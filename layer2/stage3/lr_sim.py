"""
lr_sim.py -- Layer 2, Stage 3: checks C-L3 and C-L4 (criteria section 6), the long-range escapes in
simulation.

    C-L3  500 B4 starts from Stage 2's sample (seed 1130) x Stage 1's seven team laws (spot.B1_TEAM_LAWS,
          A_1 as "i", horizon 12).  The bandit flies LR2's open-loop law: turn sign(theta*) for
          |theta*|, then straight.  Along each run, while an attacker lives,
              h_i(t) = -R_i(t) cos(psi_i(t) + Theta(t)),   Theta(t) = theta* - (turn so far),
          the separation from the bandit along the fixed direction d.
          Pass: no run ends in a, b or d, and min_t min_i h_i >= M_B(x, theta*) - 1e-3 on every run.
    C-L4  (a) 500 starts with both attackers LR1-certified, both on LR1's open-loop law, x the nine laws
          of sim2v1.bandit_suite (horizon 12): every outcome is c.
          (b) 500 starts with exactly one attacker certified, on the escape law, the other on the
          pursuit heuristic, x the same nine laws: the certified attacker is alive at the end of
          every run.  It counts as possibly killed if the run ends in d or f, if it was seen dead
          while the run went on, or if its range ever came within R_bar_0 + 2 dt (a shot needs
          R <= R_bar_0, and R moves at most 2 dt per step).
    Controls (report-only): C-L3's starts with the bandit on 'pursue nearest'; C-L4(a)'s starts with
          both attackers straight.  They should show that the harness sees a kill.

tau = 20, T_c = 6, dt = 2e-3.  The open-loop laws turn by exactly the planned angle on the step grid
(longrange.turn_rate).  Runs past R = 12 count: the lemmas hold against every control, including
value laws reading the clamped edge row; they are reported.  Report-only: min_t (R_i - M_1) for LR1's
escapers, which checks the escape law's sign convention as h does for B4.

The attacker escape law is added to sim2v1.attacker_sigma for this process only (role ATT_ESC, the
horizon column carrying the signed turn duration s_0 alpha_0); Stage 1's code is not changed.

Imports jax through sim2v1 (pole stepper); set LAYER1_POLE=1 as for Stage 1's spot runs.
Usage:  python lr_sim.py [--quick]      Output: stage3_out/lr_sim_<grid>.{log,json} (not committed).
"""

import argparse
import json
import os
import sys
import time

import numpy as np

import _paths  # noqa: F401
import fields as F
import flags as G
import run_stage1 as R1
import sim2v1 as S2
import spot as SP
import run_stage2 as R2
import longrange as LR
import run_stage3 as R3

TAU, TC, T_LAW, DT = 20.0, 6.0, 12.0, 2e-3
ATT_ESC = 9
H_TOL = 1e-3


# ---------------------------------------------------------------------------
# The open-loop laws
# ---------------------------------------------------------------------------

def install_escape_law(dt):
    """sim2v1.attacker_sigma with one more role, ATT_ESC: LR1's open-loop turn, then straight."""
    base = S2.attacker_sigma

    def attacker_sigma(gr, y, t, role, horizon, ids=None, k=0):
        esc = role == ATT_ESC
        out = base(gr, y, t, np.where(esc, S2.ATT_ZERO, role), horizon, ids, k)
        if esc.any():
            out[esc] = LR.turn_rate(horizon[esc], t, dt)
        return out
    S2.attacker_sigma = attacker_sigma


class Watch:
    """Wraps a bandit law; records, per run, what the checks need while each attacker lives."""

    def __init__(self, n, theta=None, dt=DT):
        self.min_R = np.full((n, 2), np.inf)
        self.min_h = np.full(n, np.inf)
        self.seen_dead = np.zeros((n, 2), bool)
        self.theta, self.dt = theta, dt

    def see(self, y1, y2, a1, a2, t, ids):
        for k, (y, a) in enumerate(((y1, a1), (y2, a2))):
            self.min_R[ids[a], k] = np.minimum(self.min_R[ids[a], k], y[a, 0])
            self.seen_dead[ids[~a], k] = True
        if self.theta is not None:
            th = self.theta[ids]
            Theta = th - np.sign(th) * np.minimum(t, np.abs(th))
            h = np.full(len(ids), np.inf)
            for y, a in ((y1, a1), (y2, a2)):
                hk = -y[:, 0] * np.cos(y[:, 2] + Theta)
                h = np.where(a, np.minimum(h, hk), h)
            self.min_h[ids] = np.minimum(self.min_h[ids], h)

    def wrap(self, law):
        def b(gr, y1, y2, a1, a2, t, ids):
            self.see(y1, y2, a1, a2, t, ids)
            return law(gr, y1, y2, a1, a2, t, ids)
        return b


