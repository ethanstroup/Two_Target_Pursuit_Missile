"""
longrange.py -- Layer 2, Stage 3.  Long-range escape (criteria section 2): LR1, LR2 and the rows
they give, T2L, T4L, T5L and B4.

Criteria: Overview/Layer2/Layer2_Stage3_Criteria_2026-11-30.md, section 2 and Appendix A.

    kappa(delta) = Rbar_0 + sqrt(5) delta        beyond it the opponent's target function exceeds delta

LR1 (one player escapes one opponent).  For a pair state with the escaper's angle chi (chi = 0: it
points at the opponent), alpha_0 = pi - |chi| and

    M_1 = R - (alpha_0 - sin alpha_0).

If M_1 > kappa, the open-loop law "turn sign(chi) for alpha_0, then fly straight" keeps R > kappa
for all t, against any opponent control.  The attacker of pair i escapes with chi = phi_i; the
bandit escapes pair i with chi = psi_i.

LR2 (the bandit escapes both attackers).  For a direction theta in the bandit's body frame
(counterclockwise in the (xi, eta) chart, so sigma_B = +1 turns toward theta > 0):

    h_i(theta) = -R_i cos(psi_i + theta),    M_B(x, theta) = min_i h_i(theta) - (|theta| - sin|theta|).

If M_B(x, theta*) > kappa, the open-loop law "turn sign(theta*) for |theta*|, then fly straight"
keeps both R_i > kappa for all t.  theta* is the best of N_THETA directions; the certificate is
stated for the theta* used, so a coarse search only makes the row conservative.

Rows on 6D states (no TIE value: the margin delta is inside kappa):

    T2L  both attackers escape                        IN for {a,c} and up      (T2 with no horizon)
    T4L  some attacker escapes                        IN for {a,b,c,e} and up  (T4 with no horizon)
    T5L  win_i(tau) and the other attacker escapes    IN for {a} and up        (T5)
    B4   the bandit escapes both                      OUT for {a,b} and down

Labels are combined with stored Stage 1 labels exactly as certify.combine would: a new IN on an OUT,
or a new OUT on an IN, is CONFLICT; otherwise the certified side wins over TIE and UNKNOWN.
"""

import numpy as np

import _paths  # noqa: F401
import certify as C
import fields as F
import flags as G

N_THETA = 3601
NEW_IN_ROWS = {'T2L': 'ac', 'T4L': 'abce', 'T5L': 'a'}
NEW_OUT_ROWS = {'B4': 'ab'}


# ---------------------------------------------------------------------------
# Margins
# ---------------------------------------------------------------------------

def kappa(delta):
    """Escape radius: R beyond which ell >= (R - Rbar_0) / sqrt(5) exceeds delta (sdist weights)."""
    if F.E.SCALING != 'sdist':
        raise RuntimeError('kappa is derived for the sdist weights, not %r' % F.E.SCALING)
    return F.RBAR0 + np.sqrt(5.0) * delta


def turn_cost(alpha):
    """Largest loss of separation along d while turning through alpha toward d: alpha - sin(alpha)."""
    alpha = np.abs(alpha)
    return alpha - np.sin(alpha)


def lr1_turn(chi):
    """The LR1 turn: direction s_0 = sign(chi) (+1 at chi = 0) and duration alpha_0 = pi - |chi|."""
    chi = F.SIM.wrap(np.asarray(chi, float))
    s0 = np.where(chi >= 0, 1.0, -1.0)
    return s0, np.pi - np.abs(chi)


def lr1_margin(R, chi):
    """M_1 = R - (alpha_0 - sin alpha_0)."""
    return np.asarray(R, float) - turn_cost(lr1_turn(chi)[1])


def lr2_margin(x, n_theta=N_THETA, kap=None):
    """
    max over a grid of n_theta directions of M_B(x, theta), and the maximizing theta*.
    With kap given, states with min(R_1, R_2) <= kap are skipped (h_i <= R_i, so they cannot
    pass) and get M_B = -inf, theta* = 0.
    """
    x = np.asarray(x, float)
    n = len(x)
    best = np.full(n, -np.inf)
    arg = np.zeros(n)
    live = np.ones(n, bool) if kap is None else np.minimum(x[:, 0], x[:, 3]) > kap
    if not live.any():
        return best, arg
    xl = x[live]
    # -R cos(psi + theta) = -(R cos psi) cos theta + (R sin psi) sin theta
    a1, b1 = xl[:, 0] * np.cos(xl[:, 2]), xl[:, 0] * np.sin(xl[:, 2])
    a2, b2 = xl[:, 3] * np.cos(xl[:, 5]), xl[:, 3] * np.sin(xl[:, 5])
    bl = np.full(len(xl), -np.inf)
    al = np.zeros(len(xl))
    for th in np.linspace(-np.pi, np.pi, n_theta):
        c, s = np.cos(th), np.sin(th)
        m = np.minimum(-a1 * c + b1 * s, -a2 * c + b2 * s) - turn_cost(th)
        up = m > bl
        bl[up], al[up] = m[up], th
    best[live], arg[live] = bl, al
    return best, arg


