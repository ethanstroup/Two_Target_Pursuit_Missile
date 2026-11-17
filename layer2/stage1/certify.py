"""
certify.py -- Layer 2, Stage 1.  Team-side inner bounds T1-T6 (Formulation v0.3.1 section 7).

Each row reads its flags at the horizon the referee check proved it for (ProofCheck_PairwiseBounds
section 7, P1), with T a pair-field horizon, tau the 2v1 phase and T_c the continuation:

    row  set                certified if                                   horizons
    T1   {a,b}              win_1 or win_2                                  T = min(tau, T_c)
    T2   {a,c}              safe_1 and safe_2                               T = tau
    T3   {a,b,c}            win_1(T_c) or win_2(T_c) or (safe_1 and safe_2)  win T_c; safe tau
    T4   {a,b,c,e}          safe_1 or safe_2                                T = tau + T_c
         {a,b,c,d,e}        the same
    T5   {a}                (win_i and safe_j), i != j                      T_1 = T_2 = tau
    T6   {a}                stacked, pi_1 = pi_2, and win                   T = tau

Why those horizons.  win(T) grows with T and safe(T) shrinks, so each row reads the largest win set
and the largest safe set its hypothesis allows.  T4 is the one that needs a long field: with
tau = T_c = 6 that is 12, which the delivered runs do not have (they stop at 10).  `t4_horizon`
lets a caller read T4 at another stored horizon; the result then says so, and a T4 read below
tau + T_c is NOT a proved bound (it rests on the sign of V_RA2 having stopped changing).

Patterns.  T1 and T6 are strategy and response guarantees; T2-T5 are strategy guarantees.  A
strategy guarantee for a set is one for every larger set, so `close_upward` carries each
certificate up the nesting order before labels are read.

Labels per set: IN (= TRUE), TIE (tie or graze), UNKNOWN (= FALSE: no rule fires).  OUT needs the
bandit-side rows B1-B3 and their cooperative tubes, which are not computed yet.
"""

import numpy as np

import flags as G

SETS = ('a', 'ab', 'ac', 'abc', 'abce', 'abcde')
SET_NAMES = {'a': '{a}', 'ab': '{a,b}', 'ac': '{a,c}', 'abc': '{a,b,c}',
             'abce': '{a,b,c,e}', 'abcde': '{a,b,c,d,e}'}
IN, TIE, UNKNOWN = G.TRUE, G.TIE, G.FALSE

# U -> carried sets that contain U (U included)
SUPERSETS = {U: tuple(V for V in SETS if set(U) <= set(V)) for U in SETS}


def row_horizons(tau, Tc, t4_horizon=None):
    """The pair-field horizon each row reads."""
    return dict(T1_win=min(tau, Tc), T2_safe=tau, T3_win=Tc, T3_safe=tau,
                T4_safe=tau + Tc if t4_horizon is None else t4_horizon,
                T5_win=tau, T5_safe=tau, T6_win=tau)


def horizon_report(pf, tau, Tc, t4_horizon=None):
    """Which rows can be read from this field, and whether T4 is at its proved horizon."""
    h = row_horizons(tau, Tc, t4_horizon)
    have = {k: pf.has(v) for k, v in h.items()}
    proved_T4 = h['T4_safe'] >= tau + Tc
    return dict(horizons=h, available=have, T4_proved=proved_T4)


def stacked(x, atol=0.0):
    y1, y2 = G.split_state(x)
    return np.all(np.abs(y1 - y2) <= atol, axis=1)


def team_rows(pf, x, tau, Tc, delta, t4_horizon=None):
    """Kleene value of each row at 6D states x.  A row whose horizon is not stored is absent."""
    h = row_horizons(tau, Tc, t4_horizon)
    win_T = [v for k, v in h.items() if k.endswith('_win') and pf.has(v)]
    safe_T = [v for k, v in h.items() if k.endswith('_safe') and pf.has(v)]
    f = G.pair_flags(pf, x, win_T, safe_T, delta)
    w = lambda i, T: f[('win', i, T)]
    s = lambda i, T: f[('safe', i, T)]
    rows = {}
    if pf.has(h['T1_win']):
        rows['T1'] = G.OR(w(1, h['T1_win']), w(2, h['T1_win']))
    if pf.has(h['T2_safe']):
        rows['T2'] = G.AND(s(1, h['T2_safe']), s(2, h['T2_safe']))
    if pf.has(h['T3_win']) and pf.has(h['T3_safe']):
        rows['T3'] = G.OR(w(1, h['T3_win']), w(2, h['T3_win']),
                          G.AND(s(1, h['T3_safe']), s(2, h['T3_safe'])))
    if pf.has(h['T4_safe']):
        rows['T4'] = G.OR(s(1, h['T4_safe']), s(2, h['T4_safe']))
    if pf.has(h['T5_win']) and pf.has(h['T5_safe']):
        rows['T5'] = G.OR(G.AND(w(1, h['T5_win']), s(2, h['T5_safe'])),
                          G.AND(w(2, h['T5_win']), s(1, h['T5_safe'])))
    if pf.has(h['T6_win']):
        st = stacked(x)
        rows['T6'] = np.where(st, w(1, h['T6_win']), G.FALSE).astype(np.int8)
    off = np.zeros(len(x), bool)
    for key, m in f.items():
        if key[0] == 'off':
            off |= m
    return rows, off


SET_ROWS = {'a': ('T5', 'T6'), 'ab': ('T1',), 'ac': ('T2',), 'abc': ('T3',),
            'abce': ('T4',), 'abcde': ('T4',)}


def raw_sets(rows, n):
    """Each set from its own rows only (no nesting).  A set with no available row is UNKNOWN."""
    out = {}
    for U, names in SET_ROWS.items():
        have = [rows[k] for k in names if k in rows]
        out[U] = G.OR(*have) if have else np.full(n, G.FALSE, np.int8)
    return out


def close_upward(raw):
    """A certificate for U is one for every carried superset of U."""
    out = {U: raw[U].copy() for U in SETS}
    for U in SETS:
        for V in SUPERSETS[U]:
            out[V] = G.OR(out[V], raw[U])
    return out


def certify(pf, x, tau, Tc, delta, t4_horizon=None):
    """
    Labels for the six carried sets at 6D states x: {set: int8 array of IN / TIE / UNKNOWN}.
    Also returns the raw per-set values, the per-row values and the off-grid mask.
    """
    rows, off = team_rows(pf, x, tau, Tc, delta, t4_horizon)
    raw = raw_sets(rows, len(x))
    return close_upward(raw), dict(raw=raw, rows=rows, off_grid=off,
                                   report=horizon_report(pf, tau, Tc, t4_horizon))


def fractions(labels):
    """Share of IN, TIE, UNKNOWN per set."""
    return {U: {name: float(np.mean(labels[U] == code))
                for name, code in (('in', IN), ('tie', TIE), ('unknown', UNKNOWN))} for U in SETS}
