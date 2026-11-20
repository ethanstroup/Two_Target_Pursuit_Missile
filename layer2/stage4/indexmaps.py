"""
indexmaps.py -- Layer 2, Stage 4.  Integer index maps on the 6D grid: the pole map of each pair, the
reflection Rf, the attacker exchange P, Q = Rf o P, and the reduced-domain lookups built from them.

Index tuple x = (a1, k1, l1, a2, k2, l2): pair i's R row a_i (pole layout, rows 0..2 ghost), and its
angle indices k_i (phi_i) and l_i (psi_i), with phi_k = -pi + 2 pi k / n (n = n_phi = n_psi, even).

    M_i  pole map of pair i      a_i -> 2 g - 1 - a_i,  k_i -> k_i + n/2,  l_i -> l_i + n/2   (mod n)
                                 (layer1/M5/pole.py: ghost row a copies real row 2g-1-a, angles rolled
                                 by n/2; g = N_GHOST = 3, so ghost row 2 - m <-> real row 3 + m)
    Rf   negate all four angles  k -> (n - k) mod n on each angle axis; R rows unchanged.
         With phi_k = -pi + 2 pi k/n, -phi_k = phi_{n-k} because -pi and pi are the same angle.
    P    exchange the pairs      (a1,k1,l1,a2,k2,l2) -> (a2,k2,l2,a1,k1,l1)
    Q    Rf o P

Half domain (decisions doc section 5, stage 2): phi_1 indices 0..n/2 are stored (both ends fixed by
Rf).  `to_half` maps any full index to its stored representative: identity if k1 <= n/2, else Rf.
Quarter domain (stage 3, built only if G50 is a go): pairs with a1 <= a2, packed by `pack_rr`.

Every function is plain integer arithmetic written so that it runs on numpy arrays (host versions,
for tests and precomputation) and compiles unchanged for a kernel through build(target).
"""

import numpy as np

import config as CFG
from _jit import device_jit


# ---------------------------------------------------------------------------
# Scalar / elementwise maps (numpy arrays or Python ints)
# ---------------------------------------------------------------------------

def pole_row(a, n_ghost=CFG.N_GHOST):
    """Source row of ghost row a (and the ghost row of real row 2g-1-a): an involution on 0..2g-1."""
    return 2 * n_ghost - 1 - a


def pole_angle(k, n):
    """phi + pi as an index shift."""
    return (k + n // 2) % n


def rf_angle(k, n):
    """-phi as an index map."""
    return (n - k) % n


def wrap(k, n):
    """Periodic index (Python floor-mod semantics: the result is in 0..n-1)."""
    return k % n


def to_half(k1, l1, k2, l2, n):
    """Stored representative of the four angle indices: identity if k1 <= n/2, else Rf on all four."""
    f = (k1 > n // 2) * 1
    return (f * rf_angle(k1, n) + (1 - f) * k1,
            f * rf_angle(l1, n) + (1 - f) * l1,
            f * rf_angle(k2, n) + (1 - f) * k2,
            f * rf_angle(l2, n) + (1 - f) * l2)


def half_neighbor_phi1(k1, l1, k2, l2, m, n):
    """Stored node reached from stored (k1, l1, k2, l2) by an offset m along phi_1 (decisions doc s5)."""
    return to_half(wrap(k1 + m, n), l1, k2, l2, n)


def pack_rr(a1, a2):
    """Quarter-domain packed index of (a1, a2) with a1 <= a2."""
    return a2 * (a2 + 1) // 2 + a1


# ---------------------------------------------------------------------------
# Maps on whole index tuples (host)
# ---------------------------------------------------------------------------

def M1(x, n, n_ghost=CFG.N_GHOST):
    a1, k1, l1, a2, k2, l2 = x
    return (pole_row(a1, n_ghost), pole_angle(k1, n), pole_angle(l1, n), a2, k2, l2)


def M2(x, n, n_ghost=CFG.N_GHOST):
    a1, k1, l1, a2, k2, l2 = x
    return (a1, k1, l1, pole_row(a2, n_ghost), pole_angle(k2, n), pole_angle(l2, n))


def Rf(x, n):
    a1, k1, l1, a2, k2, l2 = x
    return (a1, rf_angle(k1, n), rf_angle(l1, n), a2, rf_angle(k2, n), rf_angle(l2, n))


def P(x, n=None):
    a1, k1, l1, a2, k2, l2 = x
    return (a2, k2, l2, a1, k1, l1)


def Q(x, n):
    return Rf(P(x), n)


def half_index(x, n):
    """Full index tuple -> stored index tuple on the half domain."""
    a1, k1, l1, a2, k2, l2 = x
    k1h, l1h, k2h, l2h = to_half(k1, l1, k2, l2, n)
    return (a1, k1h, l1h, a2, k2h, l2h)


def unpack_rr(p):
    """Inverse of pack_rr (host)."""
    p = np.asarray(p, dtype=np.int64)
    a2 = ((np.sqrt(8.0 * p + 1.0) - 1.0) // 2).astype(np.int64)
    # guard the float square root at large p
    a2 = np.where(a2 * (a2 + 1) // 2 > p, a2 - 1, a2)
    a2 = np.where((a2 + 1) * (a2 + 2) // 2 <= p, a2 + 1, a2)
    return p - a2 * (a2 + 1) // 2, a2


def p_canonical(x):
    """Quarter-domain representative: exchange the pairs if a1 > a2."""
    a1, k1, l1, a2, k2, l2 = (np.asarray(v) for v in x)
    s = a1 > a2
    return (np.where(s, a2, a1), np.where(s, k2, k1), np.where(s, l2, l1),
            np.where(s, a1, a2), np.where(s, k1, k2), np.where(s, l1, l2))


# ---------------------------------------------------------------------------
# Device versions
# ---------------------------------------------------------------------------

class _NS:
    pass


def build(target='cpu', n_ghost=CFG.N_GHOST):
    """Compile the scalar maps for one target.  Returns a namespace of device functions."""
    jit = device_jit(target)
    g2 = 2 * n_ghost - 1

    @jit
    def d_pole_row(a):
        return g2 - a

    @jit
    def d_pole_angle(k, n):
        return (k + n // 2) % n

    @jit
    def d_rf_angle(k, n):
        return (n - k) % n

    @jit
    def d_wrap(k, n):
        if k < 0:
            return k + n
        if k >= n:
            return k - n
        return k

    @jit
    def d_to_half(k1, l1, k2, l2, n):
        if k1 > n // 2:
            return d_rf_angle(k1, n), d_rf_angle(l1, n), d_rf_angle(k2, n), d_rf_angle(l2, n)
        return k1, l1, k2, l2

    @jit
    def d_half_neighbor_phi1(k1, l1, k2, l2, m, n):
        return d_to_half(d_wrap(k1 + m, n), l1, k2, l2, n)

    @jit
    def d_pack_rr(a1, a2):
        return a2 * (a2 + 1) // 2 + a1

    ns = _NS()
    ns.pole_row, ns.pole_angle, ns.rf_angle, ns.wrap = d_pole_row, d_pole_angle, d_rf_angle, d_wrap
    ns.to_half, ns.half_neighbor_phi1, ns.pack_rr = d_to_half, d_half_neighbor_phi1, d_pack_rr
    return ns
