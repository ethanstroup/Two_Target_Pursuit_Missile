"""
test_a2_nesting.py -- Layer 2, Stage 4, acceptance test A2 (tests/CRITERIA.md, Part 6): nesting of
the carried sets (Formulation v0.4 section 8 item 2).  G42 scored at tau = 2, 4, 5, 6; cross-type
inclusions and G30 reported.
"""

import sys

import _common as C                                       # sets the import paths
import accept6d as AC

TAUS = (2.0, 4.0, 5.0, 6.0)


def main():
    g1, g2 = AC.grids()
    rec = C.Recorder('A2', 'Nesting of the carried sets (%s, tau = 2, 4, 5, 6)%s' % (g1, ' HARNESS CHECK ONLY' if AC.HARNESS else ''))
    same = ['%s<%s' % p for p in AC.SAME_TYPE]
    cross = ['%s<%s' % p for p in AC.CROSS_TYPE]
    worst, notes = 0.0, []
    for tau in TAUS:
        r = AC.nesting(g1, tau)
        AC.save('A2_%s_tau%g' % (g1, tau), r)
        reg = r['regions']['all']
        T = r['total']['all']
        worst = C.worst(worst, *[reg[k]['violations'] for k in same])
        notes.append('tau %g: %s' % (tau, ', '.join('%s %d' % (k, reg[k]['violations']) for k in same)))
        rec.report('%s tau %g same type, IN-small & TIE-large (share of real nodes)' % (g1, tau),
                   ', '.join('%s %.3e' % (k, C.ratio(reg[k]['in_tie'], T)) for k in same))
        rec.report('%s tau %g cross type (report-only): violations, IN-small & TIE-large' % (g1, tau),
                   ', '.join('%s %d, %.3e' % (k, reg[k]['violations'], C.ratio(reg[k]['in_tie'], T)) for k in cross))
        rec.report('%s tau %g same type on R10: violations' % (g1, tau),
                   ', '.join('%s %d' % (k, r['regions']['R10'][k]['violations']) for k in same))
    rec.check('A2', 'same-type violations (IN smaller set & certified OUT of larger), worst inclusion and tau',
              worst, '0', worst == 0, '; '.join(notes))
    for tau in TAUS:
        r2 = AC.nesting(g2, tau)
        AC.save('A2_%s_tau%g' % (g2, tau), r2)
        reg = r2['regions']['all']
        rec.report('%s tau %g (report-only): violations same type / cross type' % (g2, tau),
                   ', '.join('%s %d' % (k, reg[k]['violations']) for k in same + cross))
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
