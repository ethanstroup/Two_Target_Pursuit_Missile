"""
test_k1_pair1_vs_3d.py -- Layer 2, Stage 4, test K1: the 6D kernel on a pair-1-only problem against
a 3D hj_reachability solve (tests/CRITERIA.md, Part 2).

The 6D problem is M5's reach-avoid problem on pair 1 (targets.pair1_reach_avoid), team role.  The
reference is hj_reachability 0.7.0 in float32 on a 3D grid built from grid6d's float32 coordinates,
with Layer 1's own reach-avoid settings (pole.reach_avoid_settings) at CFL 0.375, marched in the
same 0.25 intervals by hj.step.  hji.py turns x64 on when imported; it is turned off again here
before any JAX array exists, and the grid dtype is asserted.

Horizon: AE8900_K_TAU (default 1.0, the workspace horizon; the PACE confirmation run sets 2).
Grid: AE8900_K_GRID (default G20; anything else is a harness check, not the registered test).
"""

import os
import shutil
import sys
import tempfile
import time

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import grid6d as G6
import io6d
import march as MA
import rk3
import targets as TG

TAU = float(os.environ.get('AE8900_K_TAU', '1.0'))
GRID = os.environ.get('AE8900_K_GRID', 'G20')
REF_P2 = (3, 0, 0)                                        # pair-2 indices of the slice compared


def reference_3d(g, v3, o3, taus, log=print):
    """hj_reachability in float32 on the pair grid; returns {tau: V} at the interval ends and its dt."""
    import jax
    import hji                                             # noqa: F401  (layer1/common; enables x64)
    import pole                                            # layer1/M5
    jax.config.update('jax_enable_x64', False)
    import hj_reachability as hj
    import jax.numpy as jnp
    cv = (jnp.asarray(g.R), jnp.asarray(g.phi), jnp.asarray(g.phi))
    sp = (jnp.asarray(g.dR), jnp.asarray(g.dphi), jnp.asarray(g.dphi))
    states = jnp.stack(jnp.meshgrid(*cv, indexing='ij'), -1)
    domain = hj.sets.Box(lo=jnp.asarray([g.R[0], -np.pi, -np.pi], dtype=jnp.float32),
                         hi=jnp.asarray([CFG.R_MAX, np.pi, np.pi], dtype=jnp.float32))
    bcs = (hj.boundary_conditions.extrapolate, hj.boundary_conditions.periodic, hj.boundary_conditions.periodic)
    grid = hj.Grid(states, domain, cv, sp, bcs)
    assert grid.states.dtype == jnp.float32, grid.states.dtype
    dyn = hji.TwoTargetPursuit()
    ell2 = jnp.asarray(-o3)
    ss = pole.reach_avoid_settings(ell2).replace(CFL_number=CFG.CFL_3D_K1)
    V = jnp.asarray(v3)
    assert V.dtype == jnp.float32
    _, v1 = hj.time_integration.euler_step(ss, dyn, grid, jnp.float32(0.0), V, max_time_step=jnp.float32(-100.0))
    dt_hj = -float(_)
    out, tau, t0 = {}, 0.0, time.time()
    while tau < taus[-1] - 1e-12:
        nxt = min(tau + CFG.MARCH_INTERVAL, taus[-1])
        V = hj.step(ss, dyn, grid, -tau, V, -nxt, progress_bar=False)
        V.block_until_ready()
        tau = nxt
        out[round(tau, 6)] = np.asarray(V)
        log('   3D reference tau = %.2f  min V %+.5f  (%.1f s)' % (tau, float(out[round(tau, 6)].min()), time.time() - t0))
    return out, dt_hj, str(V.dtype)


def cert(V, d):
    return np.where(V < -d, -1, np.where(V > d, 1, 0))


