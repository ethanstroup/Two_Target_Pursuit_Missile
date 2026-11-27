"""
fields.py -- Layer 2, Stage 1.  The Layer 1 reach-avoid field as a lookup on pair states.

Roadmap section 4, steps 1-2.  One stored field, V_RA1(., T), on M5's pole grid; its mirror
V_RA2 = V_RA1 o S comes free at every horizon (S swaps phi_1 and phi_2, index-exact on the grid).

A pair state y = (R, phi_1, phi_2) is the Layer 1 state with the attacker as player 1 and the
bandit as player 2 (Formulation v0.3.1 section 2).  Lookups follow three rules:

  * R < 0 is never looked up.  The ghost rows below zero hold the mirrored values (pole.py), so a
    lookup at small R > 0 interpolates across R = 0 correctly; a state with R < 0 must be flipped
    first (Formulation section 2: never evaluate ell.py at R_i < 0).
  * R > R_max (12 on the delivered grids) has no field.  Those lookups return NaN, and the flags
    built on them are 'off grid', except where the far-field rule below decides the sign exactly.
  * Only stored horizons are read.  V_RA1(., T) is nonincreasing in T (the tube clamp takes a min
    over a longer window), so a row that needs horizon T must read that snapshot: an earlier one
    over-states 'safe' and a later one over-states 'win'.

Far-field rule.  Both target sets lie in R <= Rbar_0 (= 3 + pi), and |dR/dt| <= 2.  From R > Rbar_0
+ 2T no touch is possible on [0, T] under any controls, so every play has payoff
min_t ell_1 > 0 and min_t ell_2 > 0.  With the 'sdist' weights each ell is at least
(R - R_hi) / sqrt(5) >= (R - Rbar_0) / sqrt(5), so from R > Rbar_0 + 2T + sqrt(5) * delta both
V_RA1(., T) > delta and V_RA2(., T) > delta hold for either one-sided value, path by path.
"""

import json
import os
import sys
from collections import OrderedDict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'layer1', 'M5'))
sys.path.insert(0, os.path.join(ROOT, 'layer1', 'common'))

import ell as E          # noqa: E402  (layer1/common, which imports layer0's constants)
import sim_m5 as SIM     # noqa: E402  (interpolation rule shared with M5's rollouts)

M5_OUT = os.path.join(ROOT, 'layer1', 'M5', 'm5_out', 'm5_out_V1_pole')
RBAR0 = E.RBAR0


CACHE_BYTES = 1.0e9        # snapshots held in memory at once, per field (the fine stack is 1.7 GB)


