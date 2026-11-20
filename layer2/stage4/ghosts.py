"""
ghosts.py -- Layer 2, Stage 4.  Refresh the pole ghost rows of a 6D array.

Rule (layer1/M5/pole.py, applied to each pair): ghost row a of pair i holds real row 2g-1-a of pair i
with that pair's two angles shifted by n/2 indices; the other pair's indices are unchanged.  A node
whose rows are ghost rows in both pairs gets both shifts: pair 1 is refreshed first (its sources are
real pair-1 rows, any pair-2 row), then pair 2 (sources are real pair-2 rows, any pair-1 row, so
the pair-1 ghost rows just written are read back with the pair-2 shift).

When it runs (decisions doc section 3, resolved against hj_reachability's time_integration and
pole.reach_avoid_settings): once per full RK3 step, after max(V, obstacle), as Layer 1's
value_postprocessor fill(max(v, obstacle)) does; and once on the initial value.  Between those, the
ghost rows are ordinary rows: every RK stage updates them with the PDE, as hj_reachability does on
the pole grid, so this module is never called inside a step.

Layouts:
    full   (n_Rt, n, n, n_Rt, n, n)
    half   (n_Rt, n/2 + 1, n, n_Rt, n, n)   phi_1 indices 0..n/2 stored (indexmaps.to_half)
    quarter: not built (only if G50 is a go).
Each has a numpy reference (host) and a Numba CPU version.  The CUDA versions come with rhs_kernel.
"""

import numba
import numpy as np
from numba import prange

import config as CFG
import indexmaps as IM


# ---------------------------------------------------------------------------
# numpy references
# ---------------------------------------------------------------------------

def refresh_full_np(V, n_ghost=CFG.N_GHOST):
    """In place, full layout."""
    n = V.shape[1]
    h = n // 2
    src = slice(2 * n_ghost - 1, n_ghost - 1, -1)         # rows 2g-1 .. g, so ghost a <- row 2g-1-a
    V[:n_ghost] = np.roll(np.roll(V[src], h, axis=1), h, axis=2)
    V[:, :, :, :n_ghost] = np.roll(np.roll(V[:, :, :, src], h, axis=4), h, axis=5)
    return V


def refresh_half_np(V, n_ghost=CFG.N_GHOST):
    """In place, half layout, by explicit source indices from indexmaps (independent of the Numba code)."""
    n_Rt, nk1, n = V.shape[0], V.shape[1], V.shape[2]
    k1, l1, a2, k2, l2 = np.meshgrid(np.arange(nk1), np.arange(n), np.arange(n_Rt), np.arange(n),
                                     np.arange(n), indexing='ij')
    for a1 in range(n_ghost):
        x = IM.M1((a1, k1, l1, a2, k2, l2), n, n_ghost)
        V[a1] = V[IM.half_index(x, n)]
    a1, k1, l1, k2, l2 = np.meshgrid(np.arange(n_Rt), np.arange(nk1), np.arange(n), np.arange(n),
                                     np.arange(n), indexing='ij')
    for a2 in range(n_ghost):
        x = IM.M2((a1, k1, l1, a2, k2, l2), n, n_ghost)
        V[:, :, :, a2] = V[IM.half_index(x, n)]
    return V


# ---------------------------------------------------------------------------
# Numba CPU
# ---------------------------------------------------------------------------

@numba.njit(parallel=True, cache=False)
def refresh_full(V, n_ghost=CFG.N_GHOST):
    """In place, full layout."""
    n_Rt, n = V.shape[0], V.shape[1]
    h = n // 2
    g2 = 2 * n_ghost - 1
    for k in prange(n):                                   # pair 1: whole pair-2 blocks
        ks = (k + h) % n
        for a in range(n_ghost):
            s = g2 - a
            for l in range(n):
                V[a, k, l] = V[s, ks, (l + h) % n]
    for a1 in prange(n_Rt):                               # pair 2
        for k1 in range(n):
            for l1 in range(n):
                for a in range(n_ghost):
                    s = g2 - a
                    for k in range(n):
                        ks = (k + h) % n
                        for l in range(n):
                            V[a1, k1, l1, a, k, l] = V[a1, k1, l1, s, ks, (l + h) % n]
    return V


@numba.njit(parallel=True, cache=False)
def refresh_half(V, n_ghost=CFG.N_GHOST):
    """
    In place, half layout.  Pair-1 ghost node (a1, k1, l1, .) reads the full node
    (2g-1-a1, k1 + n/2, l1 + n/2, .).  For k1 = 0 and k1 = n/2 that node is stored (phi_1 index n/2
    and 0); for 1 <= k1 <= n/2 - 1 it is stored as its Rf image: phi_1 index n/2 - k1, and l1 + n/2,
    k2, l2 negated.  Pair-2 ghost nodes keep k1, so no reflection is needed.
    """
    n_Rt, nk1, n = V.shape[0], V.shape[1], V.shape[2]
    h = n // 2
    g2 = 2 * n_ghost - 1
    for k1 in prange(nk1):
        for a in range(n_ghost):
            s = g2 - a
            for l1 in range(n):
                ls = (l1 + h) % n
                if k1 == 0:
                    V[a, 0, l1] = V[s, h, ls]
                elif k1 == h:
                    V[a, h, l1] = V[s, 0, ls]
                else:
                    kf, lf = h - k1, (n - ls) % n
                    for a2 in range(n_Rt):
                        for k2 in range(n):
                            k2f = (n - k2) % n
                            for l2 in range(n):
                                V[a, k1, l1, a2, k2, l2] = V[s, kf, lf, a2, k2f, (n - l2) % n]
    for a1 in prange(n_Rt):
        for k1 in range(nk1):
            for l1 in range(n):
                for a in range(n_ghost):
                    s = g2 - a
                    for k in range(n):
                        ks = (k + h) % n
                        for l in range(n):
                            V[a1, k1, l1, a, k, l] = V[a1, k1, l1, s, ks, (l + h) % n]
    return V


def full_to_half(V):
    """The stored half (phi_1 indices 0..n/2) of a full-layout array, as a new C-ordered array."""
    return np.ascontiguousarray(V[:, :V.shape[1] // 2 + 1])
