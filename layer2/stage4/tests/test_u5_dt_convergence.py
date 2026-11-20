"""
test_u5_dt_convergence.py -- Layer 2, Stage 4, test U5: the time step and WENO5 convergence
(tests/CRITERIA.md).

U5.2 builds Layer 1's own 3D pole grid and dynamics (pole.make_grid, hji.TwoTargetPursuit) and asks
hj_reachability's euler_step for its time step.  hji.py turns x64 on at import; this script turns it
off again before any array exists, so that solve is float32 like the kernel.
"""

import math
import sys

import _common as C                                       # sets the import paths
import numba
import numpy as np

import config as CFG
import grid6d as G6
import weno5 as W

DOC_SUBSTEPS = {'G30': 1787, 'G42': 3210, 'G50': 4676}   # decisions doc section 2 (to tau = 6)


@numba.njit(parallel=True, cache=False)
def max_rate_6d(s_pair_terms, dR, dphi):
    """max over every (pair-1 node, pair-2 node) of the six-term sum alpha_k / dx_k, float64."""
    aR, aA = s_pair_terms[0], s_pair_terms[1]
    m = aR.shape[0]
    best = np.zeros(m)
    for i in numba.prange(m):
        b = 0.0
        t1 = aR[i] / dR + aA[i] / dphi + aA[i] / dphi
        for j in range(m):
            v = t1 + aR[j] / dR + aA[j] / dphi + aA[j] / dphi
            if v > b:
                b = v
        best[i] = b
    return best.max()


def pair_alpha64(g):
    R = g.R64[:, None, None]
    ph = g.phi64[None, :, None]
    ps = g.phi64[None, None, :]
    aR = np.abs(np.cos(ph) + np.cos(ps)) * np.ones_like(R)
    aA = np.abs((np.sin(ph) + np.sin(ps)) / R) + 1.0
    return np.stack([aR.ravel(), aA.ravel()])


def hj_dt_3d(n_R, n_phi, cfl):
    import jax
    import hji                                             # layer1/common (enables x64 at import)
    import pole                                            # layer1/M5
    jax.config.update('jax_enable_x64', False)
    import hj_reachability as hj
    import jax.numpy as jnp
    grid = pole.make_grid(n_R, n_phi)
    assert grid.states.dtype == jnp.float32, grid.states.dtype
    ss = hj.SolverSettings.with_accuracy('very_high', hamiltonian_postprocessor=hj.solver.backwards_reachable_tube,
                                         CFL_number=cfl)
    v = jnp.zeros(grid.shape, dtype=jnp.float32)
    t1, _ = hj.time_integration.euler_step(ss, hji.TwoTargetPursuit(), grid, jnp.float32(0.0), v,
                                           max_time_step=jnp.float32(-100.0))
    return float(-t1), str(t1.dtype)


def orders(hs, es):
    """Observed orders; NaN (which fails every bound below) if an error is zero or not finite."""
    out = []
    for i in range(len(hs) - 1):
        a, b = float(es[i]), float(es[i + 1])
        ok = math.isfinite(a) and math.isfinite(b) and a > 0 and b > 0
        out.append(math.log(a / b) / math.log(hs[i] / hs[i + 1]) if ok else float('nan'))
    return out


def min_order(*vals):
    """Smallest order; -inf if any is NaN, so a NaN can never pass a lower bound."""
    return float('-inf') if any(math.isnan(v) for v in vals) else min(vals)


