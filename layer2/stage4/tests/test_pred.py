"""
test_pred.py -- Layer 2, Stage 4, the Stage 4 predictions M1, M2, S1, E4a, E4b
(Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md; tests/CRITERIA.md Part 6) on G42 at tau = 6,
with the report-only items of the Predictions doc section 3.  An inconclusive bar is recorded as not
passed, with INCONCLUSIVE in its value.
"""

import sys

import _common as C                                       # sets the import paths
import accept6d as AC
import pred6d as PR


def verdict(b):
    return 'INCONCLUSIVE' if b.get('inconclusive') else ('pass' if b['passed'] else 'fail')


def main():
    g1, _ = AC.grids()
    rec = C.Recorder('PRED', 'Stage 4 predictions M1, M2, S1, E4a, E4b (%s, tau = 6)%s'
                     % (g1, ' HARNESS CHECK ONLY' if AC.HARNESS else ''))
    pf, tbs, P = PR.fields_for_slices()
    sp = PR.slice_part(g1, 6.0, pf, tbs, P)
    AC.save('PRED_slice_%s_tau6' % g1, sp)
    m1, m2, s1 = sp['M1'], sp['M2'], sp['S1']
    rec.check('M1', 'no valley: share of Q_gap nodes (|U_psi| >= 0.1) with r < -0.25',
              m1['share'] if not m1['inconclusive'] else 'INCONCLUSIVE (n %d)' % m1['n'], '<= 0.10, n >= 1000',
              m1['passed'], 'n %d; slice nodes %d, live %d, Q_gap %d' % (m1['n'], sp['n_slice'], sp['n_live'], sp['n_qgap']))
    rec.check('M2', 'the ridge flattens at seeds: median r seeds - non-seeds < -2 bootstrap SE in every qualifying R bin, >= 2 bins',
              verdict(m2), 'as stated', m2['passed'],
              '; '.join('[%g,%g] seeds %d non %d%s' % (b['lo'], b['hi'], b['n_seed'], b['n_non'],
                        (', diff %.3f se %.3f %s' % (b['diff'], b['se'], 'ok' if b['passed'] else 'no')) if b['qualifies'] else '')
                        for b in m2['bins']))
    rec.check('S1', 'mirror seeds beat stacked starts: (b - c) / sqrt(b + c)', s1['z'] if not s1['inconclusive'] else
              'INCONCLUSIVE (b + c = %d)' % (s1['b'] + s1['c']), '>= 2, b + c >= 20', s1['passed'],
              'population %d, b %d, c %d' % (s1['n'], s1['b'], s1['c']))
    sa = PR.sample_part(g1, 6.0)
    AC.save('PRED_sample_%s_tau6' % g1, sa)
    rec.check('E4a', 'Stage 2 sample, B4 TRUE, R1, R2 <= 10: states G42 labels IN for {a} or {a,b}', sa['E4a']['violations'],
              '0', sa['E4a']['passed'], 'population %d of %d B4 states' % (sa['E4a']['n'], sa['n_b4']))
    e = sa['E4b']
    rec.check('E4b', 'P(|Delta| > 2 beta | coop^LR) against p + 2 sqrt(p (1 - p) / n)',
              e['p_coop'] if not e['inconclusive'] else 'INCONCLUSIVE (n %d)' % e['n'],
              '>= bar, n >= 100', e['passed'], 'n %d, p %.4f, bar %s' % (e['n'], e['p_base'], e['bar']))
    rep = sp['report']
    rec.report('S1 on non-seeds (rho* = 0)', rep['S1_nonseeds'])
    rec.report('median r along psibar on seeds / non-seeds; Spearman(r, rho*)',
               '%s / %s; %s' % (rep['r_median_seed'], rep['r_median_nonseed'], rep['r_rho_spearman']))
    rec.report('median r along the team normal phi_1 + phi_2', rep['r_phi_median'])
    rec.report('stacked gain: share of x_P outside the 1v1 win set that G42 labels IN for {a,b}',
               '%s of %d' % (rep['stacked_gain'], rep['stacked_n_outside_win']))
    rec.report('E4b against the untrimmed G_ab', sa['report']['E4b_untrimmed'])
    rec.report('E4a on R in (10, 12]', sa['report']['E4a_far'])
    sp4 = PR.slice_part(g1, 4.0, pf, tbs, P)
    AC.save('PRED_slice_%s_tau4' % g1, sp4)
    rec.report('tau = 4: M1 %s (share %s, n %d); M2 %s; S1 %s (z %s)' % (
        verdict(sp4['M1']), sp4['M1']['share'], sp4['M1']['n'], verdict(sp4['M2']), verdict(sp4['S1']), sp4['S1']['z']), '')
    spf = PR.slice_part(g1, 6.0, pf, tbs, P, r_lo=10.0, r_hi=12.0, lo_open=True)
    AC.save('PRED_slice_%s_tau6_far' % g1, spf)
    rec.report('R in (10, 12]: M1 %s (share %s, n %d); M2 %s' % (
        verdict(spf['M1']), spf['M1']['share'], spf['M1']['n'], verdict(spf['M2'])), '')
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