def lr2_margin_at(x, theta):
    """M_B(x, theta) for a given theta per state (the certificate actually used)."""
    x = np.asarray(x, float)
    h1 = -x[:, 0] * np.cos(x[:, 2] + theta)
    h2 = -x[:, 3] * np.cos(x[:, 5] + theta)
    return np.minimum(h1, h2) - turn_cost(theta)


# ---------------------------------------------------------------------------
# Flags and rows
# ---------------------------------------------------------------------------

def tf(mask):
    """Boolean mask -> Kleene TRUE / FALSE."""
    return np.where(mask, G.TRUE, G.FALSE).astype(np.int8)


def attacker_escapes(y, delta):
    """LR1 for the attacker of pair states y (chi = phi): TRUE / FALSE."""
    y = np.asarray(y, float)
    return tf(lr1_margin(y[:, 0], y[:, 1]) > kappa(delta))


def bandit_escapes_pair(y, delta):
    """LR1 for the bandit against one attacker (chi = psi): TRUE / FALSE."""
    y = np.asarray(y, float)
    return tf(lr1_margin(y[:, 0], y[:, 2]) > kappa(delta))


def b4_row(x, delta, n_theta=N_THETA):
    """Row B4 and its witness: (Kleene row, M_B at theta*, theta*)."""
    kap = kappa(delta)
    M, th = lr2_margin(x, n_theta, kap)
    return tf(M > kap), M, th


def lr1_rows(pf, x, tau, delta):
    """Rows T2L, T4L, T5L at 6D states x (T5L reads win_i(tau) from the field, as T5 does)."""
    y1, y2 = G.split_state(x)
    e1, e2 = attacker_escapes(y1, delta), attacker_escapes(y2, delta)
    w1, w2 = G.win_flag(pf, y1, tau, delta), G.win_flag(pf, y2, tau, delta)
    return dict(T2L=G.AND(e1, e2), T4L=G.OR(e1, e2),
                T5L=G.OR(G.AND(w1, e2), G.AND(w2, e1)))


def new_sides(rows_in, rows_out, n):
    """The new rows' certificates per carried set, closed as Stage 1's are."""
    raw_in = {U: np.full(n, G.FALSE, np.int8) for U in C.SETS}
    for row, U in NEW_IN_ROWS.items():
        if row in rows_in:
            raw_in[U] = G.OR(raw_in[U], rows_in[row])
    raw_out = {U: np.full(n, G.FALSE, np.int8) for U in C.SETS}
    for row, U in NEW_OUT_ROWS.items():
        if row in rows_out:
            raw_out[U] = G.OR(raw_out[U], rows_out[row])
    return C.close_upward(raw_in), C.close_downward(raw_out)


def trimmed_labels(stored, new_in, new_out):
    """
    Stored Stage 1 labels with the new rows added, as certify.combine would give them:
    a new IN on OUT or a new OUT on IN is CONFLICT; a new IN or OUT replaces TIE and UNKNOWN.
    Returns (labels, changes per set: {'to_in', 'to_out', 'conflict'}).
    """
    out, changes = {}, {}
    for U in C.SETS:
        lab = np.asarray(stored[U], np.int8).copy()
        add_in = new_in[U] == G.TRUE
        add_out = new_out[U] == G.TRUE
        conflict = (add_in & (lab == C.OUT)) | (add_out & (lab == C.IN)) | (add_in & add_out)
        to_in = add_in & ~conflict & (lab != C.IN)
        to_out = add_out & ~conflict & (lab != C.OUT)
        lab[to_in] = C.IN
        lab[to_out] = C.OUT
        lab[conflict] = C.CONFLICT
        out[U] = lab
        changes[U] = dict(to_in=int(to_in.sum()), to_out=int(to_out.sum()), conflict=int(conflict.sum()))
    return out, changes


# ---------------------------------------------------------------------------
# The open-loop laws, as functions of time
# ---------------------------------------------------------------------------

def turn_rate(signed_duration, t, dt):
    """
    sigma(t) for 'turn sign(d) for |d|, then straight', held constant over each step [t, t + dt):
    the last step of the turn is a partial rate, so the heading turns by exactly |d| on the step grid.
    """
    d = np.asarray(signed_duration, float)
    return np.sign(d) * np.clip((np.abs(d) - t) / dt, 0.0, 1.0)
