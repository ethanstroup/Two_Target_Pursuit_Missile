"""
lookup6d.py -- Layer 2, Stage 4.  Read a stored 6D value at grid nodes and at arbitrary states
(tests/CRITERIA.md Part 6, test L1).

    read_nodes(V, g, layout, idx)   values at full-grid index tuples (array rows, angle indices)
    lookup(V, g, layout, x)         values at 6D states x = (R_1, phi_1, psi_1, R_2, phi_2, psi_2), (N, 6)

The lookup is multilinear over the 64 surrounding stored nodes: in R_i between array rows (the ghost
rows included, so 0 < R_i < dR/2 reads across the pole, decisions doc section 3), and in each angle
periodically on [-pi, pi).  In the half layout every corner is read through indexmaps.half_index.
A state with some R_i < 0 or R_i > R_max gives NaN (flip a state with R < 0 first, as Stage 1 does).
Weights and the sum are float64.  V may be memory-mapped, but 64 random reads per state are slow from
disk: load the array into memory for many states.
"""

import itertools
import math

import numpy as np

import config as CFG
import indexmaps as IM

CHUNK = 65536                       # states per pass: 64 corner reads each


def stored_index(idx, g, layout):
    """Full-grid index tuple -> the index tuple of the node that holds it in this layout."""
    if layout == 'full':
        return tuple(idx)
    if layout == 'half':
        return IM.half_index(tuple(idx), g.n_phi)
    raise ValueError('layout %r' % layout)


def read_nodes(V, g, layout, idx):
    """Values at full-grid index tuples (six integer arrays of one shape)."""
    return np.asarray(V[stored_index(idx, g, layout)], dtype=np.float64)


def positions(g, x):
    """Fractional array positions of states x: R in array rows, angles in index units on [0, n)."""
    x = np.asarray(x, dtype=np.float64)
    pos = np.empty_like(x)
    for p in (0, 3):
        pos[:, p] = (x[:, p] - g.R64[0]) / g.dR64
        for q in (1, 2):
            pos[:, p + q] = np.mod((x[:, p + q] + math.pi) / g.dphi64, g.n_phi)
    return pos


def valid(g, x):
    """States the lookup answers: 0 <= R_i <= R_max for both pairs."""
    x = np.asarray(x, dtype=np.float64)
    r_max = g.R64[-1]
    return (x[:, 0] >= 0) & (x[:, 3] >= 0) & (x[:, 0] <= r_max * (1 + 1e-12)) & (x[:, 3] <= r_max * (1 + 1e-12))


def _axis_split(pos, n, periodic):
    """Lower corner index, upper corner index and the upper corner's weight along one axis."""
    if periodic:
        lo = np.floor(pos).astype(np.int64) % n
        w = pos - np.floor(pos)
        return lo, (lo + 1) % n, w
    lo = np.clip(np.floor(pos).astype(np.int64), 0, n - 2)
    return lo, lo + 1, pos - lo


def _lookup_chunk(V, g, layout, x):
    pos = positions(g, x)
    sizes = (g.n_Rt, g.n_phi, g.n_phi) * 2
    split = [_axis_split(pos[:, d], sizes[d], g.periodic[d]) for d in range(6)]
    out = np.zeros(len(x), np.float64)
    for corner in itertools.product((0, 1), repeat=6):
        w = np.ones(len(x), np.float64)
        idx = []
        for d, c in enumerate(corner):
            lo, hi, wd = split[d]
            idx.append(hi if c else lo)
            w = w * (wd if c else 1.0 - wd)
        out += w * read_nodes(V, g, layout, idx)
    return out


def lookup(V, g, layout, x, chunk=CHUNK):
    """V at 6D states x (N, 6); NaN where valid() is False."""
    x = np.asarray(x, dtype=np.float64)
    if tuple(V.shape) != tuple(g.shape if layout == 'full' else g.half_shape):
        raise ValueError('V has shape %s, not the %s layout of %s' % (V.shape, layout, g))
    out = np.full(len(x), np.nan)
    ok = valid(g, x)
    where = np.flatnonzero(ok)
    for s in range(0, where.size, chunk):
        sel = where[s:s + chunk]
        out[sel] = _lookup_chunk(V, g, layout, x[sel])
    return out


def node_states(g, idx):
    """6D states (N, 6) at full-grid index tuples, in float64 coordinates."""
    a1, k1, l1, a2, k2, l2 = (np.asarray(i).reshape(-1) for i in idx)
    return np.stack([g.R64[a1], g.phi64[k1], g.phi64[l1], g.R64[a2], g.phi64[k2], g.phi64[l2]], -1)


assert CFG.N_GHOST == 3                                   # positions() assumes rows start at -2.5 dR
