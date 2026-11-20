"""
test_u3_hamiltonian.py -- Layer 2, Stage 4, test U3: H and the Lax-Friedrichs rate (tests/CRITERIA.md).

JAX runs in float32 (x64 off).  The 6D dynamics class below is the section 3 system written in
hj_reachability's interface; ref_hjr.py will carry the production copy.
"""

import sys

import _common as C                                       # sets the import paths
import jax

jax.config.update('jax_enable_x64', False)

import hj_reachability as hj                              # noqa: E402
import jax.numpy as jnp                                   # noqa: E402
import numba                                              # noqa: E402
import numpy as np                                        # noqa: E402
from hj_reachability import time_integration as TI        # noqa: E402

import config as CFG                                      # noqa: E402
import grid6d as G6                                       # noqa: E402
import hamiltonian as HM                                  # noqa: E402

N = 100_000
ROLES = ((CFG.ROLE_TEAM, 'team reaches'), (CFG.ROLE_BANDIT, 'bandit reaches'))


class Pair6D(hj.ControlAndDisturbanceAffineDynamics):
    """x = (R1, phi1, psi1, R2, phi2, psi2); control (sigma_1, sigma_2); disturbance sigma_B."""

    def __init__(self, control_mode, disturbance_mode):
        super().__init__(control_mode, disturbance_mode,
                         hj.sets.Box(jnp.array([-1.0, -1.0]), jnp.array([1.0, 1.0])),
                         hj.sets.Box(jnp.array([-1.0]), jnp.array([1.0])))

    def open_loop_dynamics(self, state, time=0.0):
        R1, p1, s1, R2, p2, s2 = (state[i] for i in range(6))
        L1, C1 = jnp.sin(p1) + jnp.sin(s1), jnp.cos(p1) + jnp.cos(s1)
        L2, C2 = jnp.sin(p2) + jnp.sin(s2), jnp.cos(p2) + jnp.cos(s2)
        return jnp.array([-C1, L1 / R1, L1 / R1, -C2, L2 / R2, L2 / R2])

    def control_jacobian(self, state, time=0.0):
        return jnp.array([[0., 0.], [1., 0.], [0., 0.], [0., 0.], [0., 1.], [0., 0.]])

    def disturbance_jacobian(self, state, time=0.0):
        return jnp.array([[0.], [0.], [1.], [0.], [0.], [1.]])


DYN = {CFG.ROLE_TEAM: Pair6D('min', 'max'), CFG.ROLE_BANDIT: Pair6D('max', 'min')}


# ---------------------------------------------------------------------------
# Samples
# ---------------------------------------------------------------------------

def gradients(rng, n):
    p = rng.standard_normal((n, 6)) * 10.0 ** rng.uniform(-2, 2, (n, 6))
    z = rng.random(n) < 0.10                               # exact zeros in some components
    p[z] *= (rng.random((z.sum(), 6)) < 0.5)
    t = rng.random(n) < 0.05                               # sigma_B tie
    p[t, 5] = -p[t, 2]
    return p


def samples(seed=19):
    rng = np.random.default_rng(seed)
    R = rng.uniform(0.1, 12.0, (N, 2)) * rng.choice([-1.0, 1.0], (N, 2))
    A = rng.uniform(-np.pi, np.pi, (N, 4))
    x = np.stack([R[:, 0], A[:, 0], A[:, 1], R[:, 1], A[:, 2], A[:, 3]], 1).astype(np.float32)
    p = gradients(rng, N).astype(np.float32)
    pl = gradients(rng, N)
    pr = gradients(rng, N)
    m = rng.random((N, 6)) < 0.05                          # p_bar exactly 0 in some components
    pr[m] = -pl[m]
    return x, p, pl.astype(np.float32), pr.astype(np.float32)


