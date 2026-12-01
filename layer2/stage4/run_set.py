"""
run_set.py -- Layer 2, Stage 4.  Production CLI: march one of the six carried sets on one grid to tau,
with snapshots, checkpoints, restart, a NaN stop and a run record (decisions doc sections 6, 7, 9).

    python run_set.py --set abce --grid G42
        production defaults: --domain half --device gpu --dtype float64 --tau 6, snapshots at
        tau = 2, 4, 5, 6, checkpoints every 45 min of wall time, --restart auto
    python run_set.py --set a --grid G30 --restart none
        start from tau = 0 (refused if the folder already holds this run's snapshots or checkpoints)
    python run_set.py --set abce --grid G42 --tau 9 --snap-taus 7,8,9
        tau-convergence continuation: --restart auto resumes from the tau = 6 snapshot
    python run_set.py --set ab --grid 7x10 --device cpu ...
        any n_R x n_phi grid, for harness checks

FOLDER.  --out, default config.out_dir(grid, set) = $AE8900_STAGE4_OUT/<grid>/<set>/ (scratch on
PACE).  With stem = <set>_<grid>_<domain>, the folder holds
    V_<stem>_tau<T>.npy (+ .json)      snapshots, at every --snap-taus value and at --tau itself
    ckpt_<stem>_s<steps>.npy (+ .json) checkpoints (march.py); the last --keep are kept, and all are
                                       deleted once the run completes (the final snapshot is the
                                       restart point for a longer run), unless --keep-checkpoints
    run_<stem>.log                     the march log, appended by every attempt
    run_<stem>.json                    the run record, rewritten atomically after every interval
The snapshot and checkpoint formats are io6d's (array plus JSON sidecar, atomic).

RESTART.  --restart auto (default) resumes from the restart point with the most substeps among this
stem's checkpoints and snapshots at tau <= --tau (a checkpoint the NaN stop wrote is never used), and
starts from tau = 0 when there is none.  --restart <path> resumes from that checkpoint or snapshot;
--restart none starts from tau = 0.  A resumed march continues bit for bit (march.March.resume).
A run whose record says it is complete to at least --tau is not marched again (exit 0, no file
touched).  After a NaN stop the folder is refused until the NaN checkpoint is removed or --force is
given, so a resubmitted job cannot burn GPU time repeating it.

MONITOR (on unless --no-monitor).  At every interval end, max over every stored node of
V(tau_k) - V(tau_k-1), and the numbers of nodes where that difference is > 0, > MONITOR_EPS and NaN
(V(tau_0) is the initial value, or V at the restart point).  The update only lowers V (min(0, .) at
every stage, then max with an obstacle V never falls below), so the increase is round-off at most;
test K5 scores it (tests/CRITERIA.md, Part 4).  On the GPU this copies V to the host once per
interval: two host copies of V (2 x 25 GB at G42 float64), about 5-10 s per interval.

EXIT CODES.  0 complete (or already complete); 2 NaN stop, or refused after one; 3 refused (bad
arguments, too little GPU memory, a folder that holds another run); 1 any other error.

Memory: G42 float64 half domain needs 4 x 25.3 GB on the card (an H200) and about 55 GB of host
memory while the initial value and obstacle are built (decisions doc section 9).
"""

import argparse
import glob
import json
import os
import platform
import socket
import sys
import time

import numba
import numpy as np

import config as CFG
import grid6d as G6
import io6d
import march as MA
import rk3
import targets as TG

MONITOR_EPS = 1e-11          # counted, not enforced here; K5's bound per interval (CRITERIA Part 4)
EXIT_OK, EXIT_ERROR, EXIT_NAN, EXIT_REFUSED = 0, 1, 2, 3


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

class Tee:
    """print to stdout and append to the run log, flushed per line."""

    def __init__(self, path=None):
        self.f = open(path, 'a', encoding='utf-8') if path else None

    def __call__(self, *parts):
        line = ' '.join(str(p) for p in parts)
        print(line, flush=True)
        if self.f:
            self.f.write(line + '\n')
            self.f.flush()

    def close(self):
        if self.f:
            self.f.close()


