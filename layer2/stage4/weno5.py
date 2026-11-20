"""
weno5.py -- Layer 2, Stage 4.  Left and right WENO5 first derivatives along one axis at one node.

A port of hj_reachability 0.7.0's `finite_differences.upwind_first.WENO5`
(`weighted_essentially_non_oscillatory(3, ...)`), operation for operation:

  * pad by 3 with the axis's boundary condition: periodic wrap, or linear extrapolation from the two
    end nodes, x_end + (x_end - x_inner) * j for j = 1, 2, 3 (boundary_conditions.extrapolate);
  * first divided differences D = (v[j+1] - v[j]) / h;
  * four ENO3 substencil values A_i = (D_i c_i0 + D_{i+1} c_i1) + D_{i+2} c_i2, i = 0..3;
  * second differences d2_j = D_{j+1} - D_j and smoothness indicators in Cholesky form,
        S_s = (d2_a L_s00 + d2_b L_s10)^2 + (d2_b L_s11)^2,  L_s = chol(quad form s), s = 0, 1, 2,
    which is the Jiang-Shu indicator (U2.2 checks L L^T against it);
  * weights w_s = c_s / (S_s + eps)^2 with eps = 1e-6 added BEFORE squaring, ideal weights
    (0.1, 0.6, 0.3) on substencils 0, 1, 2 for the left derivative and (0.3, 0.6, 0.1) on 1, 2, 3
    for the right one, whose indicators are those of the same physical substencils (shifted by one);
  * left = (w0 A0 + w1 A1 + w2 A2) / (w0 + w1 + w2), right likewise on A1..A3.

The constants are derived here by the library's own numpy formulas (not typed in) and cast to the
build's dtype.  Stencil: 7 values, offsets -3..+3 around the node.

On the pole layout the R axis is an ordinary extrapolated axis that includes the ghost rows, exactly
as Layer 1's pole grid declares it (pole.make_grid: extrapolate at both R ends).
"""

import numpy as np
import numpy.polynomial.polynomial as poly

import config as CFG
from _jit import device_jit

WENO_EPS = 1e-6
ENO_ORDER = 3


# ---------------------------------------------------------------------------
# Constants: the formulas of hj_reachability.finite_differences.upwind_first, in numpy
# ---------------------------------------------------------------------------

def _substencils(k):
    return np.arange(k + 1) + np.arange(k + 1)[:, np.newaxis] - k


def _spread_substencil_values(x):
    return np.reshape(np.reshape(np.pad(x, ((0, 0), (0, x.shape[0]))), -1)[:-x.shape[0]], (x.shape[0], -1))


def _diff_coefficients(k=None, stencil=None):
    if k is None:
        k = stencil.shape[-1] - 1
    elif stencil is None:
        stencil = _substencils(k)
    return np.linalg.solve(
        np.diff(poly.polyvander(stencil, k), axis=-2)[..., 1:].swapaxes(-1, -2),
        np.eye(k)[(np.newaxis,) * (stencil.ndim - 1) + (0, ..., np.newaxis)])[..., 0]


def _substencil_coefficients(k):
    left = np.linalg.solve(_spread_substencil_values(_diff_coefficients(k))[:-1, :k].T,
                           _diff_coefficients(stencil=np.arange(-k, k))[:k])
    return np.array([left, left[::-1]])


def _polyder_operator(k, d):
    return np.concatenate([np.zeros((k + 1 - d, d)), np.diag(poly.polyder(np.ones(k + 1), d))], 1)


def _smoothness_indicator_quad_form(k):
    second = (poly.polyder(np.ones(k + 1), 2)[:, np.newaxis] *
              np.linalg.inv(np.diff(poly.polyvander(_substencils(k)[1:], k), 2, axis=-2)[..., 2:]))
    quad = np.zeros((k, k - 1, k - 1))
    for m in range(k - 1):
        integ = 1 / (np.arange(k - 1 - m) + np.arange(k - 1 - m)[:, np.newaxis] + 1)
        der = _polyder_operator(k - 2, m) @ second
        quad += der.swapaxes(-1, -2) @ integ @ der
    return quad


C_DIFF = _diff_coefficients(ENO_ORDER)                                # (4, 3)
C_IDEAL = _substencil_coefficients(ENO_ORDER)                         # (2, 3): left, right
QUAD = _smoothness_indicator_quad_form(ENO_ORDER)                     # (3, 2, 2)
CHOL = np.linalg.cholesky(QUAD)                                       # (3, 2, 2), lower


# ---------------------------------------------------------------------------
# Per-node routines
# ---------------------------------------------------------------------------

class _NS:
    pass


