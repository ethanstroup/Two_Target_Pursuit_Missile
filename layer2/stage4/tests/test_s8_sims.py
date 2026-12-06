"""
test_s8_sims.py -- Layer 2, Stage 4.  Tests G8 (guarantee), C8 (converse) and O8 (outcome classifier)
of tests/CRITERIA.md Part 8, scored from the files simrun6d.py writes ($AE8900_STAGE4_OUT/sims/,
or $AE8900_SIMS_DIR): starts_<grid>.json and S8_<grid>_<set>.npz / .json.

    python tests/test_s8_sims.py G8      (also C8, O8; run_tests.py passes the name)
Grid: $AE8900_S8_GRID, default G42.
"""

import json
import os
import sys

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import sim6d as S6

GRID = os.environ.get('AE8900_S8_GRID', 'G42')
SIMS = os.environ.get('AE8900_SIMS_DIR', os.path.join(CFG.OUT_ROOT, 'sims'))
MIN_INFORMATIVE = 20


def load(set_name):
    base = os.path.join(SIMS, 'S8_%s_%s' % (GRID, set_name))
    if not os.path.exists(base + '.npz'):
        return None, None
    z = np.load(base + '.npz')
    info = json.load(open(base + '.json'))
    return z, info


def block(z, test):
    if '%s__outcome' % test not in z.files:
        return None
    return {f: z['%s__%s' % (test, f)] for f in S6_FIELDS}


S6_FIELDS = ('outcome', 't_e', 'simul', 'left_grid', 'touch', 't_touch', 't_end', 'stratum', 'start', 'law')


def score(rec, test, want_in):
    """G8 (want_in=True: a failure leaves the set) or C8 (want_in=False: a failure ends in it)."""
    starts = json.load(open(os.path.join(SIMS, 'starts_%s.json' % GRID)))
    ok_all = True
    for s in CFG.SETS:
        z, info = load(s)
        if z is None or test not in info['tests']:
            rec.check('%s %s' % (test, s), 'record present', False, 'present', False, 'no S8 file for this set')
            ok_all = False
            continue
        meta = info['tests'][test]
        laws, strata = meta['laws'], meta['strata']
        if meta.get('empty'):
            rec.check('%s %s' % (test, s), 'failures', 'no starts', '0', False,
                      'no node of the set is %s at tau 6 in the candidates drawn: not run' % ('IN' if want_in else 'OUT'))
            ok_all = False
            continue
        b = block(z, test)
        ins = np.isin(b['outcome'], list(s))
        sep = b['simul'] | b['left_grid']
        bad = (~ins if want_in else ins)
        fail = bad & ~sep
        n_inf = starts['sets'][s][strata[1]]['kept']
        n_main = starts['sets'][s][strata[0]]['kept']
        note = '%d runs (%d + %d starts x %d laws), %d separated' % (b['outcome'].size, n_main, n_inf, len(laws), sep.sum())
        passed = fail.sum() == 0
        if not want_in and n_inf < MIN_INFORMATIVE:
            passed = False
            note += '; inconclusive: %d informative starts (< %d)' % (n_inf, MIN_INFORMATIVE)
        rec.check('%s %s' % (test, s), 'failures (runs %s the set, not separated)' % ('outside' if want_in else 'inside'),
                  int(fail.sum()), '0', passed, note)
        ok_all &= passed
        # report: failures and separated runs by stratum and law, |V|/delta of failing starts
        rows = []
        for i, k in enumerate(strata):
            for j, name in enumerate(laws):
                m = (b['stratum'] == i) & (b['law'] == j)
                if not m.any():
                    continue
                rows.append('%s/%s: %d runs, %d fail, %d separated (%d of them %s the set)' % (
                    k, name, m.sum(), (m & fail).sum(), (m & sep).sum(), (m & sep & bad).sum(),
                    'outside' if want_in else 'inside'))
        rec.report('%s %s by stratum and law' % (test, s), '; '.join(rows))
        if fail.any():
            v = {k: z['%s__v_%s' % (test, k)] for k in strata}
            vf = [float(v[strata[i]][st]) for i, st in zip(b['stratum'][fail], b['start'][fail])]
            rec.report('%s %s |V|/delta of failing starts (min, median)' % (test, s),
                       '%.3f, %.3f' % (np.min(np.abs(vf)), np.median(np.abs(vf))))
        u, c = np.unique(b['outcome'], return_counts=True)
        rec.report('%s %s outcomes' % (test, s), dict(zip(u.tolist(), c.tolist())))
        rec.report('%s %s start pools (main, %s)' % (test, s, strata[1]),
                   '%d, %d of the candidates' % (starts['sets'][s][strata[0]]['pool'], starts['sets'][s][strata[1]]['pool']))
    return ok_all


def score_o8(rec):
    tot, runs = 0, 0
    for s in CFG.SETS:
        z, info = load(s)
        if z is None:
            rec.check('O8 %s' % s, 'record present', False, 'present', False, 'no S8 file for this set')
            continue
        for test in ('G8', 'C8'):
            b = block(z, test)
            if b is None:
                continue
            k = S6.classifier_check(b)
            tot += k
            runs += b['outcome'].size
            rec.report('O8 %s %s breaks' % (s, test), '%d of %d runs' % (k, b['outcome'].size))
    rec.check('O8', 'runs where outcome f differs from both pairs first touching l_B', tot, '0', tot == 0,
              '%d runs of G8 and C8, six sets' % runs)


def main():
    test = sys.argv[1] if len(sys.argv) > 1 else 'G8'
    titles = dict(G8='guarantee: certified IN starts, 6D team law against 6D and Stage 1 bandit laws',
                  C8='converse: certified OUT starts, 6D bandit law against 6D and Stage 1 team laws',
                  O8='outcome classifier on every G8 and C8 run')
    rec = C.Recorder(test, '%s (%s, tau 6, delta one cell)' % (titles[test], GRID))
    if test == 'G8':
        score(rec, 'G8', True)
    elif test == 'C8':
        score(rec, 'C8', False)
    else:
        score_o8(rec)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
