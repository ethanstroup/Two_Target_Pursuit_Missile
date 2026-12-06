"""
sim6d.py -- Layer 2, Stage 4.  Plays of the 2v1 game under the laws of a 6D value (tests/CRITERIA.md
Part 8: the guarantee and converse simulations of Formulation v0.4 section 8 items 5 and 8, and the
dashboard's engagements).

LAWS OF A SET'S VALUE V (one of the six), read at the 2v1 phase's remaining horizon r = tau - t from
the nearest stored horizon (sim_m5's rule; the stack holds tau = 0, the initial value, and the
snapshots 2, 4, 5, 6), with the bang-bang choices of the Hamiltonian (decisions doc section 3; ties
to the sign_min / sign_max convention of sim_m5):
    reach set (team minimizes V):  sigma_i = sign_min(dV/dphi_i),  sigma_B = sign_max(dV/dpsi_1 + dV/dpsi_2)
    avoid set (team maximizes V):  sigma_i = sign_max(dV/dphi_i),  sigma_B = sign_min(dV/dpsi_1 + dV/dpsi_2)
The derivatives are differences of the multilinear lookup at +-h, h = dphi (for a multilinear
lookup on a uniform lattice that is the interpolated central difference, Stage 2's C3c identity),
along phi_1, along phi_2, and along psi_1 and psi_2 together.  `grad3` does the 6 lookups per state in
numba, in the half layout, with lookup6d's conventions.
CONTINUATION.  After one attacker is lost the survivor plays the Layer 1 game for T_c = 6 (v0.4
section 4.2), with Stage 1's 3D laws at the continuation's remaining horizon: for recipes I and II
the survivor tries to win alone (att_kill) and the 6D bandit avoids it; for IV and V the survivor
plays to survive (att_safe) and the 6D bandit tries to kill it.
EVENTS, outcomes and the pole stepper are Stage 1's (sim2v1), unchanged.  rollout6 is sim2v1.rollout
with a team law that sees both pairs, an optional record of the path, and each pair's own first
touch (for v0.4 section 8 item 8).
"""

import os
import time

import numpy as np
from numba import njit, prange

import accept6d as AC                                     # sets the Stage 1 paths
import config as CFG
import snapread as SR
import targets as TG
import sim2v1 as S2                                       # layer2/stage1
import pole                                               # layer1/M5 (through Stage 1's paths)
import inertial as IN                                     # layer1/M5: exact arcs

SIM = S2.SIM
T_C = 6.0
CONT_LAWS = {'I': 'kill', 'II': 'kill', 'IV': 'safe', 'V': 'safe'}     # survivor's 1v1 objective per recipe
TOUCH_NONE, TOUCH_A, TOUCH_B, TOUCH_AB = 0, 1, 2, 3                   # a pair's own first touch
BANDIT_HEADING0 = np.pi / 2                                            # recorded poses: bandit at the origin, heading north


# ---------------------------------------------------------------------------
# Multilinear lookup in the half layout (numba)
# ---------------------------------------------------------------------------

@njit(cache=True)
def _wrapped_pos(phi, dphi, n):
    p = (phi + np.pi) / dphi
    return p - n * np.floor(p / n)


