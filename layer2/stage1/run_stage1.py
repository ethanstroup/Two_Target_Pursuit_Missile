"""
run_stage1.py -- Layer 2, Stage 1: pairwise bounds from the 3D Layer 1 field, checked.

Roadmap (Overview/Layer2/Layer2_Roadmap_2026-11-13.md) section 4, steps 1-5, with bandit rows B1-B3
(B2 and B3 decided 2026-11-19, Formulation v0.4 section 9 item 7).  Step 6 (time-indexed team
bound) is not run.

    1  field checks      monotone in T; V_RA1 + V_RA1 o S >= 0; reflection; sign motion from 6
    1b tube checks       V_co <= h; monotone; V_co(., 0) = h; V_co[l_1] <= V_1; the order of
                         the three tubes; share of Omega with tube(tau_1)
    2  shares            IN / OUT / TIE / UNKNOWN per carried set on a random sample, each tau
    3  set checks        attacker swap, reflection, raw nesting, far-R_2 limit, the v0.4 8.1
                         regression at tau = 2
    4  spot simulations  each team row's autopilots against nine bandit laws; each bandit row's
                         commitment against seven team laws; negative controls for both

Every tau is run with T_c = 6 (the delivered continuation).  Row T4 needs a field of horizon
tau + T_c, so the default field is the horizon-12 stack.  `--t4-provisional` reads T4 at the
stack's last horizon when tau + T_c is beyond it, labeled provisional.  The bandit row needs the
cooperative tubes VCOsnap_<ell1|vra1|negvra2>_<grid>_T<T>_pole.npz (solve_tube.py) on the same
grid; each row runs if its tube is there, and with none the run has no OUT labels and says so.

Usage:  python run_stage1.py                          defaults: 101x102, horizon 12, tau 4 and 6
        python run_stage1.py --grid 201x204           the fine field (no tubes there)
        python run_stage1.py --quick                  small sample, 20 starts (a smoke run)
Output: stage1_out/stage1_<grid>.json and .log next to this file (not committed).
"""

import argparse
import json
import os
import sys
import time

import numpy as np

import certify as C
import checks as K
import fields as F
import sample as S

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stage1_out')
TC = 6.0


class Tee:
    def __init__(self, path):
        self.f = open(path, 'w', encoding='utf-8')

    def __call__(self, *a):
        s = ' '.join(str(v) for v in a)
        print(s)
        self.f.write(s + '\n')
        self.f.flush()


def t4_override(pf, tau, t4_prov):
    return pf.horizons[-1] if (t4_prov and not pf.has(tau + TC)) else None


def field_checks(pf, delta, log):
    log('== 1  field checks  (%s, delta = %.4f = one cell)' % (pf.tag, delta))
    mono = K.monotone(pf)
    pid = K.pair_identity(pf)
    T_worst = min(pid, key=pid.get)
    refl = {T: K.reflection_field_error(pf, T) for T in (6.0, pf.horizons[-1])}
    log('   monotone in T: largest increase %.3e' % mono)
    log('   V_RA1 + V_RA1 o S >= 0: min %.3e at T = %g (%.2f delta)' % (pid[T_worst], T_worst,
                                                                    pid[T_worst] / delta))
    log('   reflection: max |V - V o Rf| = %s  (0.01 delta = %.2e)'
        % (', '.join('%.2e at T=%g' % (v, T) for T, v in refl.items()), 0.01 * delta))
    motion = {}
    for T in [t for t in (8.0, 10.0, pf.horizons[-1]) if pf.has(t) and t > 6.0]:
        if T in motion:
            continue
        m = K.sign_motion(pf, 6.0, T, delta)
        motion[T] = m
        log('   sign classes of V_RA1, 6 -> %g on Omega: %s;  safe(6) nodes %d'
            % (T, {k: v for k, v in m.items() if '->' in k and v}, m['safe_at_Ta']))
    return dict(monotone=mono, pair_identity_min=pid[T_worst], pair_identity_T=T_worst,
                reflection=refl, sign_motion=motion)


