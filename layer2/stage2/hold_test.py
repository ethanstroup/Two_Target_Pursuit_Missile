"""
hold_test.py -- Layer 2, Stage 2: the hold test (criteria section 5, pre-registered bars H1-H3).

Proposition 5 (BanditBounds 3.5): off the seed set one turn rate holds both margins, and at a seed
the bandit must give up margin at rate rho*.  So a bandit that holds the binding margin should lose
Vtilde = min_i V_RA1(pi_i(x(t)), tau - t) only inside the seed band.

    bandit     'hold'  = Stage 1's "avoid the greater threat" (sim2v1.bandit_greedy('avoid', tau))
               controls: Stage 1's zero and random bandit laws
    starts     1000 states of G_ab at tau = 6 from the Stage 2 sample (rng seed 1128)
    team       Stage 1's seven team laws (spot.B1_TEAM_LAWS, A_1 as "i"), horizon tau
    tracking   while both attackers live, each step's net change of Vtilde is credited to the class
               of the state at the step's start: Sigma_1, E_1 minus Sigma_1, or off E_1
    killing    outcome a, b or d at the 2v1 first touch (no single loss seen before)
    H1         at least 50 killing runs under 'hold' (else inconclusive)
    H2         f_Sigma = D_Sigma / D >= 0.5 in at least 80 % of them
    H3         each control with >= 50 killing runs: median f_Sigma <= half the hold law's

U_i is linear in horizon between stored snapshots; partials, H_i and rho* read the snapshot nearest
the remaining horizon.  Lookups clamp R to the grid, as the simulator's value laws do, so a run past
R = 12 reads the edge row; those runs are counted separately (killing_left_grid).  The strong seed band uses the remaining horizon: rho* (tau - t) > delta.

Imports jax through sim2v1 (pole stepper).  On Windows an Application Control policy can block
jaxlib's DLLs.  Usage:  python hold_test.py [--grid 101x102] [--n-starts 1000] [--quick]
Output: stage2_out/hold_<grid>.{log,json} (not committed).  Needs stage2_<grid>_sample.npz.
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
import run_stage1 as R1
import sim2v1 as S2
import spot as SP
import derivs as D
import seed as SD
import run_stage2 as R2

TAU = 6.0
TC = 6.0
VARIANTS = {'c1': (1.0, False), 'c1_strong': (1.0, True), 'c0.5': (0.5, False), 'c2': (2.0, False)}
SIGMA, EBAND, OFF = 0, 1, 2
CLASS_NAMES = ('Sigma', 'E_not_Sigma', 'off_E')


class Tracker:
    """Records Vtilde and the class of the state at every step of the 2v1 phase; wraps a bandit law."""

    def __init__(self, pf, P, n, tau, delta):
        self.pf, self.P, self.tau, self.delta = pf, P, tau, delta
        self.H = np.asarray(pf.horizons, float)
        self.V0 = np.full(n, np.nan)
        self.Vprev = np.full(n, np.nan)
        self.started = np.zeros(n, bool)
        self.single = np.zeros(n, bool)
        self.cls = {v: np.full(n, -1, np.int8) for v in VARIANTS}
        self.D = {v: np.zeros((n, 3)) for v in VARIANTS}

    def look(self, A, y):
        """Multilinear lookup with R clamped to the grid, as the simulator's value laws read it."""
        return F.SIM.interp(self.pf.geom, A, y)

    def value(self, y, r):
        """V_RA1(y, r), linear in horizon between the bracketing snapshots."""
        r = float(np.clip(r, self.H[0], self.H[-1]))
        k = int(np.clip(np.searchsorted(self.H, r, side='right') - 1, 0, len(self.H) - 2))
        w = (r - self.H[k]) / (self.H[k + 1] - self.H[k])
        return (1 - w) * self.look(self.pf.field(self.H[k]), y) + w * self.look(self.pf.field(self.H[k + 1]), y)

    def nearest(self, r):
        return float(self.H[int(np.argmin(np.abs(self.H - r)))])

    def classes(self, y1, y2, U1, U2, r):
        """Class code per variant: Sigma_c, E_c minus Sigma_c, off E_c."""
        Tn = self.nearest(r)
        terms = []
        A = self.P.arrays(Tn)
        for y in (y1, y2):
            U_R, U_phi, U_psi = (self.look(a, y) for a in A)
            s = SD.slack(SD.pair_hamiltonian(y, U_R, U_phi, U_psi))
            terms.append((U_psi, s))
        rho = SD.seed_rate(terms[0][0], terms[1][0], terms[0][1], terms[1][1])
        m = np.abs(U1 - U2) / self.delta
        out = {}
        for v, (c, strong) in VARIANTS.items():
            E = m <= c
            seed_ok = rho * max(r, 0.0) > self.delta if strong else rho > 0
            out[v] = np.where(E & seed_ok, SIGMA, np.where(E, EBAND, OFF)).astype(np.int8)
        return out

    def wrap(self, law):
        def b(gr, y1, y2, a1, a2, t, ids):
            both = a1 & a2
            self.single[ids[~both]] = True
            if both.any():
                g = ids[both]
                r = self.tau - t
                ya, yb = y1[both], y2[both]
                U1, U2 = self.value(ya, r), self.value(yb, r)
                Vt = np.minimum(U1, U2)
                codes = self.classes(ya, yb, U1, U2, r)
                prev = self.Vprev[g]
                have = self.started[g]
                drop = prev - Vt
                for v in VARIANTS:
                    cp = self.cls[v][g]
                    for k in (SIGMA, EBAND, OFF):
                        sel = have & (cp == k)
                        self.D[v][g[sel], k] += drop[sel]
                    self.cls[v][g] = codes[v]
                self.V0[g[~have]] = Vt[~have]
                self.started[g] = True
                self.Vprev[g] = Vt
            return law(gr, y1, y2, a1, a2, t, ids)
        return b