@njit(cache=True)
def _lookup1(V, x0, x1, x2, x3, x4, x5, R0, dR, dphi, n, nRt, Rmax):
    """V at one state (lookup6d.lookup for one row); NaN where some R_i < 0 or R_i > R_max."""
    if x0 < 0 or x3 < 0 or x0 > Rmax * (1 + 1e-12) or x3 > Rmax * (1 + 1e-12):
        return np.nan
    lo = np.empty(6, np.int64)
    hi = np.empty(6, np.int64)
    w = np.empty(6, np.float64)
    idx = np.empty(6, np.int64)
    for d in range(6):
        xd = x0 if d == 0 else x1 if d == 1 else x2 if d == 2 else x3 if d == 3 else x4 if d == 4 else x5
        if d == 0 or d == 3:
            p = (xd - R0) / dR
            l = int(np.floor(p))
            if l < 0:
                l = 0
            if l > nRt - 2:
                l = nRt - 2
            lo[d] = l
            hi[d] = l + 1
            w[d] = p - l
        else:
            p = _wrapped_pos(xd, dphi, n)
            f = np.floor(p)
            l = int(f) % n
            lo[d] = l
            hi[d] = (l + 1) % n
            w[d] = p - f
    half = n // 2
    out = 0.0
    for c in range(64):
        wt = 1.0
        for d in range(6):
            if (c >> (5 - d)) & 1:
                idx[d] = hi[d]
                wt *= w[d]
            else:
                idx[d] = lo[d]
                wt *= 1.0 - w[d]
        k1, l1, k2, l2 = idx[1], idx[2], idx[4], idx[5]
        if k1 > half:                                      # stored representative: Rf on all four angles
            k1, l1, k2, l2 = (n - k1) % n, (n - l1) % n, (n - k2) % n, (n - l2) % n
        out += wt * V[idx[0], k1, l1, idx[3], k2, l2]
    return out


@njit(parallel=True, cache=True)
def grad3(V, X, R0, dR, dphi, n, nRt, Rmax, h):
    """(N, 3): V(x + h e) - V(x - h e) along phi_1, phi_2, and psi_1 and psi_2 together."""
    N = X.shape[0]
    out = np.empty((N, 3), np.float64)
    for i in prange(N):
        x = X[i]
        for j in range(3):
            if j == 0:
                d = (0.0, h, 0.0, 0.0, 0.0, 0.0)
            elif j == 1:
                d = (0.0, 0.0, 0.0, 0.0, h, 0.0)
            else:
                d = (0.0, 0.0, h, 0.0, 0.0, h)
            vp = _lookup1(V, x[0] + d[0], x[1] + d[1], x[2] + d[2], x[3] + d[3], x[4] + d[4], x[5] + d[5],
                          R0, dR, dphi, n, nRt, Rmax)
            vm = _lookup1(V, x[0] - d[0], x[1] - d[1], x[2] - d[2], x[3] - d[3], x[4] - d[4], x[5] - d[5],
                          R0, dR, dphi, n, nRt, Rmax)
            out[i, j] = vp - vm
    return out


@njit(parallel=True, cache=True)
def lookup_many(V, X, R0, dR, dphi, n, nRt, Rmax):
    N = X.shape[0]
    out = np.empty(N, np.float64)
    for i in prange(N):
        x = X[i]
        out[i] = _lookup1(V, x[0], x[1], x[2], x[3], x[4], x[5], R0, dR, dphi, n, nRt, Rmax)
    return out


# ---------------------------------------------------------------------------
# A set's value at its stored horizons
# ---------------------------------------------------------------------------

def load_cast(V, dtype):
    """A stored array (snapread.Snapshot or ndarray) in memory in `dtype`, read one R_1 row at a time."""
    out = np.empty(V.shape, dtype)
    for a1 in range(V.shape[0]):
        out[a1] = SR.read_row(V, a1)
    return out


def consts_of(g):
    """The grid constants grad3 and lookup_many take after the array and the states."""
    return (float(g.R64[0]), float(g.dR64), float(g.dphi64), int(g.n_phi), int(g.n_Rt), float(g.R64[-1]))


