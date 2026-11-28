"""
check_gpu.py -- Layer 2, Stage 4.  The GPU check of the decisions doc section 9, run by check_gpu.sbatch.

  1. numba.cuda.is_available() and the device Numba sees.
  2. A trivial kernel (vector add) gives the right answer.
  3. The Stage 4 device functions compile for CUDA: weno5.build(float32, 'cuda') and
     hamiltonian.build(float32, 'cuda'), called from a kernel on random inputs, against their CPU
     builds.  Differences are reported, not scored: the GPU compiler may fuse multiply-adds, which
     changes the last bits.  rhs_kernel's tests will set the bound.
Exit code 0 if 1-3 run and the trivial kernel is exact.
"""

import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import numba                                            # noqa: E402
from numba import cuda                                  # noqa: E402


def diagnose():
    """Why Numba cannot use the GPU: the raw driver call, then Numba's own view."""
    import ctypes
    for k in ('CUDA_VISIBLE_DEVICES', 'LD_LIBRARY_PATH', 'CUDA_HOME', 'CUDA_PATH', 'NUMBA_CUDA_DRIVER',
              'NUMBA_ENABLE_CUDASIM', 'CONDA_PREFIX'):
        print('   env %s = %r' % (k, os.environ.get(k)))
    try:
        import numba_cuda
        print('   numba-cuda', numba_cuda.__version__, 'at', os.path.dirname(numba_cuda.__file__))
    except Exception as e:                                # noqa: BLE001
        print('   numba-cuda import failed:', repr(e))
    print('   numba.cuda module:', getattr(cuda, '__file__', '?'))
    # 1. the driver library directly, bypassing Numba
    try:
        lib = ctypes.CDLL('libcuda.so.1')
        rc = lib.cuInit(0)
        n = ctypes.c_int(-1)
        rc2 = lib.cuDeviceGetCount(ctypes.byref(n)) if rc == 0 else None
        print('   raw libcuda.so.1: cuInit -> %s, cuDeviceGetCount -> %s, count %d'
              ' (0 = success; 34 = stub library; 100 = no device; 999 = unknown)' % (rc, rc2, n.value))
    except OSError as e:
        print('   raw libcuda.so.1 not loadable:', e)
    # 2. which libcuda files the environment could shadow the driver with
    prefix = os.environ.get('CONDA_PREFIX', '')
    if prefix:
        for root, _, files in os.walk(prefix):
            for f in files:
                if f.startswith('libcuda.so'):
                    print('   in env:', os.path.join(root, f))
    # 3. Numba's own initialization error
    try:
        from numba.cuda.cudadrv import driver as drv
        err = getattr(drv.driver, 'initialization_error', None)
        print('   numba driver initialization_error:', repr(err))
        try:
            drv.driver.ensure_initialized() if hasattr(drv.driver, 'ensure_initialized') else drv.driver.cuInit(0)
        except Exception as e:                            # noqa: BLE001
            print('   numba driver init raised:', repr(e))
    except Exception as e:                                # noqa: BLE001
        print('   could not inspect numba driver:', repr(e))
    try:
        cuda.detect()
    except Exception as e:                                # noqa: BLE001
        print('   cuda.detect() raised:', repr(e))


