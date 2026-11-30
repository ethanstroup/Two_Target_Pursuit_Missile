"""
test_g2_float64_gpu.py -- Layer 2, Stage 4, test G2: the float64 build on a real GPU (tests/CRITERIA.md,
Part 3).  Run on PACE by pace/h200_f64.sbatch.

G2.1-G2.3 are G1 in float64 (GPU against the float64 CPU build).  G2.4 and G2.5 repeat K2 and K3 on the
GPU in float64, to tau = 2, with float64 bounds.  NVVM contracts multiply-adds on the GPU (-fma=1), so
GPU and CPU agree to round-off, not bitwise; the ghost refresh is pure copying and must be bitwise.
Needs the M5 continuation field (AE8900_M5_OUT).

AE8900_G2_HARNESS=1: harness check only (CPU backend in place of the GPU, a 7x10 grid, tau 0.25 and
0.5); scores nothing that counts.
"""

import os
import sys
import time

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import ghosts as GH
import grid6d as G6
import march as MA
import rhs_kernel as RK
import rk3
import targets as TG

HARNESS = os.environ.get('AE8900_G2_HARNESS') == '1'
GRID = '7x10' if HARNESS else 'G20'
TAU_G23 = 0.25 if HARNESS else 0.5
TAU_K = 0.5 if HARNESS else 2.0
DT = np.float64


def make_grid():
    spec = GRID if GRID in CFG.GRIDS else tuple(int(v) for v in GRID.split('x'))
    return G6.make(spec, dtype=DT)


def cert(V, d):
    return np.where(V < -d, -1, np.where(V > d, 1, 0))


def bitwise(a, b):
    return a.shape == b.shape and np.array_equal(np.ascontiguousarray(a).view(np.uint64),
                                                 np.ascontiguousarray(b).view(np.uint64))


def quiet(*_):
    pass


def march(be, name, tau, on_interval=None):
    m = MA.March(be, name, GRID, snap_taus=(), checkpoint_s=0, log_every=0, write=False, log=quiet,
                 on_interval=on_interval)
    t0 = time.time()
    res = m.run(tau)
    return res, time.time() - t0


def g21_one_step(g, field, ns_cpu, ns_gpu, dev):
    worst, notes = 0.0, []
    role = CFG.SETS['abce'][2]
    for layout in ('full', 'half'):
        V0, OB = TG.set_arrays('abce', g, layout, field=field)
        cpu = rk3.CPUBackend(g, layout, role, V0, OB, ns=ns_cpu)
        gpu = rk3.make_backend(dev, g, layout, role, V0, OB, ns=ns_gpu)
        dt = G6.dt(g)
        rk3.step(cpu, dt)
        rk3.step(gpu, dt)
        gpu.sync()
        e = C.max_abs_diff(cpu.get_V(), gpu.get_V())
        worst = C.worst(worst, e)
        t0 = time.time()
        for _ in range(5):
            rk3.step(gpu, dt)
        gpu.sync()
        notes.append('%s: %.3e, %.3f s per substep' % (layout, e, (time.time() - t0) / 5))
        del cpu, gpu, V0, OB
    return worst, '; '.join(notes)


def g22_refresh(g, ns_gpu, dev):
    ok_all, notes = True, []
    rng = np.random.default_rng(7)
    for layout in ('full', 'half'):
        shape = g.shape if layout == 'full' else g.half_shape
        V = rng.standard_normal(shape)
        be = rk3.make_backend(dev, g, layout, CFG.ROLE_TEAM, V, V, ns=ns_gpu)
        be.refresh()
        ref = V.copy()
        (GH.refresh_full if layout == 'full' else GH.refresh_half)(ref)
        ok = bitwise(be.get_V(), ref)
        ok_all &= ok
        notes.append('%s %s' % (layout, ok))
        del be
    return ok_all, '; '.join(notes)


def g23_k1_march(g, ns_cpu, ns_gpu, dev, delta):
    V0, OB, _v3, _o3 = TG.pair1_reach_avoid(g, 'full')
    out = {}
    for name, d, ns in (('cpu', 'cpu', ns_cpu), ('gpu', dev, ns_gpu)):
        be = rk3.make_backend(d, g, 'full', CFG.ROLE_TEAM, V0, OB, ns=ns)
        res, wall = march(be, 'k1pair1', TAU_G23)
        out[name] = (be.get_V().copy(), wall)
        del be
    a, b = out['cpu'][0], out['gpu'][0]
    gh = g.n_ghost
    cls = int(np.sum(cert(a[gh:, :, :, gh:], delta) != cert(b[gh:, :, :, gh:], delta)))
    nan = int(np.isnan(a).sum() + np.isnan(b).sum())
    return C.max_abs_diff(a, b), cls, nan, 'wall CPU %.0f s, GPU %.0f s' % (out['cpu'][1], out['gpu'][1])