class Stack6:
    """One set's value at tau = 0 and its snapshot horizons, in memory (half layout)."""

    def __init__(self, grid, set_name, taus=None, dtype=np.float32, with_tau0=True, log=None, tau0_path=None):
        """tau0_path: a .npy file for the tau = 0 array: read if it exists (sequentially), else written
        after the build (through a progress name), so a rerun skips the recipe build, which took
        1-10 min on most PACE nodes and 2.6-5 h on two (decisions doc section 9)."""
        self.set = set_name
        self.recipe, self.kind = CFG.SETS[set_name][0], CFG.SETS[set_name][1]
        taus = list(CFG.SNAP_TAUS) if taus is None else list(taus)
        arrays = []
        g = AC.snapshot(grid, set_name, taus[0])[2]
        if with_tau0:                                      # first: its build needs the obstacle array too
            arrays.append(self._tau0(set_name, g, dtype, tau0_path, log))
        for tau in taus:
            V, _, g = AC.snapshot(grid, set_name, tau)
            arrays.append(load_cast(V, dtype))
            if log:
                log('   stack %s: tau %g loaded (%.2f GB read)' % (set_name, tau, V.read_bytes / 1e9))
        if with_tau0:
            taus.insert(0, 0.0)
        self.g = g
        self.taus = np.array(taus, float)
        self.arrays = arrays
        self.consts = consts_of(g)
        self._cache = (None, None)

    @staticmethod
    def _tau0(set_name, g, dtype, path, log):
        t0 = time.time()
        if path and os.path.exists(path):
            V0 = load_cast(SR.Snapshot(path), dtype)
            if log:
                log('   stack %s: tau 0 read from %s (%.0f s)' % (set_name, path, time.time() - t0))
            return V0
        V0 = TG.set_arrays(set_name, g, 'half', dtype=dtype)[0]
        if log:
            log('   stack %s: tau 0 built from the recipe (%.0f s)' % (set_name, time.time() - t0))
        if path:
            tmp = path + '.part.%d.npy' % os.getpid()
            np.save(tmp, V0)
            os.replace(tmp, path)
        return V0

    def k(self, r):
        """Index of the stored horizon nearest r (sim_m5's rule), per row."""
        r = np.maximum(np.asarray(r, float), 0.0)
        return np.abs(self.taus[None, :] - np.atleast_1d(r)[:, None]).argmin(1)

    def grad(self, x, r, key=None):
        """(N, 3) differences of grad3 at the stored horizon nearest r (scalar or per row).  key = (t,
        trajectory ids): a second call with the same t and the same ids (the other side's law in the
        same step) reuses the first call's result."""
        c = self._cache[0]
        if key is not None and c is not None and c[0] == key[0] and np.array_equal(c[1], key[1]):
            return self._cache[1]
        x = np.ascontiguousarray(x, np.float64)
        kk = self.k(np.broadcast_to(r, (len(x),)))
        out = np.empty((len(x), 3))
        h = float(self.g.dphi64)
        for k in np.unique(kk):
            m = kk == k
            out[m] = grad3(self.arrays[k], x[m], *self.consts, h)
        if key is not None:
            self._cache = ((key[0], np.array(key[1])), out)
        return out

    def value(self, x, r):
        x = np.ascontiguousarray(x, np.float64)
        kk = self.k(np.broadcast_to(r, (len(x),)))
        out = np.empty(len(x))
        for k in np.unique(kk):
            m = kk == k
            out[m] = lookup_many(self.arrays[k], x[m], *self.consts)
        return out


# ---------------------------------------------------------------------------
# Laws.  team(y1, y2, a1, a2, t, ids, ctx) -> (s1, s2); bandit(...) -> sB
# ctx: dict(gr=Stage 1 Gradients, tau=2v1 horizon, t_dead=per-trajectory death time (inf while both live))
# ---------------------------------------------------------------------------

def _signs(g, kind):
    mn, mx, fz = SIM.sign_min, SIM.sign_max, SIM.finite_or_zero
    if kind == 'reach':
        return fz(mn(g[:, 0]), g[:, 0]), fz(mn(g[:, 1]), g[:, 1]), fz(mx(g[:, 2]), g[:, 2])
    return fz(mx(g[:, 0]), g[:, 0]), fz(mx(g[:, 1]), g[:, 1]), fz(mn(g[:, 2]), g[:, 2])


def survivor_attacker(gr, y, r, recipe):
    return S2.att_kill(gr, y, r) if CONT_LAWS[recipe] == 'kill' else S2.att_safe(gr, y, r)


def survivor_bandit(gr, y, r, recipe):
    return S2.bandit_avoid(gr, y, r) if CONT_LAWS[recipe] == 'kill' else S2.bandit_kill(gr, y, r)


