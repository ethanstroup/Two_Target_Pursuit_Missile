"""
test_a1_regression.py -- Layer 2, Stage 4, acceptance test A1 (tests/CRITERIA.md, Part 6): the
R_2 -> infinity regression at tau = 2 (Formulation v0.4 section 8 item 1).  G42 scored, G30 reported.
"""

import sys

import _common as C                                       # sets the import paths
import accept6d as AC


def summary(r):
    return '; '.join('%s: %d interior / %d near contradictions, mismatch %d (%d near) of %d'
                     % (s, v['contra_interior'], v['contra_near'], v['mismatch'], v['mismatch_near'], v['total'])
                     for s, v in r['sets'].items())


def main():
    g1, g2 = AC.grids()
    rec = C.Recorder('A1', 'R2 -> infinity regression at tau = 2 (%s)%s' % (g1, ' HARNESS CHECK ONLY' if AC.HARNESS else ''))
    pf = AC.field()
    r = AC.regression(g1, 2.0, pf=pf, slab=AC.slab_override())
    AC.save('A1_%s' % g1, r)
    worst = C.worst(*[v['contra_interior'] for v in r['sets'].values()]) if r['sets'] else float('inf')
    rec.check('A1', 'interior contradictions, 6D class vs 3D class at pi_1, worst set (slab R2 > %.3f, %d rows)'
              % (r['slab'], len(r['slab_rows'])), worst, '0', worst == 0, summary(r) or 'no slab rows')
    for s, v in r['sets'].items():
        rec.report('%s %s: mismatch share %.3e of slab nodes with pi_1 in Omega, %.1f %% of it near the 3D boundary; '
                   'contradictions near the boundary %d' % (g1, s, C.ratio(v['mismatch'], v['total']),
                                                            100 * C.ratio(v['mismatch_near'], v['mismatch']), v['contra_near']), '')
    r2 = AC.regression(g2, 2.0, pf=pf, slab=AC.slab_override())
    AC.save('A1_%s' % g2, r2)
    rec.report('%s (report-only), slab R2 > %.3f, %d rows' % (g2, r2['slab'], len(r2['slab_rows'])), summary(r2) or 'no slab rows')
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
