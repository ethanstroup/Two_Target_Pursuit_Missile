"""
checks.py -- Layer 2, Stage 1.  Free checks on the field and on the certified sets.

Field checks (3D, on grid nodes with R > 0):
  monotone        V_RA1(., T) nonincreasing in T
  pair_identity   V_RA1 + V_RA1 o S >= 0 at every horizon.  Pathwise Q_1 + Q_2 >= 0
                  (ProofCheck_PairwiseBounds 4.4).  It is what makes win(T) imply safe(T), and so
                  T5 nest inside T2 and T6 inside T5.
  sign_motion     sign classes of V_RA1 at one horizon against another, on Omega

Set checks (6D, on sampled states):
  swap            labels invariant under the attacker exchange P
  reflection      labels invariant under Rf applied to both pairs, (R, phi, psi) -> (R, -phi, -psi)
  nesting         raw certified sets (before close_upward) along every covering inclusion
  far_R2          pair 2 beyond the far field: each set's label equals its Layer 1 limit at pi_1
"""

import numpy as np

import certify as C
import fields as F
import flags as G
import sample as S


def real_rows(pf):
    return pf.R > 0


def omega_mask(pf):
    """Omega on the grid's real rows (R >= 0.45, ell_1 > 0, ell_2 > 0)."""
    P = pf.geom.coords()[1]
    RR, P1, P2 = np.meshgrid(pf.R, P, P, indexing='ij')
    l1, l2 = F.E.ell(RR, P1, P2), F.E.ell(RR, P2, P1)
    return (RR >= 0.45) & (l1 > 0) & (l2 > 0)


def monotone(pf):
    """Largest increase of V_RA1 from one stored horizon to the next (should be <= 0)."""
    r = real_rows(pf)
    worst = -np.inf
    for a, b in zip(pf.horizons[:-1], pf.horizons[1:]):
        worst = max(worst, float((pf.field(b)[r].astype(float) - pf.field(a)[r]).max()))
    return worst


def pair_identity(pf):
    """min over real nodes and horizons of V_RA1 + V_RA1 o S (should be >= 0 up to scheme error)."""
    r = real_rows(pf)
    out = {}
    for T in pf.horizons:
        V = pf.field(T).astype(float)
        s = (V + np.swapaxes(V, 1, 2))[r]
        out[float(T)] = float(s.min())
    return out


def sign_motion(pf, T_a, T_b, delta):
    """Counts of nodes in Omega moving between sign classes of V_RA1 from horizon T_a to T_b."""
    om = omega_mask(pf)
    ca = G.sign_class(pf.field(T_a)[om], delta)
    cb = G.sign_class(pf.field(T_b)[om], delta)
    names = {G.TRUE: '+', G.TIE: '0', G.FALSE: '-'}
    out = {}
    for u in names:
        for v in names:
            if u != v:
                out['%s->%s' % (names[u], names[v])] = int(((ca == u) & (cb == v)).sum())
    out['n_omega'] = int(om.sum())
    out['safe_at_Ta'] = int((ca == G.TRUE).sum())
    return out


def swap(x):
    return np.asarray(x)[:, [3, 4, 5, 0, 1, 2]]


def reflect(x):
    y = np.asarray(x, float).copy()
    for c in (1, 2, 4, 5):
        y[:, c] = F.SIM.wrap(-y[:, c])
    return y


def label_mismatch(lab_a, lab_b):
    return {U: int((lab_a[U] != lab_b[U]).sum()) for U in C.SETS}


def reflection_field_error(pf, T):
    """max |V_RA1 - V_RA1 o Rf| on real rows: the field's own reflection asymmetry."""
    V = pf.field(T).astype(float)
    n = pf.n_phi
    idx = (-np.arange(n)) % n           # phi_k = -pi + k dphi  ->  -phi_k is index (n - k) mod n
    Vr = V[:, idx][:, :, idx]
    return float(np.abs(V - Vr)[real_rows(pf)].max())


COVERS = (('a', 'ab'), ('a', 'ac'), ('ab', 'abc'), ('ac', 'abc'), ('abc', 'abce'), ('abce', 'abcde'))


def nesting(raw):
    """States certified IN for the smaller set and not IN for the larger, by raw rows."""
    return {'%s<%s' % (C.SET_NAMES[u], C.SET_NAMES[v]): int(((raw[u] == C.IN) & (raw[v] != C.IN)).sum())
            for u, v in COVERS}


def far_R2_states(y1, tau, Tc, delta, rng):
    """6D states with pi_1 = y1 and pair 2 beyond the far field for every horizon a row reads."""
    n = len(y1)
    T = max(tau + Tc, tau, Tc)
    R2 = F.RBAR0 + 2.0 * T + np.sqrt(5.0) * delta + rng.uniform(0.5, 5.0, n)
    y2 = np.stack([R2, rng.uniform(-np.pi, np.pi, n), rng.uniform(-np.pi, np.pi, n)], -1)
    return G.join_state(y1, y2)


