"""
test_l1_lookup.py -- Layer 2, Stage 4, test L1: lookup6d.py (tests/CRITERIA.md, Part 6).

Grid 7x10, float64, 1e5 random states.  The reference for L1.2 is scipy's RegularGridInterpolator
(linear) on the full array padded with one periodic copy of each angle axis: an implementation
independent of lookup6d's corner loop.
"""

import math
import sys

import _common as C                                       # sets the import paths
import numpy as np
from scipy.interpolate import RegularGridInterpolator

import grid6d as G6
import lookup6d as LK

N_R, N_PHI = 7, 10
N_STATES = 10 ** 5
SEED = 20261205
BOUND = 1e-12


def rf_symmetric(V, n):
    """(V + V o Rf) / 2 on the full layout: Rf negates all four angles."""
    rf = (n - np.arange(n)) % n
    W = V[:, rf][:, :, rf][:, :, :, :, rf][:, :, :, :, :, rf]
    return 0.5 * (V + W)


def half_of(V, g):
    return np.ascontiguousarray(V[:, :g.n_phi // 2 + 1])


def random_states(g, rng, n, r_lo=None):
    r_lo = g.R64[0] * 0 if r_lo is None else r_lo
    R = lambda: rng.uniform(r_lo, g.R64[-1], n)
    A = lambda: rng.uniform(-math.pi, math.pi, n)
    return np.stack([R(), A(), A(), R(), A(), A()], -1)


def scipy_reference(V, g, x):
    """Linear interpolation on the array padded periodically in each angle (independent of lookup6d)."""
    n = g.n_phi
    P = V
    for ax in (1, 2, 4, 5):
        P = np.concatenate([P, np.take(P, [0], axis=ax)], axis=ax)
    ang = -math.pi + g.dphi64 * np.arange(n + 1)
    axes = (g.R64, ang, ang, g.R64, ang, ang)
    f = RegularGridInterpolator(axes, P, method='linear', bounds_error=True)
    y = x.copy()
    for d in (1, 2, 4, 5):
        y[:, d] = -math.pi + np.mod(y[:, d] + math.pi, 2 * math.pi)
    return f(y)


def main():
    rec = C.Recorder('L1', 'lookup6d.py: multilinear 6D lookup (7x10, float64)')
    rng = np.random.default_rng(SEED)
    g = G6.make((N_R, N_PHI), dtype=np.float64)
    Vf = rng.normal(0.0, 1.0, g.shape)
    scale = float(np.abs(Vf).max())

    # ---- L1.1 at node coordinates ----------------------------------------------------------------
    worst, notes = 0.0, []
    Vs = rf_symmetric(Vf, N_PHI)
    for layout, V in (('full', Vs), ('half', half_of(Vs, g))):
        idx = tuple(rng.integers(0, s, 10 ** 4) for s in g.shape)
        idx = (np.maximum(idx[0], g.n_ghost),) + idx[1:3] + (np.maximum(idx[3], g.n_ghost),) + idx[4:]  # R >= 0
        got = LK.lookup(V, g, layout, LK.node_states(g, idx))
        want = LK.read_nodes(V, g, layout, idx)
        d = C.max_abs_diff(got, want) / scale
        worst = C.worst(worst, d)
        notes.append('%s %.2e' % (layout, d))
    rec.check('L1.1', 'lookup at node coordinates == stored value, both layouts (1e4 nodes each)',
              worst, '%g of max|V|' % BOUND, worst <= BOUND, '; '.join(notes))

    # ---- L1.2 against scipy on the periodically padded full array ----------------------------------
    x = random_states(g, rng, N_STATES, r_lo=0.0)
    x[: N_STATES // 10, 1] = -math.pi + g.dphi64 * (N_PHI - 1) + rng.uniform(0, g.dphi64, N_STATES // 10)  # wrap cells
    x[N_STATES // 10: N_STATES // 5, 5] = math.pi - rng.uniform(0, g.dphi64, N_STATES // 10)
    got = LK.lookup(Vf, g, 'full', x)
    want = scipy_reference(Vf, g, x)
    d2 = C.max_abs_diff(got, want) / scale
    rec.check('L1.2', 'full layout against scipy RegularGridInterpolator (periodic padding), 1e5 states incl. wrap cells',
              d2, '%g of max|V|' % BOUND, d2 <= BOUND, 'max|V| %.3f' % scale)

    # ---- L1.3 half against full on an Rf-symmetric array --------------------------------------------
    x3 = random_states(g, rng, N_STATES, r_lo=0.0)
    d3 = C.max_abs_diff(LK.lookup(half_of(Vs, g), g, 'half', x3), LK.lookup(Vs, g, 'full', x3)) / scale
    rec.check('L1.3', 'Rf-symmetric array: half-layout lookup == full-layout lookup, 1e5 states',
              d3, '%g of max|V|' % BOUND, d3 <= BOUND, '')

    # ---- L1.4 refusals --------------------------------------------------------------------------------
    x4 = random_states(g, rng, 1000, r_lo=0.0)
    x4[0:250, 0] = -rng.uniform(1e-9, 1.0, 250)
    x4[250:500, 3] = g.R64[-1] + rng.uniform(1e-6, 1.0, 250)
    v4 = LK.lookup(Vs, g, 'full', x4)
    ok4 = bool(np.isnan(v4[:500]).all() and np.isfinite(v4[500:]).all())
    rec.check('L1.4', 'NaN for some R_i < 0 or R_i > 12, finite otherwise', 'ok' if ok4 else 'differs', 'exact', ok4,
              'NaN %d of 500 refused, finite %d of 500 others' % (np.isnan(v4[:500]).sum(), np.isfinite(v4[500:]).sum()))
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
