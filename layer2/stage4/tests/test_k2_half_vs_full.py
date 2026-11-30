"""
test_k2_half_vs_full.py -- Layer 2, Stage 4, test K2: the half domain (reflection Rf) against the full
domain (tests/CRITERIA.md, Part 2).

Set {a,b,c,e} (recipe IV, avoid type, bandit role, V_RA2 lookups), the same initial value and
obstacle from targets.set_arrays in each layout, the same kernel and march.  The quarter domain is
not built (no G50 go), so its half of K2 does not apply.

Horizon: AE8900_K_TAU (default 0.5; the PACE confirmation run sets 2).  Grid: AE8900_K_GRID
(default G20).  Set: AE8900_K2_SET (default abce; anything else is a harness check).
"""

import os
import sys
import time

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import grid6d as G6
import march as MA
import rhs_kernel as RK
import rk3
import targets as TG

TAU = float(os.environ.get('AE8900_K_TAU', '0.5'))
GRID = os.environ.get('AE8900_K_GRID', 'G20')
SET = os.environ.get('AE8900_K2_SET', 'abce')


def cert(V, d):
    return np.where(V < -d, -1, np.where(V > d, 1, 0))


def solve(g, layout, field, ns, log=print):
    rho, kind, role = CFG.SETS[SET]
    V0, OB = TG.set_arrays(SET, g, layout, field=field)
    be = rk3.CPUBackend(g, layout, role, V0, OB, ns=ns)
    del V0
    out = {}

    def on_interval(tau, m):
        V = m.be.get_V()
        h = V[:, :g.n_phi // 2 + 1] if layout == 'full' else V
        out[round(tau, 6)] = dict(V=h.copy(), nan=int(np.isnan(V).sum()),
                                  rf=C.max_abs_diff(V, C.rf_image(V)) if layout == 'full' else None)

    m = MA.March(be, SET, GRID, snap_taus=(), checkpoint_s=0, log_every=50, on_interval=on_interval, write=False)
    t0 = time.time()
    res = m.run(TAU)
    log('   %s layout: %d substeps in %.0f s' % (layout, res['steps'], time.time() - t0))
    return out, res


def main():
    rec = C.Recorder('K2', 'Half domain against full domain (%s, set %s, tau = %g)' % (GRID, SET, TAU))
    g = C.make_grid(GRID)
    delta = CFG.delta(GRID) if GRID in CFG.GRIDS else float(g.dR64)
    gh = g.n_ghost
    field = TG.load_field()
    ns = RK.build(g.dtype, 'cpu')
    full, rf_res = solve(g, 'full', field, ns)
    half, rh_res = solve(g, 'half', field, ns)
    taus = sorted(full)
    errs, nan = [], 0
    for tau in taus:
        a, b = half[tau]['V'], full[tau]['V']
        e = C.max_abs_diff(a, b)
        errs.append(e)
        nan += half[tau]['nan'] + full[tau]['nan']
        rec.report('tau = %.2f: max |V_half - V_full| = %.3e; nodes above 1e-6: %d; full solve Rf asymmetry %.3e'
                   % (tau, e, int(np.sum(np.abs(a - b) > 1e-6)), full[tau]['rf']), '')
    k21 = C.worst(*errs)
    rec.check('K2.1', 'max |V_half - V_full| over every stored node, every interval end', k21, '1e-5 absolute',
              k21 <= 1e-5)
    last = taus[-1]
    a = half[last]['V'][gh:, :, :, gh:]
    b = full[last]['V'][gh:, :, :, gh:]
    cls = int(np.sum(cert(a, delta) != cert(b, delta)))
    rec.check('K2.2', 'certified class at delta = %.3f, stored nodes with real rows, tau = %.2f' % (delta, last), cls,
              '0 differences', cls == 0)
    rec.check('K2.3', 'no NaN in either solve at any interval end', nan, 'exact (0)', nan == 0)
    rec.report('seconds per substep, last interval (the first includes compilation): full %.2f, half %.2f'
               % (rf_res['history'][-1]['s_per_substep'], rh_res['history'][-1]['s_per_substep']), '')
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
