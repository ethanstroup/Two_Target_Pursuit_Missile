"""
spot.py -- Layer 2, Stage 1.  Spot simulations of the team rows (Roadmap section 4, expected results).

From states certified IN by one row, both attackers fly the autopilots that row's proof uses, against
every law in sim2v1.bandit_suite.  The outcome must lie in the row's set on every run.

    row  starts                                  A_i                       A_j            set
    T1   win_i(min(tau, T_c))                    kill, min(tau, T_c)        kill, same     {a,b}
    T2   safe_1(tau) and safe_2(tau)             survive, tau               survive, tau   {a,c}
    T3k  win_i(T_c), not T2                      kill, T_c                  heuristic      {a,b,c}
    T4   safe_i(tau + T_c), not T3               survive, tau + T_c         heuristic      {a,b,c,e}
    T5   win_i(tau) and safe_j(tau)              kill, tau                  survive, tau   {a}

A_j's law in T1, T3k and T4 is arbitrary: the row says nothing about it, so a weak one tests more.
"""

import numpy as np

import certify as C
import flags as G
import sim2v1 as S2

ROW_SETS = {'T1': 'ab', 'T2': 'ac', 'T3k': 'abc', 'T4': 'abce', 'T5': 'a'}
LETTERS = {'ab': 'ab', 'ac': 'ac', 'abc': 'abc', 'abce': 'abce', 'a': 'a'}


def row_starts(pf, x, tau, Tc, delta, row, t4_horizon=None):
    """Indices of states certified IN by `row`, and which attacker is A_i (0 or 1)."""
    h = C.row_horizons(tau, Tc, t4_horizon)
    y1, y2 = G.split_state(x)
    w = lambda y, T: G.win_flag(pf, y, T, delta) == G.TRUE
    s = lambda y, T: G.safe_flag(pf, y, T, delta) == G.TRUE
    T2 = s(y1, h['T2_safe']) & s(y2, h['T2_safe'])
    if row == 'T1':
        a, b = w(y1, h['T1_win']), w(y2, h['T1_win'])
    elif row == 'T2':
        a, b = T2, np.zeros(len(x), bool)
    elif row == 'T3k':
        a, b = w(y1, h['T3_win']) & ~T2, w(y2, h['T3_win']) & ~T2
    elif row == 'T4':
        T3 = w(y1, h['T3_win']) | w(y2, h['T3_win']) | T2
        a, b = s(y1, h['T4_safe']) & ~T3, s(y2, h['T4_safe']) & ~T3
    elif row == 'T5':
        a = w(y1, h['T5_win']) & s(y2, h['T5_safe'])
        b = w(y2, h['T5_win']) & s(y1, h['T5_safe'])
    else:
        raise ValueError(row)
    idx = np.nonzero(a | b)[0]
    return idx, np.where(a[idx], 0, 1)


def outside_starts(pf, x, tau, Tc, delta, row, t4_horizon=None):
    """Negative-control starts for a kill row: both win flags certified FALSE at its win horizon."""
    h = C.row_horizons(tau, Tc, t4_horizon)
    T = {'T1': h['T1_win'], 'T3k': h['T3_win'], 'T5': h['T5_win']}[row]
    y1, y2 = G.split_state(x)
    no = (G.win_flag(pf, y1, T, delta) == G.FALSE) & (G.win_flag(pf, y2, T, delta) == G.FALSE)
    if row == 'T3k':
        no &= ~((G.safe_flag(pf, y1, h['T3_safe'], delta) == G.TRUE) &
                (G.safe_flag(pf, y2, h['T3_safe'], delta) == G.TRUE))
    if row == 'T5':
        no &= (G.safe_flag(pf, y2, h['T5_safe'], delta) == G.TRUE)
    idx = np.nonzero(no)[0]
    return idx, np.zeros(idx.size, int)


def row_roles(row, i_att, tau, Tc, t4_horizon=None):
    """(N, 2) role codes and horizons for the attackers, A_i = column i_att."""
    h = C.row_horizons(tau, Tc, t4_horizon)
    spec = {'T1': ((S2.ATT_KILL, h['T1_win']), (S2.ATT_KILL, h['T1_win'])),
            'T2': ((S2.ATT_SAFE, h['T2_safe']), (S2.ATT_SAFE, h['T2_safe'])),
            'T3k': ((S2.ATT_KILL, h['T3_win']), (S2.ATT_HEUR, 0.0)),
            'T4': ((S2.ATT_SAFE, h['T4_safe']), (S2.ATT_HEUR, 0.0)),
            'T5': ((S2.ATT_KILL, h['T5_win']), (S2.ATT_SAFE, h['T5_safe']))}[row]
    n = len(i_att)
    role = np.empty((n, 2), int)
    hor = np.empty((n, 2), float)
    r = np.arange(n)
    role[r, i_att], hor[r, i_att] = spec[0]
    role[r, 1 - i_att], hor[r, 1 - i_att] = spec[1]
    return role, hor


def run_row(gr, x, tau, Tc, delta, row, n, rng, t4_horizon=None, dt=2e-3, control=None):
    """
    Spot check of one row from up to n certified starts.  Returns a summary dict.
    Negative controls, where some runs should fail:
      control='heuristic'  A_i flies the pursuit heuristic instead of its certified law (in T2 both do)
      control='outside'    kill rows only: starts with both win flags certified FALSE, same laws
    """
    starts = outside_starts if control == 'outside' else row_starts
    idx, i_att = starts(gr.pf, x, tau, Tc, delta, row, t4_horizon)
    if idx.size > n:
        pick = rng.choice(idx.size, n, replace=False)
        idx, i_att = idx[pick], i_att[pick]
    laws = S2.bandit_suite(min(gr.pf.horizons[-1], tau + Tc), len(idx) * 9)
    names = list(laws)
    k = len(names)
    X = np.repeat(x[idx], k, axis=0)
    I = np.repeat(i_att, k)
    lid = np.tile(np.arange(k), len(idx))
    role, hor = row_roles(row, I, tau, Tc, t4_horizon)
    if control == 'heuristic':
        role[np.arange(len(I)), I] = S2.ATT_HEUR
        if row == 'T2':
            role[:, :] = S2.ATT_HEUR
    elif control not in (None, 'outside'):
        raise ValueError(control)
    res = S2.rollout(gr, X, role, hor, S2.composite([laws[m] for m in names], lid), tau, Tc, dt)
    oc, left, simul = res['outcome'], res['left_grid'], res['simul']
    fail = ~np.isin(oc, list(ROW_SETS[row]))
    start_of = np.repeat(np.arange(len(idx)), k)
    by_law = {}
    for j, m in enumerate(names):
        sel = lid == j
        by_law[m] = {L: int((oc[sel] == L).sum()) for L in 'abcdef' if (oc[sel] == L).any()}
    count = lambda m: int(m.sum())
    return dict(row=row, set=C.SET_NAMES[ROW_SETS[row]], starts=int(len(idx)), runs=int(len(oc)),
                fails=count(fail), fails_on_grid=count(fail & ~left & ~simul),
                fails_left_grid=count(fail & left), fails_simultaneous=count(fail & simul),
                fail_starts=int(np.unique(start_of[fail]).size),
                left_grid=count(left), simultaneous=count(simul), by_law=by_law,
                fail_outcomes={str(a): int(b) for a, b in zip(*np.unique(oc[fail], return_counts=True))},
                fail_runs=[dict(start=int(idx[start_of[q]]), law=names[lid[q]], outcome=str(oc[q]),
                                left_grid=bool(left[q]), simul=bool(simul[q]))
                           for q in np.nonzero(fail)[0]])
