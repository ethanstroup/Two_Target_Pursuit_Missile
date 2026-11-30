"""
rk3.py -- Layer 2, Stage 4.  One TVD-RK3 step of the 6D update, and the CPU and CUDA backends that
hold the arrays and launch the stage kernels.

THE STEP (decisions doc section 3; hj_reachability 0.7.0 third_order_total_variation_diminishing_
runge_kutta with backwards_reachable_tube and Layer 1's value postprocessor fill(max(v, obstacle))):
    U1 = V + dt min(0, H_hat(V))
    U2 = 3/4 V + 1/4 (U1 + dt min(0, H_hat(U1)))
    V  = max(1/3 V + 2/3 (U2 + dt min(0, H_hat(U2))), obstacle)        (in place into V)
    refresh the pole ghost rows of V
The Hamiltonian is clipped at every stage; the obstacle and the ghost refresh run once per full step.
Ghost rows are evaluated by the PDE at every stage like any row.  Four arrays: V, U1, U2, obstacle.
dt is the substep's own (march.py shortens the last substep of each 0.25 interval); it is cast to
the build dtype, so a float32 build never sees a float64 scalar.

BACKENDS.  Both hold V, U1, U2, obstacle in the stored layout ('full' or 'half') and expose
    step(dt)       one full step as above
    get_V()        V as a host numpy array in the layout's 6D shape (a copy on CUDA)
    set_V(A)       load V from a host array
    stats()        (min V, max V, NaN count) over every stored node
    sync()         wait for queued device work (CUDA); a no-op on the CPU
CPUBackend uses rhs_kernel's Numba CPU drivers and ghosts.py's Numba refresh.  CUDABackend uses
rhs_kernel's CUDA kernels; it runs on a GPU, or in Numba's CUDA simulator when
NUMBA_ENABLE_CUDASIM=1 is set before numba is imported.
"""

import numpy as np

import config as CFG
import ghosts as GH
import rhs_kernel as RK


def step(be, dt):
    """One full RK3 step on a backend's arrays."""
    be.stage(1, dt)
    be.stage(2, dt)
    be.stage(3, dt)
    be.refresh()


class _Base:
    def __init__(self, g, layout, role, V0, obstacle):
        if layout not in RK.LAYOUTS:
            raise ValueError(layout)
        shape = g.shape if layout == 'full' else g.half_shape
        for name, A in (('V0', V0), ('obstacle', obstacle)):
            if A.shape != shape or A.dtype != g.dtype:
                raise ValueError('%s: %s %s, layout %s needs %s %s' % (name, A.shape, A.dtype, layout, shape, g.dtype))
        self.g, self.layout, self.role, self.shape = g, layout, int(role), shape
        self.t = g.dtype.type
        self.tables = RK.flat_tables(g)
        self.consts = (g.dR, g.dphi, g.n_Rt, g.n_phi)

    def step(self, dt):
        step(self, dt)

    def sync(self):
        """Wait for queued device work (CUDA launches are asynchronous); a no-op on the CPU."""


class CPUBackend(_Base):
    """Numba CPU (njit, parallel) backend."""

    name = 'cpu'

    def __init__(self, g, layout, role, V0, obstacle, ns=None):
        super().__init__(g, layout, role, V0, obstacle)
        self.ns = ns or RK.build(g.dtype, 'cpu')
        self.V = np.array(V0, order='C', copy=True)
        self.U1 = np.empty_like(self.V)
        self.U2 = np.empty_like(self.V)
        self.OB = np.ascontiguousarray(obstacle)
        self._stage = self.ns.stage_full if layout == 'full' else self.ns.stage_half
        self._refresh = GH.refresh_full if layout == 'full' else GH.refresh_half
        f = lambda A: A.reshape(-1)                                     # noqa: E731
        self._flat = dict(V=f(self.V), U1=f(self.U1), U2=f(self.U2), OB=f(self.OB))

    def stage(self, mode, dt):
        F = self._flat
        src, base, out = {1: ('V', 'V', 'U1'), 2: ('U1', 'V', 'U2'), 3: ('U2', 'V', 'V')}[mode]
        self._stage(F[src], F[base], F[out], F['OB'], mode, self.t(dt), self.role, *self.tables, *self.consts)

    def refresh(self):
        self._refresh(self.V)

    def get_V(self):
        return self.V

    def set_V(self, A):
        self.V[...] = A

    def stats(self):
        return _host_stats(self.V)


def _host_stats(A):
    nan = int(np.isnan(A).sum())
    return float(np.nanmin(A)) if nan < A.size else float('nan'), \
        float(np.nanmax(A)) if nan < A.size else float('nan'), nan


