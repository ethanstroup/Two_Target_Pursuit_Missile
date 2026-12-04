"""
derivs.py -- Layer 2, Stage 2.  Partials of a stored pair field, looked up at pair states.

Criteria (Overview/Layer2/Layer2_Stage2_Criteria_2026-11-28.md) section 2.3.  For one snapshot
V = V_RA1(., T) on a pole grid, ghost rows included:

    V_phi1, V_phi2   M5's rule: central differences, periodic in angle (sim_m5.angular_partials)
    V_R              central differences on every interior row, ghost rows included; one-sided on
                     the first and last rows (numpy.gradient)

Each array is then looked up by the same multilinear rule as the values (fields.lookup), so a
partial's lookup is the central difference of the value lookup at steps of one cell (check C3c).

Ghost rows.  The angular partials inherit the pole mirror exactly: ghost row k is real row 5 - k with
both angles shifted by n_phi / 2.  V_R is the radial derivative in the chart, which changes sign
through the pole, so its ghost rows 1 and 2 are the NEGATED mirror of real rows 4 and 3.  Ghost row
0 is one-sided and is never read by a lookup at R >= 0 (check C3b).

Pair i's state is pi_i(x) = (R_i, phi_i, psi_i), read as Layer 1's (R, phi_1, phi_2), so the
bandit-angle derivative U_{i,psi} is V_phi2 at pi_i(x) and the own-angle derivative U_{i,phi} is
V_phi1 there.  No jax.
"""

from collections import OrderedDict

import numpy as np

import _stage1  # noqa: F401  (layer2/stage1 on the path)
import fields as F

SIM = F.SIM


def grid_partials(V, dR, dphi):
    """(V_R, V_phi1, V_phi2) of one snapshot, float32, same shape as V."""
    V64 = np.asarray(V, np.float64)
    VR = np.gradient(V64, dR, axis=0).astype(np.float32)
    V1, V2 = SIM.angular_partials(V64, dphi)
    return VR, V1, V2


class Partials:
    """Partials of a PairField's snapshots, computed on first use and kept in a small LRU cache."""

    def __init__(self, pf, cache_max=8):
        self.pf = pf
        self.cache = OrderedDict()
        self.cache_max = cache_max

    def arrays(self, T):
        key = round(float(T), 6)
        if key in self.cache:
            self.cache.move_to_end(key)
        else:
            self.cache[key] = grid_partials(self.pf.field(T), self.pf.geom.dR, self.pf.geom.dphi)
            if len(self.cache) > self.cache_max:
                self.cache.popitem(last=False)
        return self.cache[key]

    def at(self, y, T):
        """(V_R, V_phi1, V_phi2) looked up at pair states y (N, 3), horizon T."""
        return tuple(F.lookup(self.pf, A, y) for A in self.arrays(T))


def nearest_node(pf, y):
    """Indices (i, j, k) of the grid node nearest each pair state (sim_m5's rounding rule)."""
    g = pf.geom
    i = np.clip(np.rint((y[:, 0] - g.R_min) / g.dR).astype(int), 0, g.n_R - 1)
    j = np.rint((y[:, 1] + np.pi) / g.dphi).astype(int) % g.n_phi
    k = np.rint((y[:, 2] + np.pi) / g.dphi).astype(int) % g.n_phi
    return i, j, k


def demand_ambiguous(pf, T, y):
    """Kink proxy: at the nearest node, the forward and backward differences in phi_2 differ in sign."""
    V = pf.field(T)
    i, j, k = nearest_node(pf, np.asarray(y, float))
    n = pf.n_phi
    fwd = V[i, j, (k + 1) % n].astype(float) - V[i, j, k]
    bwd = V[i, j, k].astype(float) - V[i, j, (k - 1) % n]
    return fwd * bwd < 0
