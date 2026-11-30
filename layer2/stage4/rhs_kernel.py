"""
rhs_kernel.py -- Layer 2, Stage 4.  The per-node right-hand side of the 6D update and the RK3 stage
kernels that apply it, for the CPU (numba.njit, parallel) and CUDA (numba.cuda) targets.

PER NODE (written once, compiled for each target by build(dtype, target)):
    six-axis WENO5 left and right derivatives (weno5.axis_lr, flat-index gather)
    -> hamiltonian.lf_rate(role, ...) = min(0, H_hat), H_hat = H(x, p_bar) + alpha . (p+ - p-) / 2
    -> x = U[f] + dt * rate                                    (decisions doc section 3)
and one of three stage combinations, as hj_reachability 0.7.0's
third_order_total_variation_diminishing_runge_kutta computes them (time_integration.py):
    mode 1   out = x                                           U1 = V + dt min(0, H_hat(V))
    mode 2   out = 3/4 base + 1/4 x                            U2 = 3/4 V + 1/4 (U1 + dt min(0, H_hat(U1)))
    mode 3   out = max(1/3 base + 2/3 x, obstacle)             V <- 1/3 V + 2/3 (U2 + dt min(0, H_hat(U2))),
                                                               then max(V, obstacle) (static_obstacle)
Mode 3 may write in place into base (= V): every write reads only base[f] and obstacle[f] at its
own node, and the stencil reads the input array (U2).  The constants 3/4, 1/4, 1/3, 2/3 are cast to
the build's dtype, as JAX casts the Python floats against a float32 array.  The max is written
`v = o if o > v else v`, so a NaN in V survives it (march.py stops on NaN) as it does in jnp.maximum.

Every node is updated, ghost rows included: inside a step the ghost rows are ordinary rows with the
R axis linearly extrapolated below the lowest one (pole.make_grid).  The mirror refresh runs only
after mode 3, once per full step (rk3.py), as Layer 1's fill(max(v, obstacle)).

LAYOUTS
    full  (n_Rt, n, n, n_Rt, n, n), C order.
    half  (n_Rt, n/2 + 1, n, n_Rt, n, n): phi_1 indices 0..n/2 stored.  The phi_1 stencil reaches
          stored nodes through indexmaps.half_neighbor_phi1 (identity inside 0..n/2, Rf outside);
          the other five axes are read in the stored layout directly (their indices are untouched
          by the reduction).  Valid while n/2 > 3 (every planned grid).
The pair tables C, LR, aR, aA (grid6d.pair_tables) are flat over one pair's (n_Rt, n, n) nodes and
are indexed by the node's actual pair indices, which in the half layout are the stored ones.

CUDA.  One thread per stored node; also the pole ghost refresh for both layouts (ghosts.py has the
host and Numba CPU versions).  numba-cuda compiles kernels with NVVM's default -fma=1 (FMA
contraction on; numba-cuda 0.30.4 exposes no switch), so a GPU stage agrees with the CPU stage to
round-off, not bitwise.  The CUDA simulator (NUMBA_ENABLE_CUDASIM=1) runs the same Python
arithmetic without contraction and must agree bitwise (test_cuda_sim.py).
"""

import numpy as np

import config as CFG
import hamiltonian as HAM
import indexmaps as IM
import weno5 as W5
from _jit import device_jit

LAYOUTS = ('full', 'half')


class _NS:
    pass


def strides(shape):
    """Element strides of a C-ordered 6D array (Python ints)."""
    s = [1] * 6
    for k in range(4, -1, -1):
        s[k] = s[k + 1] * shape[k + 1]
    return tuple(s)


