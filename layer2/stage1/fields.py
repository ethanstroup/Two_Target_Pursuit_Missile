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

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'layer1', 'M5'))
sys.path.insert(0, os.path.join(ROOT, 'layer1', 'common'))

import ell as E          # noqa: E402  (layer1/common, which imports layer0's constants)
import sim_m5 as SIM     # noqa: E402  (interpolation rule shared with M5's rollouts)

M5_OUT = os.path.join(ROOT, 'layer1', 'M5', 'm5_out', 'm5_out_V1_pole')
RBAR0 = E.RBAR0


class PairField:
    """V_RA1 snapshots on one pole grid.  Arrays keep the ghost rows; `geom` covers every row."""

    def __init__(self, R_nodes, n_phi, snaps, cell, tag=''):
        self.R = np.asarray(R_nodes, float)
        self.n_phi = int(n_phi)
        self.geom = SIM.Geom.from_R(self.R, self.n_phi)
        self.R_max = float(self.R[-1])
        self.cell = float(cell)
        self.tag = tag
        self.snaps = {round(float(k), 6): v for k, v in snaps.items()}
        self.horizons = np.array(sorted(self.snaps))

    def has(self, T):
        return round(float(T), 6) in self.snaps

    def field(self, T):
        """V_RA1(., T) on the grid.  Only stored horizons (see the module note)."""
        key = round(float(T), 6)
        if key not in self.snaps:
            raise KeyError('%s: no snapshot at horizon %g (stored %g .. %g)'
                           % (self.tag, T, self.horizons[0], self.horizons[-1]))
        return self.snaps[key]


def load(grid='101x102', T_run=10, path=M5_OUT):
    """The pole run's snapshot stack VRAsnap_<grid>_T<T_run>_pole.npz and its json."""
    tag = '%s_T%g_pole' % (grid, T_run)
    meta = json.load(open(os.path.join(path, 'm5_%s.json' % tag)))
    z = np.load(os.path.join(path, 'VRAsnap_%s.npz' % tag))
    snaps = {k: z[k] for k in z.files}
    n_phi = int(grid.split('x')[1])
    return PairField(meta['R_nodes'], n_phi, snaps, meta['cell'], tag=tag)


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