def tube_checks(pf, tubes, delta, log):
    out = {}
    om = K.omega_mask(pf)
    real = pf.R > 0
    for row, tube in tubes.items():
        log('== 1b tube checks  %s (%s)' % (row, tube.tag))
        h = tube.field(tube.horizons[0]).astype(float)[real]   # V_co(., 0) = h
        worst_h, worst_mono, prev = -np.inf, -np.inf, None
        for T in tube.horizons:
            V = tube.field(T).astype(float)[real]
            worst_h = max(worst_h, float((V - h).max()))
            if prev is not None:
                worst_mono = max(worst_mono, float((V - prev).max()))
            prev = V
        log('   V_co <= h: largest excess %.3e;  monotone in tau_1: largest increase %.3e'
            % (worst_h, worst_mono))
        rec = dict(max_V_minus_h=worst_h, max_increase=worst_mono)
        if tube.target in ('vra1', 'negvra2') and pf.has(TC):
            want = pf.field(TC).astype(float)
            want = want if tube.target == 'vra1' else -np.swapaxes(want, 1, 2)
            e = float(np.abs(h - want[real]).max())
            log('   V_co(., 0) = h = %s at T_c from %s: max |diff| %.3e'
                % ('V_RA1' if tube.target == 'vra1' else '-V_RA2', pf.tag, e))
            rec['h_match'] = e
        v1 = os.path.join(F.M5_OUT, 'VRA_%dx%d_T6_single_pole.npy' % (len(pf.R) - 3, pf.n_phi))
        if tube.target == 'ell1' and os.path.exists(v1) and tube.has(6.0):
            d = (tube.field(6.0).astype(float) - np.load(v1))[real]
            log('   V_co(., 6) <= V_1(., 6) (one minimizer vs a game): largest excess %.3e (%.3f delta), '
                'on %.4f%% of real nodes beyond 0.01 delta' % (d.max(), d.max() / delta,
                                                              100 * np.mean(d > 0.01 * delta)))
            rec['max_V_minus_V1'] = float(d.max())
        share = {}
        for T in [t for t in (0.25, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0) if tube.has(t)]:
            share[T] = float(np.mean(tube.field(T)[om] > delta))
        log('   share of Omega with tube(tau_1) TRUE: %s'
            % ', '.join('%g: %.2f%%' % (T, 100 * v) for T, v in share.items()))
        rec['tube_true_share'] = share
        out[row] = rec
    order = {}
    for small, big in (('B3', 'B2'), ('B3', 'B1')):
        if small in tubes and big in tubes:
            common = [T for T in tubes[small].horizons if tubes[big].has(T)]
            ex = max(float((tubes[small].field(T).astype(float) - tubes[big].field(T))[real].max())
                     for T in common)
            order['%s <= %s' % (small, big)] = ex
    if order:
        log('== 1b tube order (h_B3 = -V_RA2 <= V_RA1 = h_B2 and <= l_1 = h_B1, so V_co keeps the order):'
            ' largest excess %s' % ', '.join('%s %.3e (%.3f delta)' % (k, v, v / delta) for k, v in order.items()))
        out['order'] = order
    return out


def shares(pf, tubes, x, taus, delta, t4_prov, log):
    log('== 2  shares of a %d-state sample (pairs of independent Omega states)' % len(x))
    out = {}
    for tau in taus:
        t4 = t4_override(pf, tau, t4_prov)
        lab, info = C.certify(pf, x, tau, TC, delta, t4, tubes=tubes)
        rep = info['report']
        tag = 'tau=%g' % tau
        note = ('T4 at %g, proved' % rep['horizons']['T4_safe'] if rep['available']['T4_safe'] and rep['T4_proved']
                else 'T4 PROVISIONAL at %g' % rep['horizons']['T4_safe'] if rep['available']['T4_safe']
                else 'T4 not available (needs horizon %g)' % rep['horizons']['T4_safe'])
        bh = info.get('bandit_horizons', {})
        bands = ('; '.join('%s over tau_1 in %g..%g' % (r, v[0], v[-1]) for r, v in bh.items())
                 if bh else 'no bandit row (no tube on this grid)')
        log('   %s, T_c = %g: rows %s; %s; %s; off grid %.4f'
            % (tag, TC, sorted(info['rows']), note, bands, info['off_grid'].mean()))
        fr = C.fractions(lab)
        for U in C.SETS:
            log('      %-12s in %6.2f%%   out %6.2f%%   tie %6.2f%%   unknown %6.2f%%%s'
                % (C.SET_NAMES[U], 100 * fr[U]['in'], 100 * fr[U]['out'], 100 * fr[U]['tie'],
                   100 * fr[U]['unknown'],
                   '   CONFLICT %d' % int((lab[U] == C.CONFLICT).sum()) if fr[U]['conflict'] else ''))
        rec = dict(fractions=fr, T4=note, rows=sorted(info['rows']))
        for row, (w_i, w_T) in info.get('witness', {}).items():
            T1 = w_T[w_i >= 0]
            v = info['rows_out'][row]
            rec['%s_true' % row] = float(np.mean(v == 1))
            rec['%s_tie' % row] = float(np.mean(v == 0))
            rec['%s_tau1' % row.lower()] = {float(k): int(c) for k, c in zip(*np.unique(T1, return_counts=True))}
            log('      %s (excludes %s): TRUE %.2f%%, TIE %.2f%%; shortest commitment tau_1: %s'
                % (row, C.ROW_EXCLUDES[row], 100 * rec['%s_true' % row], 100 * rec['%s_tie' % row],
                   'median %.2f, 90%% below %.2f, max %.2f' % (np.median(T1), np.quantile(T1, 0.9), T1.max())
                   if T1.size else 'none'))
        if info.get('row_nesting'):
            rec['row_nesting'] = info['row_nesting']
            log('      bandit-row nesting (B3 => B2, B3 => B1 are theorems; B2 => B1 is not): %s'
                % info['row_nesting'])
        out[tag] = rec
    return out


