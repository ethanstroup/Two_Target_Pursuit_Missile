"""
test_a7_horizon.py -- Layer 2, Stage 4, acceptance test A7 (tests/CRITERIA.md, Part 6): convergence in
horizon, {a,b} and {a,c} on G42 at tau = 6, 9, 12 (the tau-convergence runs).
"""

import sys

import _common as C                                       # sets the import paths
import accept6d as AC

FLIPS, DIN = 1e-3, 5e-3


def main():
    g1, _ = AC.grids()
    rec = C.Recorder('A7', 'Convergence in horizon, {a,b} and {a,c} (%s, tau = 6, 9, 12)%s'
                     % (g1, ' HARNESS CHECK ONLY' if AC.HARNESS else ''))
    wf, wd, notes = 0.0, 0.0, []
    for s in ('ab', 'ac'):
        r = AC.horizon(g1, s, (6.0, 9.0, 12.0))
        AC.save('A7_%s_%s' % (g1, s), r)
        a = r['regions']['all']
        f = a['flips']['6-12']
        din = abs(a['shares']['12']['IN'] - a['shares']['6']['IN'])
        wf, wd = C.worst(wf, f), C.worst(wd, din)
        notes.append('%s: flips %.3e, IN %.4f -> %.4f' % (s, f, a['shares']['6']['IN'], a['shares']['12']['IN']))
        for region in ('all', 'R10'):
            x = r['regions'][region]
            rec.report('%s %s: IN share at tau 6, 9, 12: %s; flips 6-9 %.3e, 9-12 %.3e, 6-12 %.3e'
                       % (s, region, ', '.join('%.4f' % x['shares'][t]['IN'] for t in ('6', '9', '12')),
                          x['flips']['6-9'], x['flips']['9-12'], x['flips']['6-12']), '')
    rec.check('A7.1', 'flips (certified IN <-> certified OUT) between tau = 6 and 12, share of real nodes, worst set',
              wf, '%g' % FLIPS, wf <= FLIPS, '; '.join(notes))
    rec.check('A7.2', '|change of the IN share| between tau = 6 and 12, worst set', wd, '%g (0.5 pp)' % DIN, wd <= DIN, '')
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
