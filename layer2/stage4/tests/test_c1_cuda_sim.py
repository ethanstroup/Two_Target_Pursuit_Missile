"""
test_c1_cuda_sim.py -- Layer 2, Stage 4, test C1: the CUDA variant of rhs_kernel (stage kernels, ghost
refresh kernels, stats kernel) in Numba's CUDA simulator, against the CPU build (tests/CRITERIA.md).

The simulator runs each kernel's Python arithmetic thread by thread, without FMA contraction, so the
results must be bitwise those of the CPU build.  Slow (about 0.6 ms per node per stage), hence the
tiny grids.  This checks the CUDA code's indexing and logic, not GPU arithmetic (test G1 on PACE).
"""

import os
os.environ['NUMBA_ENABLE_CUDASIM'] = '1'                  # before numba is imported anywhere

import sys                                                # noqa: E402
import time                                               # noqa: E402

import _common as C                                       # noqa: E402  (sets the import paths)
import numpy as np                                        # noqa: E402

import config as CFG                                      # noqa: E402
import ghosts as GH                                       # noqa: E402
import grid6d as G6                                       # noqa: E402
import rhs_kernel as RK                                   # noqa: E402
import rk3                                                # noqa: E402


def data(g, layout, seed):
    shape = g.shape if layout == 'full' else g.half_shape
    rng = np.random.default_rng(seed)
    V = rng.standard_normal(shape).astype(np.float32)
    OB = (rng.standard_normal(shape) - 0.5).astype(np.float32)
    return V, OB


def bitwise(a, b):
    return a.shape == b.shape and np.array_equal(np.ascontiguousarray(a).view(np.uint32),
                                                 np.ascontiguousarray(b).view(np.uint32))


def one_step(g, layout, role, ns_cpu, ns_cuda, seed):
    V, OB = data(g, layout, seed)
    cpu = rk3.CPUBackend(g, layout, role, V, OB, ns=ns_cpu)
    gpu = rk3.CUDABackend(g, layout, role, V, OB, ns=ns_cuda)
    dt = G6.dt(g)
    t0 = time.time()
    rk3.step(cpu, dt)
    rk3.step(gpu, dt)
    a, b = cpu.get_V(), gpu.get_V()
    return bitwise(a, b), int(np.sum(a.view(np.uint32) != b.view(np.uint32))), time.time() - t0


def main():
    rec = C.Recorder('C1', 'CUDA variant in the Numba CUDA simulator')
    from numba import cuda
    rec.report('simulator', 'NUMBA_ENABLE_CUDASIM=%s, cuda.is_available() %s' % (os.environ['NUMBA_ENABLE_CUDASIM'],
                                                                             cuda.is_available()))
    try:
        import numba_cuda
        rec.report('numba-cuda', numba_cuda.__version__)
    except Exception:                                      # noqa: BLE001
        rec.report('numba-cuda', 'not installed (numba built-in cuda)')
    ns_cpu = RK.build(np.float32, 'cpu')
    ns_cuda = RK.build(np.float32, 'cuda')
    gF, gH = G6.make((3, 6)), G6.make((3, 8))

    ok1, notes = True, []
    for role in (CFG.ROLE_TEAM, CFG.ROLE_BANDIT):
        ok, nd, w = one_step(gF, 'full', role, ns_cpu, ns_cuda, 10 + role)
        ok1 &= ok
        notes.append('role %d: %d differing nodes (%.0f s)' % (role, nd, w))
    rec.check('C1.1', 'one RK3 step, CUDABackend (simulator) == CPUBackend, full layout, grid (3, 6), both roles',
              'bitwise' if ok1 else 'differs', 'bitwise', ok1, '; '.join(notes))
    ok2, nd, w = one_step(gH, 'half', CFG.ROLE_BANDIT, ns_cpu, ns_cuda, 20)
    rec.check('C1.2', 'one RK3 step, half layout, grid (3, 8), bandit role', 'bitwise' if ok2 else 'differs',
              'bitwise', ok2, '%d differing nodes (%.0f s)' % (nd, w))

    ok3, notes = True, []
    for g, layout in ((gF, 'full'), (gH, 'half'), (gH, 'full')):
        V, OB = data(g, layout, 30)
        be = rk3.CUDABackend(g, layout, CFG.ROLE_TEAM, V, OB, ns=ns_cuda)
        be.refresh()
        ref = V.copy()
        (GH.refresh_full if layout == 'full' else GH.refresh_half)(ref)
        ok = bitwise(be.get_V(), ref)
        ok3 &= ok
        notes.append('%s %s %s' % (layout, (g.n_R, g.n_phi), ok))
    rec.check('C1.3', 'CUDA ghost refresh kernels == ghosts.refresh_full / refresh_half', 'bitwise' if ok3 else 'differs',
              'bitwise', ok3, '; '.join(notes))

    V, OB = data(gF, 'full', 40)
    V.reshape(-1)[[5, 77, 1234]] = np.nan
    be = rk3.CUDABackend(gF, 'full', CFG.ROLE_TEAM, V, OB, ns=ns_cuda)
    got = be.stats()
    want = (float(np.nanmin(V)), float(np.nanmax(V)), 3)
    ok4 = got == want
    rec.check('C1.4', 'CUDABackend.stats() == host (nanmin, nanmax, NaN count), 3 NaNs planted', str(got), 'exact '
              + str(want), ok4)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