def load_starts(grid, n, seed, quick=False):
    """n states of G_ab at tau = 6 from the Stage 2 sample file (run_stage2.py's, or its --quick one)."""
    path = os.path.join(R2.OUT, 'stage2_%s%s_sample.npz' % (grid, '_quick' if quick else ''))
    z = np.load(path)
    x, lab = z['x'], z['label_ab_tau%g' % TAU]
    idx = np.nonzero(lab == C.UNKNOWN)[0]
    rng = np.random.default_rng(seed)
    pick = np.sort(rng.choice(idx.size, min(n, idx.size), replace=False))
    return x[idx[pick]], idx[pick], path


def team_roles(n_starts):
    """Each start against the seven team laws, A_1 as "i"."""
    k = len(SP.B1_TEAM_LAWS)
    law = np.tile(np.arange(k), n_starts)
    role = np.empty((n_starts * k, 2), int)
    role[:, 0] = np.array([SP.B1_TEAM_LAWS[q][1] for q in law], int)
    role[:, 1] = np.array([SP.B1_TEAM_LAWS[q][2] for q in law], int)
    return role, np.full((n_starts * k, 2), TAU), law


def bandit_laws(n):
    return {'hold': S2.bandit_greedy('avoid', TAU), 'zero': S2.bandit_zero(),
            'random': S2.bandit_random(n, TAU + 12, seed=4242)}


def summarize(tr, res, law_id):
    """Killing runs and their drop shares, per variant."""
    oc = res['outcome']
    kill = np.isin(oc, ['a', 'b', 'd']) & ~tr.single
    Dtot = tr.V0 - tr.Vprev
    good = kill & (Dtot > 0)
    out = dict(runs=int(len(oc)), killing=int(kill.sum()), anomalous=int((kill & ~(Dtot > 0)).sum()),
               left_grid=int(res['left_grid'].sum()), killing_left_grid=int((kill & res['left_grid']).sum()),
               outcomes={L: int((oc == L).sum()) for L in 'abcdef'},
               killing_by_team_law={SP.B1_TEAM_LAWS[q][0]: int((kill & (law_id == q)).sum())
                                    for q in range(len(SP.B1_TEAM_LAWS))})
    for v in VARIANTS:
        Dv = tr.D[v][good]
        f = Dv / Dtot[good][:, None]
        rec = {}
        if f.size:
            for k, name in enumerate(CLASS_NAMES):
                rec[name] = dict(median=float(np.median(f[:, k])), q10=float(np.quantile(f[:, k], 0.1)),
                                 q90=float(np.quantile(f[:, k], 0.9)))
            rec['share_f_Sigma_ge_half'] = float(np.mean(f[:, SIGMA] >= 0.5))
            rec['sum_check'] = float(np.max(np.abs(Dv.sum(1) - Dtot[good])))
        out[v] = rec
    return out


