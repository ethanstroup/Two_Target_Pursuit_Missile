"""
test_u8_sim6d.py -- Layer 2, Stage 4.  Test U8 (tests/CRITERIA.md, Part 8): sim6d.py against
lookup6d.py, Stage 1's simulator and the stored snapshots, on the stand-in runs of the six sets on
9x14 (float64, tau = 2, 4, 5, 6) in $AE8900_STAGE4_OUT.

    U8.1  grad3 / lookup_many against lookup6d.lookup and its differences at +-dphi (1e5 states)
    U8.2  rollout6 with Stage 1's laws against sim2v1.rollout (300 starts, two bandit laws)
    U8.3  Stack6: stored horizons = snapshot cast to float32, tau 0 = targets.set_arrays, nearest k
    U8.4  O8's classifier check on U8.2's runs and on 6D runs of every set (200 starts)
    U8.5  the recorded poses against the simulated pair states, on U8.4's 6D runs
"""

import os
import sys

import _common as C                                       # sets the import paths
import numpy as np

import accept6d as AC
import config as CFG
import lookup6d as LK
import sim6d as S6
import targets as TG
import sim2v1 as S2

GRID = os.environ.get('AE8900_U8_GRID', '9x14')
N_LOOK = 100000
N_ROLL = 300
N_6D = 200