def g24_half_vs_full(g, field, ns_gpu, dev, delta, rec):
    rho, kind, role = CFG.SETS['abce']
    h1 = g.n_phi // 2 + 1
    seen = {'full': {}, 'half': {}}
    for layout in ('full', 'half'):
        V0, OB = TG.set_arrays('abce', g, layout, field=field)
        be = rk3.make_backend(dev, g, layout, role, V0, OB, ns=ns_gpu)
        del V0, OB

        def on_interval(tau, m, layout=layout):
            V = m.be.get_V()
            seen[layout][round(tau, 6)] = (V[:, :h1].copy() if layout == 'full' else V.copy()), int(np.isnan(V).sum())

        res, wall = march(be, 'abce', TAU_K, on_interval)
        rec.report('G2.4 %s solve: %d substeps, %.0f s, %.3f s per substep (last interval)'
                   % (layout, res['steps'], wall, res['history'][-1]['s_per_substep']), '')
        del be
    worst, nan = 0.0, 0
    for tau in sorted(seen['full']):
        F, nf = seen['full'][tau]
        H, nh = seen['half'][tau]
        e = C.max_abs_diff(H, F)
        worst = C.worst(worst, e)
        nan += nf + nh
        rec.report('G2.4 tau = %.2f: max |V_half - V_full| = %.3e' % (tau, e), '')
    last = max(seen['full'])
    gh = g.n_ghost
    F, H = seen['full'][last][0][gh:, :, :, gh:], seen['half'][last][0][gh:, :, :, gh:]
    cls = int(np.sum(cert(F, delta) != cert(H, delta)))
    return worst, cls, nan


def g25_symmetry(g, field, ns_gpu, dev, rec):
    worst_p, worst_r, nan, per_set = 0.0, 0.0, 0, []
    for s in CFG.SETS:
        rho, kind, role = CFG.SETS[s]
        V0, OB = TG.set_arrays(s, g, 'full', field=field)
        be = rk3.make_backend(dev, g, 'full', role, V0, OB, ns=ns_gpu)
        del V0, OB
        seen = {}

        def on_interval(tau, m):
            V = m.be.get_V()
            seen[round(tau, 6)] = (C.max_abs_diff(V, C.p_image(V)), C.max_abs_diff(V, C.rf_image(V)),
                                   int(np.isnan(V).sum()))

        res, wall = march(be, s, TAU_K, on_interval)
        p = C.worst(*[v[0] for v in seen.values()])
        r = C.worst(*[v[1] for v in seen.values()])
        worst_p, worst_r = C.worst(worst_p, p), C.worst(worst_r, r)
        nan += sum(v[2] for v in seen.values())
        per_set.append('%s P %.1e Rf %.1e' % (s, p, r))
        rec.report('G2.5 %s (%s, %s): %s; %d substeps, %.0f s'
                   % (s, rho, kind, '; '.join('tau %.2f P %.3e Rf %.3e' % (t, a, b) for t, (a, b, _n)
                                             in sorted(seen.items())), res['steps'], wall), '')
        del be
    return worst_p, worst_r, nan, ', '.join(per_set)


def main():
    rec = C.Recorder('G2', 'float64 build on a GPU (%s)%s' % (GRID, ' HARNESS CHECK ONLY' if HARNESS else ''))
    if HARNESS:
        dev = 'cpu'
        rec.report('HARNESS CHECK ONLY', 'CPU backend in place of the GPU; grid %s; nothing here counts' % GRID)
    else:
        from numba import cuda
        if not cuda.is_available():
            rec.check('G2.0', 'numba.cuda.is_available()', False, 'True', False)
            return rec.finish()
        dev = 'gpu'
        d = cuda.get_current_device()
        rec.report('device', '%s, compute capability %s' % (d.name.decode() if isinstance(d.name, bytes) else d.name,
                                                           d.compute_capability))
    g = make_grid()
    delta = CFG.delta(GRID) if GRID in CFG.GRIDS else float(g.dR64)
    ns_cpu = RK.build(DT, 'cpu')
    ns_gpu = ns_cpu if HARNESS else RK.build(DT, 'cuda')
    field = TG.load_field()

    e1, note = g21_one_step(g, field, ns_cpu, ns_gpu, dev)
    rec.check('G2.1', 'one RK3 step of set abce, float64, GPU vs CPU, full and half layouts', e1, '1e-12 absolute',
              e1 <= 1e-12, note)
    ok2, note = g22_refresh(g, ns_gpu, dev)
    rec.check('G2.2', 'CUDA ghost refresh kernels == ghosts.py, float64, both layouts', 'bitwise' if ok2 else 'differs',
              'bitwise', ok2, note)
    e3, cls3, nan3, note = g23_k1_march(g, ns_cpu, ns_gpu, dev, delta)
    rec.check('G2.3', "K1's 6D march to tau = %g, float64, GPU vs CPU: max |diff|; certified-class differences"
              % TAU_G23, e3 if cls3 == 0 else float('inf'), '1e-10 absolute; 0 class differences',
              e3 <= 1e-10 and cls3 == 0, 'class differences %d; %s' % (cls3, note))
    e4, cls4, nan4 = g24_half_vs_full(g, field, ns_gpu, dev, delta, rec)
    rec.check('G2.4', 'K2 on the GPU, float64, set abce to tau = %g: max |V_half - V_full|, every stored node and '
              'interval end; certified-class differences at the end' % TAU_K, e4 if cls4 == 0 else float('inf'),
              '1e-10 absolute; 0 class differences', e4 <= 1e-10 and cls4 == 0, 'class differences %d' % cls4)
    p5, r5, nan5, note = g25_symmetry(g, field, ns_gpu, dev, rec)
    w5 = C.worst(p5, r5)
    rec.check('G2.5', 'K3 on the GPU, float64, six sets to tau = %g: P and Rf asymmetry, worst set and interval end'
              % TAU_K, w5, '1e-10 absolute', w5 <= 1e-10, 'P %.3e, Rf %.3e; %s' % (p5, r5, note))
    nan = nan3 + nan4 + nan5
    rec.check('G2.6', 'no NaN in any solve at any interval end', nan, 'exact (0)', nan == 0)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