def flat_tables(g, tables=None):
    """
    The four pair tables as flat C-ordered arrays over one pair's (n_Rt, n, n) nodes, in g.dtype.
    grid6d.pair_tables returns C and aR = |C| on (1, n, n) (they do not depend on R); they are
    broadcast here so that one pair index addresses all four.
    """
    import grid6d as G6
    tb = G6.pair_tables(g) if tables is None else tables
    shape = g.pair_shape
    return tuple(np.ascontiguousarray(np.broadcast_to(tb[k], shape), dtype=g.dtype).reshape(-1)
                 for k in ('C', 'LR', 'aR', 'aA'))


def build(dtype=CFG.DTYPE, target='cpu'):
    """
    Compile the per-node routines for one dtype and target.  Returns a namespace with
        node_rate_full(V, f, a1, k1, l1, a2, k2, l2, n_Rt, n, s0..s5, dR, dphi, C, LR, aR, aA, role)
        node_rate_half(...)  same arguments, half layout (phi_1 axis through the Rf map)
        combine(mode, x, b, o)  the stage combination above
    and, for target 'cpu', the parallel drivers stage_full and stage_half; for target 'cuda', the
    kernels stage_full_k, stage_half_k, refresh_full_k1/_k2 and refresh_half_k1/_k2.
    """
    jit = device_jit(target)
    t = np.dtype(dtype).type
    W = W5.build(dtype, target)
    H = HAM.build(dtype, target)
    M = IM.build(target)
    axis_lr, weno5_lr = W.axis_lr, W.weno5_lr
    lf_rate = H.lf_rate
    half_nb = M.half_neighbor_phi1
    c34, c14, c13, c23 = t(3.0 / 4.0), t(1.0 / 4.0), t(1.0 / 3.0), t(2.0 / 3.0)

    @jit
    def pair_index(a, k, l, n):
        return (a * n + k) * n + l

    @jit
    def rate_from_lr(role, C, LR, aR, aA, p1, p2, l0, l1, l2, l3, l4, l5, r0, r1, r2, r3, r4, r5):
        return lf_rate(role, C[p1], LR[p1], aR[p1], aA[p1], C[p2], LR[p2], aR[p2], aA[p2],
                       l0, l1, l2, l3, l4, l5, r0, r1, r2, r3, r4, r5)

    @jit
    def node_rate_full(V, f, a1, k1, l1, a2, k2, l2, n_Rt, n, s0, s1, s2, s3, s4, s5,
                       dR, dphi, C, LR, aR, aA, role):
        """min(0, H_hat) at flat index f of a full-layout array."""
        L0, R0 = axis_lr(V, f, a1, n_Rt, s0, dR, False)
        L1, R1 = axis_lr(V, f, k1, n, s1, dphi, True)
        L2, R2 = axis_lr(V, f, l1, n, s2, dphi, True)
        L3, R3 = axis_lr(V, f, a2, n_Rt, s3, dR, False)
        L4, R4 = axis_lr(V, f, k2, n, s4, dphi, True)
        L5, R5 = axis_lr(V, f, l2, n, s5, dphi, True)
        return rate_from_lr(role, C, LR, aR, aA, pair_index(a1, k1, l1, n), pair_index(a2, k2, l2, n),
                            L0, L1, L2, L3, L4, L5, R0, R1, R2, R3, R4, R5)

    @jit
    def half_fetch(V, a1, k1, l1, a2, k2, l2, m, n, s0, s1, s2, s3, s4):
        """Stored value at offset m along phi_1 from stored node (a1, k1, l1, a2, k2, l2)."""
        kk, ll, kk2, ll2 = half_nb(k1, l1, k2, l2, m, n)
        return V[a1 * s0 + kk * s1 + ll * s2 + a2 * s3 + kk2 * s4 + ll2]

    @jit
    def phi1_lr_half(V, a1, k1, l1, a2, k2, l2, n, s0, s1, s2, s3, s4, dphi):
        return weno5_lr(half_fetch(V, a1, k1, l1, a2, k2, l2, -3, n, s0, s1, s2, s3, s4),
                        half_fetch(V, a1, k1, l1, a2, k2, l2, -2, n, s0, s1, s2, s3, s4),
                        half_fetch(V, a1, k1, l1, a2, k2, l2, -1, n, s0, s1, s2, s3, s4),
                        half_fetch(V, a1, k1, l1, a2, k2, l2, 0, n, s0, s1, s2, s3, s4),
                        half_fetch(V, a1, k1, l1, a2, k2, l2, 1, n, s0, s1, s2, s3, s4),
                        half_fetch(V, a1, k1, l1, a2, k2, l2, 2, n, s0, s1, s2, s3, s4),
                        half_fetch(V, a1, k1, l1, a2, k2, l2, 3, n, s0, s1, s2, s3, s4),
                        dphi)

    @jit
    def node_rate_half(V, f, a1, k1, l1, a2, k2, l2, n_Rt, n, s0, s1, s2, s3, s4, s5,
                       dR, dphi, C, LR, aR, aA, role):
        """min(0, H_hat) at flat index f of a half-layout array (k1 in 0..n/2)."""
        L0, R0 = axis_lr(V, f, a1, n_Rt, s0, dR, False)
        L1, R1 = phi1_lr_half(V, a1, k1, l1, a2, k2, l2, n, s0, s1, s2, s3, s4, dphi)
        L2, R2 = axis_lr(V, f, l1, n, s2, dphi, True)
        L3, R3 = axis_lr(V, f, a2, n_Rt, s3, dR, False)
        L4, R4 = axis_lr(V, f, k2, n, s4, dphi, True)
        L5, R5 = axis_lr(V, f, l2, n, s5, dphi, True)
        return rate_from_lr(role, C, LR, aR, aA, pair_index(a1, k1, l1, n), pair_index(a2, k2, l2, n),
                            L0, L1, L2, L3, L4, L5, R0, R1, R2, R3, R4, R5)

    @jit
    def combine(mode, x, b, o):
        if mode == 1:
            return x
        if mode == 2:
            return c34 * b + c14 * x
        v = c13 * b + c23 * x
        return o if o > v else v

    ns = _NS()
    ns.dtype, ns.target = np.dtype(dtype), target
    ns.node_rate_full, ns.node_rate_half = node_rate_full, node_rate_half
    ns.phi1_lr_half, ns.combine, ns.pair_index = phi1_lr_half, combine, pair_index
    ns.weno, ns.ham, ns.maps = W, H, M
    if target == 'cpu':
        _cpu_drivers(ns, t)
    elif target == 'cuda':
        _cuda_kernels(ns, t)
    return ns


