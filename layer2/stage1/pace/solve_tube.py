"""
solve_tube.py -- Layer 2, Stage 1 prerequisite.  Cooperative tube V_co[h] on M5's pole grid.

    V_co[h](y, tau) = inf_{sigma_1, sigma_2} min_{t in [0, tau]} h(y(t))

Both turn controls are chosen by one minimizer, over all measurable control pairs, and the
trajectory is not stopped at any target (Formulation v0.3.1 section 7, bandit table).  It is M3's
single-target tube with the bandit's control switched from max to min; the pole fill follows every
step, as in every M5 pole solve.

    target   h                      bandit row   status
    ell1     ell_1                  B1           planned (StateReduction 4.3(e))
    vra1     V_RA1(., T_c)          B2           Formulation section 9 item 7: not yet decided
    negvra2  -V_RA2(., T_c)         B3           Formulation section 9 item 7: not yet decided

B1 is read as V_co[ell_1](pi_j, tau_1) > delta for each tau_1 <= tau, so the snapshots are kept
(every 0.25, as the M5 runs).

Usage (run from the folder that should receive m5_out/):
    LAYER1_POLE=1 python solve_tube.py n_R n_phi T_max target [ra_tag]
    ra_tag: the V_RA1 run whose snapshot at T_c = 6 is h for vra1 / negvra2, e.g. 101x102_T10_pole
Writes m5_out/VCO_<target>_<grid>_T<T>_pole.npy, VCOsnap_<...>.npz and vco_<...>.json.
"""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
M5 = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'layer1', 'M5'))
sys.path.insert(0, M5)
sys.path.insert(0, os.path.join(M5, '..', 'common'))

import hji                      # noqa: E402  (enables jax x64 before any array exists)
import jax.numpy as jnp         # noqa: E402
import pole                     # noqa: E402
import reach_avoid as RA        # noqa: E402

T_C = 6.0


def cooperative_dynamics():
    """D&S dynamics with both sigma_1 and sigma_2 minimizing."""
    return hji.TwoTargetPursuit(control_mode='min', disturbance_mode='min')


def target_function(grid, target, ra_tag=None, out_dir=RA.OUT):
    """h on the full pole grid (ghost rows included and mirrored)."""
    if target == 'ell1':
        return pole.fill(RA.ell1_on_grid(grid))
    z = np.load(os.path.join(out_dir, 'VRAsnap_%s.npz' % ra_tag))
    V = jnp.asarray(z['%.3f' % T_C], jnp.float64)
    if V.shape != grid.shape:
        raise ValueError('%s has shape %s, grid %s' % (ra_tag, V.shape, grid.shape))
    if target == 'vra1':
        return V
    if target == 'negvra2':
        return -jnp.swapaxes(V, 1, 2)        # S commutes with the pole map, so the ghost rows stay mirrored
    raise ValueError(target)


def checks(grid, h, V, snaps):
    """V_co <= h everywhere; nonincreasing in tau; ghost rows mirrored."""
    hv = np.asarray(h)
    keys = sorted(snaps, key=float)
    mono = max(float((snaps[b].astype(float) - snaps[a]).max()) for a, b in zip(keys[:-1], keys[1:]))
    return dict(max_V_minus_h=float((np.asarray(V) - hv).max()), max_increase=mono,
                ghost_residual=pole.ghost_residual(V))


def main():
    if not RA.POLE:
        sys.exit('set LAYER1_POLE=1: the tube is solved on the pole grid')
    n_R, n_phi, T_max, target = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    ra_tag = sys.argv[5] if len(sys.argv) > 5 else None
    if target != 'ell1' and ra_tag is None:
        sys.exit('target %s needs the V_RA1 run tag' % target)
    tag = '%s_%dx%d_T%g_pole' % (target, n_R, n_phi, T_max)
    grid = pole.make_grid(n_R, n_phi)
    h = target_function(grid, target, ra_tag)
    ss = pole.single_target_settings()
    print('cooperative tube %s  grid %dx%dx%d  T_max %g' % (tag, n_R, n_phi, n_phi, T_max))
    V, t_arr, taus, frac, moved, snaps, wall = RA.march(grid, cooperative_dynamics(), ss, h, T_max)
    ck = checks(grid, h, V, snaps)
    print('   march %.0f s; {V_co <= 0} share %.4f at tau = %g; checks %s' % (wall, frac[-1], T_max, ck))
    os.makedirs(RA.OUT, exist_ok=True)
    np.save('%s/VCO_%s.npy' % (RA.OUT, tag), np.asarray(V))
    np.savez('%s/VCOsnap_%s.npz' % (RA.OUT, tag), **snaps)
    diag = dict(target=target, ra_tag=ra_tag, n_R=n_R, n_phi=n_phi, T_max=T_max, wall_s=wall,
                taus=taus.tolist(), frac=frac.tolist(), checks=ck, T_c=T_C,
                R_nodes=np.asarray(grid.coordinate_vectors[0]).tolist())
    json.dump(diag, open('%s/vco_%s.json' % (RA.OUT, tag), 'w'), indent=1)
    print('   wrote %s/{VCO_,VCOsnap_,vco_}%s' % (RA.OUT, tag))


if __name__ == '__main__':
    main()
