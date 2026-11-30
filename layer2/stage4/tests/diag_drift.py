"""
diag_drift.py -- Layer 2, Stage 4.  How far the float32 solve drifts from a float64 solve of the same
problem out to tau = 6, and whether the half domain stays exact.  A diagnostic, not a registered test.

Why: the PACE tau = 2 runs (2026-11-30) showed the float32 round-off differences growing with tau:
half against full 2.9e-6 at tau = 0.25 and 5.9e-4 at tau = 2 (K2), the same growth in K3's P and Rf
asymmetries, and K2.2's first certified-class flip at tau = 2.  Production marches to tau = 6, so
the growth has to be measured before choosing float32 or float64, which decides how G42 and G50
fit on a GPU.

What: for each set, four solves of the same data marched in lockstep, 0.25 interval by interval:
float32 full, float32 half, float64 full, float64 half.  At every interval end:
    e32       max |V32 - V64| (full domain), over every node and over nodes with |V64| <= 2 delta
    flips     real nodes whose certified class at delta differs between V32 and V64
    hf32/64   max |V_half - V_full| per dtype (the half domain is exact if hf64 stays at round-off)
    rf32/64   the full solves' own Rf asymmetry
Writes one JSON line per interval end and set to <out>/drift.jsonl and prints a table, then the
decision rule fixed in the decisions doc (section 9, "Float32 drift check") before this ran: float32
stays if e32 over |V64| <= 2 delta is <= 1e-3 and hf64 <= 1e-12 at every interval end of every set.

    python layer2/stage4/tests/diag_drift.py [--grid G20] [--tau 6] [--sets abce,a] [--device gpu]
                                             [--out DIR]

Needs the M5 field (AE8900_M5_OUT) for sets II, IV, V.  GPU memory at G20: about 10 GB.
"""

import argparse
import json
import os
import sys
import time

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import grid6d as G6
import march as MA
import rk3
import rhs_kernel as RK
import targets as TG


def cert(V, d):
    return np.where(V < -d, -1, np.where(V > d, 1, 0))


def amax(a):
    return C.worst(float(np.max(a))) if a.size else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--grid', default='G20')
    ap.add_argument('--tau', type=float, default=6.0)
    ap.add_argument('--sets', default='abce,a')
    ap.add_argument('--device', default='gpu', choices=('gpu', 'cpu'))
    ap.add_argument('--out', default=os.path.join(os.path.expanduser(os.environ.get(
        'AE8900_STAGE4_OUT', '~/scratch/ae8900_layer2_stage4')), 'diag_drift'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    jl = open(os.path.join(a.out, 'drift.jsonl'), 'a')
    field = TG.load_field()
    spec = a.grid if a.grid in CFG.GRIDS else tuple(int(v) for v in a.grid.split('x'))   # '7x10': harness check
    grids = {dt: G6.make(spec, dtype=dt) for dt in (np.float32, np.float64)}
    g32 = grids[np.float32]
    delta = CFG.delta(a.grid) if a.grid in CFG.GRIDS else float(g32.dR64)
    gh, h1 = g32.n_ghost, g32.n_phi // 2 + 1
    target = 'cuda' if a.device == 'gpu' else 'cpu'
    ns = {dt: RK.build(dt, target) for dt in grids}
    quiet = lambda *x: None                               # noqa: E731
    worst_near, worst_hf64 = 0.0, 0.0
    print('grid %s, delta %.4f, tau %g, device %s, sets %s' % (a.grid, delta, a.tau, a.device, a.sets), flush=True)
    for s in a.sets.split(','):
        rho, kind, role = CFG.SETS[s]
        runs = {}
        for dt, g in grids.items():
            for layout in ('full', 'half'):
                V0, OB = TG.set_arrays(s, g, layout, field=field)
                be = rk3.make_backend(a.device, g, layout, role, V0, OB, ns=ns[dt])
                runs[(dt, layout)] = MA.March(be, s, a.grid, snap_taus=(), checkpoint_s=0, log_every=0,
                                              write=False, log=quiet)
                del V0, OB
        print('\nset %s (%s, %s)\n  tau   e32 all    e32 |V|<=2d  flips  hf32       hf64       rf32       rf64'
              % (s, rho, kind), flush=True)
        t0 = time.time()
        n_int = int(round(a.tau / CFG.MARCH_INTERVAL))
        for k in range(1, n_int + 1):
            tau = k * CFG.MARCH_INTERVAL
            for m in runs.values():
                m.run(tau)
            F32 = runs[(np.float32, 'full')].be.get_V().astype(np.float64)
            F64 = runs[(np.float64, 'full')].be.get_V()
            H32 = runs[(np.float32, 'half')].be.get_V().astype(np.float64)
            H64 = runs[(np.float64, 'half')].be.get_V()
            d = np.abs(F32 - F64)
            near = np.abs(F64) <= 2 * delta
            r32, r64 = F32[gh:, :, :, gh:], F64[gh:, :, :, gh:]
            rec = dict(grid=a.grid, set=s, tau=tau, delta=delta,
                       e32=amax(d), e32_near=amax(d[near]), flips=int(np.sum(cert(r32, delta) != cert(r64, delta))),
                       hf32=C.max_abs_diff(H32, F32[:, :h1]), hf64=C.max_abs_diff(H64, F64[:, :h1]),
                       rf32=C.max_abs_diff(F32, C.rf_image(F32)), rf64=C.max_abs_diff(F64, C.rf_image(F64)),
                       min64=float(F64.min()), real_nodes=int(r64.size), wall_s=time.time() - t0)
            del d, near, F32, F64, H32, H64, r32, r64
            worst_near, worst_hf64 = max(worst_near, rec['e32_near']), max(worst_hf64, rec['hf64'])
            jl.write(json.dumps(rec) + '\n')
            jl.flush()
            print('  %4.2f  %.3e  %.3e  %5d  %.3e  %.3e  %.3e  %.3e'
                  % (tau, rec['e32'], rec['e32_near'], rec['flips'], rec['hf32'], rec['hf64'], rec['rf32'],
                     rec['rf64']), flush=True)
        del runs
    jl.close()
    keep = worst_near <= 1e-3 and worst_hf64 <= 1e-12
    print('\ndecision rule (decisions doc section 9): max e32 over |V64| <= 2 delta = %.3e (bound 1e-3), '
          'max hf64 = %.3e (bound 1e-12) -> %s' % (worst_near, worst_hf64,
                                                   'float32 stays' if keep else 'float64 for production'), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