def random_states(g, n, rng):
    """States over the lookup's domain and a little past it: the pole rows (R < dR/2), the angle
    wrap (angles at and past +-pi) and R just outside [0, R_max] (NaN there)."""
    rmax = float(g.R64[-1])
    x = np.empty((n, 6))
    for p in (0, 3):
        x[:, p] = rng.uniform(0.0, rmax, n)
        x[:, p + 1] = rng.uniform(-np.pi, np.pi, n)
        x[:, p + 2] = rng.uniform(-np.pi, np.pi, n)
    q = n // 10
    x[:q, 0] = rng.uniform(0.0, 0.5 * float(g.dR64), q)                    # pole rows, pair 1
    x[q:2 * q, 3] = rng.uniform(0.0, 0.5 * float(g.dR64), q)               # pole rows, pair 2
    x[2 * q:3 * q, [1, 2, 4, 5]] = rng.choice([-np.pi, np.pi - 1e-13, np.pi + 0.01, -np.pi - 0.01],
                                              size=(q, 4))                # wrap
    x[3 * q:3 * q + q // 4, 0] = -rng.uniform(1e-9, 0.2, q // 4)           # R < 0: NaN
    x[3 * q + q // 4:3 * q + q // 2, 3] = rmax + rng.uniform(1e-6, 0.2, q // 4)   # R > R_max: NaN
    return x


def u81(rec, g, V):
    rng = np.random.default_rng(81)
    x = random_states(g, N_LOOK, rng)
    scale = float(np.nanmax(np.abs(V)))
    ref = LK.lookup(V, g, 'half', x)
    got = S6.lookup_many(V, np.ascontiguousarray(x), *S6.consts_of(g))
    h = float(g.dphi64)
    dirs = [(1,), (4,), (2, 5)]
    gref = np.empty((len(x), 3))
    for j, cols in enumerate(dirs):
        xp, xm = x.copy(), x.copy()
        for c in cols:
            xp[:, c] += h
            xm[:, c] -= h
        gref[:, j] = LK.lookup(V, g, 'half', xp) - LK.lookup(V, g, 'half', xm)
    ggot = S6.grad3(V, np.ascontiguousarray(x), *S6.consts_of(g), h)
    nan_ok = bool(np.array_equal(np.isnan(ref), np.isnan(got)) and np.array_equal(np.isnan(gref), np.isnan(ggot)))
    fin, gfin = np.isfinite(ref), np.isfinite(gref)
    err_v = float(np.max(np.abs(got[fin] - ref[fin]))) / scale
    err_g = float(np.max(np.abs(ggot[gfin] - gref[gfin]))) / scale
    rec.report('U8.1 states (NaN in lookup6d)', '%d (%d)' % (len(x), int((~fin).sum())))
    rec.check('U8.1a', 'lookup_many vs lookup6d.lookup, / max|V|', err_v, '1e-12', err_v <= 1e-12)
    rec.check('U8.1b', 'grad3 vs lookup6d differences at +-dphi, / max|V|', err_g, '1e-12', err_g <= 1e-12)
    rec.check('U8.1c', 'NaN exactly where lookup6d gives NaN', nan_ok, 'True', nan_ok)


def start_states(g, n, rng):
    """n continuous states with both pairs in Omega and R_i <= 6 (off-node)."""
    out = []
    while sum(len(o) for o in out) < n:
        m = 4 * n
        y = np.empty((m, 6))
        for p in (0, 3):
            y[:, p] = rng.uniform(0.45, 6.0, m)
            y[:, p + 1] = rng.uniform(-np.pi, np.pi, m)
            y[:, p + 2] = rng.uniform(-np.pi, np.pi, m)
        ok = AC.in_omega(y[:, :3]) & AC.in_omega(y[:, 3:])
        out.append(y[ok])
    return np.vstack(out)[:n]


def u82(rec, gr):
    rng = np.random.default_rng(82)
    x0 = start_states(None, N_ROLL, rng)
    role = np.full((N_ROLL, 2), S2.ATT_KILL)
    horizon = np.full((N_ROLL, 2), 6.0)
    runs = []
    for name in ('avoid greater threat', 'pursue nearest'):
        law = S2.bandit_suite(6.0, N_ROLL)[name]
        ref = S2.rollout(gr, x0, role, horizon, law, 6.0, S6.T_C)
        got = S6.rollout6(gr, x0, S6.stage1_team(role, horizon), S6.stage1_bandit(law), 6.0)
        same = {k: bool(np.array_equal(ref[k], got[k])) for k in ('outcome', 't_e', 'simul', 'left_grid')}
        ok = all(same.values())
        u, c = np.unique(got['outcome'], return_counts=True)
        rec.report('U8.2 %s outcomes' % name, dict(zip(u.tolist(), c.tolist())))
        rec.check('U8.2 %s' % name[:6], 'rollout6 = sim2v1.rollout (%s): %s' % (name, same), ok, 'all equal', ok)
        runs.append(got)
    return runs


def u83(rec, g):
    ok_all, notes = True, []
    for s in CFG.SETS:
        st = S6.Stack6(GRID, s)
        for k, tau in enumerate(st.taus):
            if tau == 0:
                want = TG.set_arrays(s, st.g, 'half', dtype=np.float32)[0]
            else:
                want = AC.snapshot(GRID, s, tau, load=True)[0].astype(np.float32)
            same = st.arrays[k].dtype == np.float32 and np.array_equal(st.arrays[k], want, equal_nan=True)
            if not same:
                notes.append('%s tau %g' % (s, tau))
            ok_all &= same
    rec.check('U8.3a', 'Stack6 arrays = snapshot cast to float32; tau 0 = set_arrays', ok_all, 'bitwise',
              ok_all, '; '.join(notes))
    taus = np.array([0.0] + list(CFG.SNAP_TAUS))
    r = np.linspace(-1.0, 8.0, 9001)
    want = np.array([int(np.argmin(np.abs(taus - max(q, 0.0)))) for q in r])       # Gradients.k's rule
    got = st.k(r)
    ok = bool(np.array_equal(want, got))
    rec.check('U8.3b', 'Stack6.k = nearest stored horizon (Stage 1 Gradients.k rule)', ok, 'exact', ok)


def pose_error(res):
    """Largest difference between the simulated pair states and those rebuilt from the recorded
    poses, over every frame while both attackers live: (R, angles)."""
    eR, eA = 0.0, 0.0
    for t, ids, x, alive, P in res['path']:
        both = alive[:, 0] & alive[:, 1]
        if not both.any():
            continue
        P = P[both].astype(np.float64)
        for k in (0, 1):
            y = S6.pair_from_poses(P, k)
            xs = x[both, 3 * k:3 * k + 3].astype(np.float64)
            eR = max(eR, float(np.max(np.abs(y[:, 0] - xs[:, 0]))))
            eA = max(eA, float(np.max(np.abs(S6.SIM.wrap(y[:, 1:] - xs[:, 1:])))))
    return eR, eA


def u84(rec, gr, runs):
    breaks = sum(S6.classifier_check(r) for r in runs)
    rec.check('U8.4a', "O8 classifier on U8.2's runs (breaks)", breaks, '0', breaks == 0)
    rng = np.random.default_rng(84)
    x0 = start_states(None, N_6D, rng)
    tot, pose_worst = 0, 0.0
    for s in CFG.SETS:
        st = S6.Stack6(GRID, s, dtype=np.float64)
        res = S6.rollout6(gr, x0, S6.team6(st), S6.bandit6(st), 6.0, record_every=5)
        eR, eA = pose_error(res)
        pose_worst = max(pose_worst, eR, eA)
        b = S6.classifier_check(res)
        tot += b
        u, c = np.unique(res['outcome'], return_counts=True)
        v0 = st.value(x0, 6.0)
        d = float(st.g.dR64)
        IN = (v0 < -d) if st.kind == 'reach' else (v0 > d)
        ins = np.isin(res['outcome'], list(s))
        rec.report('U8.4 %s outcomes (6D team vs 6D bandit)' % s, dict(zip(u.tolist(), c.tolist())))
        rec.report('U8.4 %s starts IN at one cell / in the set among them' % s, '%d / %d' % (IN.sum(), (IN & ins).sum()))
    rec.check('U8.4b', 'O8 classifier on 6D runs of the six sets (breaks)', tot, '0', tot == 0)
    rec.check('U8.5', 'recorded poses vs simulated pair states (R, wrapped angles)', pose_worst, '1e-5',
              pose_worst <= 1e-5, 'float32 frames; every frame while both attackers live')


def main():
    rec = C.Recorder('U8', 'sim6d.py: lookup, laws, rollout, stack (%s, float64)' % GRID)
    V, _, g = AC.snapshot(GRID, 'abc', 6.0, load=True)
    u81(rec, g, V)
    gr = S2.Gradients(AC.field())
    runs = u82(rec, gr)
    u83(rec, g)
    u84(rec, gr, runs)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
