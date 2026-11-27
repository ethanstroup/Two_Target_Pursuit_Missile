"""
sim2v1.py -- Layer 2, Stage 1.  Forward simulation of the stopped 2v1 game, for spot checks.

Formulation v0.3.1 section 4.1, with the two clocks of h7:
  * the 2v1 phase runs on [0, tau]; its first touch t_e of any of the four target sets ends it;
  * a single loss hands play to the survivor's 1v1 game on [t_e, t_e + T_c];
  * no touch by tau is outcome c.
Each pair is advanced with M5's pole stepper under (sigma_i, sigma_B), so a pass through R_i = 0
is followed exactly as in Layer 1.  Touch times are located inside the step by bisection, as in
sim_m5; entries within sim_m5.TIE_EPS of the first are one pattern, read by section 4.1's table:

    some l_A = 0                 bandit dies, with every A_i whose l_B = 0     a, b or d
    no l_A, both l_B = 0         double kill                                   f
    no l_A, one l_B = 0          that attacker dies; survivor continues        then b, d, e or f

Outcome letters as Formulation 5.1.  A pair that passes R = 12 is still simulated: the dynamics
hold there, and value laws read the grid's edge row (sim_m5.interp clamps R), so such runs are a
test of that clamped law, not of the certificate's strategy.  `left_grid` marks them, and they are
reported separately.  `simul` marks runs decided by a pattern with two or more zeros (reported
separately, per the 2026-11-16 reporting decision).

Laws.  Attacker laws act on their own pair state; bandit laws see both pairs and which attackers
are alive.  Value laws read the snapshot nearest to the remaining horizon (sim_m5's rule):
    attacker kill      A_i minimizes V_RA1(y_i):   sigma_i = -sign dV_RA1/dphi_1 (y_i)
    attacker survive   A_i maximizes V_RA2(y_i):   sigma_i = +sign dV_RA1/dphi_2 (S y_i)
    bandit avoid A_i   B maximizes V_RA1(y_i):     sigma_B = +sign dV_RA1/dphi_2 (y_i)
    bandit kill A_i    B minimizes V_RA2(y_i):     sigma_B = -sign dV_RA1/dphi_1 (S y_i)
"""

from collections import OrderedDict

import numpy as np

import fields as F
import pole                          # layer1/M5: pole stepper (imports jax via hji)

SIM = F.SIM
R_EXIT = 12.0
ATT_KILL, ATT_SAFE, ATT_HEUR, ATT_ZERO, ATT_RAND = 0, 1, 2, 3, 4


