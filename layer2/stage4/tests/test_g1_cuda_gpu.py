"""
test_g1_cuda_gpu.py -- Layer 2, Stage 4, test G1: the CUDA variant of rhs_kernel on a real GPU against
the CPU build (tests/CRITERIA.md, Part 2).  Run on PACE by pace/g1_gpu.sbatch, after
pace/check_gpu.sbatch shows numba.cuda.is_available() True in s4.

NVVM compiles numba-cuda kernels with -fma=1 (FMA contraction on; numba-cuda 0.30.4 has no switch),
so the GPU agrees with the CPU build to round-off, not bitwise.  The ghost refresh is pure copying
and must be bitwise.  Needs the M5 continuation field (config.M5_OUT, or AE8900_M5_OUT) for G1.1.
"""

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

GRID = 'G20'
TAU_G13 = 0.5


def bitwise(a, b):
    return a.shape == b.shape and np.array_equal(np.ascontiguousarray(a).view(np.uint32),
                                                 np.ascontiguousarray(b).view(np.uint32))


def cert(V, d):
    return np.where(V < -d, -1, np.where(V > d, 1, 0))


def main():
    rec = C.Recorder('G1', 'CUDA variant on a GPU against the CPU build (%s)' % GRID)
    from numba import cuda
    if not cuda.is_available():
        rec.check('G1.0', 'numba.cuda.is_available()', False, 'True', False)
        return rec.finish()
    dev = cuda.get_current_device()
    rec.report('device', '%s, compute capability %s' % (dev.name.decode() if isinstance(dev.name, bytes) else dev.name,
                                                       dev.compute_capability))
    g = G6.make(GRID)
    delta = CFG.delta(GRID)
    ns_cpu, ns_gpu = RK.build(np.float32, 'cpu'), RK.build(np.float32, 'cuda')
    field = TG.load_field()
    dt = G6.dt(g)

    # G1.1 one step of set abce's initial data, both layouts
    worst11, notes = 0.0, []
    for layout in ('full', 'half'):
        V0, OB = TG.set_arrays('abce', g, layout, field=field)
        role = CFG.SETS['abce'][2]
        cpu = rk3.CPUBackend(g, layout, role, V0, OB, ns=ns_cpu)
        gpu = rk3.CUDABackend(g, layout, role, V0, OB, ns=ns_gpu)
        rk3.step(cpu, dt)
        rk3.step(gpu, dt)
        cuda.synchronize()
        e = C.max_abs_diff(cpu.get_V(), gpu.get_V())
        worst11 = C.worst(worst11, e)
        t0 = time.time()
        for _ in range(5):
            rk3.step(gpu, dt)
        cuda.synchronize()
        notes.append('%s: %.3e, GPU %.3f s per substep' % (layout, e, (time.time() - t0) / 5))
        del cpu, gpu, V0, OB
    rec.check('G1.1', 'one RK3 step of set abce on %s, GPU vs CPU, full and half layouts' % GRID, worst11,
              '1e-5 absolute', worst11 <= 1e-5, '; '.join(notes))

    # G1.2 ghost refresh kernels
    ok12, notes = True, []
    rng = np.random.default_rng(5)
    for layout in ('full', 'half'):
        shape = g.shape if layout == 'full' else g.half_shape
        V = rng.standard_normal(shape).astype(np.float32)
        be = rk3.CUDABackend(g, layout, CFG.ROLE_TEAM, V, V, ns=ns_gpu)
        be.refresh()
        ref = V.copy()
        (GH.refresh_full if layout == 'full' else GH.refresh_half)(ref)
        ok = bitwise(be.get_V(), ref)
        ok12 &= ok
        notes.append('%s %s' % (layout, ok))
        del be
    rec.check('G1.2', 'CUDA ghost refresh kernels == ghosts.py, %s, both layouts' % GRID, 'bitwise' if ok12 else 'differs',
              'bitwise', ok12, '; '.join(notes))

    # G1.3 K1's march to tau = 0.5, GPU vs CPU
    V0, OB, _v3, _o3 = TG.pair1_reach_avoid(g, 'full')
    out = {}
    for dev_name, ns in (('cpu', ns_cpu), ('gpu', ns_gpu)):
        be = rk3.make_backend(dev_name, g, 'full', CFG.ROLE_TEAM, V0, OB, ns=ns)
        m = MA.March(be, 'k1pair1', GRID, snap_taus=(), checkpoint_s=0, log_every=0, write=False)
        t0 = time.time()
        res = m.run(TAU_G13)
        out[dev_name] = (be.get_V().copy(), time.time() - t0, res)
        del be
    a, b = out['cpu'][0], out['gpu'][0]
    e13 = C.max_abs_diff(a, b)
    cls = int(np.sum(cert(a[g.n_ghost:, :, :, g.n_ghost:], delta) != cert(b[g.n_ghost:, :, :, g.n_ghost:], delta)))
    rec.check('G1.3', "K1's 6D march to tau = %g, GPU vs CPU: max |diff|; certified-class differences" % TAU_G13,
              e13 if cls == 0 else float('inf'), '1e-4 absolute; 0 class differences', e13 <= 1e-4 and cls == 0,
              'class differences %d' % cls)
    rec.report('G1.3 wall: CPU %.0f s, GPU %.0f s (both include compilation)' % (out['cpu'][1], out['gpu'][1]), '')
    rec.report('G1.3 GPU seconds per substep, last interval', out['gpu'][2]['history'][-1]['s_per_substep'])
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