def team6(stack):
    """The team's law of a set's value; after a loss the survivor's 1v1 law for the set's recipe."""
    def team(y1, y2, a1, a2, t, ids, ctx):
        s1, s2 = np.zeros(len(y1)), np.zeros(len(y1))
        both = a1 & a2
        if both.any():
            g = stack.grad(np.hstack([y1[both], y2[both]]), ctx['tau'] - t, key=(t, ids[both]))
            s1[both], s2[both], _ = _signs(g, stack.kind)
        for k, alive, y in ((0, a1, y1), (1, a2, y2)):
            m = alive & ~both
            if m.any():
                r = np.maximum(ctx['t_dead'][ids[m]] + T_C - t, 0.0)
                (s1 if k == 0 else s2)[m] = _per_r(lambda yy, rr: survivor_attacker(ctx['gr'], yy, rr, stack.recipe),
                                                   y[m], r, ctx['gr'])
        return s1, s2
    return team


def bandit6(stack):
    """The bandit's law of a set's value; after a loss the 1v1 law against the survivor."""
    def bandit(y1, y2, a1, a2, t, ids, ctx):
        sB = np.zeros(len(y1))
        both = a1 & a2
        if both.any():
            g = stack.grad(np.hstack([y1[both], y2[both]]), ctx['tau'] - t, key=(t, ids[both]))
            sB[both] = _signs(g, stack.kind)[2]
        m = ~both & (a1 | a2)
        if m.any():
            ys = np.where(a1[m][:, None], y1[m], y2[m])
            r = np.maximum(ctx['t_dead'][ids[m]] + T_C - t, 0.0)
            sB[m] = _per_r(lambda yy, rr: survivor_bandit(ctx['gr'], yy, rr, stack.recipe), ys, r, ctx['gr'])
        return sB
    return bandit


def composite_bandit(laws, law_id):
    """One bandit law per trajectory: laws[law_id[i]] (this module's signature)."""
    def bandit(y1, y2, a1, a2, t, ids, ctx):
        out = np.zeros(len(y1))
        lid = law_id[ids]
        for j in np.unique(lid):
            m = lid == j
            out[m] = laws[j](y1[m], y2[m], a1[m], a2[m], t, ids[m], ctx)
        return out
    return bandit


def composite_team(laws, law_id):
    """One team law per trajectory: laws[law_id[i]] (this module's signature)."""
    def team(y1, y2, a1, a2, t, ids, ctx):
        s1, s2 = np.zeros(len(y1)), np.zeros(len(y1))
        lid = law_id[ids]
        for j in np.unique(lid):
            m = lid == j
            s1[m], s2[m] = laws[j](y1[m], y2[m], a1[m], a2[m], t, ids[m], ctx)
        return s1, s2
    return team


def _per_r(law, y, r, gr):
    """A Stage 1 law at per-row horizons r, grouped by the snapshot each reads."""
    out = np.empty(len(y))
    kk = np.abs(gr.taus[None, :] - r[:, None]).argmin(1)
    for k in np.unique(kk):
        m = kk == k
        out[m] = law(y[m], float(gr.taus[k]))
    return out


def stage1_bandit(law):
    """A Stage 1 bandit law (sim2v1 signature) in this module's signature."""
    def bandit(y1, y2, a1, a2, t, ids, ctx):
        return law(ctx['gr'], y1, y2, a1, a2, t, ids)
    return bandit


def stage1_team(role, horizon):
    """Stage 1's per-pair attacker laws: role, horizon (N, 2) arrays indexed by trajectory id."""
    def team(y1, y2, a1, a2, t, ids, ctx):
        return tuple(S2.attacker_sigma(ctx['gr'], y, t, role[ids, k], horizon[ids, k], ids, k)
                     for k, y in ((0, y1), (1, y2)))
    return team


# ---------------------------------------------------------------------------
# Rollout (sim2v1.rollout with a joint team law, a path record and the pairs' own first touches)
# ---------------------------------------------------------------------------

def initial_poses(x0):
    """(N, 9) poses (x, y, heading) of attacker 1, attacker 2 and the bandit for 6D states x0, the
    bandit at the origin heading north.  Pair i: psi_i = theta_B - lambda_i - pi, phi_i = theta_i -
    lambda_i, with lambda_i the line of sight from attacker i to the bandit (inertial.to_reduced)."""
    N = len(x0)
    P = np.zeros((N, 9))
    P[:, 8] = BANDIT_HEADING0
    for k in (0, 1):
        R, phi, psi = x0[:, 3 * k], x0[:, 3 * k + 1], x0[:, 3 * k + 2]
        lam = BANDIT_HEADING0 - psi - np.pi
        P[:, 3 * k] = -R * np.cos(lam)
        P[:, 3 * k + 1] = -R * np.sin(lam)
        P[:, 3 * k + 2] = SIM.wrap(phi + lam)
    return P


