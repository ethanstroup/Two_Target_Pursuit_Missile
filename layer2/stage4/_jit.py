"""
_jit.py -- Layer 2, Stage 4.  One place that turns a plain Python function into a per-node routine
for a target.

Every per-node routine in this folder is written once as plain Python and compiled by a module's
build(dtype, target) for one dtype and one target:
    target 'cpu'   numba.njit, fastmath off (no fused multiply-add, IEEE order kept), inlined into
                   the caller at Numba IR level (inline='always')
    target 'cuda'  numba.cuda.jit(device=True); on PACE this needs the numba-cuda package
Constants are cast to the build's dtype before compilation, so a float32 build does float32
arithmetic only (a bare Python float literal inside a Numba function would promote to float64).

inline='always' (added 2026-11-28, Part 2).  Without it LLVM left the per-node calls (six WENO5
evaluations, the Hamiltonian) as calls inside the 6D stage loop: 115 ns per node per stage on the
2-core workspace at G20.  Inlined, 40 ns, and the stage output is bitwise identical (checked on a
random G20 array; tests U1-U3 and U5 rerun with identical numbers, tests/RESULTS.md).  Only the
compile time changes (about 1 min for rhs_kernel's CPU build).  CUDA device functions are inlined
by NVVM anyway.
"""

import numba


def device_jit(target='cpu'):
    """Decorator for a per-node routine on `target`."""
    if target == 'cpu':
        return numba.njit(fastmath=False, cache=False, inline='always')
    if target == 'cuda':
        from numba import cuda
        return cuda.jit(device=True)
    raise ValueError('unknown target %r' % target)