def write_json(path, obj):
    """Atomic JSON write (temporary file, fsync, rename), like io6d's sidecars."""
    tmp = '%s.tmp-%d' % (path, os.getpid())
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def parse_taus(text):
    return tuple(float(v) for v in text.split(',') if v.strip()) if text else ()


def on_interval_grid(x, interval=CFG.MARCH_INTERVAL):
    return abs(x / interval - round(x / interval)) < 1e-9


def make_grid(spec, dtype):
    """A preset name (G20 .. G50) or 'n_Rxn_phi' (harness checks)."""
    if spec in CFG.GRIDS:
        return G6.make(spec, dtype=dtype)
    n_R, n_phi = (int(v) for v in spec.lower().split('x'))
    return G6.make((n_R, n_phi), dtype=dtype)


def stem_of(set_name, grid, layout):
    return '%s_%s_%s' % (set_name, grid, layout)      # march.March._stem's form


def versions():
    out = dict(python=platform.python_version(), numpy=np.__version__, numba=numba.__version__)
    try:
        import numba_cuda
        out['numba_cuda'] = getattr(numba_cuda, '__version__', '?')
    except Exception:                                      # noqa: BLE001  (CPU-only environment)
        out['numba_cuda'] = None
    return out


# ---------------------------------------------------------------------------
# The monitor's reduction: one pass, parallel over chunks, exact (max and counts only)
# ---------------------------------------------------------------------------

@numba.njit(parallel=True, cache=False)
def _increase_chunks(cur, prev, eps, nchunk):
    n = cur.size
    mx = np.full(nchunk, -np.inf)
    npos = np.zeros(nchunk, np.int64)
    neps = np.zeros(nchunk, np.int64)
    nnan = np.zeros(nchunk, np.int64)
    for c in numba.prange(nchunk):
        lo = c * n // nchunk
        hi = (c + 1) * n // nchunk
        m = -np.inf
        a = 0
        b = 0
        z = 0
        for i in range(lo, hi):
            d = cur[i] - prev[i]
            if d != d:
                z += 1
            else:
                if d > m:
                    m = d
                if d > 0:
                    a += 1
                if d > eps:
                    b += 1
        mx[c] = m
        npos[c] = a
        neps[c] = b
        nnan[c] = z
    return mx, npos, neps, nnan