def pair_terms(x, dtype):
    """C_i, LR_i per sample, computed as grid6d.pair_tables does, in `dtype`."""
    x = x.astype(dtype)
    C1 = np.cos(x[:, 1]) + np.cos(x[:, 2])
    C2 = np.cos(x[:, 4]) + np.cos(x[:, 5])
    LR1 = (np.sin(x[:, 1]) + np.sin(x[:, 2])) / x[:, 0]
    LR2 = (np.sin(x[:, 4]) + np.sin(x[:, 5])) / x[:, 3]
    return C1, LR1, C2, LR2


def brute(role, C1, LR1, C2, LR2, p, levels):
    """min over (s1, s2) of max over sB (team), or max-min (bandit), of p . f; also the other order."""
    p = p.astype(np.float64)
    vals = np.empty((p.shape[0], len(levels), len(levels), len(levels)))
    for i, s1 in enumerate(levels):
        for j, s2 in enumerate(levels):
            for k, sb in enumerate(levels):
                vals[:, i, j, k] = (-p[:, 0] * C1 + p[:, 1] * (LR1 + s1) + p[:, 2] * (LR1 + sb)
                                    - p[:, 3] * C2 + p[:, 4] * (LR2 + s2) + p[:, 5] * (LR2 + sb))
    flat = vals.reshape(p.shape[0], -1, len(levels))
    if role == CFG.ROLE_TEAM:
        return flat.max(2).min(1), flat.min(1).max(1)      # min-max, max-min
    return flat.min(2).max(1), flat.max(1).min(1)


def scale(C1, LR1, C2, LR2, p):
    F = np.stack([np.abs(C1), np.abs(LR1) + 1, np.abs(LR1) + 1, np.abs(C2), np.abs(LR2) + 1, np.abs(LR2) + 1], 1)
    return np.sum(np.abs(p.astype(np.float64)) * F, 1), F


# ---------------------------------------------------------------------------
# Kernel evaluated over arrays
# ---------------------------------------------------------------------------

def kernel_loops(ns):
    ham, lf = ns.ham, ns.lf_rate

    @numba.njit(cache=False)
    def H_all(role, C1, LR1, C2, LR2, p):
        out = np.empty(p.shape[0], dtype=p.dtype)
        for i in range(p.shape[0]):
            out[i] = ham(role, C1[i], LR1[i], C2[i], LR2[i], p[i, 0], p[i, 1], p[i, 2], p[i, 3], p[i, 4], p[i, 5])
        return out

    @numba.njit(cache=False)
    def rate_all(role, C1, LR1, aR1, aA1, C2, LR2, aR2, aA2, pl, pr):
        out = np.empty(pl.shape[0], dtype=pl.dtype)
        for i in range(pl.shape[0]):
            out[i] = lf(role, C1[i], LR1[i], aR1[i], aA1[i], C2[i], LR2[i], aR2[i], aA2[i],
                        pl[i, 0], pl[i, 1], pl[i, 2], pl[i, 3], pl[i, 4], pl[i, 5],
                        pr[i, 0], pr[i, 1], pr[i, 2], pr[i, 3], pr[i, 4], pr[i, 5])
        return out

    return H_all, rate_all


def hj_hamiltonian(role, x, p):
    dyn = DYN[role]
    f = jax.jit(jax.vmap(lambda s, g: dyn.hamiltonian(s, 0.0, 0.0, g)))
    return np.asarray(f(jnp.asarray(x), jnp.asarray(p)))


def hj_alpha(role, x):
    dyn = DYN[role]
    f = jax.jit(jax.vmap(lambda s: dyn.partial_max_magnitudes(s, 0.0, 0.0, None)))
    return np.asarray(f(jnp.asarray(x)))


def hj_rate(role, x, pl, pr):
    """-dvalues_dt of euler_step for a backward march (time_direction = -1), from the library's pieces."""
    dyn = DYN[role]
    td = jnp.float32(-1.0)
    signed = lambda s, t, v, g: td * dyn.hamiltonian(s, t, v, g)      # noqa: E731

    def one(s, l, r):
        a = dyn.partial_max_magnitudes(s, 0.0, 0.0, None)
        return TI.lax_friedrichs_numerical_hamiltonian(signed, s, 0.0, 0.0, l, r, a)

    lf = jax.jit(jax.vmap(one))(jnp.asarray(x), jnp.asarray(pl), jnp.asarray(pr))
    dvdt = -hj.solver.backwards_reachable_tube(td * lf)
    return np.asarray(-dvdt)