def set_checks(pf, tubes, x, taus, delta, t4_prov, rng, log):
    log('== 3  set checks')
    out = {}
    for tau in taus:
        t4 = t4_override(pf, tau, t4_prov)
        lab, info = C.certify(pf, x, tau, TC, delta, t4, tubes=tubes)
        sw = K.label_mismatch(lab, C.certify(pf, K.swap(x), tau, TC, delta, t4, tubes=tubes)[0])
        rf = K.label_mismatch(lab, C.certify(pf, K.reflect(x), tau, TC, delta, t4, tubes=tubes)[0])
        nest = K.nesting(info['raw'])
        y1 = S.sample_omega(min(len(x), 50000), rng)
        lf = C.certify(pf, K.far_R2_states(y1, tau, TC, delta, rng), tau, TC, delta, t4, tubes=tubes)[0]
        far = K.label_mismatch(lf, K.far_R2_limit(pf, y1, tau, TC, delta, t4, tubes=tubes))
        conflict = {U: int((lab[U] == C.CONFLICT).sum()) for U in C.SETS}
        log('   tau=%g  swap mismatches %d, reflection %d, far-R_2 limit %d, IN-and-OUT conflicts %d'
            % (tau, sum(sw.values()), sum(rf.values()), sum(far.values()), sum(conflict.values())))
        log('           raw nesting violations (bound weakness, closed upward): %s'
            % {k: v for k, v in nest.items() if v})
        out['tau=%g' % tau] = dict(swap=sw, reflection=rf, far_R2=far, nesting_raw=nest,
                                   conflict=conflict)
    if pf.has(2.0) and pf.has(TC):
        rs = K.r_star(pf, delta, TC)
        g_dec = K.regression_guard(pf, delta, K.R_STAR_DECIDED, TC)
        g_rs = K.regression_guard(pf, delta, rs + 1e-9, TC)
        log('   v0.4 8.1 guard: min(V_RA1, V_RA2) at T_c on R >= %.2f is %.4f (needs > delta = %.4f);'
            ' R_*(delta) = %.3f, and above it %.4f'
            % (K.R_STAR_DECIDED, g_dec, delta, rs, g_rs))
        reg = {}
        for name, Rs in (('decided', K.R_STAR_DECIDED), ('R_*(delta)', rs)):
            y1, xr = K.regression_states(min(len(x), 50000), 2.0, Rs, rng)
            lab = C.certify(pf, xr, 2.0, TC, delta)[0]
            mm = K.regression_mismatch(lab, K.regression_limit(pf, y1, 2.0, delta, TC))
            reg[name] = dict(R_star=Rs, threshold=4.0 + Rs, mismatch=mm)
            log('   v0.4 8.1 regression at tau = 2, R_2 > %.2f (%s): %s'
                % (4.0 + Rs, name, {k: v for k, v in mm.items() if v['differ']} or 'all sets 0 mismatches'))
        out['regression_tau2'] = dict(R_star_delta=rs, guard_decided=g_dec, guard_R_star=g_rs, runs=reg)
    return out