def pair_from_poses(P, k):
    """Pair k's state (R, phi, psi) rebuilt from (N, 9) poses (inertial.to_reduced, attacker first)."""
    return IN.to_reduced(np.hstack([P[:, 3 * k:3 * k + 3], P[:, 6:9]]))


def _advance_poses(P, s, sB, a1, a2, dt):
    """Each live aircraft along its exact arc for dt under the step's control."""
    out = P.copy()
    out[:, 6], out[:, 7], out[:, 8] = IN.arc(P[:, 6], P[:, 7], P[:, 8], sB, dt)
    for k, live in ((0, a1), (1, a2)):
        if live.any():
            x, y, h = IN.arc(P[live, 3 * k], P[live, 3 * k + 1], P[live, 3 * k + 2], s[k][live], dt)
            out[live, 3 * k], out[live, 3 * k + 1], out[live, 3 * k + 2] = x, y, h
    for c in (2, 5, 8):
        out[:, c] = SIM.wrap(out[:, c])
    return out


def rollout6(gr, x0, team, bandit, tau, Tc=T_C, dt=2e-3, record_every=0):
    """
    x0 (N, 6).  Returns dict(outcome, t_e, simul, left_grid, touch (N, 2) codes, t_touch (N, 2),
    t_end, x_end (N, 6) the state after the last step) and, if record_every > 0, path: list of
    (t, ids, x (n, 6) float32, alive (n, 2), poses (n, 9) float32) every record_every steps, and
    pose_end (N, 9) after the last step.
    """
    N = len(x0)
    y = [np.array(x0[:, 0:3], float), np.array(x0[:, 3:6], float)]
    alive = [np.ones(N, bool), np.ones(N, bool)]
    done = np.zeros(N, bool)
    out = np.full(N, '', dtype='<U1')
    t_e = np.full(N, np.inf)
    t_end = np.full(N, np.nan)
    deadline = np.full(N, float(tau))
    simul = np.zeros(N, bool)
    left = np.zeros(N, bool)
    touch = np.zeros((N, 2), np.int8)
    t_touch = np.full((N, 2), np.inf)
    ctx = dict(gr=gr, tau=float(tau), t_dead=np.full(N, np.inf))
    path = []
    track = record_every > 0
    pose = initial_poses(np.asarray(x0, float)) if track else None
    n_steps = int(round((tau + Tc) / dt)) + 1
    for n in range(n_steps):
        t = n * dt
        ids = np.nonzero(~done)[0]
        if ids.size == 0:
            break
        a1, a2 = alive[0][ids], alive[1][ids]
        ya = [y[0][ids], y[1][ids]]
        if track and n % record_every == 0:
            path.append((t, ids, np.hstack(ya).astype(np.float32), np.stack([a1, a2], 1),
                         pose[ids].astype(np.float32)))
        sB = bandit(ya[0], ya[1], a1, a2, t, ids, ctx)
        s = list(team(ya[0], ya[1], a1, a2, t, ids, ctx))
        if track:
            pose[ids] = _advance_poses(pose[ids], s, sB, a1, a2, dt)
        yn = [ya[k].copy() for k in (0, 1)]
        for k, live in ((0, a1), (1, a2)):
            if live.any():
                yn[k][live] = pole.stepper(ya[k][live], s[k][live], sB[live], dt)
        hA1, hB1 = S2.crossing_times(ya[0], s[0], sB, yn[0], a1, dt)
        hA2, hB2 = S2.crossing_times(ya[1], s[1], sB, yn[1], a2, dt)
        h0, (zA1, zB1, zA2, zB2) = S2.first_pattern([hA1, hB1, hA2, hB2])
        dl = deadline[ids] - t
        _note_touches(touch, t_touch, ids, t, dl, (hA1, hB1), (hA2, hB2))
        hit = np.isfinite(h0) & (h0 <= dl + 1e-12)
        both = a1 & a2
        e = hit & both
        if e.any():
            letter, loser = S2.two_v_one_outcome(zA1[e], zB1[e], zA2[e], zB2[e])
            g = ids[e]
            npat = (zA1[e].astype(int) + zB1[e] + zA2[e] + zB2[e])
            simul[g] = npat >= 2
            t_e[g] = t + h0[e]
            fin = letter != ''
            out[g[fin]] = letter[fin]
            done[g[fin]] = True
            t_end[g[fin]] = t_e[g[fin]]
            sg = g[~fin]
            if sg.size:
                ls = loser[~fin]
                alive[0][sg[ls == 1]] = False
                alive[1][sg[ls == 2]] = False
                deadline[sg] = t_e[sg] + Tc
                ctx['t_dead'][sg] = t_e[sg]
                sub = np.nonzero(e)[0][~fin]
                hs_A = np.where(ls == 1, hA2[sub], hA1[sub])
                hs_B = np.where(ls == 1, hB2[sub], hB1[sub])
                hs0, (za, zb) = S2.first_pattern([hs_A, hs_B])
                late = np.isfinite(hs0) & (hs0 > h0[sub] + SIM.TIE_EPS)
                if late.any():
                    out[sg[late]] = S2.continuation_outcome(za[late], zb[late])
                    done[sg[late]] = True
                    t_end[sg[late]] = t + hs0[late]
        c = hit & ~both & ~e
        if c.any():
            g = ids[c]
            zA = np.where(a1[c], zA1[c], zA2[c])
            zB = np.where(a1[c], zB1[c], zB2[c])
            out[g] = S2.continuation_outcome(zA, zB)
            done[g] = True
            t_end[g] = t + h0[c]
            simul[g] |= zA & zB
        for k in (0, 1):
            y[k][ids] = yn[k]
        act = ~done[ids]
        over = act & (t + dt >= deadline[ids] - 1e-12)
        g = ids[over]
        out[g] = np.where(alive[0][g] & alive[1][g], 'c', 'e')
        done[g] = True
        t_end[g] = deadline[g]
        left[ids] |= (a1 & (yn[0][:, 0] >= S2.R_EXIT)) | (a2 & (yn[1][:, 0] >= S2.R_EXIT))
    res = dict(outcome=out, t_e=t_e, simul=simul, left_grid=left, touch=touch, t_touch=t_touch, t_end=t_end,
               x_end=np.hstack(y))
    if track:
        res['path'] = path
        res['pose_end'] = pose
    return res