class Gradients:
    """
    Angular partials of the V_RA1 snapshots of a PairField (sim_m5.SnapshotStack's rule), computed
    on first use and kept in a least-recently-used cache the size of the field's own.
    """

    def __init__(self, pf):
        self.pf = pf
        self.taus = pf.horizons
        self.cache = OrderedDict()
        self.cache_max = max(6, pf.cache_max // 2)

    def k(self, r):
        return int(np.argmin(np.abs(self.taus - max(r, 0.0))))

    def partials(self, k):
        if k in self.cache:
            self.cache.move_to_end(k)
        else:
            self.cache[k] = SIM.angular_partials(self.pf.field(self.taus[k]), self.pf.geom.dphi)
            if len(self.cache) > self.cache_max:
                self.cache.popitem(last=False)
        return self.cache[k]

    def dphi1(self, y, r):
        return SIM.interp(self.pf.geom, self.partials(self.k(r))[0], y)

    def dphi2(self, y, r):
        return SIM.interp(self.pf.geom, self.partials(self.k(r))[1], y)

    def value(self, y, r):
        return SIM.interp(self.pf.geom, self.pf.field(self.taus[self.k(r)]), y)


# ---------------------------------------------------------------------------
# Pair-level laws
# ---------------------------------------------------------------------------

def att_kill(gr, y, r):
    g = gr.dphi1(y, r)
    return SIM.finite_or_zero(SIM.sign_min(g), g)


def att_safe(gr, y, r):
    g = gr.dphi2(F.mirror(y), r)
    return SIM.finite_or_zero(SIM.sign_max(g), g)


def bandit_avoid(gr, y, r):
    g = gr.dphi2(y, r)
    return SIM.finite_or_zero(SIM.sign_max(g), g)


def bandit_kill(gr, y, r):
    g = gr.dphi1(F.mirror(y), r)
    return SIM.finite_or_zero(SIM.sign_min(g), g)


def random_sign(ids, k, t, period=0.25):
    """A fixed +-1 sequence per trajectory and attacker, redrawn every `period` (a hash, no state)."""
    b = np.floor(t / period)
    return np.where(np.sin(12.9898 * ids + 78.233 * b + 37.719 * k + 0.5) > 0, 1.0, -1.0)


def attacker_sigma(gr, y, t, role, horizon, ids=None, k=0):
    """
    Per-trajectory attacker law: ATT_KILL / ATT_SAFE (value laws, each at its own horizon),
    ATT_HEUR (pursuit), ATT_ZERO (straight), ATT_RAND (random bang-bang, needs ids).
    """
    out = np.zeros(len(y))
    for code, law in ((ATT_KILL, att_kill), (ATT_SAFE, att_safe)):
        for T in np.unique(horizon[role == code]):
            m = (role == code) & (horizon == T)
            out[m] = law(gr, y[m], T - t)
    m = role == ATT_HEUR
    out[m] = -np.sign(y[m, 1])
    m = role == ATT_RAND
    if m.any():
        out[m] = random_sign(ids[m], k, t)
    return out


# ---------------------------------------------------------------------------
# Bandit laws: law(gr, y1, y2, alive1, alive2, t, ids) -> sigma_B
# ---------------------------------------------------------------------------

def _pick(m1, s1, s2):
    return np.where(m1, s1, s2)


def bandit_commit(kind, i, T):
    """Fly the pair-i law ('avoid' or 'kill'); if A_i is dead, the same law on the survivor."""
    law = bandit_avoid if kind == 'avoid' else bandit_kill

    def b(gr, y1, y2, a1, a2, t, ids):
        use1 = a1 if i == 1 else ~a2
        return _pick(use1, law(gr, y1, T - t), law(gr, y2, T - t))
    return b


def bandit_commit_each(i_att, T_att, kind='kill'):
    """
    Per trajectory: fly the pair-i law ('kill' or 'avoid') at horizon T_att[id], i_att[id] in {0, 1}.
    If that attacker is dead, the same law on the survivor.  The commitment strategy of row B1.
    """
    law = bandit_avoid if kind == 'avoid' else bandit_kill

    def b(gr, y1, y2, a1, a2, t, ids):
        out = np.empty(len(y1))
        i, T = i_att[ids], T_att[ids]
        use1 = np.where(i == 0, a1, ~a2)
        for Tv in np.unique(T):
            m = T == Tv
            out[m] = _pick(use1[m], law(gr, y1[m], Tv - t), law(gr, y2[m], Tv - t))
        return out
    return b


def bandit_commit_then(i_att, T_att, after, Tc, n_traj):
    """
    The commitment strategy of rows B2 and B3, per trajectory.  Until an attacker dies: fly the
    kill law on A_i (i_att[id] in {0, 1}) at horizon T_att[id].  From the first death (seen at the
    first step after it, within one dt of t_e): fly `after` on the survivor with the continuation's
    remaining horizon t_dead + T_c - t:
        'avoid'  B maximizes V_RA1 on the survivor: not killed (B2, outcome e or f)
        'kill'   B minimizes V_RA2 on the survivor: kills it alone (B3, outcome f)
    """
    t_dead = np.full(n_traj, np.inf)
    cont = bandit_avoid if after == 'avoid' else bandit_kill

    def b(gr, y1, y2, a1, a2, t, ids):
        out = np.empty(len(y1))
        both = a1 & a2
        fresh = ~both & ~np.isfinite(t_dead[ids])
        t_dead[ids[fresh]] = t
        i, T = i_att[ids], T_att[ids]
        use1 = np.where(i == 0, a1, ~a2)
        for Tv in np.unique(T[both]):
            m = both & (T == Tv)
            out[m] = _pick(use1[m], bandit_kill(gr, y1[m], Tv - t), bandit_kill(gr, y2[m], Tv - t))
        m = np.nonzero(~both)[0]
        if m.size:
            r = np.maximum(t_dead[ids[m]] + Tc - t, 0.0)
            kk = np.abs(gr.taus[None, :] - r[:, None]).argmin(1)     # Gradients.k, vectorized
            for k in np.unique(kk):
                q = m[kk == k]
                rv = float(gr.taus[k])
                out[q] = _pick(a1[q], cont(gr, y1[q], rv), cont(gr, y2[q], rv))
        return out
    return b


def bandit_greedy(kind, T):
    """'avoid': the pair with the smaller V_RA1 (bigger threat).  'kill': the smaller V_RA2."""
    law = bandit_avoid if kind == 'avoid' else bandit_kill

    def b(gr, y1, y2, a1, a2, t, ids):
        r = T - t
        v1 = gr.value(y1 if kind == 'avoid' else F.mirror(y1), r)
        v2 = gr.value(y2 if kind == 'avoid' else F.mirror(y2), r)
        use1 = (a1 & ~a2) | (a1 & a2 & (v1 <= v2))
        return _pick(use1, law(gr, y1, r), law(gr, y2, r))
    return b


def bandit_nearest():
    """Pursuit heuristic on the nearer live attacker: sigma_B = -sign(psi_i)."""
    def b(gr, y1, y2, a1, a2, t, ids):
        use1 = (a1 & ~a2) | (a1 & a2 & (y1[:, 0] <= y2[:, 0]))
        return _pick(use1, -np.sign(y1[:, 2]), -np.sign(y2[:, 2]))
    return b


def bandit_random(n_traj, T, period=0.25, seed=0):
    table = np.random.default_rng(seed).choice([-1.0, 1.0], size=(n_traj, int(np.ceil(T / period)) + 2))

    def b(gr, y1, y2, a1, a2, t, ids):
        return table[ids, int(t // period)]
    return b


def bandit_zero():
    def b(gr, y1, y2, a1, a2, t, ids):
        return np.zeros(len(y1))
    return b


def bandit_suite(T, n_traj):
    """The bandit laws every spot check is run against."""
    return {'avoid A1': bandit_commit('avoid', 1, T), 'avoid A2': bandit_commit('avoid', 2, T),
            'kill A1': bandit_commit('kill', 1, T), 'kill A2': bandit_commit('kill', 2, T),
            'avoid greater threat': bandit_greedy('avoid', T), 'kill weaker': bandit_greedy('kill', T),
            'pursue nearest': bandit_nearest(), 'random': bandit_random(n_traj, T + 12, seed=4242),
            'zero': bandit_zero()}


def composite(laws, law_id):
    """One bandit law per trajectory, by index into the list `laws`."""
    def b(gr, y1, y2, a1, a2, t, ids):
        out = np.empty(len(y1))
        lid = law_id[ids]
        for j, law in enumerate(laws):
            m = lid == j
            if m.any():
                out[m] = law(gr, y1[m], y2[m], a1[m], a2[m], t, ids[m])
        return out
    return b


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

def touch_time(y, s, sB, h_hi, efun, iters=40):
    """Smallest h in (0, h_hi] with efun(y(h)) <= 0 (sim_m5.locate_crossing with the pair's controls)."""
    return SIM.locate_crossing(y, s, sB, h_hi, efun, iters)


def crossing_times(y, s, sB, yn, live, dt):
    """Per pair: touch times of l_A (ell_1) and l_B (ell_2) within the step; inf where none."""
    hA = np.full(len(y), np.inf)
    hB = np.full(len(y), np.inf)
    mA = live & (SIM.ell1(yn) <= 0)
    mB = live & (SIM.ell2(yn) <= 0)
    if mA.any():
        hA[mA] = touch_time(y[mA], s[mA], sB[mA], dt, SIM.ell1)
    if mB.any():
        hB[mB] = touch_time(y[mB], s[mB], sB[mB], dt, SIM.ell2)
    return hA, hB


def first_pattern(hs):
    """hs: list of arrays of touch times.  Returns (h_min, list of masks 'in the pattern')."""
    H = np.stack(hs, 0)
    h0 = H.min(0)
    with np.errstate(invalid='ignore'):
        return h0, [np.isfinite(h) & (np.abs(h - h0) <= SIM.TIE_EPS) for h in hs]


def two_v_one_outcome(zA1, zB1, zA2, zB2):
    """Section 4.1's table on a 2v1 pattern.  Returns (letter or '' for a single loss, loser 1/2/0)."""
    n = len(zA1)
    out = np.full(n, '', dtype='<U1')
    loser = np.zeros(n, int)
    kill = zA1 | zA2
    lost = zB1.astype(int) + zB2.astype(int)
    out[kill] = np.array(['a', 'b', 'd'])[lost[kill]]
    out[~kill & zB1 & zB2] = 'f'
    single = ~kill & (lost == 1)
    loser[single & zB1] = 1
    loser[single & zB2] = 2
    return out, loser


def continuation_outcome(zA, zB):
    """Survivor's own first touch: W -> b, M -> d, L -> f."""
    return np.where(zA & zB, 'd', np.where(zA, 'b', 'f'))


# ---------------------------------------------------------------------------
# Rollout
# ---------------------------------------------------------------------------

def rollout(gr, x0, role, horizon, bandit, tau, Tc, dt=2e-3):
    """
    x0 (N, 6).  role, horizon: (N, 2) attacker law codes and certificate horizons.
    Returns dict(outcome letters, t_e, simul, t_end).
    """
    N = len(x0)
    y = [np.array(x0[:, 0:3], float), np.array(x0[:, 3:6], float)]
    alive = [np.ones(N, bool), np.ones(N, bool)]
    done = np.zeros(N, bool)
    out = np.full(N, '', dtype='<U1')
    t_e = np.full(N, np.inf)
    deadline = np.full(N, float(tau))          # end of the current phase
    simul = np.zeros(N, bool)
    left = np.zeros(N, bool)
    n_steps = int(round((tau + Tc) / dt)) + 1
    for n in range(n_steps):
        t = n * dt
        ids = np.nonzero(~done)[0]
        if ids.size == 0:
            break
        a1, a2 = alive[0][ids], alive[1][ids]
        ya = [y[0][ids], y[1][ids]]
        sB = bandit(gr, ya[0], ya[1], a1, a2, t, ids)
        s = [attacker_sigma(gr, ya[k], t, role[ids, k], horizon[ids, k], ids, k) for k in (0, 1)]
        yn = [ya[k].copy() for k in (0, 1)]
        for k, live in ((0, a1), (1, a2)):
            if live.any():
                yn[k][live] = pole.stepper(ya[k][live], s[k][live], sB[live], dt)
        hA1, hB1 = crossing_times(ya[0], s[0], sB, yn[0], a1, dt)
        hA2, hB2 = crossing_times(ya[1], s[1], sB, yn[1], a2, dt)
        h0, (zA1, zB1, zA2, zB2) = first_pattern([hA1, hB1, hA2, hB2])
        dl = deadline[ids] - t
        hit = np.isfinite(h0) & (h0 <= dl + 1e-12)
        both = a1 & a2
        # -- 2v1 phase
        e = hit & both
        if e.any():
            letter, loser = two_v_one_outcome(zA1[e], zB1[e], zA2[e], zB2[e])
            g = ids[e]
            npat = (zA1[e].astype(int) + zB1[e] + zA2[e] + zB2[e])
            simul[g] = npat >= 2
            t_e[g] = t + h0[e]
            fin = letter != ''
            out[g[fin]] = letter[fin]
            done[g[fin]] = True
            sg = g[~fin]
            if sg.size:
                ls = loser[~fin]
                alive[0][sg[ls == 1]] = False
                alive[1][sg[ls == 2]] = False
                deadline[sg] = t_e[sg] + Tc
                # the survivor may touch later in this same step
                sub = np.nonzero(e)[0][~fin]
                hs_A = np.where(ls == 1, hA2[sub], hA1[sub])
                hs_B = np.where(ls == 1, hB2[sub], hB1[sub])
                hs0, (za, zb) = first_pattern([hs_A, hs_B])
                late = np.isfinite(hs0) & (hs0 > h0[sub] + SIM.TIE_EPS)
                if late.any():
                    out[sg[late]] = continuation_outcome(za[late], zb[late])
                    done[sg[late]] = True
        # -- continuation
        c = hit & ~both & ~e
        if c.any():
            g = ids[c]
            zA = np.where(a1[c], zA1[c], zA2[c])
            zB = np.where(a1[c], zB1[c], zB2[c])
            out[g] = continuation_outcome(zA, zB)
            done[g] = True
            simul[g] |= zA & zB
        # -- write back, then phase ends and exits
        for k in (0, 1):
            y[k][ids] = yn[k]
        act = ~done[ids]
        over = act & (t + dt >= deadline[ids] - 1e-12)
        g = ids[over]
        out[g] = np.where(alive[0][g] & alive[1][g], 'c', 'e')
        done[g] = True
        left[ids] |= (a1 & (yn[0][:, 0] >= R_EXIT)) | (a2 & (yn[1][:, 0] >= R_EXIT))
    return dict(outcome=out, t_e=t_e, simul=simul, left_grid=left)