def main():
    rec = C.Recorder('U3', 'Hamiltonian and Lax-Friedrichs rate')
    x, p, pl, pr = samples()
    ns32, ns64 = HM.build(np.float32), HM.build(np.float64)
    H32, R32 = kernel_loops(ns32)
    H64, _ = kernel_loops(ns64)
    T64 = pair_terms(x, np.float64)
    T32 = pair_terms(x, np.float32)
    S, F = scale(*T64, p)
    pbar64 = (pl.astype(np.float64) + pr.astype(np.float64)) / 2
    a64 = np.stack([np.abs(T64[0]), np.abs(T64[1]) + 1, np.abs(T64[1]) + 1,
                    np.abs(T64[2]), np.abs(T64[3]) + 1, np.abs(T64[3]) + 1], 1)
    dp = pr.astype(np.float64) - pl.astype(np.float64)
    Sbar = scale(*T64, pbar64)[0] + 0.5 * np.sum(a64 * np.abs(dp), 1)

    w = {k: 0.0 for k in ('3.1', '3.2', '3.3', '3.4', '3.5', '3.6', '3.7')}
    neg_min, isaacs = np.inf, 0.0
    aR32, aA32 = [], []
    for i, (Cx, LRx) in enumerate(((T32[0], T32[1]), (T32[2], T32[3]))):
        a, b = G6.alpha_pair(Cx, LRx)
        aR32.append(a)
        aA32.append(b)
    for role, _ in ROLES:
        mm2, xm2 = brute(role, *T64, p, (-1.0, 1.0))
        mm5, _ = brute(role, *T64, p, (-1.0, -0.5, 0.0, 0.5, 1.0))
        w['3.1'] = C.worst(w['3.1'], C.ratio(mm5 - mm2, S))
        isaacs = C.worst(isaacs, C.ratio(mm2 - xm2, S))
        h64 = H64(role, *T64, p.astype(np.float64))
        w['3.2'] = C.worst(w['3.2'], C.ratio(h64 - mm2, S))
        h32 = H32(role, *T32, p)
        assert h32.dtype == np.float32
        w['3.3'] = C.worst(w['3.3'], C.ratio(h32.astype(np.float64) - mm2, S))
        # diagnostics for U3.3 (reported, not scored): split input rounding from arithmetic
        hround, _ = brute(role, *(v.astype(np.float64) for v in T32), p, (-1.0, 1.0))
        r33 = C.ratio(h32.astype(np.float64) - mm2, S)
        rec.report('%s U3.3 diagnostics: samples above 1e-5: %d of %d; worst sample %d, p = %s, C = (%.4e, %.4e)'
                   % (dict(ROLES)[role], int(np.sum(r33 > 1e-5)), N, int(np.argmax(r33)),
                      np.array2string(p[int(np.argmax(r33))], precision=4),
                      T64[0][int(np.argmax(r33))], T64[2][int(np.argmax(r33))]), '')
        rec.report('%s U3.3 arithmetic only: float32 kernel vs float64 H of the float32-rounded C, LR, err/scale'
                   % dict(ROLES)[role], C.worst(C.ratio(h32.astype(np.float64) - hround, S)))
        xx = x.astype(np.float64)
        Fc = np.stack([np.abs(np.cos(xx[:, 1])) + np.abs(np.cos(xx[:, 2])),
                       (np.abs(np.sin(xx[:, 1])) + np.abs(np.sin(xx[:, 2]))) / np.abs(xx[:, 0]) + 1,
                       (np.abs(np.sin(xx[:, 1])) + np.abs(np.sin(xx[:, 2]))) / np.abs(xx[:, 0]) + 1,
                       np.abs(np.cos(xx[:, 4])) + np.abs(np.cos(xx[:, 5])),
                       (np.abs(np.sin(xx[:, 4])) + np.abs(np.sin(xx[:, 5]))) / np.abs(xx[:, 3]) + 1,
                       (np.abs(np.sin(xx[:, 4])) + np.abs(np.sin(xx[:, 5]))) / np.abs(xx[:, 3]) + 1], 1)
        Sc = np.sum(np.abs(p.astype(np.float64)) * Fc, 1)
        rec.report('%s U3.3 against the input-rounding scale (|cos|+|cos| and (|sin|+|sin|)/|R|+1 per row)'
                   % dict(ROLES)[role], C.worst(C.ratio(h32.astype(np.float64) - mm2, Sc)))
        hh = hj_hamiltonian(role, x, p)
        assert hh.dtype == np.float32
        w['3.4'] = C.worst(w['3.4'], C.ratio(h32.astype(np.float64) - hh.astype(np.float64), S))
        ah = hj_alpha(role, x)
        ak = np.stack([aR32[0], aA32[0], aA32[0], aR32[1], aA32[1], aA32[1]], 1)
        w['3.5'] = C.worst(w['3.5'], C.ratio(ak.astype(np.float64) - ah, np.maximum(1.0, np.abs(ah))))
        hbar, _ = brute(role, *T64, pbar64, (-1.0, 1.0))
        rate64 = np.minimum(0.0, hbar + 0.5 * np.sum(a64 * dp, 1))
        rk = R32(role, T32[0], T32[1], aR32[0], aA32[0], T32[2], T32[3], aR32[1], aA32[1], pl, pr)
        assert rk.dtype == np.float32
        w['3.6'] = C.worst(w['3.6'], C.ratio(rk - rate64, Sbar))
        rh = hj_rate(role, x, pl, pr)
        w['3.7'] = C.worst(w['3.7'], C.ratio(rk.astype(np.float64) - rh, Sbar))
        neg = np.minimum(0.0, hbar - 0.5 * np.sum(a64 * dp, 1))
        neg_min = min(neg_min, C.worst(C.ratio(neg - rh, Sbar)))
        rec.report('%s: samples with zero scale (all gradient components 0)' % dict(ROLES)[role],
                   int(np.sum(S == 0)))
        rec.report('%s: max |H| over samples, max |rate|' % dict(ROLES)[role],
                   [float(np.max(np.abs(mm2))), float(np.max(np.abs(rate64)))])

    rec.check('U3.1', 'bang-bang: 5-level control grid == {-1,1}^3 brute force, both roles', w['3.1'], '1e-12',
              w['3.1'] <= 1e-12)
    rec.check('U3.2', 'kernel H float64 vs brute force, both roles', w['3.2'], '1e-12', w['3.2'] <= 1e-12)
    rec.check('U3.3', 'kernel H float32 vs float64 brute force, both roles', w['3.3'], '1e-5', w['3.3'] <= 1e-5)
    rec.check('U3.4', 'kernel H float32 vs hj_reachability hamiltonian (float32), both roles', w['3.4'], '1e-5',
              w['3.4'] <= 1e-5)
    rec.check('U3.5', 'kernel alpha float32 vs hj_reachability partial_max_magnitudes', w['3.5'], '1e-6',
              w['3.5'] <= 1e-6)
    rec.check('U3.6', 'kernel min(0, H_hat) float32 vs float64 formula, both roles', w['3.6'], '1e-5', w['3.6'] <= 1e-5)
    rec.check('U3.7', 'kernel min(0, H_hat) vs hj_reachability euler_step composition, both roles', w['3.7'], '1e-5',
              w['3.7'] <= 1e-5)
    rec.check('U3.8', 'negative control: reversed dissipation sign vs hj_reachability must FAIL 1e-5 (min over roles)',
              neg_min, '> 1e-5', neg_min > 1e-5)
    rec.report('Isaacs: |min-max - max-min| / scale, both roles', isaacs)
    rec.report('samples per role', N)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
