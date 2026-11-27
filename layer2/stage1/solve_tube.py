"""
solve_tube.py -- Layer 2, Stage 1 prerequisite.  Cooperative tube V_co[h] on M5's pole grid.
Run it with LAYER1_POLE=1 set in the shell, from any folder.

    V_co[h](y, tau) = inf_{sigma_1, sigma_2} min_{t in [0, tau]} h(y(t))

Both turn controls are chosen by one minimizer, over all measurable control pairs, and the
trajectory is not stopped at any target (Formulation v0.4 section 7, bandit table).  It is M3's
single-target tube with the bandit's control switched from max to min; the pole fill follows every
step, as in every M5 pole solve.

    target   h                      bandit row   tau_1 read          horizon needed
    ell1     ell_1                  B1           <= tau              tau (solved to 12)
    vra1     V_RA1(., T_c)          B2           <= min(tau, T_c)    6
    negvra2  -V_RA2(., T_c)         B3           <= min(tau, T_c)    6

Each row is read as V_co[h](pi_j, tau_1) > delta for each tau_1, so the snapshots are kept (every
0.25, as the M5 runs).

Usage:
    python solve_tube.py n_R n_phi T_max target [ra_tag] [--src DIR] [--out DIR]
    ra_tag: the V_RA1 run whose snapshot at T_c = 6 is h for vra1 / negvra2, e.g. 101x102_T12_pole
    --src: folder holding VRAsnap_<ra_tag>.npz; --out: folder for the outputs.  Both default to
    layer1/M5/m5_out/m5_out_V1_pole, where Stage 1 reads them.
Writes VCO_<target>_<grid>_T<T>_pole.npy, VCOsnap_<...>.npz and vco_<...>.json.
"""

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
M5 = os.path.normpath(os.path.join(HERE, '..', '..', 'layer1', 'M5'))
M5_OUT = os.path.join(M5, 'm5_out', 'm5_out_V1_pole')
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


def target_function(grid, target, ra_tag=None, src=M5_OUT):
    """h on the full pole grid (ghost rows included and mirrored)."""
    if target == 'ell1':
        return pole.fill(RA.ell1_on_grid(grid))
    z = np.load(os.path.join(src, 'VRAsnap_%s.npz' % ra_tag))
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
    ap = argparse.ArgumentParser(description='Cooperative tube V_co[h] on the pole grid.')
    ap.add_argument('n_R', type=int)
    ap.add_argument('n_phi', type=int)
    ap.add_argument('T_max', type=float)
    ap.add_argument('target', choices=('ell1', 'vra1', 'negvra2'))
    ap.add_argument('ra_tag', nargs='?')
    ap.add_argument('--src', default=M5_OUT)
    ap.add_argument('--out', default=M5_OUT)
    a = ap.parse_args()
    if not RA.POLE:
        sys.exit('set LAYER1_POLE=1: the tube is solved on the pole grid')
    if a.target != 'ell1' and a.ra_tag is None:
        sys.exit('target %s needs the V_RA1 run tag' % a.target)
    tag = '%s_%dx%d_T%g_pole' % (a.target, a.n_R, a.n_phi, a.T_max)
    grid = pole.make_grid(a.n_R, a.n_phi)
    h = target_function(grid, a.target, a.ra_tag, a.src)
    ss = pole.single_target_settings()
    print('cooperative tube %s  grid %dx%dx%d  T_max %g' % (tag, a.n_R, a.n_phi, a.n_phi, a.T_max))
    V, t_arr, taus, frac, moved, snaps, wall = RA.march(grid, cooperative_dynamics(), ss, h, a.T_max)
    ck = checks(grid, h, V, snaps)
    print('   march %.0f s; {V_co <= 0} share %.4f at tau = %g; checks %s' % (wall, frac[-1], a.T_max, ck))
    os.makedirs(a.out, exist_ok=True)
    np.save(os.path.join(a.out, 'VCO_%s.npy' % tag), np.asarray(V))
    np.savez(os.path.join(a.out, 'VCOsnap_%s.npz' % tag), **snaps)
    diag = dict(target=a.target, ra_tag=a.ra_tag, n_R=a.n_R, n_phi=a.n_phi, T_max=a.T_max,
                wall_s=wall, taus=taus.tolist(), frac=frac.tolist(), checks=ck, T_c=T_C, pole=True,
                R_nodes=np.asarray(grid.coordinate_vectors[0]).tolist())
    json.dump(diag, open(os.path.join(a.out, 'vco_%s.json' % tag), 'w'), indent=1)
    print('   wrote %s/{VCO_,VCOsnap_,vco_}%s' % (a.out, tag))


if __name__ == '__main__':
    main()
