"""
test_u2_weno5.py -- Layer 2, Stage 4, test U2: WENO5 against hj_reachability's WENO5 (tests/CRITERIA.md).

JAX runs in float32 (x64 off); this script does not import Layer 1's hji.py, which turns x64 on.
"""

import sys

import _common as C                                       # sets the import paths
import jax

jax.config.update('jax_enable_x64', False)

import jax.numpy as jnp                                   # noqa: E402
import numpy as np                                        # noqa: E402
from hj_reachability import boundary_conditions as BC     # noqa: E402
from hj_reachability.finite_differences import upwind_first as U   # noqa: E402

import config as CFG                                      # noqa: E402
import ell as E                                           # noqa: E402  (layer1/common)
import grid6d as G6                                       # noqa: E402
import weno5 as W                                         # noqa: E402

N_PER_KIND = 100


def hj_batch(X, h, periodic):
    bc = BC.periodic if periodic else BC.extrapolate
    f = jax.jit(jax.vmap(lambda v: U.WENO5(v, jnp.float32(h), bc)))
    l, r = f(jnp.asarray(X, dtype=jnp.float32))
    return np.asarray(l), np.asarray(r)


def arel(d, ref):
    """Array-relative error; inf if either array has a NaN, or if ref is all zero and d is not."""
    d, ref = np.asarray(d, np.float64), np.asarray(ref, np.float64)
    if not (np.all(np.isfinite(d)) and np.all(np.isfinite(ref))):
        return float('inf')
    return C.worst(C.ratio(np.max(np.abs(d - ref)), np.max(np.abs(ref))))


def main():
    rec = C.Recorder('U2', 'WENO5 against hj_reachability WENO5, float32')

    # U2.1 constants equal the library's
    chol_hj = np.linalg.cholesky(U._smoothness_indicator_quad_form(3))
    ok = (np.array_equal(W.C_DIFF, U._diff_coefficients(3)) and
          np.array_equal(W.C_IDEAL, U._substencil_coefficients(3)) and
          np.array_equal(W.CHOL, chol_hj) and W.WENO_EPS == U.WENO_EPS)
    rec.check('U2.1', 'derived constants == hj_reachability _diff_coefficients, _substencil_coefficients, '
              'chol(quad form), WENO_EPS', 'exact' if ok else 'MISMATCH', 'exact (float64)', ok)

    # U2.2 constants equal the textbook values
    eno = np.array([[1 / 3, -7 / 6, 11 / 6], [-1 / 6, 5 / 6, 1 / 3], [1 / 3, 5 / 6, -1 / 6], [11 / 6, -7 / 6, 1 / 3]])
    ideal = np.array([[0.1, 0.6, 0.3], [0.3, 0.6, 0.1]])
    js = np.array([[[4 / 3, -11 / 6], [-11 / 6, 10 / 3]],
                   [[4 / 3, -5 / 6], [-5 / 6, 4 / 3]],
                   [[10 / 3, -11 / 6], [-11 / 6, 4 / 3]]])
    e = max(np.abs(W.C_DIFF - eno).max(), np.abs(W.C_IDEAL - ideal).max(),
            np.abs(W.CHOL @ W.CHOL.swapaxes(-1, -2) - js).max())
    rec.check('U2.2', 'constants == ENO3 coefficients, ideal weights (0.1,0.6,0.3), Jiang-Shu forms (L L^T)',
              float(e), '1e-12', e <= 1e-12)

    # U2.3 random and structured data
    ns = W.build(np.float32, 'cpu')
    rng = np.random.default_rng(1119)
    worst, n_arrays, n_vals, n_bitwise = 0.0, 0, 0, 0
    worst_case = ''
    for name in CFG.GRIDS:
        g = G6.make(name)
        for periodic, n, h in ((True, g.n_phi, g.dphi), (False, g.n_Rt, g.dR)):
            q = np.arange(n)
            kinds = {
                'uniform': rng.uniform(-1, 1, (N_PER_KIND, n)),
                'scale1e-3': 1e-3 * rng.uniform(-1, 1, (N_PER_KIND, n)),
                'scale1e2': 1e2 * rng.uniform(-1, 1, (N_PER_KIND, n)),
                'smooth+noise': (np.sin(2 * np.pi * q / n + rng.uniform(0, 6.3, (N_PER_KIND, 1)))
                                 + 1e-3 * rng.standard_normal((N_PER_KIND, n))),
            }
            for kind, X in kinds.items():
                X = X.astype(np.float32)
                Lh, Rh = hj_batch(X, h, periodic)
                for i in range(X.shape[0]):
                    l, r = ns.line_lr(X[i], h, periodic)
                    err = max(arel(l, Lh[i]), arel(r, Rh[i]))
                    n_arrays += 1
                    n_vals += 2 * n
                    n_bitwise += int(np.sum(l.view(np.uint32) == Lh[i].view(np.uint32)) +
                                     np.sum(r.view(np.uint32) == Rh[i].view(np.uint32)))
                    if not err <= worst:
                        worst, worst_case = err, '%s %s %s n=%d' % (name, 'periodic' if periodic else 'extrapolate', kind, n)

    # every 1D line of ell_1 on the G20 pole grid, along each axis
    g = G6.make('G20')
    Rg, P1, P2 = np.meshgrid(g.R64, g.phi64, g.phi64, indexing='ij')
    ell = E.ell(Rg, P1, P2).astype(np.float32)
    n_ell = 0
    for axis, periodic, h in ((0, False, g.dR), (1, True, g.dphi), (2, True, g.dphi)):
        X = np.ascontiguousarray(np.moveaxis(ell, axis, -1).reshape(-1, ell.shape[axis]))
        Lh, Rh = hj_batch(X, h, periodic)
        for i in range(X.shape[0]):
            l, r = ns.line_lr(X[i], h, periodic)
            err = max(arel(l, Lh[i]), arel(r, Rh[i]))
            n_arrays += 1
            n_ell += 1
            n_vals += 2 * X.shape[1]
            n_bitwise += int(np.sum(l.view(np.uint32) == Lh[i].view(np.uint32)) +
                             np.sum(r.view(np.uint32) == Rh[i].view(np.uint32)))
            if not err <= worst:
                worst, worst_case = err, 'ell_1 G20 axis %d' % axis
    rec.check('U2.3', 'array-relative error, worst of %d arrays (%d lines of ell_1), left and right' % (n_arrays, n_ell),
              worst, '1e-6 each array', worst <= 1e-6, note='worst: %s' % (worst_case or 'all zero'))
    rec.report('bitwise identical outputs', '%d of %d (%.4f%%)' % (n_bitwise, n_vals, 100.0 * n_bitwise / n_vals))
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
