"""
test_a3_symmetry.py -- Layer 2, Stage 4, acceptance item A3 (tests/CRITERIA.md, Part 6), report-only:
max |V(x) - V(Px)| on 1e6 random real G42 nodes at tau = 6, each set.
"""

import sys

import _common as C                                       # sets the import paths
import accept6d as AC
import config as CFG


def main():
    g1, _ = AC.grids()
    rec = C.Recorder('A3', 'P symmetry on random real nodes (%s, tau = 6), report-only%s' % (g1, ' HARNESS CHECK ONLY' if AC.HARNESS else ''))
    out = {}
    for s in CFG.SETS:
        r = AC.p_asymmetry(g1, s, 6.0, n=AC.n_sample())
        out[s] = r
        rec.report('%s: max |V(x) - V(Px)| %.3e, mean %.3e over %d nodes' % (s, r['max_abs'], r['mean_abs'], r['n']), '')
    AC.save('A3_%s' % g1, out)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