def bandit_escape(theta, dt):
    """LR2's open-loop law per run: turn sign(theta*) for |theta*|, then straight."""
    def b(gr, y1, y2, a1, a2, t, ids):
        return LR.turn_rate(theta[ids], t, dt)
    return b


def suite(n):
    """sim2v1.bandit_suite at horizon 12, with the random law's table long enough for tau + T_c."""
    laws = S2.bandit_suite(T_LAW, n)
    laws['random'] = S2.bandit_random(n, TAU + TC + 1.0, seed=4242)
    return laws


# ---------------------------------------------------------------------------
# Starts
# ---------------------------------------------------------------------------

def pick(idx, n, rng):
    return np.sort(rng.choice(idx, min(n, idx.size), replace=False)) if idx.size else idx


def escape_columns(x, delta):
    """Per attacker: LR1 certified?, its margin M_1 and signed turn duration s_0 alpha_0."""
    out = []
    for c in (0, 3):
        s0, a0 = LR.lr1_turn(x[:, c + 1])
        M = LR.lr1_margin(x[:, c], x[:, c + 1])
        out.append((M > LR.kappa(delta), M, s0 * a0))
    return out


# ---------------------------------------------------------------------------
# C-L3 and C-L4
# ---------------------------------------------------------------------------

def team_roles(n_starts):
    """Each start against the seven team laws (A_1 as "i"), value laws at horizon 12."""
    k = len(SP.B1_TEAM_LAWS)
    law = np.tile(np.arange(k), n_starts)
    role = np.empty((n_starts * k, 2), int)
    role[:, 0] = [SP.B1_TEAM_LAWS[q][1] for q in law]
    role[:, 1] = [SP.B1_TEAM_LAWS[q][2] for q in law]
    return role, np.full((n_starts * k, 2), T_LAW), law


def check_l3(gr, x0, theta, M, control=False):
    """C-L3 (or its control: the bandit on 'pursue nearest')."""
    k = len(SP.B1_TEAM_LAWS)
    X = np.repeat(x0, k, axis=0)
    th = np.repeat(theta, k)
    Mx = np.repeat(M, k)
    role, hor, law = team_roles(len(x0))
    w = Watch(len(X), theta=th)
    bandit = S2.bandit_nearest() if control else bandit_escape(th, DT)
    res = S2.rollout(gr, X, role, hor, w.wrap(bandit), TAU, TC, DT)
    oc = res['outcome']
    killed = np.isin(oc, ['a', 'b', 'd'])
    h_bad = w.min_h < Mx - H_TOL
    out = dict(runs=int(len(oc)), outcomes={L: int((oc == L).sum()) for L in 'abcdef'},
               bandit_killed=int(killed.sum()), left_grid=int(res['left_grid'].sum()),
               bandit_killed_by_team_law={SP.B1_TEAM_LAWS[q][0]: int((killed & (law == q)).sum()) for q in range(k)})
    if not control:
        out.update(h_below_bound=int(h_bad.sum()), min_h_minus_bound=float((w.min_h - Mx).min()),
                   passed=bool(not killed.any() and not h_bad.any()))
    return out


def run_vs_suite(gr, X, role, hor):
    """X against each of the nine suite laws; returns rollout result, the watch and the law index."""
    laws = suite(len(X) * 9)
    names = list(laws)
    Xr = np.repeat(X, len(names), axis=0)
    rr, hr = np.repeat(role, len(names), axis=0), np.repeat(hor, len(names), axis=0)
    lid = np.tile(np.arange(len(names)), len(X))
    w = Watch(len(Xr))
    res = S2.rollout(gr, Xr, rr, hr, w.wrap(S2.composite([laws[m] for m in names], lid)), TAU, TC, DT)
    return res, w, lid, names, Xr


def check_l4a(gr, x0, cols, control=False):
    """C-L4(a): both attackers escape (or, as the control, both fly straight)."""
    role = np.full((len(x0), 2), S2.ATT_ZERO if control else ATT_ESC)
    hor = np.stack([cols[0][2], cols[1][2]], 1)
    res, w, lid, names, Xr = run_vs_suite(gr, x0, role, hor)
    oc = res['outcome']
    out = dict(runs=int(len(oc)), outcomes={L: int((oc == L).sum()) for L in 'abcdef'},
               not_c=int((oc != 'c').sum()), left_grid=int(res['left_grid'].sum()),
               not_c_by_law={m: int(((oc != 'c') & (lid == j)).sum()) for j, m in enumerate(names)})
    if not control:
        M = np.repeat(np.stack([cols[0][1], cols[1][1]], 1), len(names), axis=0)
        out.update(min_R_minus_M1=float((w.min_R - M).min()), passed=bool((oc == 'c').all()))
    return out


