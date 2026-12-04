"""
run_stage2.py -- Layer 2, Stage 2: measure the gap.

Criteria: Overview/Layer2/Layer2_Stage2_Criteria_2026-11-28.md (pre-registered).  Roadmap section 5.

    1  labels        Stage 1's certify on a fresh sample (10^6, seed 1127), tau = 4 and 6, all tubes
    2  gap table     shares with standard errors; the populations G_ab, G_a^V, G_a^P, G_ac, G_abc
    3  features      R_1, R_2, Delta, d_Q, U_i, m, U_{i,psi}, H_i, s_i, opposite demand, rho*, bands
    4  location      fixed histograms; band and seed shares over the c sweep; slack check
    5  sweep         delta in {0.5, 1, 2} cells
    6  checks        C1 Stage 1 reproduced; C2 Stage 1's set checks (run_stage1.set_checks, reused);
                     C3 derivative lookups; C4 mirror formation; C5 feature invariance
    7  fine grid     features of the same states on 201x204; team-side replicate (report-only)

No jax: nothing here imports sim2v1.  The hold test (criteria section 5) is hold_test.py.

Usage:  python run_stage2.py                  101x102 of record, fine pass on 201x204
        python run_stage2.py --quick          2 x 10^4 states (a smoke run)
        python run_stage2.py --grid 51x52     the smoke grid (horizon 6 only, no tubes)
        python run_stage2.py --no-fine
Output: stage2_out/stage2_<grid>.{log,json} and stage2_<grid>_sample.npz (not committed).
"""

import argparse
import json
import os
import sys
import time

import numpy as np

import _stage1  # noqa: F401
import certify as C
import fields as F
import sample as S
import run_stage1 as R1          # Tee and set_checks; jax-free at import
import checks2 as K2
import derivs as D
import features as FT
import fine as FN
import gap as GP

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stage2_out')
TC = 6.0
TAU_RECORD = 6.0
DELTA_SWEEP = (0.5, 1.0, 2.0)


def load_field(grid, T_run=None):
    """The pole snapshot stack for a grid: the longest stored run unless T_run is given."""
    for T in ([T_run] if T_run else [12, 10, 6]):
        if os.path.exists(os.path.join(F.M5_OUT, 'VRAsnap_%s_T%g_pole.npz' % (grid, T))):
            return F.load(grid, T)
    raise FileNotFoundError('no VRAsnap_%s_T*_pole.npz in %s' % (grid, F.M5_OUT))


def label(pf, tubes, x, tau, delta):
    """Stage 1's labels and the win flags T5 reads."""
    lab, info = C.certify(pf, x, tau, TC, delta, tubes=tubes)
    w1, w2 = GP.win_flags(pf, x, tau, delta)
    return lab, info, GP.populations(lab, w1, w2)


def log_shares(log, tab, tau, n):
    log('   tau=%g  (n = %d)' % (tau, n))
    for U in C.SETS:
        r = tab[U]
        log('      %-12s in %6.2f%%   out %6.2f%%   tie %6.2f%%   unknown %6.2f%% +- %.3f'
            % (C.SET_NAMES[U], 100 * r['in']['p'], 100 * r['out']['p'], 100 * r['tie']['p'],
               100 * r['unknown']['p'], 100 * r['unknown']['se']))


def log_location(log, name, loc, bands, tau):
    n = loc['n']
    if not n:
        log('      %-6s empty' % name)
        return
    s1 = bands['1']
    log('      %-6s n %7d  |Delta|<=2beta %5.1f%%  opposite demand %5.1f%%  E_1 %5.1f%%  Sigma_1 %5.2f%%'
        '  Sigma\'_1 %5.2f%%  kink in Sigma_1 %s'
        % (name, n, 100 * loc['share_absDelta_le_2beta'], 100 * loc['share_opposite_demand'],
           100 * s1['E'], 100 * s1['Sigma'], 100 * s1['Sigma_strong'],
           '%.1f%%' % (100 * s1['kink_in_Sigma']) if s1.get('kink_in_Sigma') is not None else '-'))


