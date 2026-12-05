"""
test_a4_bounds.py -- Layer 2, Stage 4, acceptance tests A4 and A9 (tests/CRITERIA.md, Part 6):
Stage 1's pairwise bounds as inclusions on 1e6 sampled G42 nodes at tau = 2, 4, 5, 6, and the f bound
(B3) against the certified {a,b,c,d,e} (report-only).
"""

import sys

import _common as C                                       # sets the import paths
import accept6d as AC

TAUS = (2.0, 4.0, 5.0, 6.0)
BOUND = 1e-3


def main():
    g1, _ = AC.grids()
    rec = C.Recorder('A4', "Stage 1's pairwise bounds as inclusions (%s, tau = 2, 4, 5, 6)%s"
                     % (g1, ' HARNESS CHECK ONLY' if AC.HARNESS else ''))
    r = AC.bounds(g1, TAUS, n=AC.n_sample())
    AC.save('A4_%s' % g1, r)
    worst, notes = 0.0, []
    for tau, res in r['taus'].items():
        for s, v in res.items():
            if v['certified']:
                q = float(C.ratio(v['contradictions'], v['certified']))
                worst = C.worst(worst, q)
                notes.append('tau %s %s %d/%d' % (tau, s, v['contradictions'], v['certified']))
            rec.report('tau %s %s: Stage 1 IN %.4f OUT %.4f | 6D IN %.4f OUT %.4f | contradictions %d '
                       '(IN/OUT %d, OUT/IN %d), |V|/delta min %s median %s max %s; CONFLICT %d'
                       % (tau, s, v['share_s1_in'], v['share_s1_out'], v['share_6d_in'], v['share_6d_out'],
                          v['contradictions'], v['in_out'], v['out_in'], v['ratio_min'], v['ratio_median'],
                          v['ratio_max'], v['conflict']), '')
        a9 = res.get('abcde', {})
        rec.report('A9 tau %s (report-only, needs value equality off the zero level set): B3 fires at %s states, '
                   'of which 6D IN for {a,b,c,d,e}: %s' % (tau, a9.get('a9_b3_fires'), a9.get('a9_b3_and_6d_in')), '')
    rec.check('A4', 'contradictions as a share of the states Stage 1 certifies, worst set and tau',
              worst, '%g' % BOUND, worst <= BOUND, '; '.join(notes))
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