class PairField:
    """
    Snapshots of one field on one pole grid (V_RA1, or a cooperative tube V_co).  Arrays keep the
    ghost rows; `geom` covers every row.  Snapshots are read from `source` on first use and kept
    in a least-recently-used cache of about CACHE_BYTES, so a fine-grid stack fits in memory.
    """

    def __init__(self, R_nodes, n_phi, source, cell, tag=''):
        self.R = np.asarray(R_nodes, float)
        self.n_phi = int(n_phi)
        self.geom = SIM.Geom.from_R(self.R, self.n_phi)
        self.R_max = float(self.R[-1])
        self.cell = float(cell)
        self.tag = tag
        self.source = source
        self.names = {round(float(k), 6): k for k in source.keys()}
        self.horizons = np.array(sorted(self.names))
        nbytes = 4 * len(self.R) * self.n_phi ** 2
        self.cache_max = max(8, int(CACHE_BYTES // nbytes))
        self.cache = OrderedDict()

    def has(self, T):
        return round(float(T), 6) in self.names

    def field(self, T):
        """The snapshot at horizon T.  Only stored horizons (see the module note)."""
        key = round(float(T), 6)
        if key not in self.names:
            raise KeyError('%s: no snapshot at horizon %g (stored %g .. %g)'
                           % (self.tag, T, self.horizons[0], self.horizons[-1]))
        if key in self.cache:
            self.cache.move_to_end(key)
        else:
            self.cache[key] = np.asarray(self.source[self.names[key]])
            if len(self.cache) > self.cache_max:
                self.cache.popitem(last=False)
        return self.cache[key]


def check_pole(meta, R_nodes, what):
    """Refuse a field solved without LAYER1_POLE=1 (the R_min = 0.2 extrapolation grid)."""
    R = np.asarray(R_nodes, float)
    if meta.get('pole') is False or R[0] >= 0:
        raise ValueError('%s is not a pole-grid solve (first R row %.3f): rerun it with '
                         'LAYER1_POLE=1 set in the shell' % (what, R[0]))


def load(grid='101x102', T_run=10, path=M5_OUT):
    """The pole run's snapshot stack VRAsnap_<grid>_T<T_run>_pole.npz and its json."""
    tag = '%s_T%g_pole' % (grid, T_run)
    meta = json.load(open(os.path.join(path, 'm5_%s.json' % tag)))
    check_pole(meta, meta['R_nodes'], 'm5_%s.json' % tag)
    z = np.load(os.path.join(path, 'VRAsnap_%s.npz' % tag))
    n_phi = int(grid.split('x')[1])
    return PairField(meta['R_nodes'], n_phi, z, meta['cell'], tag=tag)


def tube_path(grid, T_run, target='ell1', path=M5_OUT):
    return os.path.join(path, 'VCOsnap_%s_%s_T%g_pole.npz' % (target, grid, T_run))


# Tube target -> (bandit row, flag value in the far field, horizon added to tau_1 by the far rule).
# ell1: no shot within tau_1, so the far field is TRUE at tau_1.  vra1, negvra2: h = V_RA1(., T_c)
# or -V_RA2(., T_c), decided beyond R_bar_0 + 2 (tau_1 + T_c): there V_RA1 > delta and V_RA2 > delta,
# so h > delta (TRUE) for vra1 and h < -delta (FALSE, already at tau_1 = 0) for negvra2.
TUBES = {'ell1': ('B1', 1, 0.0), 'vra1': ('B2', 1, 6.0), 'negvra2': ('B3', -1, 6.0)}


def load_tube(pf, target='ell1', T_run=None, path=M5_OUT):
    """
    The cooperative tube V_co[h] (solve_tube.py) on the same grid as `pf`, or None if it has not
    been solved.  It is checked against pf's grid and takes pf's delta.  `far_value` and
    `far_extra` carry the far-field rule for this target (TUBES).
    """
    grid = '%dx%d' % (len(pf.R) - 3, pf.n_phi)
    runs = [T_run] if T_run is not None else [12, 10, 6]
    for T in runs:
        npz = tube_path(grid, T, target, path)
        if os.path.exists(npz):
            meta = json.load(open(os.path.join(path, 'vco_%s_%s_T%g_pole.json' % (target, grid, T))))
            if not np.allclose(meta['R_nodes'], pf.R) or meta['n_phi'] != pf.n_phi:
                raise ValueError('tube %s is not on the grid of %s' % (npz, pf.tag))
            tb = PairField(meta['R_nodes'], pf.n_phi, np.load(npz), pf.cell,
                           tag='VCO_%s_%s_T%g_pole' % (target, grid, T))
            tb.target, tb.row = target, TUBES[target][0]
            tb.far_value, tb.far_extra = TUBES[target][1], float(meta.get('T_c', TUBES[target][2]))
            if target == 'ell1':
                tb.far_extra = 0.0
            tb.ra_tag = meta.get('ra_tag')
            return tb
    return None


def load_tubes(pf, path=M5_OUT):
    """Every tube solved on pf's grid, by bandit row: {'B1': ..., 'B2': ..., 'B3': ...}."""
    out = {}
    for target, (row, _, _) in TUBES.items():
        tb = load_tube(pf, target, path=path)
        if tb is not None:
            out[row] = tb
    return out


def mirror(y):
    """S: (R, phi_1, phi_2) -> (R, phi_2, phi_1)."""
    return np.asarray(y)[:, [0, 2, 1]]


def lookup(pf, V, y):
    """Multilinear value of grid field V at pair states y (N, 3); NaN where R > R_max."""
    y = np.asarray(y, float)
    if (y[:, 0] < 0).any():
        raise ValueError('pair state with R < 0: flip it first (pole identity)')
    out = SIM.interp(pf.geom, V, y)
    out[y[:, 0] > pf.R_max] = np.nan
    return out


def v_ra1(pf, y, T):
    """V_RA1(y, T): attacker reaches its target and avoids the bandit's."""
    return lookup(pf, pf.field(T), y)


def v_ra2(pf, y, T):
    """V_RA2(y, T) = V_RA1(S y, T): bandit reaches its target and avoids the attacker's."""
    return lookup(pf, pf.field(T), mirror(y))


def far_field(y, T, delta):
    """True where no touch is possible on [0, T] with margin delta (module note)."""
    if E.SCALING != 'sdist':
        raise RuntimeError('far-field margin is derived for the sdist weights, not %r' % E.SCALING)
    return np.asarray(y)[:, 0] > RBAR0 + 2.0 * T + np.sqrt(5.0) * delta