def main():
    rec = C.Recorder('U5', 'Time step and WENO5 convergence')

    # U5.1 and U5.2: the time step
    rel1, rel2 = 0.0, 0.0
    for name in ('G20', 'G30'):
        g = G6.make(name)
        dt = float(G6.dt(g))
        M = max_rate_6d(pair_alpha64(g), g.dR64, g.dphi64)
        dt_ref = 0.75 / M
        rel1 = C.worst(rel1, C.ratio(dt - dt_ref, dt_ref))
        dt_hj, dtype = hj_dt_3d(g.n_R, g.n_phi, CFG.CFL_3D_K1)
        rel2 = C.worst(rel2, C.ratio(dt - dt_hj, dt_hj))
        rec.report('%s dt: kernel %.9g, brute force %.9g, hj 3D at CFL 0.375 %.9g (%s)' % (name, dt, dt_ref, dt_hj, dtype),
                   '')
    rec.check('U5.1', 'grid6d dt vs 0.75 / max over every 6D node (float64 brute force), G20 and G30', rel1, '1e-6',
              rel1 <= 1e-6)
    rec.check('U5.2', 'grid6d 6D dt vs hj_reachability euler_step on the 3D pole grid at CFL 0.375, G20 and G30',
              rel2, '1e-6', rel2 <= 1e-6)
    for name in CFG.GRIDS:
        g = G6.make(name)
        dt = float(G6.dt(g))
        per, tot = G6.substeps(dt)
        rec.report('%s dt %.6f; substeps per 0.25: %d; to tau = 6: %d (doc section 2: %s); ceil(6/dt) = %d'
                   % (name, dt, per, tot, DOC_SUBSTEPS.get(name, 'small'), math.ceil(6.0 / dt)), '')

    ns64 = W.build(np.float64)
    ns32 = W.build(np.float32)

    # U5.3 non-periodic axis, f = exp(R/2), pole layout
    nRs = [21, 31, 41, 51, 101, 201, 401]
    hs, eL, eR, bL = [], [], [], []
    for n_R in nRs:
        dR = CFG.R_MAX / (n_R - 0.5)
        R = (np.arange(n_R + 3) - 2.5) * dR
        f, fp = np.exp(R / 2), 0.5 * np.exp(R / 2)
        l, r = ns64.line_lr(f, dR, False)
        inner = slice(3, len(R) - 3)
        hs.append(dR)
        eL.append(np.max(np.abs(l[inner] - fp[inner])))
        eR.append(np.max(np.abs(r[inner] - fp[inner])))
        bL.append(max(np.max(np.abs(l - fp)), np.max(np.abs(r - fp))))
    oL, oR = orders(hs, eL), orders(hs, eR)
    worst = min_order(oL[-2], oL[-1], oR[-2], oR[-1])
    rec.check('U5.3', 'order, exp(R/2), extrapolated axis, interior, 101->201 and 201->401, left and right', worst,
              '>= 4.5', worst >= 4.5)
    rec.report('U5.3 orders left  (21->31 ... 201->401)', [round(o, 3) for o in oL])
    rec.report('U5.3 orders right (21->31 ... 201->401)', [round(o, 3) for o in oR])
    rec.report('U5.3 errors left/right at n_R 401', [eL[-1], eR[-1]])
    rec.report('U5.3 orders of the max error including the end nodes', [round(o, 3) for o in orders(hs, bL)])

    # U5.4 periodic axis
    nps = [22, 30, 42, 50, 100, 200, 400]
    hs, eL, eR = [], [], []
    for n in nps:
        phi = -np.pi + 2 * np.pi * np.arange(n) / n
        f = np.sin(phi + 0.3) + 0.5 * np.cos(2 * phi)
        fp = np.cos(phi + 0.3) - np.sin(2 * phi)
        l, r = ns64.line_lr(f, 2 * np.pi / n, True)
        hs.append(2 * np.pi / n)
        eL.append(np.max(np.abs(l - fp)))
        eR.append(np.max(np.abs(r - fp)))
    oL, oR = orders(hs, eL), orders(hs, eR)
    worst = min_order(oL[-2], oL[-1], oR[-2], oR[-1])
    rec.check('U5.4', 'order, sin(phi+0.3) + cos(2 phi)/2, periodic, 100->200 and 200->400, left and right', worst,
              '>= 2.8', worst >= 2.8)
    rec.report('U5.4 orders left  (22->30 ... 200->400)', [round(o, 3) for o in oL])
    rec.report('U5.4 orders right (22->30 ... 200->400)', [round(o, 3) for o in oR])

    # report: float32 build on the production spacings
    for name in CFG.GRIDS:
        g = G6.make(name)
        f, fp = np.exp(g.R64 / 2), 0.5 * np.exp(g.R64 / 2)
        l, r = ns32.line_lr(f.astype(np.float32), g.dR, False)
        inner = slice(3, g.n_Rt - 3)
        eR32 = max(np.max(np.abs(l[inner] - fp[inner])), np.max(np.abs(r[inner] - fp[inner])))
        ph = g.phi64
        fa, fap = np.sin(ph + 0.3) + 0.5 * np.cos(2 * ph), np.cos(ph + 0.3) - np.sin(2 * ph)
        la, ra = ns32.line_lr(fa.astype(np.float32), g.dphi, True)
        ea = max(np.max(np.abs(la - fap)), np.max(np.abs(ra - fap)))
        rec.report('%s float32 build: max error exp(R/2) interior %.3e, periodic %.3e' % (name, eR32, ea), '')

    # U5.5 6D gather
    rng = np.random.default_rng(5)
    g = G6.make('G20')
    V = rng.standard_normal(g.shape, dtype=np.float32)
    nodes = np.stack([rng.integers(0, s, 20000) for s in g.shape], 1)
    ok, n_cmp = check_gather(ns32, V, g.shape, g.spacings, g.periodic, nodes)
    del V
    shape = (9, 6, 8, 7, 10, 4)
    per = (False, True, True, False, True, True)
    sp = tuple(np.float32(v) for v in (0.7, 0.3, 0.25, 0.9, 0.2, 1.1))
    V = rng.standard_normal(shape, dtype=np.float32)
    allnodes = np.stack([a.ravel() for a in np.meshgrid(*[np.arange(s) for s in shape], indexing='ij')], 1)
    ok2, n2 = check_gather(ns32, V, shape, sp, per, allnodes)
    rec.check('U5.5', '6D flat-array gather == 1D line routine, every axis (G20 random nodes; all nodes of %s)' % (shape,),
              '%d comparisons, %s' % (n_cmp + n2, 'bitwise equal' if ok and ok2 else 'MISMATCH'), 'bitwise', ok and ok2)
    return rec.finish()


def check_gather(ns, V, shape, spacings, periodic, nodes):
    strides = G6.c_strides(shape)
    flat = nodes @ np.array(strides, dtype=np.int64)
    Vf = V.ravel()
    ok, n = True, 0
    for ax in range(6):
        l6, r6 = ns.lr_at_nodes(Vf, flat, nodes[:, ax].astype(np.int64), shape[ax], strides[ax],
                                spacings[ax], periodic[ax])
        for i in range(nodes.shape[0]):
            idx = list(nodes[i])
            idx[ax] = slice(None)
            line = np.ascontiguousarray(V[tuple(idx)])
            l1, r1 = ns.line_lr(line, spacings[ax], periodic[ax])
            q = nodes[i, ax]
            ok &= (l1[q].view(np.uint32) == l6[i].view(np.uint32)) and (r1[q].view(np.uint32) == r6[i].view(np.uint32))
            n += 2
    return bool(ok), n


if __name__ == '__main__':
    sys.exit(main())