def main():
    print('numba', numba.__version__)
    ok = cuda.is_available()
    print('1. cuda.is_available():', ok)
    if not ok:
        diagnose()
        return 1
    cuda.detect()
    if hasattr(cuda, 'get_current_device'):              # absent in the CUDA simulator
        dev = cuda.get_current_device()
        print('   device:', dev.name, '| compute capability', dev.compute_capability)

    # 2. trivial kernel
    @cuda.jit
    def add(a, b, out):
        i = cuda.grid(1)
        if i < out.size:
            out[i] = a[i] + b[i]

    n = 1 << 20
    a = np.random.default_rng(0).standard_normal(n).astype(np.float32)
    b = np.random.default_rng(1).standard_normal(n).astype(np.float32)
    out = cuda.device_array(n, np.float32)
    add[(n + 255) // 256, 256](cuda.to_device(a), cuda.to_device(b), out)
    exact = bool(np.array_equal(out.copy_to_host(), a + b))
    print('2. vector add exact:', exact)

    # 3. Stage 4 device functions
    import hamiltonian as HM
    import weno5 as W
    t0 = time.time()
    wg, wc = W.build(np.float32, 'cuda'), W.build(np.float32, 'cpu')
    hg, hc = HM.build(np.float32, 'cuda'), HM.build(np.float32, 'cpu')
    w5g, lfg = wg.weno5_lr, hg.lf_rate

    @cuda.jit
    def k_weno(v, h, left, right):
        i = cuda.grid(1)
        if i < left.size:
            left[i], right[i] = w5g(v[i, 0], v[i, 1], v[i, 2], v[i, 3], v[i, 4], v[i, 5], v[i, 6], h)

    @cuda.jit
    def k_rate(role, t, pl, pr, out):
        i = cuda.grid(1)
        if i < out.size:
            out[i] = lfg(role, t[i, 0], t[i, 1], t[i, 2], t[i, 3], t[i, 4], t[i, 5], t[i, 6], t[i, 7],
                         pl[i, 0], pl[i, 1], pl[i, 2], pl[i, 3], pl[i, 4], pl[i, 5],
                         pr[i, 0], pr[i, 1], pr[i, 2], pr[i, 3], pr[i, 4], pr[i, 5])

    w5c, lfc = wc.weno5_lr, hc.lf_rate

    @numba.njit
    def c_weno(v, h, left, right):
        for i in range(left.size):
            left[i], right[i] = w5c(v[i, 0], v[i, 1], v[i, 2], v[i, 3], v[i, 4], v[i, 5], v[i, 6], h)

    @numba.njit
    def c_rate(role, t, pl, pr, out):
        for i in range(out.size):
            out[i] = lfc(role, t[i, 0], t[i, 1], t[i, 2], t[i, 3], t[i, 4], t[i, 5], t[i, 6], t[i, 7],
                         pl[i, 0], pl[i, 1], pl[i, 2], pl[i, 3], pl[i, 4], pl[i, 5],
                         pr[i, 0], pr[i, 1], pr[i, 2], pr[i, 3], pr[i, 4], pr[i, 5])

    rng = np.random.default_rng(2)
    m = 200_000
    v = rng.uniform(-1, 1, (m, 7)).astype(np.float32)
    h = np.float32(0.15)
    lg, rg = cuda.device_array(m, np.float32), cuda.device_array(m, np.float32)
    k_weno[(m + 255) // 256, 256](cuda.to_device(v), h, lg, rg)
    lc, rc = np.empty(m, np.float32), np.empty(m, np.float32)
    c_weno(v, h, lc, rc)
    dl = max(np.abs(lg.copy_to_host() - lc).max(), np.abs(rg.copy_to_host() - rc).max())
    den = max(np.abs(lc).max(), np.abs(rc).max())
    same_w = np.mean(lg.copy_to_host().view(np.uint32) == lc.view(np.uint32))
    print('3a. WENO5 CUDA vs CPU: array-relative %.3e, bitwise share %.4f' % (dl / den, same_w))

    R = rng.uniform(0.15, 12, (m, 2)) * rng.choice([-1, 1], (m, 2))
    A = rng.uniform(-np.pi, np.pi, (m, 4))
    C1, C2 = np.cos(A[:, 0]) + np.cos(A[:, 1]), np.cos(A[:, 2]) + np.cos(A[:, 3])
    L1, L2 = (np.sin(A[:, 0]) + np.sin(A[:, 1])) / R[:, 0], (np.sin(A[:, 2]) + np.sin(A[:, 3])) / R[:, 1]
    t = np.stack([C1, L1, np.abs(C1), np.abs(L1) + 1, C2, L2, np.abs(C2), np.abs(L2) + 1], 1).astype(np.float32)
    pl = rng.standard_normal((m, 6)).astype(np.float32)
    pr = rng.standard_normal((m, 6)).astype(np.float32)
    for role, name in ((0, 'team'), (1, 'bandit')):
        og = cuda.device_array(m, np.float32)
        k_rate[(m + 255) // 256, 256](role, cuda.to_device(t), cuda.to_device(pl), cuda.to_device(pr), og)
        oc = np.empty(m, np.float32)
        c_rate(role, t, pl, pr, oc)
        g = og.copy_to_host()
        print('3b. min(0, H_hat) %s CUDA vs CPU: max abs %.3e (max |rate| %.3e), bitwise share %.4f'
              % (name, np.abs(g - oc).max(), np.abs(oc).max(), np.mean(g.view(np.uint32) == oc.view(np.uint32))))
    print('   compile + run %.1f s' % (time.time() - t0))
    return 0 if exact else 1


if __name__ == '__main__':
    sys.exit(main())
