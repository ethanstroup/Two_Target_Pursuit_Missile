"""
test_e123.py -- Layer 2, Stage 4, tests E1-E3 (Stage 2 criteria section 6, copied into
tests/CRITERIA.md Part 6): cooperation states in Stage 2's {a,b} gap, labeled by G42 at tau = 6
through lookup6d.  G30 and the variants are reported.
"""

import sys

import _common as C                                       # sets the import paths
import accept6d as AC


def describe(r):
    return ('gap %d, cooperation %d; P(Sigma_1 | coop) %s, P(Sigma_1 | gap) %.4f; bins %s'
            % (r['n_gap'], r['n_coop'], r['p_sigma1_coop'], r['p_sigma1_gap'],
               ', '.join('[%g,%g) %d/%d' % (b['lo'], b['hi'], b['coop'], b['n']) for b in r['bins'])))


def main():
    g1, g2 = AC.grids()
    rec = C.Recorder('E123', "Stage 2's enrichment test on %s (tau = 6)%s" % (g1, ' HARNESS CHECK ONLY' if AC.HARNESS else ''))
    r = AC.enrichment(g1)
    AC.save('E123_%s' % g1, r)
    e1 = r['n_coop'] >= 100
    rec.check('E1', 'cooperation states (gap states G42 labels IN for {a,b})', r['n_coop'], '>= 100 (else inconclusive)',
              e1, describe(r) + ('' if e1 else '; INCONCLUSIVE: E2 and E3 not scored'))
    if e1:
        e2 = r['p_sigma1_coop'] >= 2 * r['p_sigma1_gap']
        rec.check('E2', 'P(Sigma_1 | coop) / P(Sigma_1 | gap)', float(C.ratio(r['p_sigma1_coop'], r['p_sigma1_gap'])),
                  '>= 2', e2, '%.4f against %.4f' % (r['p_sigma1_coop'], r['p_sigma1_gap']))
        b = r['bins']
        first_twice = (b[0]['share'] is not None and b[3]['share'] is not None and b[0]['share'] >= 2 * b[3]['share'])
        mono, zs = AC.e3_monotone(b)
        rec.check('E3', 'share in [0,1) >= 2 x share in [4,inf), and no rise > 2 combined binomial SE',
                  'ok' if (first_twice and mono) else 'fails', 'as stated', first_twice and mono,
                  'shares %s; rises in SE %s' % (', '.join('%s' % (None if x['share'] is None else round(x['share'], 4)) for x in b),
                                                ', '.join('%s' % (None if z is None else round(z, 2)) for z in zs)))
    rec.report("Sigma'_1 (rho* tau > 0.1194): share among cooperation states / among gap states",
               '%s / %.4f' % (r['sigma1_strong_coop'], r['sigma1_strong_gap']))
    rec.report('rho* of cooperation states, 10/50/90 %', r['rho_coop_quantiles'])
    for c, v in r['variants'].items():
        rec.report('%s: P(E_c & rho* > 0 | coop) / P(... | gap)' % c, '%s / %.4f' % (v['p_coop'], v['p_gap']))
    rec.report('G_a^V: states, labeled IN for {a} by %s' % g1, '%d, %d' % (r['ga_v']['n'], r['ga_v']['in_6d']))
    r2 = AC.enrichment(g2)
    AC.save('E123_%s' % g2, r2)
    rec.report('%s (report-only)' % g2, describe(r2))
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
