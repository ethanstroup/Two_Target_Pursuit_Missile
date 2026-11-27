"""
certify.py -- Layer 2, Stage 1.  Pairwise bounds of Formulation v0.4 section 7: the team rows T1-T6
(certified IN) and the bandit rows B1-B3 (certified OUT).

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
tau = T_c = 6 that is 12 (the horizon-12 pole run, VRAsnap_<grid>_T12_pole.npz).  `t4_horizon`
lets a caller read T4 at another stored horizon; the result then says so, and a T4 read below
tau + T_c is NOT a proved bound (it rests on the sign of V_RA2 having stopped changing).

Patterns.  T1 and T6 are strategy and response guarantees; T2-T5 are strategy guarantees.  A
strategy guarantee for a set is one for every larger set, so `close_upward` carries each
certificate up the nesting order before labels are read.

Bandit rows B1-B3.  The bandit commits to A_i, which it kills within tau_1 (kill_i(tau_1)),
while pair j stays in a tube for tau_1 under any controls of both turn rates (tube_j(tau_1)):

    row  bandit forces            tube h on pair j     tau_1         excludes, and every subset
    B1   an attacker is lost      l_1                  <= tau        {a,c}
    B2   e or f                   V_RA1(., T_c)        <= min(tau, T_c)   {a,b,c}
    B3   f                        -V_RA2(., T_c)       <= min(tau, T_c)   {a,b,c,d,e}

Exclusions are of the team's response-pattern set (OUT_PATTERN says what that gives each set).

Labels per set: IN, OUT, TIE (tie or graze: a deciding value within delta), UNKNOWN (no row
fires).  Without a tube there is no OUT.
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


# ---------------------------------------------------------------------------
# Bandit side: rows B1-B3 (Formulation v0.4 section 7, bandit table)
# ---------------------------------------------------------------------------

# U -> carried sets contained in U (U included): an exclusion of U excludes each of them
SUBSETS = {U: tuple(V for V in SETS if set(V) <= set(U)) for U in SETS}

BANDIT_ROWS = ('B1', 'B2', 'B3')
OUT_ROWS = {'ac': ('B1',), 'abc': ('B2',), 'abcde': ('B3',)}
ROW_LOSS = {'B1': 'bdef', 'B2': 'ef', 'B3': 'f'}        # outcomes the bandit forces
ROW_EXCLUDES = {'B1': '{a,c}', 'B2': '{a,b,c}', 'B3': '{a,b,c,d,e}'}
OUT_PATTERN = {
    'B1': 'exact for {a} (reach, response pattern); {a,c} is avoid (strategy pattern): needs equal '
          'upper and lower 6D values',
    'B2': 'one stored field reads V_RA2 on pair i and V_RA1 on the tube from opposite sides: needs '
          'equal values for every set it excludes',
    'B3': 'the bound needs no value equality; exact for {a} and {a,b} (reach); the avoid sets need '
          'equal 6D values'}


def bandit_horizons(pf, tube, tau, row='B1', Tc=6.0):
    """Commitment horizons tau_1 in (0, tau] (B1) or (0, min(tau, T_c)] (B2, B3) in field and tube."""
    cap = tau if row == 'B1' else min(tau, Tc)
    return [float(T) for T in tube.horizons if 0.0 < T <= cap + 1e-9 and pf.has(T)]


def b1_horizons(pf, tube, tau):
    return bandit_horizons(pf, tube, tau, 'B1')


def bandit_row(pf, tube, x, tau, delta, row='B1', Tc=6.0):
    """
    One bandit row: certified if, for some i and tau_1 in its horizons, kill_i(tau_1) and
    tube_j(tau_1), with the row's tube.  Returns the Kleene row and a witness for each certified
    state: the attacker the bandit commits to (0 or 1, else -1) and the smallest tau_1 that works.
    """
    y = G.split_state(x)
    n = len(x)
    out = np.full(n, G.FALSE, np.int8)
    w_i = np.full(n, -1, int)
    w_T = np.full(n, np.nan)
    for T in bandit_horizons(pf, tube, tau, row, Tc):
        kill = [G.kill_flag(pf, y[k], T, delta) for k in (0, 1)]
        free = [G.tube_flag(tube, y[k], T, delta) for k in (0, 1)]
        for i, j in ((0, 1), (1, 0)):
            c = G.AND(kill[i], free[j])
            new = (c == G.TRUE) & (w_i < 0)
            w_i[new], w_T[new] = i, T
            out = G.OR(out, c)
    return out, w_i, w_T


def b1_row(pf, tube, x, tau, delta):
    return bandit_row(pf, tube, x, tau, delta, 'B1')


def close_downward(raw_out):
    """An exclusion of U is an exclusion of every carried subset of U."""
    out = {U: np.full(len(next(iter(raw_out.values()))), G.FALSE, np.int8) for U in SETS}
    for U, r in raw_out.items():
        for V in SUBSETS[U]:
            out[V] = G.OR(out[V], r)
    return out


def out_sets(rows_out):
    """Exclusions per carried set from whichever bandit rows are present, closed downward."""
    n = len(next(iter(rows_out.values())))
    raw = {}
    for U, names in OUT_ROWS.items():
        have = [rows_out[k] for k in names if k in rows_out]
        raw[U] = G.OR(*have) if have else np.full(n, G.FALSE, np.int8)
    return close_downward(raw)


def row_nesting(rows_out, witness):
    """
    The f condition implies the other two for the same i and tau_1 (no value equality): pointwise
    -V_RA2 <= l_1 (h6) and -V_RA2 <= V_RA1 (V_RA1 + V_RA2 >= 0), and V_co is monotone in h.  So on
    the grid B3 TRUE should give B2 and B1 TRUE, with a B1 / B2 witness no later than B3's.  Counts
    of states where that fails.  B2 does not imply B1 (the tube is unstopped, and V_RA1 > 0 allows
    l_1 <= 0 where l_2 < 0); 'B2 not B1' is reported for information only.
    """
    out = {}
    for small, big in (('B3', 'B2'), ('B3', 'B1'), ('B2', 'B1')):
        if small in rows_out and big in rows_out:
            m = rows_out[small] == G.TRUE
            out['%s not %s' % (small, big)] = int((m & (rows_out[big] != G.TRUE)).sum())
            wi_s, wT_s = witness[small]
            wi_b, wT_b = witness[big]
            later = m & (rows_out[big] == G.TRUE) & (wT_b > wT_s + 1e-9)
            out['%s witness earlier than %s' % (small, big)] = int(later.sum())
    return out


OUT, CONFLICT = -2, -3
LABEL_NAMES = {IN: 'in', TIE: 'tie', UNKNOWN: 'unknown', OUT: 'out', CONFLICT: 'conflict'}


def combine(in_k, out_k):
    """
    One label per state from the closed team side (in_k) and the closed bandit side (out_k):
    IN, OUT, TIE where either side is within delta and neither is certified, UNKNOWN otherwise.
    CONFLICT marks a state certified both ways; the rows make that impossible (section 9 of the
    explainer), so any count is a code error.
    """
    lab = np.full(in_k.shape, UNKNOWN, np.int8)
    lab[(in_k == G.TIE) | (out_k == G.TIE)] = TIE
    lab[out_k == G.TRUE] = OUT
    lab[in_k == G.TRUE] = IN
    lab[(in_k == G.TRUE) & (out_k == G.TRUE)] = CONFLICT
    return lab


def certify(pf, x, tau, Tc, delta, t4_horizon=None, tube=None, tubes=None):
    """
    Labels for the six carried sets at 6D states x: {set: int8 array of IN / TIE / UNKNOWN / OUT}.
    `tubes` maps bandit rows to their tubes ({'B1': ..., 'B2': ..., 'B3': ...}, any subset);
    `tube` alone is B1's.  Without tubes there is no bandit row, and no OUT.  Also returns the
    closed team and bandit sides, the raw per-set values, the per-row values, each bandit row's
    witnesses and horizons, and the off-grid mask.
    """
    if tubes is None:
        tubes = {} if tube is None else {'B1': tube}
    rows, off = team_rows(pf, x, tau, Tc, delta, t4_horizon)
    raw = raw_sets(rows, len(x))
    in_k = close_upward(raw)
    info = dict(raw=raw, rows=rows, off_grid=off, in_k=in_k,
                report=horizon_report(pf, tau, Tc, t4_horizon))
    if not tubes:
        return in_k, info
    rows_out, witness, horizons = {}, {}, {}
    for row in BANDIT_ROWS:
        if row in tubes:
            r, w_i, w_T = bandit_row(pf, tubes[row], x, tau, delta, row, Tc)
            rows_out[row], witness[row] = r, (w_i, w_T)
            horizons[row] = bandit_horizons(pf, tubes[row], tau, row, Tc)
    out_k = out_sets(rows_out)
    info.update(rows_out=rows_out, out_k=out_k, witness=witness, bandit_horizons=horizons,
                row_nesting=row_nesting(rows_out, witness))
    if 'B1' in witness:
        info.update(b1_witness=witness['B1'], b1_horizons=horizons['B1'])
    return {U: combine(in_k[U], out_k[U]) for U in SETS}, info


def fractions(labels):
    """Share of each label per set."""
    return {U: {name: float(np.mean(labels[U] == code)) for code, name in LABEL_NAMES.items()}
            for U in SETS}
