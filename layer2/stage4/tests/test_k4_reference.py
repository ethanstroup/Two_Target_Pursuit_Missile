"""
test_k4_reference.py -- Layer 2, Stage 4, test K4 (tests/CRITERIA.md Part 9): the custom kernel
against hj_reachability 0.7.0 doing the same 6D solve (ref_hjr.py), full domain, float64, both on
the CPU, sets {a} (team, recipe I) and {a,b,c,e} (bandit, recipe IV, reads the M5 field), to
tau = 2, compared at every 0.25 interval end on the real nodes.

Grid: AE8900_K4_GRID (default G20, the registered grid; anything else is a harness check).
Horizon: AE8900_K4_TAU (default 2).  Sets: AE8900_K4_SETS (default "a abce").
"""

import os
import shutil
import sys
import tempfile
import time

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import grid6d as G6
import march as MA
import rk3
import targets as TG

GRID = os.environ.get('AE8900_K4_GRID', 'G20')
TAU = float(os.environ.get('AE8900_K4_TAU', '2.0'))
SETS = os.environ.get('AE8900_K4_SETS', 'a abce').split()
BOUND = 1e-6


def make_grid64(name):
    if 'x' in name and not name.startswith('G'):
        a, b = name.split('x')
        return G6.make((int(a), int(b)), dtype=np.float64)
    return G6.make(name, dtype=np.float64)


def cert(V, d):
    return np.where(V < -d, -1, np.where(V > d, 1, 0)).astype(np.int8)


def kernel_march(g, set_name, V0, OB, taus):
    """The custom kernel (CPU build, full layout, float64): V on the real nodes at every interval end."""
    real = (slice(g.n_ghost, None),) * 1 + (slice(None),) * 2 + (slice(g.n_ghost, None),) + (slice(None),) * 2
    keep = {}

    def on_interval(tau, m):
        keep[round(tau, 6)] = m.be.get_V()[real].copy()

    tmp = tempfile.mkdtemp(prefix='k4_')
    try:
        be = rk3.CPUBackend(g, 'full', CFG.SETS[set_name][2], V0, OB)
        m = MA.March(be, 'k4' + set_name, GRID, out_dir=tmp, snap_taus=(), checkpoint_s=0, log_every=100,
                     on_interval=on_interval)
        t0 = time.time()
        res = m.run(max(taus))
        wall = time.time() - t0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return keep, res, wall


def main():
    import ref_hjr as REF
    rec = C.Recorder('K4', 'custom kernel against hj_reachability 6D (%s, float64, tau = %g, sets %s)'
                     % (GRID, TAU, ' '.join(SETS)))
    g = make_grid64(GRID)
    d = CFG.delta(GRID) if GRID in CFG.GRIDS else float(g.dR64)
    taus = [CFG.MARCH_INTERVAL * (k + 1) for k in range(int(round(TAU / CFG.MARCH_INTERVAL)))]
    real = (slice(g.n_ghost, None),) + (slice(None),) * 2 + (slice(g.n_ghost, None),) + (slice(None),) * 2
    worst, opp_all, cls_all, nan_all = 0.0, 0, 0, 0
    for s in SETS:
        V0, OB = TG.set_arrays(s, g, 'full', dtype=np.float64)
        ker, res, wall_k = kernel_march(g, s, V0, OB, taus)
        ref, dt_hj, wall_r = REF.march(g, CFG.SETS[s][2], V0, OB, taus,
                                       log=lambda m: print(m, flush=True))
        del V0, OB
        for tau in taus:
            a, b = ker[round(tau, 6)], ref[round(tau, 6)][real]
            nan = int(np.isnan(a).sum() + np.isnan(b).sum())
            e = C.worst(np.abs(a - b))
            ca, cb = cert(a, d), cert(b, d)
            cls = int(np.sum(ca != cb))
            opp = int(np.sum(ca.astype(np.int16) * cb < 0))
            worst, cls_all, opp_all, nan_all = max(worst, e), cls_all + cls, opp_all + opp, nan_all + nan
            rec.report('%s tau = %.2f: max |V_kernel - V_hjr| %.3e (of max |V| %.3e); class differences %d; '
                       'opposite strict %d' % (s, tau, e, float(np.abs(b).max()), cls, opp), '')
        rec.report('%s dt: kernel %.12g, hj euler_step %.12g (relative difference %.1e)'
                   % (s, float(G6.dt(g)), dt_hj, abs(float(G6.dt(g)) - dt_hj) / dt_hj), '')
        rec.report('%s wall: kernel %.0f s (%d substeps), hj_reachability %.0f s' % (s, wall_k, res['steps'], wall_r), '')
        u, c = np.unique(cert(ker[round(TAU, 6)], d), return_counts=True)
        rec.report('%s kernel classes at tau %g (-1: V < -delta, 0: TIE, 1: V > delta)' % (s, TAU), dict(zip(u.tolist(), c.tolist())))
        del ker, ref
    rec.check('K4.1', 'max |V_kernel - V_hjr| over real nodes, every interval end, both sets', worst,
              '%g absolute' % BOUND, worst <= BOUND)
    rec.check('K4.2', 'nodes with opposite strict certified classes at delta = %.3f' % d, opp_all, '0', opp_all == 0)
    rec.check('K4.3', 'certified-class differences at delta (one side TIE)', cls_all, '0', cls_all == 0)
    rec.check('K4.4', 'no NaN in either solve', nan_all, '0', nan_all == 0)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