def _note_touches(touch, t_touch, ids, t, dl, p1, p2):
    """Each pair's own first touch within the current phase (A = l_A, B = l_B, AB within TIE_EPS)."""
    for k, (hA, hB) in enumerate((p1, p2)):
        hA = np.where(hA <= dl + 1e-12, hA, np.inf)
        hB = np.where(hB <= dl + 1e-12, hB, np.inf)
        new = (touch[ids, k] == TOUCH_NONE) & (np.isfinite(hA) | np.isfinite(hB))
        if not new.any():
            continue
        h = np.minimum(hA, hB)
        code = np.where(np.isfinite(hA) & (hA <= h + SIM.TIE_EPS), TOUCH_A, 0) + \
            np.where(np.isfinite(hB) & (hB <= h + SIM.TIE_EPS), TOUCH_B, 0)
        g = ids[new]
        touch[g, k] = code[new]
        t_touch[g, k] = t + h[new]


def classifier_check(res):
    """v0.4 section 8 item 8 on finished runs: outcome f exactly when both pairs' own first touches
    are losses (B only).  Returns the number of runs that break it."""
    f = res['outcome'] == 'f'
    by_end = res['t_touch'] <= res['t_end'][:, None] + SIM.TIE_EPS          # touches after the play ended do not count
    lost = (res['touch'] == TOUCH_B) & by_end
    return int((f != (lost[:, 0] & lost[:, 1])).sum())