def tolerance_sweep(pf, tubes, x, feat, tau, cell, log):
    """Section 3 item 4: delta in {0.5, 1, 2} cells, the band scaled with delta."""
    out = {}
    for k in DELTA_SWEEP:
        d = k * cell
        lab, _, pops = label(pf, tubes, x, tau, d)
        g = pops['G_ab']
        sig = (np.abs(feat['U1'] - feat['U2']) <= d) & (feat['rho'] > 0) & g
        out['%g' % k] = dict(delta=d, unknown={U: float(np.mean(lab[U] == C.UNKNOWN)) for U in C.SETS},
                             G_ab=float(g.mean()), Sigma_1_in_G_ab=float(sig.sum() / max(g.sum(), 1)))
        log('   delta = %g cells: unknown {a,b} %.2f%%, {a} %.2f%%, {a,c} %.2f%%;  Sigma_1 in G_ab %.2f%%'
            % (k, 100 * out['%g' % k]['unknown']['ab'], 100 * out['%g' % k]['unknown']['a'],
               100 * out['%g' % k]['unknown']['ac'], 100 * out['%g' % k]['Sigma_1_in_G_ab']))
    return out


def derivative_checks(pf, P, taus, rng, log):
    """C3 (a)-(d) and C4 at each tau."""
    out = {}
    for tau in taus:
        a = K2.node_check(pf, P, tau)
        b = K2.ghost_check(pf, P, tau)
        c = K2.lattice_identity(pf, P, tau, rng)
        m = K2.mirror_check(pf, P, tau, rng)
        okA, okB = a <= 1e-6, b['V_phi1'] == 0 and b['V_phi2'] == 0 and b['V_R'] == 0
        okC = all(v <= 1e-5 for v in c.values())
        log('   tau=%g  C3a nodes %.1e %s;  C3b ghost rows %s (snapshot %.1e) %s;  C3c lattice %s %s'
            % (tau, a, 'PASS' if okA else 'FAIL', {k: '%.1e' % v for k, v in b.items() if k != 'snapshot'},
               b['snapshot'], 'PASS' if okB else 'FAIL', {k: '%.1e' % v for k, v in c.items()},
               'PASS' if okC else 'FAIL'))
        log('           C4 mirror formation: e_T %.2e;  %s;  opposite demand %.4f  %s'
            % (m['e_T'], ', '.join('%s %.1e (bar %.1e)' % (k, m['got'][k], m['bar'][k]) for k in m['got']),
               m['opposite_share'], 'PASS' if m['passed'] else 'FAIL'))
        out['tau=%g' % tau] = dict(C3a=dict(worst=a, passed=bool(okA)), C3b=dict(b, passed=bool(okB)),
                                   C3c=dict(c, passed=bool(okC)), C4=m)
    d = K2.seed_rate_check(rng)
    log('   C3d rho* closed form vs scan: max err %.2f of tol, sign mismatches %d, criterion mismatches %d  %s'
        % (d['max_err_over_tol'], d['sign_mismatch'], d['criterion_mismatch'], 'PASS' if d['passed'] else 'FAIL'))
    out['C3d'] = d
    return out


def invariance_checks(pf, P, x, taus, delta, log):
    out = {}
    for tau in taus:
        r = K2.invariance(pf, P, x[:100000], tau, delta)
        log('   tau=%g  C5 swap: m %.1e, rho %.1e, flag mismatches %d;  reflection: flag mismatches %d  %s'
            % (tau, r['swap']['m_rel'], r['swap']['rho_rel'], sum(r['swap']['flags'].values()),
               sum(r['reflection']['flags'].values()), 'PASS' if r['passed'] else 'FAIL'))
        out['tau=%g' % tau] = r
    return out