# ---------------------------------------------------------------------------
# CPU drivers
# ---------------------------------------------------------------------------

def _cpu_drivers(ns, t):
    import numba
    from numba import prange
    nrf, nrh, combine = ns.node_rate_full, ns.node_rate_half, ns.combine

    @numba.njit(parallel=True, cache=False)
    def stage_full(U, B, OUT, OB, mode, dt, role, C, LR, aR, aA, dR, dphi, n_Rt, n):
        """One RK3 stage over every node of a full-layout array (flat views)."""
        s5 = 1
        s4 = n
        s3 = n * n
        s2 = n_Rt * s3
        s1 = n * s2
        s0 = n * s1
        dtt = t(dt)
        for q in prange(n_Rt * n):
            a1 = q // n
            k1 = q - a1 * n
            for l1 in range(n):
                for a2 in range(n_Rt):
                    for k2 in range(n):
                        f0 = a1 * s0 + k1 * s1 + l1 * s2 + a2 * s3 + k2 * s4
                        for l2 in range(n):
                            f = f0 + l2
                            r = nrf(U, f, a1, k1, l1, a2, k2, l2, n_Rt, n, s0, s1, s2, s3, s4, s5,
                                    dR, dphi, C, LR, aR, aA, role)
                            OUT[f] = combine(mode, U[f] + dtt * r, B[f], OB[f])

    @numba.njit(parallel=True, cache=False)
    def stage_half(U, B, OUT, OB, mode, dt, role, C, LR, aR, aA, dR, dphi, n_Rt, n):
        """One RK3 stage over every stored node of a half-layout array (flat views)."""
        h1 = n // 2 + 1
        s5 = 1
        s4 = n
        s3 = n * n
        s2 = n_Rt * s3
        s1 = n * s2
        s0 = h1 * s1
        dtt = t(dt)
        for q in prange(n_Rt * h1):
            a1 = q // h1
            k1 = q - a1 * h1
            for l1 in range(n):
                for a2 in range(n_Rt):
                    for k2 in range(n):
                        f0 = a1 * s0 + k1 * s1 + l1 * s2 + a2 * s3 + k2 * s4
                        for l2 in range(n):
                            f = f0 + l2
                            r = nrh(U, f, a1, k1, l1, a2, k2, l2, n_Rt, n, s0, s1, s2, s3, s4, s5,
                                    dR, dphi, C, LR, aR, aA, role)
                            OUT[f] = combine(mode, U[f] + dtt * r, B[f], OB[f])

    @numba.njit(parallel=True, cache=False)
    def rate_full(U, OUT, role, C, LR, aR, aA, dR, dphi, n_Rt, n):
        """min(0, H_hat) at every node (diagnostics and tests)."""
        s5 = 1
        s4 = n
        s3 = n * n
        s2 = n_Rt * s3
        s1 = n * s2
        s0 = n * s1
        for q in prange(n_Rt * n):
            a1 = q // n
            k1 = q - a1 * n
            for l1 in range(n):
                for a2 in range(n_Rt):
                    for k2 in range(n):
                        f0 = a1 * s0 + k1 * s1 + l1 * s2 + a2 * s3 + k2 * s4
                        for l2 in range(n):
                            OUT[f0 + l2] = nrf(U, f0 + l2, a1, k1, l1, a2, k2, l2, n_Rt, n,
                                               s0, s1, s2, s3, s4, s5, dR, dphi, C, LR, aR, aA, role)

    ns.stage_full, ns.stage_half, ns.rate_full = stage_full, stage_half, rate_full


