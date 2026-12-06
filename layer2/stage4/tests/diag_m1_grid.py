"""
diag_m1_grid.py -- Layer 2, Stage 4.  Diagnostic D2 (tests/CRITERIA.md Part 7), report-only: the
predictions' slice statistics (M1, M2, S1) on another grid, by the same code as PRED, to read M1's
valley share against resolution.  M1's bar is not applied.

    python tests/diag_m1_grid.py G30        tau = 6 and 4 on R in [1, 10], and tau = 6 on R in (10, 12]
Writes $AE8900_STAGE4_OUT/accept/DIAG_M1_<grid>_<case>.json.
"""

import sys

import _common as C                                       # noqa: F401  (sets the import paths)

import accept6d as AC
import pred6d as PR

CASES = (('tau6', 6.0, {}), ('tau4', 4.0, {}), ('tau6_far', 6.0, dict(r_lo=10.0, r_hi=12.0, lo_open=True)))


def main():
    grid = sys.argv[1] if len(sys.argv) > 1 else 'G30'
    pf, tbs, P = PR.fields_for_slices()
    for name, tau, kw in CASES:
        sp = PR.slice_part(grid, tau, pf, tbs, P, **kw)
        AC.save('DIAG_M1_%s_%s' % (grid, name), sp)
        m1, m2, s1 = sp['M1'], sp['M2'], sp['S1']
        print('%s %s: M1 share %s of n %d (slice %d, Q_gap %d); M2 %s; S1 b %d c %d z %s' % (
            grid, name, m1.get('share'), m1['n'], sp['n_slice'], sp['n_qgap'],
            'INCONCLUSIVE' if m2.get('inconclusive') else ('pass' if m2['passed'] else 'fail'),
            s1['b'], s1['c'], s1.get('z')), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