def fine_pass(pf, x, feats, pops, taus, delta, fine_grid, log):
    """Section 7: fine features on the same states, and the team-side replicate."""
    try:
        pff = load_field(fine_grid)
    except FileNotFoundError as e:
        log('   fine grid skipped: %s' % e)
        return None
    Pf = D.Partials(pff, cache_max=2)
    out = dict(field=pff.tag)
    for tau in taus:
        ff = FT.state_features(pff, Pf, x, tau, pff.cell, with_kink=False)
        ag = FN.agreement(feats[tau], ff, pops[tau]['G_ab'], tau, delta)
        out['tau=%g' % tau] = ag
        log('   tau=%g on G_ab: sign U_psi agree %.3f / %.3f;  opposite P(f|c) %.3f P(c|f) %.3f;'
            '  Sigma_1 coarse %.2f%% fine %.2f%%, P(f|c) %.3f P(c|f) %.3f'
            % (tau, ag['sign_U1psi_agree'], ag['sign_U2psi_agree'], ag['opposite']['fine_given_coarse'],
               ag['opposite']['coarse_given_fine'], 100 * ag['Sigma']['coarse'], 100 * ag['Sigma']['fine'],
               ag['Sigma']['fine_given_coarse'] or 0, ag['Sigma']['coarse_given_fine'] or 0))
    rep = FN.replicate(pf, pff, x, TAU_RECORD, TC)
    out['replicate'] = rep
    for U in ('a', 'ab', 'ac', 'abce'):
        log('   team side tau=6, %-10s fine (delta %.4f) in %.2f%% tie %.2f%%;  coarse (delta %.4f) in %.2f%% tie %.2f%%'
            % (C.SET_NAMES[U], rep['delta_fine'], 100 * rep['fine'][U]['in'], 100 * rep['fine'][U]['tie'],
               rep['delta_coarse'], 100 * rep['coarse'][U]['in'], 100 * rep['coarse'][U]['tie']))
    return out


def save_sample(path, x, labs, feats):
    """States, labels and features for hold_test.py and the Stage 4 enrichment test."""
    arrs = dict(x=x)
    for tau, lab in labs.items():
        for U in C.SETS:
            arrs['label_%s_tau%g' % (U, tau)] = lab[U]
    if TAU_RECORD in feats:
        arrs.update(FT.pack(feats[TAU_RECORD], 'tau%g' % TAU_RECORD))
    np.savez_compressed(path, **arrs)


