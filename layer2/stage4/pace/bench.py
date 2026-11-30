"""
bench.py -- Layer 2, Stage 4.  The benchmark of the decisions doc section 9: seconds per substep of the
6D kernel on one device, a grid and a layout, then the cost of a full march to tau = 6.

    python bench.py --device cpu --grid G30 --layout half [--set a] [--warm 3] [--timed 50]
    python bench.py --device gpu --grid G42 --layout half
    python bench.py --device gpu --grid G42 --layout half --dtype float64      (H200: 4 arrays of 25 GB)

Set {a} by default: its data needs no continuation field, and the kernel's cost does not depend on
the data.  Warm-up substeps (and the JIT compile) are excluded; the timed substeps are full RK3
steps of size dt, ghost refresh included.  Reports seconds per substep, ns per stored node per
substep, peak host memory (and device memory on a GPU), and extrapolates: substeps to tau = 6
(grid6d's float32 loop, decisions doc section 2) times seconds per substep, in hours per set.
Appends one JSON line per run to $WORK/bench/bench.jsonl (or --out).
"""

import argparse
import json
import os
import resource
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import numpy as np                                        # noqa: E402

import config as CFG                                      # noqa: E402
import grid6d as G6                                       # noqa: E402
import march as MA                                        # noqa: E402
import rk3                                                # noqa: E402
import targets as TG                                      # noqa: E402


def substeps_to(g, tau=CFG.TAU_MAX):
    dt = G6.dt(g)
    n, t = 0, 0.0
    while t < tau - 1e-12:
        nxt = min(t + CFG.MARCH_INTERVAL, tau)
        n += len(MA.interval_substeps(t, nxt, dt, dtype=g.dtype))
        t = nxt
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--device', default='cpu', choices=('cpu', 'gpu'))
    ap.add_argument('--grid', default='G30', help='G20 .. G50, or n_Rxn_phi for a harness check')
    ap.add_argument('--layout', default='half', choices=('full', 'half'))
    ap.add_argument('--set', default='a', choices=tuple(CFG.SETS))
    ap.add_argument('--dtype', default='float32', choices=('float32', 'float64'))
    ap.add_argument('--warm', type=int, default=3)
    ap.add_argument('--timed', type=int, default=50)
    ap.add_argument('--out', default=os.path.join(os.path.expanduser(os.environ.get(
        'AE8900_STAGE4_OUT', '~/scratch/ae8900_layer2_stage4')), 'bench', 'bench.jsonl'))
    a = ap.parse_args()

    spec = a.grid if a.grid in CFG.GRIDS else tuple(int(v) for v in a.grid.split('x'))
    g = G6.make(spec, dtype=np.dtype(a.dtype).type)
    rho, kind, role = CFG.SETS[a.set]
    t0 = time.time()
    V0, OB = TG.set_arrays(a.set, g, a.layout)
    t_targets = time.time() - t0
    be = rk3.make_backend(a.device, g, a.layout, role, V0, OB)
    del V0
    if a.device == 'cpu':
        del OB
    dt = G6.dt(g)
    nodes = int(np.prod(be.shape, dtype=np.int64))
    sync = (lambda: be.cuda.synchronize()) if a.device == 'gpu' else (lambda: None)
    t0 = time.time()
    for _ in range(a.warm):
        rk3.step(be, dt)
    sync()
    t_warm = time.time() - t0
    t0 = time.time()
    for _ in range(a.timed):
        rk3.step(be, dt)
    sync()
    t_timed = time.time() - t0
    lo, hi, nan = be.stats()
    s = t_timed / a.timed
    n6 = substeps_to(g)
    rec = dict(host=socket.gethostname(), device=a.device, grid=a.grid, layout=a.layout, set=a.set, dtype=a.dtype,
               stored_nodes=nodes, dt=float(dt), warm=a.warm, timed=a.timed, s_per_substep=s,
               ns_per_node_substep=s / nodes * 1e9, substeps_to_tau6=n6, hours_per_set_tau6=s * n6 / 3600,
               t_targets_s=t_targets, t_warm_s=t_warm, minV=lo, maxV=hi, nan=nan,
               peak_host_GB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6,
               threads=int(os.environ.get('NUMBA_NUM_THREADS', '0') or 0),
               slurm_job=os.environ.get('SLURM_JOB_ID'), written=time.strftime('%Y-%m-%d %H:%M:%S'))
    if a.device == 'gpu':
        dev = be.cuda.get_current_device()
        free, total = be.cuda.current_context().get_memory_info()
        rec.update(gpu=str(dev.name), gpu_used_GB=(total - free) / 1e9, gpu_total_GB=total / 1e9)
    print(json.dumps(rec, indent=1))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'a') as f:
        f.write(json.dumps(rec) + '\n')
    return 0 if nan == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