class CUDABackend(_Base):
    """numba.cuda backend: flat device arrays, one thread per stored node."""

    name = 'cuda'

    def __init__(self, g, layout, role, V0, obstacle, ns=None, threads=256):
        super().__init__(g, layout, role, V0, obstacle)
        from numba import cuda
        self.cuda = cuda
        self.ns = ns or RK.build(g.dtype, 'cuda')
        self.threads = int(threads)
        self.size = int(np.prod(self.shape, dtype=np.int64))
        self.blocks = (self.size + self.threads - 1) // self.threads
        self.dV = cuda.to_device(np.ascontiguousarray(V0).reshape(-1))
        self.dU1 = cuda.device_array_like(self.dV)
        self.dU2 = cuda.device_array_like(self.dV)
        self.dOB = cuda.to_device(np.ascontiguousarray(obstacle).reshape(-1))
        self.dtab = tuple(cuda.to_device(a) for a in self.tables)
        self._k = self.ns.stage_full_k if layout == 'full' else self.ns.stage_half_k
        self._stats_k = _stats_kernel(cuda)

    def stage(self, mode, dt):
        src, base, out = {1: (self.dV, self.dV, self.dU1), 2: (self.dU1, self.dV, self.dU2),
                          3: (self.dU2, self.dV, self.dV)}[mode]
        self._k[self.blocks, self.threads](src, base, out, self.dOB, mode, self.t(dt), self.role, *self.dtab,
                                           *self.consts)

    def refresh(self):
        g, n, gh, T = self.g, self.g.n_phi, self.g.n_ghost, self.threads
        n1 = n if self.layout == 'full' else n // 2 + 1
        m1 = gh * n1 * n * g.n_Rt * n * n
        k1 = self.ns.refresh_full_k1 if self.layout == 'full' else self.ns.refresh_half_k1
        k1[(m1 + T - 1) // T, T](self.dV, g.n_Rt, n, gh)
        m2 = g.n_Rt * n1 * n * gh * n * n
        self.ns.refresh_full_k2[(m2 + T - 1) // T, T](self.dV, g.n_Rt, n1, n, gh)

    def sync(self):
        self.cuda.synchronize()

    def get_V(self):
        return self.dV.copy_to_host().reshape(self.shape)

    def set_V(self, A):
        self.dV.copy_to_device(np.ascontiguousarray(A, dtype=self.g.dtype).reshape(-1))

    def stats(self):
        cuda = self.cuda
        out = cuda.to_device(np.array([np.inf, -np.inf], dtype=np.float64))
        cnt = cuda.to_device(np.zeros(1, dtype=np.int64))
        blocks = min(self.blocks, 4096)
        self._stats_k[blocks, self.threads](self.dV, out, cnt)
        o, c = out.copy_to_host(), cnt.copy_to_host()
        nan = int(c[0])
        return (float(o[0]) if nan < self.size else float('nan'),
                float(o[1]) if nan < self.size else float('nan'), nan)


_STATS = {}
cuda = None          # numba.cuda as a module global (the CUDA simulator swaps globals, not closures)


def _stats_kernel(cuda_module):
    """min, max (NaN skipped) and NaN count of a flat float32 or float64 device array, grid-stride."""
    global cuda
    cuda = cuda_module
    if 'k' in _STATS:
        return _STATS['k']

    @cuda.jit
    def stats_k(A, out, cnt):
        # float64 accumulators, so one kernel serves float32 and float64 arrays (exact for both)
        i0 = cuda.grid(1)
        stride = cuda.gridsize(1)
        lo = np.inf
        hi = -np.inf
        nan = 0
        for i in range(i0, A.shape[0], stride):
            v = np.float64(A[i])
            if v != v:
                nan += 1
            else:
                if v < lo:
                    lo = v
                if v > hi:
                    hi = v
        cuda.atomic.min(out, 0, lo)
        cuda.atomic.max(out, 1, hi)
        if nan:
            cuda.atomic.add(cnt, 0, nan)

    _STATS['k'] = stats_k
    return stats_k


def make_backend(device, g, layout, role, V0, obstacle, **kw):
    """'cpu' or 'gpu'/'cuda' (also the CUDA simulator, by NUMBA_ENABLE_CUDASIM=1)."""
    if device == 'cpu':
        return CPUBackend(g, layout, role, V0, obstacle, **kw)
    if device in ('gpu', 'cuda'):
        return CUDABackend(g, layout, role, V0, obstacle, **kw)
    raise ValueError(device)


ROLE_OF = {name: role for name, (_r, _k, role) in CFG.SETS.items()}
