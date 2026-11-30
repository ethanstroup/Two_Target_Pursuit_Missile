#!/usr/bin/env python3
"""
layer2_check_formulation_v03.py -- checks for Layer2_Formulation v0.3, Sec. 6.1-6.2 and Sec. 5.3.

Record: Layer2_Formulation_2026-11-16.md, Sec. 10 (checks 7-9).

Tests the recipe functions r_rho and the bandit-side functions psi_rho exactly as v0.3
writes them, that is, with V_RA1 in place of V_K1 and V_RA2 in place of V_K1 o S.

  7  r_rho >= e everywhere; r_rho > 0 and psi_rho > 0 on live states.
  8  At exact first touches (entering functions exactly 0, all 15 patterns, ties included,
     continuation values at the ends of their allowed intervals, at 0, and inside):
       g_rho = min(-e, r_rho) = 0;
       psi_rho > 0 only at favorable entries; r_rho > 0 only at unfavorable entries;
       every favorable entry has r_rho = 0;
       every entry with r_rho <= 0 and psi_rho <= 0 has two or more zeros in its pattern
       or a survivor continuation value of exactly 0;
       at entries with one zero in the pattern, recipes II and III classify alike, and so
       do IV and V (the pairs of sets that differ only by outcome d).
     Truth is read from Sec. 4.1's table and Sec. 4.2's strict-sign table (hypothesis H4).
  9  L_2 and L_5 label the region G({a,b,c}) \\ G({a}) differently on exactly two of its
     four parts (Sec. 0 item 3, Sec. 5.3).

Exact rationals, standard library only, a few seconds.  Tests the logic of the functions,
not any grid solve, strategy or value.
"""
from fractions import Fraction as Fr
import itertools

NAMES = ('A1', 'A2', 'B1', 'B2')
PAIRS = ((1, 2), (2, 1))                  # (i shot, j survives)
TERMINAL = {'I': 'a', 'II': 'ab', 'III': 'abd', 'IV': 'ab', 'V': 'abd'}
FIELD = {'I': None, 'II': 'V1', 'III': 'V1', 'IV': 'V2', 'V': 'V2'}


def functions(lA, lB, V1, V2):
    """r_rho and psi_rho.  V1[j] = V_RA1(pi_j), V2[j] = V_RA2(pi_j)."""
    k = min(lA[1], lA[2])
    mB = max(lB[1], lB[2])
    r = {'I': max(k, -lB[1], -lB[2]),
         'II': min(max(k, -mB), min(max(lB[i], V1[j]) for i, j in PAIRS)),
         'III': min(k, min(max(lB[i], V1[j]) for i, j in PAIRS)),
         'IV': min(max(k, -mB), min(max(lB[i], -V2[j]) for i, j in PAIRS)),
         'V': min(k, min(max(lB[i], -V2[j]) for i, j in PAIRS))}
    p = {'I': min(lB[1], lB[2]),
         'II': min(mB, min(max(lB[i], -V1[j]) for i, j in PAIRS)),
         'III': min(max(lB[i], -V1[j]) for i, j in PAIRS),
         'IV': min(mB, min(max(lB[i], V2[j]) for i, j in PAIRS)),
         'V': min(max(lB[i], V2[j]) for i, j in PAIRS)}
    return r, p


def interval(field, l1, l2):
    """Bounds from the obstacle and the initial data of the 1v1 value at a state (l1, l2)."""
    return (-l2, max(l1, -l2)) if field == 'V1' else (-l1, max(l2, -l1))


def candidates(lo, hi):
    s = {lo, hi, (lo + hi) / 2}
    if lo <= 0 <= hi:
        s.add(Fr(0))
    if lo < 0:
        s.add((lo + min(hi, Fr(0))) / 2)
    if hi > 0:
        s.add((hi + max(lo, Fr(0))) / 2)
    return sorted(x for x in s if lo <= x <= hi)


def truth(Z, rho, V):
    """Sec. 4.1 table, then Sec. 4.2 by strict sign.  Returns 'fav', 'unf' or 'und'."""
    shot = [i for i in (1, 2) if 'B%d' % i in Z]
    if 'A1' in Z or 'A2' in Z:
        return 'fav' if 'abd'[len(shot)] in TERMINAL[rho] else 'unf'
    if len(shot) == 2:
        return 'unf'
    if rho == 'I':
        return 'unf'
    v = V[3 - shot[0]]
    if v == 0:
        return 'und'
    good = (v < 0) if FIELD[rho] == 'V1' else (v > 0)
    return 'fav' if good else 'unf'