def check_l4b(gr, x0, cols, delta):
    """C-L4(b): exactly one attacker certified; it escapes, the other pursues."""
    c1 = cols[0][0]
    i_cert = np.where(c1, 0, 1)
    role = np.full((len(x0), 2), S2.ATT_HEUR)
    hor = np.zeros((len(x0), 2))
    r = np.arange(len(x0))
    role[r, i_cert] = ATT_ESC
    hor[r, i_cert] = np.where(i_cert == 0, cols[0][2], cols[1][2])
    res, w, lid, names, Xr = run_vs_suite(gr, x0, role, hor)
    oc = res['outcome']
    ic = np.repeat(i_cert, len(names))
    rr = np.arange(len(oc))
    near = w.min_R[rr, ic] <= F.RBAR0 + 2 * DT
    dead = np.isin(oc, ['d', 'f']) | w.seen_dead[rr, ic] | near
    M = np.repeat(np.where(i_cert == 0, cols[0][1], cols[1][1]), len(names))
    return dict(runs=int(len(oc)), outcomes={L: int((oc == L).sum()) for L in 'abcdef'},
                certified_possibly_killed=int(dead.sum()), left_grid=int(res['left_grid'].sum()),
                min_R_minus_M1=float((w.min_R[rr, ic] - M).min()), passed=bool(not dead.any()))


def main():
    ap = argparse.ArgumentParser(description='Layer 2 Stage 3: C-L3 and C-L4 in simulation.')
    ap.add_argument('--grid', default='101x102')
    ap.add_argument('--T-run', type=float, default=12)
    ap.add_argument('--n-starts', type=int, default=500)
    ap.add_argument('--seed', type=int, default=1130)
    ap.add_argument('--quick', action='store_true', help='50 starts per check')
    a = ap.parse_args()
    if a.quick:
        a.n_starts = min(a.n_starts, 50)
    os.makedirs(R3.OUT, exist_ok=True)
    stem = os.path.join(R3.OUT, 'lr_sim_%s%s' % (a.grid, '_quick' if a.quick else ''))
    log = R1.Tee(stem + '.log')
    install_escape_law(DT)
    pf = R2.load_field(a.grid, a.T_run)
    gr = S2.Gradients(pf)
    delta = pf.cell
    x, _, _, path = R3.load_sample(a.grid)
    log('Layer 2 Stage 3 long-range simulations   %s   %s   delta %.4f, kappa %.4f   %s   tau %g, T_c %g, dt %g'
        % (time.strftime('%Y-%m-%d %H:%M'), pf.tag, delta, LR.kappa(delta), os.path.basename(path), TAU, TC, DT))
    rec = dict(grid=a.grid, field=pf.tag, delta=delta, kappa=LR.kappa(delta), tau=TAU, Tc=TC, dt=DT,
               seed=a.seed, n_starts=a.n_starts)

    b4, M_B, theta = LR.b4_row(x, delta)
    rng = np.random.default_rng(a.seed)
    s3 = pick(np.nonzero(b4 == G.TRUE)[0], a.n_starts, rng)
    cols = escape_columns(x, delta)
    both = np.nonzero(cols[0][0] & cols[1][0])[0]
    one = np.nonzero(cols[0][0] ^ cols[1][0])[0]
    rng = np.random.default_rng(a.seed)
    s4a = pick(both, a.n_starts, rng)
    rng = np.random.default_rng(a.seed)
    s4b = pick(one, a.n_starts, rng)
    rec['starts'] = dict(B4=int(len(s3)), both_certified=int(len(s4a)), one_certified=int(len(s4b)))

    for name, fn in (('C-L3', lambda: check_l3(gr, x[s3], theta[s3], M_B[s3])),
                     ('C-L3 control', lambda: check_l3(gr, x[s3], theta[s3], M_B[s3], control=True)),
                     ('C-L4a', lambda: check_l4a(gr, x[s4a], [tuple(c[s4a] for c in col) for col in cols])),
                     ('C-L4a control', lambda: check_l4a(gr, x[s4a], [tuple(c[s4a] for c in col) for col in cols],
                                                          control=True)),
                     ('C-L4b', lambda: check_l4b(gr, x[s4b], [tuple(c[s4b] for c in col) for col in cols], delta))):
        t0 = time.time()
        r = fn()
        rec[name] = r
        verdict = ('PASS' if r['passed'] else 'FAIL') if 'passed' in r else 'report-only'
        log('   %-14s runs %5d  outcomes %s  left grid %d  %s  %s  (%.0f s)'
            % (name, r['runs'], {k: v for k, v in r['outcomes'].items() if v}, r['left_grid'],
               {k: v for k, v in r.items() if k in ('bandit_killed', 'h_below_bound', 'min_h_minus_bound',
                                                     'not_c', 'certified_possibly_killed', 'min_R_minus_M1')},
               verdict, time.time() - t0))
    passed = all(rec[k]['passed'] for k in ('C-L3', 'C-L4a', 'C-L4b'))
    rec['passed'] = passed
    log('C-L3, C-L4: %s' % ('PASS' if passed else 'FAIL'))
    json.dump(rec, open(stem + '.json', 'w'), indent=1, default=float)
    log('wrote %s.json' % stem)
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