def spot_checks(pf, tubes, x, taus, delta, n, t4_prov, rng, log):
    import sim2v1 as S2
    import spot as SP
    log('== 4  spot simulations (%d starts per row; team rows x 9 bandit laws, bandit rows x 7 team laws)' % n)
    gr = S2.Gradients(pf)
    out = {}

    def report(tag, r, t0):
        extra = ''
        if r['row'].startswith('B') and r.get('loss_by_tau1') is not None:
            extra = '  loss by tau_1 %.0f%%, median tau_1 %.2f' % (100 * r['loss_by_tau1'], r['tau1_median'])
        log('   %-44s starts %4d  runs %5d  FAILS %4d (on grid %d, left grid %d, simultaneous %d)'
            '  left grid %4d  %s%s  %.0fs'
            % (tag, r['starts'], r['runs'], r['fails'], r['fails_on_grid'], r['fails_left_grid'],
               r['fails_simultaneous'], r['left_grid'], r['fail_outcomes'] or '', extra, time.time() - t0))
        out[tag] = r

    for tau in taus:
        t4 = t4_override(pf, tau, t4_prov)
        for row in SP.ROW_SETS:
            if row == 'T4' and not (pf.has(tau + TC) or t4 is not None):
                continue
            for control in (None, 'heuristic', 'outside'):
                if control == 'outside' and row not in ('T1', 'T3k', 'T5'):
                    continue
                t0 = time.time()
                r = SP.run_row(gr, x, tau, TC, delta, row, n, rng, t4, control=control)
                tag = 'tau=%g %s%s' % (tau, row, '' if control is None else ' [control: %s]' % control)
                if row == 'T4' and t4 is not None:
                    tag += ' (T4 provisional)'
                report(tag, r, t0)
        for row in C.BANDIT_ROWS:
            if row not in tubes:
                continue
            controls = (None, 'wrong', 'no tube') + (('wrong continuation',) if row != 'B1' else ())
            for control in controls:
                t0 = time.time()
                r = SP.run_bandit(gr, tubes, row, x, tau, TC, delta, n, rng, control=control)
                report('tau=%g %s%s' % (tau, row, '' if control is None else ' [control: %s]' % control), r, t0)
    return out


def main():
    ap = argparse.ArgumentParser(description='Layer 2 Stage 1: pairwise bounds from Layer 1.')
    ap.add_argument('--grid', default='101x102')
    ap.add_argument('--T-run', type=float, default=12.0, help='horizon of the snapshot stack to load')
    ap.add_argument('--taus', type=float, nargs='+', default=[4.0, 6.0])
    ap.add_argument('--n-sample', type=int, default=100000)
    ap.add_argument('--n-starts', type=int, default=200)
    ap.add_argument('--delta', type=float, default=None, help='tolerance (default: one cell)')
    ap.add_argument('--t4-provisional', action='store_true')
    ap.add_argument('--no-tube', action='store_true', help='skip the bandit rows even if tubes exist')
    ap.add_argument('--no-sim', action='store_true')
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--seed', type=int, default=1117)
    a = ap.parse_args()
    if a.quick:
        a.n_sample, a.n_starts = 20000, 20
    os.makedirs(OUT, exist_ok=True)
    stem = os.path.join(OUT, 'stage1_%s%s' % (a.grid, '_quick' if a.quick else ''))
    log = Tee(stem + '.log')
    pf = F.load(a.grid, a.T_run)
    tubes = {} if a.no_tube else F.load_tubes(pf)
    delta = pf.cell if a.delta is None else a.delta
    rng = np.random.default_rng(a.seed)
    tube_tags = {r: tb.tag for r, tb in tubes.items()}
    log('Layer 2 Stage 1   %s   %s   tubes %s   taus %s, T_c %g, delta %.4f, seed %d'
        % (time.strftime('%Y-%m-%d %H:%M'), pf.tag, tube_tags or 'none', a.taus, TC, delta, a.seed))
    missing = [r for r in C.BANDIT_ROWS if r not in tubes]
    if missing and not a.no_tube:
        log('   no tube for %s on this grid: those rows are not run (solve them with solve_tube.py)' % missing)
    rec = dict(grid=a.grid, field=pf.tag, tubes=tube_tags, delta=delta,
               taus=a.taus, Tc=TC, seed=a.seed,
               horizons_stored=[float(pf.horizons[0]), float(pf.horizons[-1])])
    rec['field_checks'] = field_checks(pf, delta, log)
    if tubes:
        rec['tube_checks'] = tube_checks(pf, tubes, delta, log)
    x = S.sample_pairs(a.n_sample, rng)
    rec['shares'] = shares(pf, tubes, x, a.taus, delta, a.t4_provisional, log)
    rec['set_checks'] = set_checks(pf, tubes, x, a.taus, delta, a.t4_provisional, rng, log)
    if not a.no_sim:
        rec['spot'] = spot_checks(pf, tubes, x, a.taus, delta, a.n_starts, a.t4_provisional, rng, log)
    json.dump(rec, open(stem + '.json', 'w'), indent=1, default=float)
    log('wrote %s.json' % stem)


if __name__ == '__main__':
    sys.exit(main())