def bars(res, n_min=50):
    """H1-H3 on the record variant c1."""
    h = res['hold']
    H1 = h['killing'] >= n_min
    out = dict(H1=dict(killing=h['killing'], passed=bool(H1)))
    if not H1 or not h['c1']:
        out['verdict'] = 'INCONCLUSIVE'
        return out
    share = h['c1']['share_f_Sigma_ge_half']
    out['H2'] = dict(share_f_Sigma_ge_half=share, passed=bool(share >= 0.8))
    med_hold = h['c1']['Sigma']['median']
    H3 = {}
    for name in ('zero', 'random'):
        r = res[name]
        if r['killing'] < n_min:
            H3[name] = dict(killing=r['killing'], scored=False)
        else:
            med = r['c1']['Sigma']['median']
            H3[name] = dict(killing=r['killing'], median=med, bar=0.5 * med_hold, scored=True,
                            passed=bool(med <= 0.5 * med_hold))
    out['H3'] = H3
    scored = [v['passed'] for v in H3.values() if v['scored']]
    out['verdict'] = 'PASS' if out['H2']['passed'] and all(scored) else 'FAIL'
    return out


def main():
    ap = argparse.ArgumentParser(description='Layer 2 Stage 2: hold test.')
    ap.add_argument('--grid', default='101x102')
    ap.add_argument('--T-run', type=float, default=None)
    ap.add_argument('--n-starts', type=int, default=1000)
    ap.add_argument('--seed', type=int, default=1128)
    ap.add_argument('--dt', type=float, default=2e-3)
    ap.add_argument('--quick', action='store_true', help='100 starts from the --quick Stage 2 sample')
    a = ap.parse_args()
    if a.quick:
        a.n_starts = min(a.n_starts, 100)
    os.makedirs(R2.OUT, exist_ok=True)
    stem = os.path.join(R2.OUT, 'hold_%s%s' % (a.grid, '_quick' if a.quick else ''))
    log = R1.Tee(stem + '.log')
    pf = R2.load_field(a.grid, a.T_run)
    delta = pf.cell
    x0, idx, path = load_starts(a.grid, a.n_starts, a.seed, a.quick)
    log('Layer 2 Stage 2 hold test   %s   %s   delta %.4f   %d starts from %s (seed %d), tau %g, T_c %g'
        % (time.strftime('%Y-%m-%d %H:%M'), pf.tag, delta, len(x0), os.path.basename(path), a.seed, TAU, TC))
    role, hor, law_id = team_roles(len(x0))
    X = np.repeat(x0, len(SP.B1_TEAM_LAWS), axis=0)
    gr = S2.Gradients(pf)
    P = D.Partials(pf)
    res = {}
    for name, law in bandit_laws(len(X)).items():
        t0 = time.time()
        tr = Tracker(pf, P, len(X), TAU, delta)
        out = S2.rollout(gr, X, role, hor, tr.wrap(law), TAU, TC, a.dt)
        res[name] = summarize(tr, out, law_id)
        r = res[name]
        c1 = r['c1']
        log('   %-7s runs %5d  killing %4d (anomalous %d, left grid %d)  %s  %.0fs'
            % (name, r['runs'], r['killing'], r['anomalous'], r['killing_left_grid'],
               ('f_Sigma median %.3f, share >= 0.5: %.3f;  E-not-Sigma median %.3f;  off-E median %.3f'
                % (c1['Sigma']['median'], c1['share_f_Sigma_ge_half'], c1['E_not_Sigma']['median'],
                   c1['off_E']['median'])) if c1 else 'no killing runs', time.time() - t0))
        log('           killing by team law: %s;  outcomes %s' % (r['killing_by_team_law'], r['outcomes']))
        for v in ('c1_strong', 'c0.5', 'c2'):
            if r[v]:
                log('           %-9s f_Sigma median %.3f, share >= 0.5: %.3f'
                    % (v, r[v]['Sigma']['median'], r[v]['share_f_Sigma_ge_half']))
    b = bars(res)
    log('== bars (c = 1): H1 killing %d %s' % (b['H1']['killing'], 'PASS' if b['H1']['passed'] else 'INCONCLUSIVE'))
    if 'H2' in b:
        log('   H2 share with f_Sigma >= 0.5: %.3f (bar 0.8) %s' % (b['H2']['share_f_Sigma_ge_half'],
                                                                 'PASS' if b['H2']['passed'] else 'FAIL'))
        for name, v in b['H3'].items():
            log('   H3 %-6s %s' % (name, ('median %.3f (bar %.3f) %s' % (v['median'], v['bar'],
                                                                      'PASS' if v['passed'] else 'FAIL'))
                                   if v['scored'] else 'killing %d < 50: not scored' % v['killing']))
    log('   verdict: %s' % b['verdict'])
    json.dump(dict(grid=a.grid, field=pf.tag, delta=delta, tau=TAU, Tc=TC, seed=a.seed, n_starts=len(x0),
                   start_index=idx.tolist(), results=res, bars=b), open(stem + '.json', 'w'), indent=1, default=float)
    log('wrote %s.json' % stem)


if __name__ == '__main__':
    sys.exit(main())