# ---------------------------------------------------------------------------
# CUDA kernels
# ---------------------------------------------------------------------------

cuda = None          # numba.cuda, bound on the first CUDA build (a module global, so that the CUDA
                     # simulator can swap in its fake module while a kernel runs)


def _cuda_kernels(ns, t):
    global cuda
    from numba import cuda as _cuda
    cuda = _cuda
    nrf, nrh, combine = ns.node_rate_full, ns.node_rate_half, ns.combine

    @cuda.jit(device=True)
    def decode(f, n1, nA2, n):
        """(a1, k1, l1, a2, k2, l2) of flat index f in a (., n1, n, nA2, n, n) array."""
        l2 = f % n
        r = f // n
        k2 = r % n
        r = r // n
        a2 = r % nA2
        r = r // nA2
        l1 = r % n
        r = r // n
        k1 = r % n1
        a1 = r // n1
        return a1, k1, l1, a2, k2, l2

    @cuda.jit
    def stage_full_k(U, B, OUT, OB, mode, dt, role, C, LR, aR, aA, dR, dphi, n_Rt, n):
        f = cuda.grid(1)
        if f >= U.shape[0]:
            return
        s5 = 1
        s4 = n
        s3 = n * n
        s2 = n_Rt * s3
        s1 = n * s2
        s0 = n * s1
        a1, k1, l1, a2, k2, l2 = decode(f, n, n_Rt, n)
        r = nrf(U, f, a1, k1, l1, a2, k2, l2, n_Rt, n, s0, s1, s2, s3, s4, s5, dR, dphi, C, LR, aR, aA, role)
        OUT[f] = combine(mode, U[f] + dt * r, B[f], OB[f])

    @cuda.jit
    def stage_half_k(U, B, OUT, OB, mode, dt, role, C, LR, aR, aA, dR, dphi, n_Rt, n):
        f = cuda.grid(1)
        if f >= U.shape[0]:
            return
        h1 = n // 2 + 1
        s5 = 1
        s4 = n
        s3 = n * n
        s2 = n_Rt * s3
        s1 = n * s2
        s0 = h1 * s1
        a1, k1, l1, a2, k2, l2 = decode(f, h1, n_Rt, n)
        r = nrh(U, f, a1, k1, l1, a2, k2, l2, n_Rt, n, s0, s1, s2, s3, s4, s5, dR, dphi, C, LR, aR, aA, role)
        OUT[f] = combine(mode, U[f] + dt * r, B[f], OB[f])

    # Pole ghost refresh (ghosts.py rule).  Pass 1 (pair 1) then pass 2 (pair 2), two launches, so
    # pass 2 reads the pair-1 ghost rows pass 1 wrote.  One thread per written node.

    @cuda.jit
    def refresh_full_k1(V, n_Rt, n, n_ghost):
        """Pair-1 ghost rows a1 < g of a full-layout array: (a1, k1, l1, .) <- (2g-1-a1, k1+h, l1+h, .)."""
        i = cuda.grid(1)
        blk = n * n * n_Rt * n * n            # one pair-1 row
        if i >= n_ghost * blk:
            return
        h = n // 2
        a1, k1, l1, a2, k2, l2 = decode(i, n, n_Rt, n)
        rest = (a2 * n + k2) * n + l2
        s = 2 * n_ghost - 1 - a1
        src = ((s * n + (k1 + h) % n) * n + (l1 + h) % n) * (n_Rt * n * n) + rest
        V[i] = V[src]

    @cuda.jit
    def refresh_full_k2(V, n_Rt, n1, n, n_ghost):
        """Pair-2 ghost rows a2 < g, any pair-1 index (n1 = n full, n/2 + 1 half: no reflection needed)."""
        i = cuda.grid(1)
        per = n_ghost * n * n                 # ghost block per pair-1 node
        if i >= n_Rt * n1 * n * per:
            return
        h = n // 2
        p = i // per
        r = i - p * per
        a = r // (n * n)
        r2 = r - a * n * n
        k = r2 // n
        l = r2 - k * n
        base = p * (n_Rt * n * n)
        s = 2 * n_ghost - 1 - a
        V[base + (a * n + k) * n + l] = V[base + (s * n + (k + h) % n) * n + (l + h) % n]

    @cuda.jit
    def refresh_half_k1(V, n_Rt, n, n_ghost):
        """Pair-1 ghost rows of a half-layout array (ghosts.refresh_half's rule)."""
        i = cuda.grid(1)
        h = n // 2
        h1 = h + 1
        blk = n_Rt * n * n                    # pair-2 block
        if i >= n_ghost * h1 * n * blk:
            return
        a1, k1, l1, a2, k2, l2 = decode(i, h1, n_Rt, n)
        s = 2 * n_ghost - 1 - a1
        ls = (l1 + h) % n
        if k1 == 0:
            kf, lf, k2f, l2f = h, ls, k2, l2
        elif k1 == h:
            kf, lf, k2f, l2f = 0, ls, k2, l2
        else:
            kf, lf, k2f, l2f = h - k1, (n - ls) % n, (n - k2) % n, (n - l2) % n
        src = ((s * h1 + kf) * n + lf) * blk + (a2 * n + k2f) * n + l2f
        V[i] = V[src]

    ns.decode = decode
    ns.stage_full_k, ns.stage_half_k = stage_full_k, stage_half_k
    ns.refresh_full_k1, ns.refresh_full_k2, ns.refresh_half_k1 = refresh_full_k1, refresh_full_k2, refresh_half_k1