def main():
    ap = argparse.ArgumentParser(description='Layer 2 Stage 2: measure the gap.')
    ap.add_argument('--grid', default='101x102')
    ap.add_argument('--fine-grid', default='201x204')
    ap.add_argument('--T-run', type=float, default=None)
    ap.add_argument('--taus', type=float, nargs='+', default=[4.0, 6.0])
    ap.add_argument('--n-sample', type=int, default=1000000)
    ap.add_argument('--seed', type=int, default=1127)
    ap.add_argument('--no-fine', action='store_true')
    ap.add_argument('--quick', action='store_true')
    a = ap.parse_args()
    if a.quick:
        a.n_sample = 20000
    os.makedirs(OUT, exist_ok=True)
    stem = os.path.join(OUT, 'stage2_%s%s' % (a.grid, '_quick' if a.quick else ''))
    log = R1.Tee(stem + '.log')
    t0 = time.time()
    pf = load_field(a.grid, a.T_run)
    tubes = F.load_tubes(pf)
    P = D.Partials(pf)
    delta = pf.cell
    rng = np.random.default_rng(a.seed)
    log('Layer 2 Stage 2   %s   %s   tubes %s   taus %s, T_c %g, delta %.4f, n %d, seed %d'
        % (time.strftime('%Y-%m-%d %H:%M'), pf.tag, {r: tb.tag for r, tb in tubes.items()} or 'none',
           a.taus, TC, delta, a.n_sample, a.seed))
    rec = dict(grid=a.grid, field=pf.tag, tubes={r: tb.tag for r, tb in tubes.items()}, delta=delta,
               taus=a.taus, Tc=TC, seed=a.seed, n=a.n_sample, criteria='Layer2_Stage2_Criteria_2026-11-28.md')

    x = S.sample_pairs(a.n_sample, rng)
    labs, pops, feats, shares = {}, {}, {}, {}
    log('== 1-2  labels and gap table')
    for tau in a.taus:
        lab, info, pp = label(pf, tubes, x, tau, delta)
        labs[tau], pops[tau] = lab, pp
        shares[tau] = GP.share_table(lab)
        log_shares(log, shares[tau], tau, len(x))
        log('      populations: %s' % ', '.join('%s %.2f%%' % (k, 100 * v.mean()) for k, v in pp.items() if k != 'all'))
    rec['shares'] = {'tau=%g' % t: v for t, v in shares.items()}
    rec['populations'] = {'tau=%g' % t: {k: int(v.sum()) for k, v in pp.items()} for t, pp in pops.items()}

    log('== 3-4  features and location  (U_i = V_RA1(pi_i, tau); band |U_1 - U_2| <= c delta)')
    rec['location'], rec['bands'], rec['slack'] = {}, {}, {}
    for tau in a.taus:
        feats[tau] = FT.state_features(pf, P, x, tau, delta)
        gab = pops[tau]['G_ab']
        rec['Vt_min_on_G_ab_over_delta'] = rec.get('Vt_min_on_G_ab_over_delta', {})
        rec['Vt_min_on_G_ab_over_delta']['tau=%g' % tau] = (float(feats[tau]['Vt'][gab].min() / delta)
                                                             if gab.any() else None)
        log('   tau=%g%s   min Vtilde / delta on G_ab: %s (must exceed 1)'
            % (tau, ' (of record)' if tau == TAU_RECORD else '', rec['Vt_min_on_G_ab_over_delta']['tau=%g' % tau]))
        rec['location']['tau=%g' % tau], rec['bands']['tau=%g' % tau] = {}, {}
        for name in GP.POPULATIONS:
            mask = pops[tau][name]
            loc = GP.location(feats[tau], mask)
            bnd = GP.band_shares(feats[tau], mask, tau, delta)
            rec['location']['tau=%g' % tau][name], rec['bands']['tau=%g' % tau][name] = loc, bnd
            log_location(log, name, loc, bnd, tau)
        rec['slack']['tau=%g' % tau] = sl = GP.slack_check(feats[tau], gab)
        log('      slack on G_ab: median s/|U_psi| frozen %s (%d pairs), other %s (%d pairs)'
            % (sl['median_ratio_frozen'], sl['frozen_pairs'], sl['median_ratio_other'], sl['other_pairs']))

    if TAU_RECORD in a.taus:
        log('== 5  tolerance sweep at tau = %g' % TAU_RECORD)
        rec['sweep'] = tolerance_sweep(pf, tubes, x, feats[TAU_RECORD], TAU_RECORD, pf.cell, log)

    log('== 6  checks')
    c1 = K2.stage1_regression(shares, len(x), a.grid, a.taus)
    if c1 is None:
        log('   C1 skipped: no Stage 1 record for %s' % a.grid)
    else:
        log('   C1 Stage 1 reproduced: %d shares, beyond 3 SE %d, beyond 4 SE %d, max |z| %.2f  %s%s'
            % (c1['n_compared'], c1['beyond_3'], c1['beyond_4'], c1['max_abs_z'],
               'PASS' if c1['passed'] else 'FAIL', ' (warning: one share beyond 3 SE)' if c1['warning'] else ''))
    rec['C1'] = c1
    rec['C2'] = c2 = R1.set_checks(pf, tubes, x, a.taus, delta, False, rng, log)
    bad = {t: {k: sum(c2[t][k].values()) for k in ('swap', 'reflection', 'far_R2', 'conflict')}
           for t in c2 if t.startswith('tau=')}
    c2['passed'] = not any(v for d in bad.values() for v in d.values())
    log('   C2 Stage 1 set checks on the Stage 2 sample: %s  %s' % (bad, 'PASS' if c2['passed'] else 'FAIL'))
    rec['C3_C4'] = derivative_checks(pf, P, a.taus, rng, log)
    rec['C5'] = invariance_checks(pf, P, x, a.taus, delta, log)

    if not a.no_fine:
        log('== 7  fine grid (report-only)')
        rec['fine'] = fine_pass(pf, x, feats, pops, a.taus, delta, a.fine_grid, log)

    save_sample(stem + '_sample.npz', x, labs, feats)
    json.dump(rec, open(stem + '.json', 'w'), indent=1, default=float)
    log('wrote %s.json and %s_sample.npz  (%.0f s)' % (stem, stem, time.time() - t0))


if __name__ == '__main__':
    sys.exit(main())