def far_R2_limit(pf, y1, tau, Tc, delta, t4_horizon=None, tube=None, tubes=None):
    """
    Layer 1 labels at pi_1 that each 6D set must reduce to when pair 2 is out of play: the far
    field for every horizon a row reads.  Without a stored T4 horizon the {a,b,c,e} limit is the
    one nesting gives.  Bandit rows with pair 2 far away: B1 and B2 reduce to kill_1 at their
    longest commitment horizon (pair 2's tube is TRUE by the far-field rule, and kill grows with
    tau_1); B3 is FALSE (pair 2 is far, so the bandit cannot also take A_2 within T_c).
    The bandit cannot commit to A_2, which it cannot reach within tau.
    """
    if tubes is None:
        tubes = {} if tube is None else {'B1': tube}
    h = C.row_horizons(tau, Tc, t4_horizon)
    w = lambda T: G.win_flag(pf, y1, T, delta)
    s = lambda T: G.safe_flag(pf, y1, T, delta)
    t4 = np.full(len(y1), G.TRUE if pf.has(h['T4_safe']) else G.FALSE, np.int8)
    raw = {'a': w(h['T5_win']), 'ab': w(h['T1_win']), 'ac': s(h['T2_safe']),
           'abc': G.OR(w(h['T3_win']), s(h['T3_safe'])), 'abce': t4, 'abcde': t4}
    in_k = C.close_upward(raw)
    if not tubes:
        return in_k
    rows_out = {}
    for row, tb in tubes.items():
        if row == 'B3':
            rows_out[row] = np.full(len(y1), G.FALSE, np.int8)
        else:
            T1 = max(C.bandit_horizons(pf, tb, tau, row, Tc))
            rows_out[row] = G.kill_flag(pf, y1, T1, delta)
    out_k = C.out_sets(rows_out)
    return {U: C.combine(in_k[U], out_k[U]) for U in C.SETS}


# ---------------------------------------------------------------------------
# Formulation v0.4 section 8 item 1: the on-grid R_2 regression at the tau = 2 snapshot
# ---------------------------------------------------------------------------

R_STAR_DECIDED = 6.14   # v0.4 section 9 item 12: the zero-level edge of Layer 1's winning zones


def r_star(pf, delta, Tc=6.0):
    """R_*(delta): outer radius of {min(V_RA1, V_RA2) <= delta} in the horizon-T_c field (v0.4 8.1)."""
    V = pf.field(Tc).astype(float)
    m = np.minimum(V, np.swapaxes(V, 1, 2))
    rows = np.nonzero(((m <= delta) & (pf.R[:, None, None] > 0)).any(axis=(1, 2)))[0]
    return float(pf.R[rows].max())


def regression_guard(pf, delta, R_star, Tc=6.0):
    """min over real nodes with R >= R_star of min(V_RA1, V_RA2) at T_c: must exceed delta."""
    V = pf.field(Tc).astype(float)
    m = np.minimum(V, np.swapaxes(V, 1, 2))[pf.R >= R_star]
    return float(m.min())


def regression_states(n, tau, R_star, rng):
    """pi_1 anywhere in Omega; pi_2 in Omega with R_2 > 2 tau + R_star (inside the grid)."""
    y1 = S.sample_omega(n, rng)
    y2 = S.sample_omega(n, rng, R_lo=2.0 * tau + R_star, R_hi=12.0)
    return y1, G.join_state(y1, y2)


def regression_limit(pf, y1, tau, delta, Tc=6.0):
    """
    The certified limits of v0.4 section 8 item 1, read from the field at pi_1 at horizon tau.
    {a,b,c,e} and {a,b,c,d,e} limit to Omega only where row T4 can be read (horizon tau + T_c
    stored); otherwise to what nesting gives, as far_R2_limit does.
    """
    win, safe = G.win_flag(pf, y1, tau, delta), G.safe_flag(pf, y1, tau, delta)
    t4 = np.full(len(y1), G.TRUE if pf.has(tau + Tc) else G.FALSE, np.int8)
    raw = {'a': win, 'ab': win, 'ac': safe, 'abc': safe, 'abce': t4, 'abcde': t4}
    return C.close_upward(raw)


def regression_mismatch(got, want):
    """Per set: states whose class differs, split into 'certified vs tie' and 'certified flipped'."""
    out = {}
    for U in C.SETS:
        g, w = got[U], want[U]
        diff = g != w
        flip = diff & (g != G.TIE) & (w != G.TIE)
        out[C.SET_NAMES[U]] = dict(differ=int(diff.sum()), flipped=int(flip.sum()))
    return out