def increase_stats(cur, prev, eps=MONITOR_EPS):
    """(max of cur - prev, #(> 0), #(> eps), #NaN) over every element; max is NaN if any is NaN."""
    a = np.ascontiguousarray(cur).reshape(-1)
    b = np.ascontiguousarray(prev).reshape(-1)
    if a.shape != b.shape or a.dtype != b.dtype:
        raise ValueError('monitor: %s %s against %s %s' % (a.shape, a.dtype, b.shape, b.dtype))
    nchunk = max(1, min(4096, a.size // 65536)) * max(1, numba.get_num_threads())
    mx, npos, neps, nnan = _increase_chunks(a, b, float(eps), int(nchunk))
    z = int(nnan.sum())
    return (float('nan') if z else float(mx.max())), int(npos.sum()), int(neps.sum()), z


# ---------------------------------------------------------------------------
# The folder: restart points, NaN stops, completion
# ---------------------------------------------------------------------------

def restart_points(out, stem):
    """[(steps, tau, kind, path, sidecar)] for this stem's checkpoints and snapshots with a sidecar."""
    pts = []
    for pat in ('ckpt_%s_s*.npy' % stem, 'V_%s_tau*.npy' % stem):
        for p in glob.glob(os.path.join(out, pat)):
            sp = io6d.sidecar_path(p)
            if not os.path.exists(sp):
                continue                                   # an array without its sidecar is incomplete
            m = read_json(sp)
            tau = m['tau'] if m.get('kind') == 'snapshot' else m.get('tau_k')
            pts.append((int(m['steps']), float(tau), m.get('kind'), p, m))
    return sorted(pts, key=lambda q: (q[0], q[2] == 'snapshot'))


def nan_checkpoints(out, stem):
    return [p for (_s, _t, kind, p, m) in restart_points(out, stem) if kind == 'checkpoint' and m.get('why') == 'nan']


def choose_restart(out, stem, tau_end):
    """The restart point with the most substeps at tau <= tau_end (NaN checkpoints excluded), or None."""
    good = [q for q in restart_points(out, stem)
            if not (q[2] == 'checkpoint' and q[4].get('why') == 'nan') and q[1] <= tau_end + 1e-12]
    return good[-1][3] if good else None


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------

def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument('--set', required=True, choices=tuple(CFG.SETS), help='one of the six carried sets')
    ap.add_argument('--grid', required=True, help='G20, G30, G42, G50, or n_Rxn_phi for a harness check')
    ap.add_argument('--domain', default='half', choices=('full', 'half'), help='stored layout (default half)')
    ap.add_argument('--device', default='gpu', choices=('cpu', 'gpu'), help='default gpu')
    ap.add_argument('--dtype', default='float64', choices=('float32', 'float64'), help='default float64')
    ap.add_argument('--tau', type=float, default=CFG.TAU_MAX, help='march to this tau (default 6)')
    ap.add_argument('--snap-taus', default=','.join('%g' % s for s in CFG.SNAP_TAUS),
                    help='comma list; those <= --tau are written, and --tau always is (default 2,4,5,6)')
    ap.add_argument('--restart', default='auto', help="'auto' (default), 'none', or a checkpoint or snapshot path")
    ap.add_argument('--out', default=None, help='output folder (default config.out_dir(grid, set))')
    ap.add_argument('--checkpoint-min', type=float, default=45.0, help='wall minutes between checkpoints')
    ap.add_argument('--keep', type=int, default=2, help='checkpoints kept while running (0 keeps all)')
    ap.add_argument('--keep-checkpoints', action='store_true', help='do not delete checkpoints on completion')
    ap.add_argument('--log-every', type=int, default=100, help='min/max/NaN log every N substeps')
    ap.add_argument('--no-monitor', action='store_true', help='skip the per-interval increase check')
    ap.add_argument('--force', action='store_true', help='run even after a NaN stop or a complete record')
    return ap


def main(argv=None, _after_build=None):
    """Returns an exit code.  _after_build(backend) is a test hook (P1.6 plants a NaN through it)."""
    a = build_parser().parse_args(argv)
    argv = list(sys.argv[1:] if argv is None else argv)
    T = np.dtype(a.dtype).type
    layout = a.domain
    rho, kind, role = CFG.SETS[a.set]

    # -- arguments --------------------------------------------------------------------------------
    if not (a.tau > 0 and on_interval_grid(a.tau)):
        print('refused: --tau %g is not a positive multiple of the march interval %g' % (a.tau, CFG.MARCH_INTERVAL))
        return EXIT_REFUSED
    snaps = sorted(set(s for s in parse_taus(a.snap_taus) if s <= a.tau + 1e-12) | {a.tau})
    bad = [s for s in snaps if not (s > 0 and on_interval_grid(s))]
    if bad:
        print('refused: snapshot times %s are not positive multiples of %g' % (bad, CFG.MARCH_INTERVAL))
        return EXIT_REFUSED
    try:
        g = make_grid(a.grid, T)
    except (KeyError, ValueError) as e:
        print('refused: grid %r: %s' % (a.grid, e))
        return EXIT_REFUSED
    out = os.path.abspath(a.out or CFG.out_dir(a.grid, a.set))
    stem = stem_of(a.set, a.grid, layout)
    rec_path = os.path.join(out, 'run_%s.json' % stem)

    # -- the folder: done already, a NaN stop, or another run's files ------------------------------
    if os.path.exists(rec_path) and not a.force and a.restart == 'auto':
        r = read_json(rec_path)
        if r.get('complete') and r.get('tau_end', -1) >= a.tau - 1e-12 and r.get('dtype') == a.dtype:
            print('already complete to tau = %g: %s (nothing done)' % (r['tau_end'], rec_path))
            return EXIT_OK
    if os.path.isdir(out) and not a.force:
        nans = nan_checkpoints(out, stem)
        if nans:
            print('refused: a NaN stop left %s; inspect it, then remove it or pass --force' % nans[-1])
            return EXIT_NAN
    if a.restart == 'none':
        if os.path.isdir(out) and restart_points(out, stem):
            print('refused: %s already holds snapshots or checkpoints of %s; use --restart auto or another --out'
                  % (out, stem))
            return EXIT_REFUSED
        start = None
    elif a.restart == 'auto':
        start = choose_restart(out, stem, a.tau) if os.path.isdir(out) else None
    else:
        start = os.path.abspath(a.restart)
        if not os.path.exists(start):
            print('refused: restart file %s does not exist' % start)
            return EXIT_REFUSED

    # -- GPU memory, before minutes are spent on the targets -----------------------------------------
    shape = g.shape if layout == 'full' else g.half_shape
    nbytes = int(np.prod(shape, dtype=np.int64)) * g.dtype.itemsize
    gpu = {}
    if a.device == 'gpu':
        from numba import cuda
        if not cuda.is_available():
            print('refused: numba.cuda.is_available() is False')
            return EXIT_REFUSED
        free, total = cuda.current_context().get_memory_info()
        d = cuda.get_current_device()
        name = getattr(d, 'name', 'CUDA simulator')                        # the simulator's device has no name
        name = name.decode() if isinstance(name, bytes) else str(name)
        gpu = dict(gpu=name, gpu_total_GB=total / 1e9, gpu_free_GB_at_start=free / 1e9)
        need = 4 * nbytes + (1 << 30)
        if free < need:
            print('refused: %s has %.1f GB free; 4 arrays of %s %s need %.1f GB'
                  % (name, free / 1e9, shape, a.dtype, need / 1e9))
            return EXIT_REFUSED

    os.makedirs(out, exist_ok=True)
    log = Tee(os.path.join(out, 'run_%s.log' % stem))
    for p in glob.glob(os.path.join(out, '.*_%s_*.tmp-*' % stem)):          # left by a killed write (io6d)
        log('   removing a partial write left by an earlier attempt: %s' % p)
        os.remove(p)
    try:
        return _run(a, argv, g, T, layout, rho, kind, role, snaps, out, stem, rec_path, start, nbytes, gpu, log,
                    _after_build)
    finally:
        log.close()


def _run(a, argv, g, T, layout, rho, kind, role, snaps, out, stem, rec_path, start, nbytes, gpu, log, _after_build):
    t_start = time.time()
    job = os.environ.get('SLURM_JOB_ID')
    log('=' * 96)
    log('run_set %s  (%s)' % (' '.join(argv), time.strftime('%Y-%m-%d %H:%M:%S')))
    log('   set %s: recipe %s, %s type, role %s; grid %s (n_R %d, n_phi %d), %s domain %s, %s, %s'
        % (a.set, rho, kind, role, a.grid, g.n_R, g.n_phi, layout, tuple(int(v) for v in
                                                                        (g.shape if layout == 'full' else g.half_shape)),
           a.dtype, a.device))
    log('   host %s, SLURM job %s, NUMBA_NUM_THREADS %s, %s' % (socket.gethostname(), job,
                                                             os.environ.get('NUMBA_NUM_THREADS'), versions()))
    if gpu:
        log('   GPU %s: %.1f of %.1f GB free; this run needs 4 x %.2f GB' % (gpu['gpu'], gpu['gpu_free_GB_at_start'],
                                                                        gpu['gpu_total_GB'], nbytes / 1e9))
    log('   out %s; snapshots at tau %s; checkpoints every %g min, keep %d; restart from %s'
        % (out, ', '.join('%g' % s for s in snaps), a.checkpoint_min, a.keep, start or 'tau = 0'))

    # -- data and backend ----------------------------------------------------------------------------
    t0 = time.time()
    V0, OB = TG.set_arrays(a.set, g, layout, log=log)
    t_targets = time.time() - t0
    log('   initial value and obstacle built in %.1f s' % t_targets)
    be = rk3.make_backend(a.device, g, layout, role, V0, OB)
    del OB
    if _after_build is not None:
        _after_build(be)

    rec = dict(read_json(rec_path)) if (start and os.path.exists(rec_path)) else {}
    if rec and (rec.get('dtype') != a.dtype or rec.get('layout') != layout):
        rec = {}                                                      # another run's record: start a new one
    version = io6d.code_version()
    meta = dict(dtype=a.dtype, domain=layout, recipe=rho, type=kind, slurm_job=job, run_argv=argv)
    m = MA.March(be, a.set, a.grid, out_dir=out, snap_taus=snaps, checkpoint_s=60.0 * a.checkpoint_min,
                 keep=a.keep, log_every=a.log_every, log=log, meta=meta)
    if start:
        m.resume(start)
    history = [h for h in rec.get('history', []) if h['steps'] <= m.steps]
    segments = rec.get('segments', [])
    seg = dict(start=start or 'tau = 0', steps0=m.steps, tau0=m.tau, host=socket.gethostname(), slurm_job=job,
               device=a.device, **gpu, started=time.strftime('%Y-%m-%d %H:%M:%S'), t_targets_s=t_targets)
    segments.append(seg)
    rec.update(set=a.set, recipe=rho, type=kind, role=role, grid=a.grid, n_R=g.n_R, n_phi=g.n_phi, layout=layout,
               dtype=a.dtype, stored_nodes=int(nbytes // g.dtype.itemsize), dt=float(m.dt),
               dt_bits=m._meta()['dt_bits'], interval=CFG.MARCH_INTERVAL, tau_end=a.tau, snap_taus=snaps,
               monitor=not a.no_monitor, monitor_eps=MONITOR_EPS, code=version, versions=versions(),
               complete=False, segments=segments, history=history, out=out)

    state = dict(prev=None)
    if not a.no_monitor:
        if start:
            V = be.get_V()
            state['prev'] = V.copy() if be.name == 'cpu' else V
        else:
            state['prev'] = V0                                          # be holds its own copy of V0
    del V0

    def on_interval(tau, mm):
        h = dict(mm.history[-1])
        if state['prev'] is not None:
            cur = mm.be.get_V()
            if mm.be.name == 'cpu':
                cur = cur.copy()                                        # get_V is the live array on the CPU
            t1 = time.time()
            mx, npos, neps, nnan = increase_stats(cur, state['prev'])
            state['prev'] = cur
            h.update(max_increase=mx, n_increase_pos=npos, n_increase_gt_eps=neps, n_increase_nan=nnan,
                     monitor_s=time.time() - t1)
            mm.log('   monitor tau %.2f: max increase %.3e, nodes > 0: %d, > %g: %d, NaN %d'
                   % (tau, mx, npos, MONITOR_EPS, neps, nnan))
        h['segment'] = len(segments) - 1
        rec['history'].append(h)
        rec['tau_reached'] = tau
        seg.update(steps=mm.steps, wall_s=time.time() - t_start)
        write_json(rec_path, rec)

    m.on_interval = on_interval
    write_json(rec_path, rec)
    try:
        res = m.run(a.tau)
    except FloatingPointError as e:
        log('*** %s' % e)
        seg.update(exit='nan', steps=m.steps, wall_s=time.time() - t_start, finished=time.strftime('%Y-%m-%d %H:%M:%S'))
        write_json(rec_path, rec)
        return EXIT_NAN

    # -- completion: the final snapshot reads back, then the checkpoints go ----------------------------
    final = m.snapshot_path(a.tau)
    side = io6d.sidecar(final)
    A = np.load(final, mmap_mode='r', allow_pickle=False)
    if list(A.shape) != side['shape'] or str(A.dtype) != side['dtype'] or side['steps'] != m.steps:
        raise RuntimeError('final snapshot %s does not read back as written' % final)
    del A
    removed = []
    if not a.keep_checkpoints:
        for (_s, _t, k, p, _m) in restart_points(out, stem):
            if k == 'checkpoint':
                for q in (p, io6d.sidecar_path(p)):
                    if os.path.exists(q):
                        os.remove(q)
                removed.append(os.path.basename(p))
    seg.update(exit='complete', steps=m.steps, wall_s=time.time() - t_start,
               finished=time.strftime('%Y-%m-%d %H:%M:%S'))
    rec.update(complete=True, steps=m.steps, final_snapshot=os.path.basename(final),
               snapshots=sorted(os.path.basename(p) for p in glob.glob(os.path.join(out, 'V_%s_tau*.npy' % stem))))
    write_json(rec_path, rec)
    log('complete: tau %g, %d substeps, march %.0f s (%.3f s per substep), wall %.0f s; checkpoints removed: %s'
        % (a.tau, res['steps'], res['wall_s'], res['wall_s'] / max(1, res['steps'] - seg['steps0']),
           time.time() - t_start, ', '.join(removed) or 'none'))
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