def main():
    rec = C.Recorder('K1', 'Pair 1 only against hj_reachability 3D (%s, tau = %g)' % (GRID, TAU))
    g = C.make_grid(GRID)
    delta = CFG.delta(GRID) if GRID in CFG.GRIDS else float(g.dR64)
    gh = g.n_ghost
    taus = [CFG.MARCH_INTERVAL * (k + 1) for k in range(int(round(TAU / CFG.MARCH_INTERVAL)))]
    V0, OB, v3, o3 = TG.pair1_reach_avoid(g, 'full')
    rec.report('6D pair-1 slice of V(x,0) equals the 3D initial value (ghost rows by the pole rule)',
               bool(np.array_equal(V0[(slice(None),) * 3 + REF_P2].view(np.uint32), v3.view(np.uint32))))

    # the 6D march; at each interval end keep the compared slice and the pair-2 independence error
    keep, indep = {}, {}

    def on_interval(tau, m):
        V = m.be.get_V()
        ref = V[(slice(None),) * 3 + REF_P2]
        indep[round(tau, 6)] = C.worst(float(np.max(np.abs(V - ref[:, :, :, None, None, None]))))
        keep[round(tau, 6)] = ref.copy()

    tmp = tempfile.mkdtemp(prefix='k1_')
    try:
        be = rk3.CPUBackend(g, 'full', CFG.ROLE_TEAM, V0, OB)
        del V0
        m = MA.March(be, 'k1pair1', GRID, out_dir=tmp, snap_taus=(TAU,), checkpoint_s=0, log_every=50,
                     on_interval=on_interval)
        t0 = time.time()
        res = m.run(TAU)
        wall6 = time.time() - t0
        V = be.get_V()
        nan = int(np.isnan(V).sum())
        W = V.copy()
        TG.refresh(W, 'full')
        ghosts_ok = bool(np.array_equal(V.view(np.uint32), W.view(np.uint32)))
        del W
        A, meta = io6d.load(m.snapshot_path(TAU))
        snap_ok = bool(np.array_equal(A.view(np.uint32), V.view(np.uint32))) and abs(meta['tau'] - TAU) < 1e-12 \
            and meta['steps'] == res['steps']
        del A
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # the 3D reference
    t0 = time.time()
    ref, dt_hj, ref_dtype = reference_3d(g, v3, o3, taus)
    wall3 = time.time() - t0

    k11 = C.worst(*indep.values())
    rec.check('K1.1', '6D value independent of pair 2 (every node vs pair-2 indices %s), every interval end'
              % (REF_P2,), k11, 'exact (0)', k11 == 0)
    errs, cls, opp = [], 0, 0
    vmax = 0.0
    for tau in taus:
        a = keep[round(tau, 6)][gh:].astype(np.float64)
        b = ref[round(tau, 6)][gh:].astype(np.float64)
        e = C.worst(np.abs(a - b))
        errs.append(e)
        vmax = max(vmax, float(np.abs(b).max()))
        ca, cb = cert(a, delta), cert(b, delta)
        cls += int(np.sum(ca != cb))
        opp += int(np.sum(ca * cb < 0))
        rec.report('tau = %.2f: max |V6D - V3D| = %.3e (relative to max |V| %.3e); nodes above 1e-6: %d; '
                   'certified-class differences %d' % (tau, e, e / max(float(np.abs(b).max()), 1e-30),
                                                       int(np.sum(np.abs(a - b) > 1e-6)), int(np.sum(ca != cb))), '')
    k12 = C.worst(*errs)
    rec.check('K1.2', 'max |V6D - V3D| over real pair-1 rows, every interval end', k12, '1e-4 absolute', k12 <= 1e-4)
    rec.check('K1.3', 'certified class at delta = %.3f, every real pair-1 node and interval end' % delta, cls,
              '0 differences', cls == 0, 'opposite strict signs %d' % opp)
    rec.check('K1.4', 'no NaN; ghost rows = mirror (second refresh changes nothing); io6d snapshot reads back',
              'NaN %d, ghosts %s, snapshot %s' % (nan, ghosts_ok, snap_ok), 'bitwise', nan == 0 and ghosts_ok and snap_ok)
    rec.report('substeps per interval', [h['substeps'] for h in res['history']])
    rec.report('kernel dt %.9g; hj euler_step dt on the reference grid at CFL 0.375 %.9g (%s); relative difference'
               % (float(G6.dt(g)), dt_hj, ref_dtype), abs(float(G6.dt(g)) - dt_hj) / dt_hj)
    rec.report('seconds per 6D substep, last interval (the first includes compilation)',
               res['history'][-1]['s_per_substep'])
    rec.report('wall: 6D march %.0f s, 3D reference %.0f s' % (wall6, wall3), '')
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
