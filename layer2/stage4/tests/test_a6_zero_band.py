"""
test_a6_zero_band.py -- Layer 2, Stage 4, acceptance item A6 (tests/CRITERIA.md, Part 6): the zero
band on two grids, thin or fat.  A classification from certify6d's JSON files, not a pass bar.
"""

import json
import os
import sys

import _common as C                                       # sets the import paths
import accept6d as AC
import config as CFG


def main():
    g1, g2 = AC.grids()
    rec = C.Recorder('A6', 'Zero band on two grids, thin or fat (%s against %s), classification%s'
                     % (g1, g2, ' HARNESS CHECK ONLY' if AC.HARNESS else ''))
    fine = json.load(open(os.path.join(CFG.OUT_ROOT, 'certify_%s.json' % g1)))
    coarse = json.load(open(os.path.join(CFG.OUT_ROOT, 'certify_%s.json' % g2)))
    out = {}
    for tau in (6.0, 2.0, 4.0, 5.0):
        for region in ('all', 'R10'):
            zb = AC.zero_band(coarse, fine, tau, region)
            out['tau%g_%s' % (tau, region)] = zb
            rec.report('tau %g %s%s' % (tau, region, ' (of record)' if (tau == 6.0 and region == 'all') else ''),
                       '; '.join('%s: TIE %.4f / %.4f, r %.3f -> %s' % (s, z['v_coarse'], z['v_fine'], z['r'], z['verdict'])
                                 if z and z['r'] is not None else '%s: missing' % s for s, z in zb.items()))
    any_z = next(z for z in out['tau6_all'].values() if z)
    rec.report('rule', 'h = %.4f: thin if r <= %.3f, fat if r >= %.3f' % (any_z['h'], any_z['thin_max'], any_z['fat_min']))
    AC.save('A6_%s_%s' % (g1, g2), out)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
