"""
slices.py -- Layer 2, Stage 3.  The two 3D slices of criteria section 4, on a Layer 1 grid.

    mirror formation  S_Q = {pi_2(x) = Rf pi_1(x)},  x_Q(y) = (y, Rf y)
    stacked attackers S_P = {pi_1(x) = pi_2(x)},     x_P(y) = (y, y)

with y every node of Omega on the grid's real rows (R >= 0.45, ell_1 > 0, ell_2 > 0).  Rf maps angle
index k to (n - k) mod n on these grids (angles -pi + k dphi), so Rf y is a node too and both slices
are evaluated at grid nodes exactly.

Labels are Stage 1's certify; features are Stage 2's state_features; B4 is longrange.b4_row.
Slice classes for the maps of criteria section 5 item 4 (the {a,b} label at one tau):

    IN, OUT, TIE                 Stage 1's label
    B4                           UNKNOWN under Stage 1, OUT once B4 is added
    GAP_SEED, GAP_NONSEED        the rest of the gap, split by rho* > 0
"""

import numpy as np

import _paths  # noqa: F401
import certify as C
import checks as K
import fields as F
import flags as G
import features as FT
import longrange as LR

CLS_IN, CLS_OUT, CLS_TIE, CLS_B4, CLS_SEED, CLS_NONSEED = 0, 1, 2, 3, 4, 5
CLS_NAMES = ('in', 'out', 'tie', 'B4', 'gap seed', 'gap non-seed')


def omega_nodes(pf):
    """Pair states of every Omega node on the real rows, and their (i, j, k) grid indices."""
    om = K.omega_mask(pf)
    i, j, k = np.nonzero(om)
    _, P = pf.geom.coords()
    y = np.stack([pf.R[i], P[j], P[k]], -1)
    return y, (i, j, k)


def reflect_pair(y):
    """Rf on pair states: (R, phi, psi) -> (R, -phi, -psi), wrapped to [-pi, pi)."""
    y = np.asarray(y, float).copy()
    y[:, 1], y[:, 2] = F.SIM.wrap(-y[:, 1]), F.SIM.wrap(-y[:, 2])
    return y


def mirror_states(y):
    """x_Q(y) = (y, Rf y)."""
    return G.join_state(y, reflect_pair(y))


def stacked_states(y):
    """x_P(y) = (y, y)."""
    return G.join_state(y, y)


def labels(pf, tubes, x, tau, delta, Tc=6.0):
    """Stage 1's labels at 6D states x."""
    lab, _ = C.certify(pf, x, tau, Tc, delta, tubes=tubes)
    return lab


def features(pf, P, x, tau, delta, with_kink=True):
    """Stage 2's features at 6D states x."""
    return FT.state_features(pf, P, x, tau, delta, with_kink=with_kink)


def classes(lab_ab, b4, rho):
    """Map class per state from the {a,b} label, B4 and rho* (module note)."""
    out = np.full(len(lab_ab), CLS_NONSEED, np.int8)
    unk = lab_ab == C.UNKNOWN
    out[lab_ab == C.IN] = CLS_IN
    out[lab_ab == C.OUT] = CLS_OUT
    out[lab_ab == C.TIE] = CLS_TIE
    out[unk & (b4 == G.TRUE)] = CLS_B4
    out[unk & (b4 != G.TRUE) & (rho > 0)] = CLS_SEED
    return out


def class_shares(cls):
    return {name: float(np.mean(cls == code)) for code, name in enumerate(CLS_NAMES)}


# ---------------------------------------------------------------------------
# Checks C-Q1, C-Q2, C-P1
# ---------------------------------------------------------------------------

def mirror_node_check(pf, P, y, T):
    """C-Q1: U_1 = U_2 and U_{1,psi} = -U_{2,psi} at mirror nodes, to the field's own asymmetry."""
    yr = reflect_pair(y)
    U1, U2 = F.v_ra1(pf, y, T), F.v_ra1(pf, yr, T)
    p1, p2 = P.at(y, T)[2], P.at(yr, T)[2]
    e = K.reflection_field_error(pf, T)
    got = dict(U=float(np.abs(U1 - U2).max()), U_psi=float(np.abs(p1 + p2).max()))
    bar = dict(U=e + 1e-6, U_psi=e / pf.geom.dphi + 1e-5)
    return dict(e_T=e, got=got, bar=bar, passed=bool(all(got[k] <= bar[k] for k in got)))


def swap_check(lab_a, lab_b):
    """C-Q2: labels at (y, Rf y) and (Rf y, y), per set."""
    return {U: int((lab_a[U] != lab_b[U]).sum()) for U in C.SETS}


def stacked_check(lab, feat):
    """C-P1: rho* = 0 everywhere on S_P, and IN for {a} equals IN for {a,b}."""
    return dict(rho_nonzero=int((feat['rho'] != 0).sum()),
                a_vs_ab_IN=int(((lab['a'] == C.IN) != (lab['ab'] == C.IN)).sum()))


def b4_on_slice(x, delta):
    """B4 on slice states (Kleene row only)."""
    return LR.b4_row(x, delta)[0]