def sign_class(r, p):
    return 'fav' if p > 0 else ('unf' if r > 0 else 'und')


def values_for(field, lA, lB):
    """All candidate (V[1], V[2]) pairs for one field; the other field is unused by the recipe."""
    if field is None:
        return [({1: Fr(1), 2: Fr(1)})]
    c = {j: candidates(*interval(field, lA[j], lB[j])) for j in (1, 2)}
    return [{1: a, 2: b} for a in c[1] for b in c[2]]


def call(rho, lA, lB, V):
    one = {1: Fr(1), 2: Fr(1)}
    r, p = functions(lA, lB, V if FIELD[rho] == 'V1' else one, V if FIELD[rho] == 'V2' else one)
    return r[rho], p[rho]


def check7():
    grid = [Fr(-2), Fr(-1, 2), Fr(0), Fr(1, 2), Fr(2)]
    n = r_lt_e = live_bad = 0
    for v in itertools.product(grid, repeat=4):
        lA, lB = {1: v[0], 2: v[1]}, {1: v[2], 2: v[3]}
        e = min(v)
        for rho in TERMINAL:
            for V in values_for(FIELD[rho], lA, lB):
                r, p = call(rho, lA, lB, V)
                n += 1
                r_lt_e += r < e
                live_bad += e > 0 and not (r > 0 and p > 0)
    return dict(cases=n, r_lt_e=r_lt_e, live_violations=live_bad)


def check8():
    pos = [Fr(3, 10), Fr(1), Fr(5, 2)]
    out = dict(entries=0, g_nonzero=0, psi_pos_not_fav=0, r_pos_not_unf=0, fav_with_r_pos=0,
               unclassified=0, unclassified_unexplained=0, single_zero_pair_mismatch=0,
               fav=0, unf=0, und=0)
    for m in range(1, 5):
        for Z in itertools.combinations(NAMES, m):
            for mags in itertools.product(pos, repeat=4 - m):
                it = iter(mags)
                val = {nm: (Fr(0) if nm in Z else next(it)) for nm in NAMES}
                lA, lB = {1: val['A1'], 2: val['A2']}, {1: val['B1'], 2: val['B2']}
                e = min(val.values())
                shot = [i for i in (1, 2) if 'B%d' % i in Z]
                single_loss = not ('A1' in Z or 'A2' in Z) and len(shot) == 1
                for rho in TERMINAL:
                    for V in values_for(FIELD[rho], lA, lB):
                        r, p = call(rho, lA, lB, V)
                        tr = truth(Z, rho, V)
                        out['entries'] += 1
                        out[tr] += 1
                        out['g_nonzero'] += min(-e, r) != 0
                        out['psi_pos_not_fav'] += p > 0 and tr != 'fav'
                        out['r_pos_not_unf'] += r > 0 and tr != 'unf'
                        out['fav_with_r_pos'] += tr == 'fav' and r > 0
                        if r <= 0 and p <= 0:
                            out['unclassified'] += 1
                            zero_cont = single_loss and rho != 'I' and V[3 - shot[0]] == 0
                            out['unclassified_unexplained'] += not (len(Z) >= 2 or zero_cont)
                # the pairs of recipes that differ only by outcome d, at one-zero entries
                if m == 1:
                    for a, b in (('II', 'III'), ('IV', 'V')):
                        for V in values_for(FIELD[a], lA, lB):
                            out['single_zero_pair_mismatch'] += \
                                sign_class(*call(a, lA, lB, V)) != sign_class(*call(b, lA, lB, V))
    return out


def check9():
    """Label under L_2 (prefixes {a}, {a,b}, {a,b,c}) and L_5 ({a}, {a,c}, {a,b,c})
    on a state in G({a,b,c}) but not G({a}), by membership in G({a,b}) and G({a,c})."""
    rows = []
    for in_ab in (True, False):
        for in_ac in (True, False):
            l2 = 'b' if in_ab else 'c'
            l5 = 'c' if in_ac else 'b'
            rows.append((in_ab, in_ac, l2, l5, l2 != l5))
    return rows


if __name__ == '__main__':
    print('check 7 (r >= e; live states):', check7())
    print('check 8 (exact first touches):', check8())
    print('check 9 (in G{a,b}, in G{a,c}, L_2 label, L_5 label, differ):')
    for row in check9():
        print('   ', row)