def build(dtype=CFG.DTYPE, target='cpu'):
    """
    Compile the WENO5 routines for one dtype and target.  Returns a namespace with
        weno5_lr(v0..v6, h)                       left, right from the 7 stencil values
        fetch(V, f, pos, n, stride, m, periodic)  value at offset m along an axis of a flat array
        axis_lr(V, f, pos, n, stride, h, periodic)  left, right at flat index f along one axis
    where V is the flat array, f the node's flat index, pos its index along the axis, n the axis
    length and stride its element stride.  `periodic` selects wrap or linear extrapolation.
    """
    jit = device_jit(target)
    t = np.dtype(dtype).type
    c = [[t(C_DIFF[i, j]) for j in range(3)] for i in range(4)]
    wl = [t(C_IDEAL[0, j]) for j in range(3)]
    wr = [t(C_IDEAL[1, j]) for j in range(3)]
    L = [[t(CHOL[s, 0, 0]), t(CHOL[s, 1, 0]), t(CHOL[s, 1, 1])] for s in range(3)]
    eps = t(WENO_EPS)
    zero = t(0.0)
    k1, k2, k3 = t(1.0), t(2.0), t(3.0)
    c00, c01, c02 = c[0]
    c10, c11, c12 = c[1]
    c20, c21, c22 = c[2]
    c30, c31, c32 = c[3]
    wl0, wl1, wl2 = wl
    wr0, wr1, wr2 = wr
    L000, L010, L011 = L[0]
    L100, L110, L111 = L[1]
    L200, L210, L211 = L[2]

    @jit
    def smooth(da, db, l00, l10, l11):
        """One indicator in the library's Cholesky form, in its summation order."""
        u = (zero + da * l00) + db * l10
        v = zero + db * l11
        return (zero + u * u) + v * v

    @jit
    def weno5_lr(v0, v1, v2, v3, v4, v5, v6, h):
        D0 = (v1 - v0) / h
        D1 = (v2 - v1) / h
        D2 = (v3 - v2) / h
        D3 = (v4 - v3) / h
        D4 = (v5 - v4) / h
        D5 = (v6 - v5) / h
        A0 = ((zero + D0 * c00) + D1 * c01) + D2 * c02
        A1 = ((zero + D1 * c10) + D2 * c11) + D3 * c12
        A2 = ((zero + D2 * c20) + D3 * c21) + D4 * c22
        A3 = ((zero + D3 * c30) + D4 * c31) + D5 * c32
        e0 = D1 - D0
        e1 = D2 - D1
        e2 = D3 - D2
        e3 = D4 - D3
        e4 = D5 - D4
        # left: indicators of substencils 0, 1, 2 at this node
        s0 = smooth(e0, e1, L000, L010, L011)
        s1 = smooth(e1, e2, L100, L110, L111)
        s2 = smooth(e2, e3, L200, L210, L211)
        q0 = s0 + eps
        q1 = s1 + eps
        q2 = s2 + eps
        a0 = wl0 / (q0 * q0)
        a1 = wl1 / (q1 * q1)
        a2 = wl2 / (q2 * q2)
        left = (((zero + a0 * A0) + a1 * A1) + a2 * A2) / (((zero + a0) + a1) + a2)
        # right: the same three indicator forms one node over (substencils 1, 2, 3)
        r0 = smooth(e1, e2, L000, L010, L011)
        r1 = smooth(e2, e3, L100, L110, L111)
        r2 = smooth(e3, e4, L200, L210, L211)
        p0 = r0 + eps
        p1 = r1 + eps
        p2 = r2 + eps
        b0 = wr0 / (p0 * p0)
        b1 = wr1 / (p1 * p1)
        b2 = wr2 / (p2 * p2)
        right = (((zero + b0 * A1) + b1 * A2) + b2 * A3) / (((zero + b0) + b1) + b2)
        return left, right

    @jit
    def extrap(x_end, x_in, j):
        """Linear extrapolation j = 1, 2, 3 nodes beyond an end (boundary_conditions.extrapolate)."""
        if j == 1:
            m = k1
        elif j == 2:
            m = k2
        else:
            m = k3
        return x_end + (x_end - x_in) * m

    @jit
    def fetch(V, f, pos, n, stride, m, periodic):
        q = pos + m
        if periodic:
            if q < 0:
                q += n
            elif q >= n:
                q -= n
            return V[f + (q - pos) * stride]
        if q < 0:
            return extrap(V[f - pos * stride], V[f + (1 - pos) * stride], -q)
        if q >= n:
            return extrap(V[f + (n - 1 - pos) * stride], V[f + (n - 2 - pos) * stride], q - n + 1)
        return V[f + m * stride]

    @jit
    def axis_lr(V, f, pos, n, stride, h, periodic):
        return weno5_lr(fetch(V, f, pos, n, stride, -3, periodic),
                        fetch(V, f, pos, n, stride, -2, periodic),
                        fetch(V, f, pos, n, stride, -1, periodic),
                        V[f],
                        fetch(V, f, pos, n, stride, 1, periodic),
                        fetch(V, f, pos, n, stride, 2, periodic),
                        fetch(V, f, pos, n, stride, 3, periodic),
                        h)

    ns = _NS()
    ns.dtype = np.dtype(dtype)
    ns.weno5_lr, ns.extrap, ns.fetch, ns.axis_lr = weno5_lr, extrap, fetch, axis_lr
    if target == 'cpu':
        ns.line_lr = _make_line_lr(axis_lr, t)
        ns.lr_at_nodes = _make_lr_at_nodes(axis_lr, t)
    return ns


def _make_line_lr(axis_lr, t):
    import numba

    @numba.njit(cache=False)
    def line_lr(x, h, periodic):
        """Left and right derivatives at every node of a 1D array (host, for tests)."""
        n = x.shape[0]
        left = np.empty(n, dtype=x.dtype)
        right = np.empty(n, dtype=x.dtype)
        hh = t(h)
        for q in range(n):
            left[q], right[q] = axis_lr(x, q, q, n, 1, hh, periodic)
        return left, right

    return line_lr


def _make_lr_at_nodes(axis_lr, t):
    import numba

    @numba.njit(parallel=True, cache=False)
    def lr_at_nodes(Vflat, flat, pos, n, stride, h, periodic):
        """Left and right derivatives at the given flat indices along one axis of a flat array."""
        m = flat.shape[0]
        left = np.empty(m, dtype=Vflat.dtype)
        right = np.empty(m, dtype=Vflat.dtype)
        hh = t(h)
        for i in numba.prange(m):
            left[i], right[i] = axis_lr(Vflat, flat[i], pos[i], n, stride, hh, periodic)
        return left, right

    return lr_at_nodes
