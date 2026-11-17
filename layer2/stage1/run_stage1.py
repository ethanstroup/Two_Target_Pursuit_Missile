"""
run_stage1.py -- Layer 2, Stage 1: bounds from the 3D Layer 1 field, checked.

Roadmap (Overview/Layer2/Layer2_Roadmap_2026-11-13.md) section 4, steps 1-4.  Steps 5 (bandit
rows B1-B3) and 6 (time-indexed bound) wait for the cooperative tubes and are not run here.

    1  field checks      monotone in T; V_RA1 + V_RA1 o S >= 0; reflection; sign motion 6 -> 10
    2  shares            IN / TIE / UNKNOWN per carried set on a random sample, each tau
    3  set checks        attacker swap, reflection, raw nesting, far-R_2 limit
    4  spot simulations  each row's autopilots against nine bandit laws, plus negative controls

Every tau is run with T_c = 6 (the delivered continuation).  Row T4 needs a field of horizon
tau + T_c; with the delivered stack (to 10) it is proved for tau <= 4.  `--t4-provisional` also
reads T4 at tau = 6 from the horizon-10 field, labeled provisional.

Usage:  python run_stage1.py                      defaults: tau 4 and 6, 10^5 sample, 200 starts
        python run_stage1.py --quick              small sample, 20 starts (a smoke run)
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
    for T in [t for t in (8.0, pf.horizons[-1]) if pf.has(t)]:
        m = K.sign_motion(pf, 6.0, T, delta)
        motion[T] = m
        log('   sign classes of V_RA1, 6 -> %g on Omega: %s;  safe(6) nodes %d'
            % (T, {k: v for k, v in m.items() if '->' in k and v}, m['safe_at_Ta']))
    return dict(monotone=mono, pair_identity_min=pid[T_worst], pair_identity_T=T_worst,
                reflection=refl, sign_motion=motion)


def shares(pf, x, taus, delta, t4_prov, log):
    log('== 2  shares of a %d-state sample (pairs of independent Omega states)' % len(x))
    out = {}
    for tau in taus:
        t4 = pf.horizons[-1] if (t4_prov and not pf.has(tau + TC)) else None
        lab, info = C.certify(pf, x, tau, TC, delta, t4)
        rep = info['report']
        tag = 'tau=%g' % tau
        note = ('T4 at %g, proved' % rep['horizons']['T4_safe'] if rep['available']['T4_safe'] and rep['T4_proved']
                else 'T4 PROVISIONAL at %g' % rep['horizons']['T4_safe'] if rep['available']['T4_safe']
                else 'T4 not available (needs horizon %g)' % rep['horizons']['T4_safe'])
        log('   %s, T_c = %g: rows %s; %s; off grid %.4f' % (tag, TC, sorted(info['rows']), note,
                                                         info['off_grid'].mean()))
        fr = C.fractions(lab)
        for U in C.SETS:
            log('      %-12s in %6.2f%%   tie %6.2f%%   unknown %6.2f%%'
                % (C.SET_NAMES[U], 100 * fr[U]['in'], 100 * fr[U]['tie'], 100 * fr[U]['unknown']))
        out[tag] = dict(fractions=fr, T4=note, rows=sorted(info['rows']))
    return out


def set_checks(pf, x, taus, delta, t4_prov, rng, log):
    log('== 3  set checks')
    out = {}
    for tau in taus:
        t4 = pf.horizons[-1] if (t4_prov and not pf.has(tau + TC)) else None
        lab, info = C.certify(pf, x, tau, TC, delta, t4)
        sw = K.label_mismatch(lab, C.certify(pf, K.swap(x), tau, TC, delta, t4)[0])
        rf = K.label_mismatch(lab, C.certify(pf, K.reflect(x), tau, TC, delta, t4)[0])
        nest = K.nesting(info['raw'])
        y1 = S.sample_omega(min(len(x), 50000), rng)
        lf = C.certify(pf, K.far_R2_states(y1, tau, TC, delta, rng), tau, TC, delta, t4)[0]
        far = K.label_mismatch(lf, K.far_R2_limit(pf, y1, tau, TC, delta, t4))
        log('   tau=%g  swap mismatches %d, reflection %d, far-R_2 limit %d'
            % (tau, sum(sw.values()), sum(rf.values()), sum(far.values())))
        log('           raw nesting violations (bound weakness, closed upward): %s'
            % {k: v for k, v in nest.items() if v})
        out['tau=%g' % tau] = dict(swap=sw, reflection=rf, far_R2=far, nesting_raw=nest)
    return out


def spot_checks(pf, x, taus, delta, n, t4_prov, rng, log):
    import sim2v1 as S2
    import spot as SP
    log('== 4  spot simulations (%d starts per row x 9 bandit laws)' % n)
    gr = S2.Gradients(pf)
    out = {}
    for tau in taus:
        t4 = pf.horizons[-1] if (t4_prov and not pf.has(tau + TC)) else None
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
                log('   %-44s starts %4d  runs %5d  FAILS %4d (on grid %d, left grid %d, simultaneous %d)'
                    '  left grid %4d  %s  %.0fs'
                    % (tag, r['starts'], r['runs'], r['fails'], r['fails_on_grid'], r['fails_left_grid'],
                       r['fails_simultaneous'], r['left_grid'], r['fail_outcomes'] or '', time.time() - t0))
                out[tag] = r
    return out


def main():
    ap = argparse.ArgumentParser(description='Layer 2 Stage 1: pairwise team bounds from Layer 1.')
    ap.add_argument('--grid', default='101x102')
    ap.add_argument('--T-run', type=float, default=10.0, help='horizon of the snapshot stack to load')
    ap.add_argument('--taus', type=float, nargs='+', default=[4.0, 6.0])
    ap.add_argument('--n-sample', type=int, default=100000)
    ap.add_argument('--n-starts', type=int, default=200)
    ap.add_argument('--delta', type=float, default=None, help='tolerance (default: one cell)')
    ap.add_argument('--t4-provisional', action='store_true')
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
    delta = pf.cell if a.delta is None else a.delta
    rng = np.random.default_rng(a.seed)
    log('Layer 2 Stage 1   %s   %s   taus %s, T_c %g, delta %.4f, seed %d'
        % (time.strftime('%Y-%m-%d %H:%M'), pf.tag, a.taus, TC, delta, a.seed))
    rec = dict(grid=a.grid, field=pf.tag, delta=delta, taus=a.taus, Tc=TC, seed=a.seed,
               horizons_stored=[float(pf.horizons[0]), float(pf.horizons[-1])])
    rec['field_checks'] = field_checks(pf, delta, log)
    x = S.sample_pairs(a.n_sample, rng)
    rec['shares'] = shares(pf, x, a.taus, delta, a.t4_provisional, log)
    rec['set_checks'] = set_checks(pf, x, a.taus, delta, a.t4_provisional, rng, log)
    if not a.no_sim:
        rec['spot'] = spot_checks(pf, x, a.taus, delta, a.n_starts, a.t4_provisional, rng, log)
    json.dump(rec, open(stem + '.json', 'w'), indent=1, default=float)
    log('wrote %s.json' % stem)


if __name__ == '__main__':
    sys.exit(main())
