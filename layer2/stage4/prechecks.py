"""
prechecks.py -- Layer 2, Stage 4.  The one-line checks on the 3D continuation field that the
decisions doc (section 10) requires before production.  Runs on the laptop: it reads only the
delivered M5 pole field, through Stage 1's fields.py.

  1. max |ell_1| < 10 on the real rows of every 6D grid (so hat-ell = ell at every node).
  2. Regression guard at the 6D delta: V_RA1(., T_c) > delta and V_RA2(., T_c) > delta on all of
     R >= R_* = 6.14, T_c = 6.  Checked on the 3D field's own nodes and at the pair nodes each
     6D grid will look up.  Also reported: R_*(delta), the outer radius of
     {V_RA1 <= delta} U {V_RA2 <= delta}, and the regression slab R_2 > 2 tau + max(Rbar_0, R_*(delta))
     at tau = 2 with the rows of each grid that lie in it.
  3. The outer-face condition of the M5 pole solve: linear extrapolation at both R ends
     (resolved in the decisions doc section 3 from pole.make_grid; restated, not recomputed).

Usage:  python layer2/stage4/prechecks.py            writes prechecks_out/prechecks.json
"""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config as CFG                                    # noqa: E402
import grid6d as G6                                     # noqa: E402

sys.path.insert(0, CFG.STAGE1)
import fields as F                                      # noqa: E402  (layer2/stage1; adds layer1 paths)
import ell as E                                         # noqa: E402

R_STAR = 6.14
TAU_REG = 2.0


def check_ell():
    out = {}
    for name in CFG.GRIDS:
        g = G6.make(name)
        R = g.R64[g.n_ghost:]
        Rg, P1, P2 = np.meshgrid(R, g.phi64, g.phi64, indexing='ij')
        L = E.ell(Rg, P1, P2)
        out[name] = float(np.abs(L).max())
    return out


def outer_radius(pf, V, delta):
    """Largest real-row R where V_RA1 <= delta or V_RA2 = V_RA1 o S <= delta (grid nodes)."""
    real = pf.R > 0
    bad = (V <= delta) | (np.swapaxes(V, 1, 2) <= delta)
    rows = np.where(real & bad.any(axis=(1, 2)))[0]
    return float(pf.R[rows[-1]]) if rows.size else float('nan')


def check_guard(pf, V, name):
    g = G6.make(name)
    delta = CFG.delta(name)
    # (a) the 3D field's own nodes, R >= R_STAR
    rows = pf.R >= R_STAR
    v1 = V[rows]
    v2 = np.swapaxes(V, 1, 2)[rows]
    m1, m2 = float(v1.min()), float(v2.min())
    # (b) the pair nodes this 6D grid looks up, R >= R_STAR (multilinear, as targets.py will)
    R = g.R64[g.n_ghost:]
    R = R[R >= R_STAR]
    Rg, P1, P2 = np.meshgrid(R, g.phi64, g.phi64, indexing='ij')
    y = np.stack([Rg.ravel(), P1.ravel(), P2.ravel()], 1)
    l1 = F.lookup(pf, V, y)
    l2 = F.lookup(pf, V, F.mirror(y))
    n1, n2 = float(np.nanmin(l1)), float(np.nanmin(l2))
    nan = int(np.isnan(l1).sum() + np.isnan(l2).sum())
    r_star = outer_radius(pf, V, delta)
    slab = 2 * TAU_REG + max(float(E.RBAR0), r_star)
    rows6 = g.R64[g.n_ghost:]
    return dict(delta=delta,
                min_VRA1_nodes=m1, min_VRA2_nodes=m2,
                min_VRA1_6d_lookups=n1, min_VRA2_6d_lookups=n2, nan_lookups=nan,
                passed=bool(min(m1, m2, n1, n2) > delta and nan == 0),
                R_star_delta=r_star,
                slab_threshold_tau2=slab,
                slab_rows=int(np.sum(rows6 > slab)),
                slab_rows_at_10_14=int(np.sum(rows6 > 2 * TAU_REG + R_STAR)))


def main():
    pf = F.load()
    V = pf.field(CFG.T_C)
    res = dict(field=pf.tag, T_c=CFG.T_C, R_star=R_STAR, Rbar0=float(E.RBAR0),
               ell_max=check_ell(), guard={})
    print('Field %s at horizon %g: %d rows (R %.3f .. %.3f), n_phi %d'
          % (pf.tag, CFG.T_C, len(pf.R), pf.R[0], pf.R[-1], pf.n_phi))
    print('\n1. max |ell_1| on real rows:', ', '.join('%s %.4f' % kv for kv in res['ell_max'].items()),
          '->', 'PASS' if max(res['ell_max'].values()) < 10 else 'FAIL')
    print('\n2. Regression guard, R >= %.2f, horizon %g' % (R_STAR, CFG.T_C))
    for name in CFG.GRIDS:
        r = check_guard(pf, V, name)
        res['guard'][name] = r
        print('  %s delta %.3f: min V_RA1 %.4f / V_RA2 %.4f on 3D nodes; %.4f / %.4f at 6D lookups -> %s'
              % (name, r['delta'], r['min_VRA1_nodes'], r['min_VRA2_nodes'], r['min_VRA1_6d_lookups'],
                 r['min_VRA2_6d_lookups'], 'PASS' if r['passed'] else 'FAIL'))
        print('       R_*(delta) = %.3f; tau=2 slab R_2 > %.3f holds %d rows (%d rows beyond 10.14)'
              % (r['R_star_delta'], r['slab_threshold_tau2'], r['slab_rows'], r['slab_rows_at_10_14']))
    print('\n3. Outer face of the M5 pole solve: linear extrapolation at both R ends (pole.make_grid).')
    out = os.path.join(HERE, 'prechecks_out')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'prechecks.json'), 'w') as f:
        json.dump(res, f, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
