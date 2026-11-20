"""
grid6d.py -- Layer 2, Stage 4.  The 6D grid: node coordinates, spacings, the per-pair tables the
Hamiltonian reads, the Lax-Friedrichs bounds alpha_k, and the time step.

LAYOUT (full domain).  Axes (R_1, phi_1, psi_1, R_2, phi_2, psi_2), C order.  Each pair's R axis is
Layer 1's pole layout (layer1/M5/pole.py): N_GHOST ghost rows at R = -(5/2, 3/2, 1/2) dR, then the
real rows R = (m + 1/2) dR, m = 0 .. n_R - 1, the last at R = 12.  Array row a holds
R = (a - N_GHOST + 1/2) dR, so ghost row 2 - m is exactly the negative of real row 3 + m.
Angles: phi_k = -pi + 2 pi k / n_phi (hj_reachability's periodic linspace on [-pi, pi)).

WHAT HJ_REACHABILITY COMPUTES, AND SO WHAT THIS DOES (decisions doc section 3, resolved):
  * alpha_k(x) = |f_k(x)| + |G_u| u_max + |G_d| d_max  (dynamics.py, partial_max_magnitudes), so
        alpha_{R_i} = |cos phi_i + cos psi_i|,   alpha_{phi_i} = alpha_{psi_i} = |L_i| + 1,
    with L_i = (sin phi_i + sin psi_i) / R_i.  The scheme is named global Lax-Friedrichs, but for
    control-and-disturbance-affine dynamics the bound ignores the gradient box and is per node.
  * dt = CFL * (1 / max_x sum_k alpha_k(x) / dx_k), over EVERY node, ghost rows included
    (time_integration.euler_step).  alpha does not depend on V, so dt is fixed per grid.  The ghost
    rows hold the same |R| and angle sets as real rows 0-2, so including them changes nothing.
  * sum_k is separable across the two pairs, so the 6D max is twice the per-pair max.

The tables C = cos phi + cos psi and LR = (sin phi + sin psi) / R are computed in the build dtype in
the order hj_reachability's open_loop_dynamics uses (sum of sines first, then divide by R).
"""

import math

import numpy as np

import config as CFG


class Grid6D:
    """Coordinates and spacings of one 6D grid (full-domain layout)."""

    def __init__(self, n_R, n_phi, name=None, n_ghost=CFG.N_GHOST, R_max=CFG.R_MAX, dtype=CFG.DTYPE):
        if n_phi % 2:
            raise ValueError('the pole map needs an even n_phi (phi + pi must be an index shift)')
        self.name = name or 'n%dx%d' % (n_R, n_phi)
        self.n_R, self.n_phi, self.n_ghost = int(n_R), int(n_phi), int(n_ghost)
        self.n_Rt = self.n_R + self.n_ghost          # rows per pair, ghost rows included
        self.dtype = np.dtype(dtype)
        self.dR64 = R_max / (n_R - 0.5)
        self.dphi64 = 2.0 * math.pi / n_phi
        self.R64 = (np.arange(self.n_Rt) - n_ghost + 0.5) * self.dR64
        self.phi64 = -math.pi + self.dphi64 * np.arange(n_phi)
        self.R = self.R64.astype(self.dtype)
        self.phi = self.phi64.astype(self.dtype)
        self.dR = self.dtype.type(self.dR64)
        self.dphi = self.dtype.type(self.dphi64)
        self.pair_shape = (self.n_Rt, self.n_phi, self.n_phi)
        self.shape = self.pair_shape * 2
        self.spacings = (self.dR, self.dphi, self.dphi) * 2
        self.periodic = (False, True, True) * 2
        self.strides = c_strides(self.shape)
        self.half_shape = (self.n_Rt, self.n_phi // 2 + 1, self.n_phi) + self.pair_shape

    @property
    def size(self):
        return int(np.prod(self.shape, dtype=np.int64))

    @property
    def real_size(self):
        return (self.n_R * self.n_phi ** 2) ** 2

    def __repr__(self):
        return 'Grid6D(%s: n_R=%d, n_phi=%d, rows/pair=%d, dR=%.4f, dphi=%.4f)' % (
            self.name, self.n_R, self.n_phi, self.n_Rt, self.dR64, self.dphi64)


def make(grid, dtype=CFG.DTYPE):
    """Grid6D from a preset name ('G20' .. 'G50') or an (n_R, n_phi) pair."""
    if isinstance(grid, str):
        n_R, n_phi = CFG.grid_dims(grid)
        return Grid6D(n_R, n_phi, name=grid, dtype=dtype)
    n_R, n_phi = grid
    return Grid6D(n_R, n_phi, dtype=dtype)


def c_strides(shape):
    """Element strides of a C-ordered array of `shape` (int64)."""
    s = [1] * len(shape)
    for k in range(len(shape) - 2, -1, -1):
        s[k] = s[k + 1] * shape[k + 1]
    return tuple(int(v) for v in s)


# ---------------------------------------------------------------------------
# Per-pair tables and alpha
# ---------------------------------------------------------------------------

def alpha_pair(C, LR):
    """(alpha_R, alpha_angle) at a node or on arrays: |C| and |L/R| + 1, in the inputs' dtype."""
    one = np.asarray(C).dtype.type(1.0)
    return np.abs(C), np.abs(LR) + one


def pair_tables(g):
    """
    Per-pair arrays on (n_Rt, n_phi, n_phi), in g.dtype:
        C  = cos phi + cos psi              (R-dot = -C)
        LR = (sin phi + sin psi) / R        (phi-dot = LR + sigma_i, psi-dot = LR + sigma_B)
        aR = |C|,  aA = |LR| + 1            (Lax-Friedrichs bounds; aA serves phi and psi)
    Both pairs share them (identical grids).
    """
    R = g.R[:, None, None]
    ph = g.phi[None, :, None]
    ps = g.phi[None, None, :]
    C = np.cos(ph) + np.cos(ps)
    L = np.sin(ph) + np.sin(ps)
    LR = L / R
    aR, aA = alpha_pair(C, LR)
    return dict(C=C.astype(g.dtype), LR=LR.astype(g.dtype), aR=aR.astype(g.dtype), aA=aA.astype(g.dtype))


# ---------------------------------------------------------------------------
# Time step
# ---------------------------------------------------------------------------

def pair_rate_max(g, tables=None):
    """max over one pair's nodes of alpha_R / dR + alpha_phi / dphi + alpha_psi / dphi (g.dtype)."""
    t = pair_tables(g) if tables is None else tables
    s = t['aR'] / g.dR + t['aA'] / g.dphi + t['aA'] / g.dphi
    return s.max()


def dt(g, cfl=CFG.CFL, tables=None):
    """The 6D time step, hj_reachability's rule: cfl * (1 / max_x sum over the six axes)."""
    m = pair_rate_max(g, tables)
    one = g.dtype.type(1.0)
    return g.dtype.type(cfl) * (one / (m + m))


def dt_pair(g, cfl, tables=None):
    """The same rule on one pair's 3D grid (what a Layer 1 solve on this R and angle grid takes)."""
    m = pair_rate_max(g, tables)
    return g.dtype.type(cfl) * (g.dtype.type(1.0) / m)


def substeps(step, interval=CFG.MARCH_INTERVAL, tau=CFG.TAU_MAX):
    """(substeps per interval, total to tau) when each interval ends on its output time."""
    per = int(math.ceil(interval / float(step) - 1e-9))
    return per, per * int(round(tau / interval))
