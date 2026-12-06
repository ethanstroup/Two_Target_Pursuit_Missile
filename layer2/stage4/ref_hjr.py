"""
ref_hjr.py -- Layer 2, Stage 4.  The 6D solve done by hj_reachability 0.7.0, as an independent
reference for the custom kernel (test K4, tests/CRITERIA.md Part 9).

The same problem as run_set.py in the full layout: grid6d's coordinates with the 3 pole ghost rows
per pair declared as ordinary grid rows (extrapolated in R at both ends, periodic in the angles, as
layer1/M5/pole.make_grid does in 3D), the six-state dynamics of decisions doc section 3 as a
ControlAndDisturbanceAffineDynamics (team: sigma_1, sigma_2 the control, sigma_B the disturbance),
Layer 1's reach-avoid settings (backwards_reachable_tube clip, then the obstacle max), and the pole
fill of both pairs after every step (pair 1 first, then pair 2, as ghosts.refresh_full).  Marched in
the same 0.25 intervals by hj.step.

    march(g, role, V0, obstacle, taus)   -> {tau: V (numpy)} at the requested interval ends, and dt

Precision follows the grid's dtype: hji.py turns jax_enable_x64 on when imported; for a float32
grid it is turned off again before any JAX array exists (K1's rule).
"""

import time

import numpy as np

import config as CFG


def _jax(dtype):
    import jax
    import hji                                             # noqa: F401  (layer1/common; enables x64)
    jax.config.update('jax_enable_x64', np.dtype(dtype) == np.float64)
    import hj_reachability as hj
    import jax.numpy as jnp
    return jax, hj, jnp


def dynamics(role, dtype=np.float64):
    """The 6D dynamics; role CFG.ROLE_TEAM (team minimizes: reach sets) or ROLE_BANDIT."""
    _, hj, jnp = _jax(dtype)

    class SixD(hj.ControlAndDisturbanceAffineDynamics):
        """x = (R_1, phi_1, psi_1, R_2, phi_2, psi_2); control (sigma_1, sigma_2), disturbance sigma_B."""

        def __init__(self, control_mode, disturbance_mode):
            one = jnp.ones(2)
            super().__init__(control_mode, disturbance_mode, hj.sets.Box(-one, one),
                             hj.sets.Box(-jnp.ones(1), jnp.ones(1)))

        def open_loop_dynamics(self, state, time=0.0):
            R1, p1, s1, R2, p2, s2 = (state[k] for k in range(6))
            L1 = (jnp.sin(p1) + jnp.sin(s1)) / R1
            L2 = (jnp.sin(p2) + jnp.sin(s2)) / R2
            return jnp.array([-(jnp.cos(p1) + jnp.cos(s1)), L1, L1, -(jnp.cos(p2) + jnp.cos(s2)), L2, L2])

        def control_jacobian(self, state, time=0.0):
            return jnp.array([[0.0, 0.0], [1.0, 0.0], [0.0, 0.0], [0.0, 0.0], [0.0, 1.0], [0.0, 0.0]])

        def disturbance_jacobian(self, state, time=0.0):
            return jnp.array([[0.0], [0.0], [1.0], [0.0], [0.0], [1.0]])

    if role == CFG.ROLE_TEAM:
        return SixD('min', 'max')
    return SixD('max', 'min')


def make_grid(g):
    """hj.Grid on grid6d's own coordinates (ghost rows included) in the grid's dtype."""
    _, hj, jnp = _jax(g.dtype)
    dt = jnp.float64 if np.dtype(g.dtype) == np.float64 else jnp.float32
    R, ph = jnp.asarray(g.R, dtype=dt), jnp.asarray(g.phi, dtype=dt)
    cv = (R, ph, ph, R, ph, ph)
    sp = tuple(jnp.asarray(s, dtype=dt) for s in (g.dR, g.dphi, g.dphi, g.dR, g.dphi, g.dphi))
    states = jnp.stack(jnp.meshgrid(*cv, indexing='ij'), -1)
    lo = jnp.asarray([g.R[0], -np.pi, -np.pi, g.R[0], -np.pi, -np.pi], dtype=dt)
    hi = jnp.asarray([CFG.R_MAX, np.pi, np.pi, CFG.R_MAX, np.pi, np.pi], dtype=dt)
    ex, pe = hj.boundary_conditions.extrapolate, hj.boundary_conditions.periodic
    grid = hj.Grid(states, hj.sets.Box(lo=lo, hi=hi), cv, sp, (ex, pe, pe, ex, pe, pe))
    assert grid.states.dtype == dt, grid.states.dtype
    return grid


def fill6(v, n_ghost=CFG.N_GHOST):
    """Pole ghost rows of both pairs (ghosts.refresh_full_np in JAX): pair 1, then pair 2."""
    import jax.numpy as jnp
    h = v.shape[1] // 2
    src = slice(2 * n_ghost - 1, n_ghost - 1, -1)
    v = v.at[:n_ghost].set(jnp.roll(jnp.roll(v[src], h, axis=1), h, axis=2))
    return v.at[:, :, :, :n_ghost].set(jnp.roll(jnp.roll(v[:, :, :, src], h, axis=4), h, axis=5))


def settings(obstacle):
    """Layer 1's reach-avoid update (pole.reach_avoid_settings) with the 6D fill."""
    import hj_reachability as hj
    import jax.numpy as jnp
    return hj.SolverSettings.with_accuracy(
        'very_high', hamiltonian_postprocessor=hj.solver.backwards_reachable_tube,
        value_postprocessor=lambda t, v: fill6(jnp.maximum(v, obstacle)))


def march(g, role, V0, obstacle, taus, log=print):
    """hj.step in 0.25 intervals to max(taus); returns ({tau: V}, dt of euler_step, wall s)."""
    _, hj, jnp = _jax(g.dtype)
    grid = make_grid(g)
    dyn = dynamics(role, g.dtype)
    ob = jnp.asarray(obstacle)
    ss = settings(ob)
    V = jnp.asarray(V0)
    assert V.dtype == grid.states.dtype, (V.dtype, grid.states.dtype)
    t_dt, _ = hj.time_integration.euler_step(ss, dyn, grid, 0.0 * V.dtype.type(1), V,
                                             max_time_step=V.dtype.type(-100.0))
    dt = -float(t_dt)
    want = {round(t, 6) for t in taus}
    out, tau, t0 = {}, 0.0, time.time()
    while tau < max(taus) - 1e-12:
        nxt = min(tau + CFG.MARCH_INTERVAL, max(taus))
        V = hj.step(ss, dyn, grid, -tau, V, -nxt, progress_bar=False)
        V.block_until_ready()
        tau = nxt
        if round(tau, 6) in want:
            out[round(tau, 6)] = np.asarray(V)
        log('   hj_reachability tau = %.2f  min V %+.6f  max V %+.6f  (%.0f s)'
            % (tau, float(jnp.min(V)), float(jnp.max(V)), time.time() - t0))
    return out, dt, time.time() - t0
