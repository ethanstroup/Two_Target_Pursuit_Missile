"""
_jit.py -- Layer 2, Stage 4.  One place that turns a plain Python function into a per-node routine
for a target.

Every per-node routine in this folder is written once as plain Python and compiled by a module's
build(dtype, target) for one dtype and one target:
    target 'cpu'   numba.njit, fastmath off (no fused multiply-add, IEEE order kept)
    target 'cuda'  numba.cuda.jit(device=True); on PACE this needs the numba-cuda package
Constants are cast to the build's dtype before compilation, so a float32 build does float32
arithmetic only (a bare Python float literal inside a Numba function would promote to float64).
"""

import numba


def device_jit(target='cpu'):
    """Decorator for a per-node routine on `target`."""
    if target == 'cpu':
        return numba.njit(fastmath=False, cache=False)
    if target == 'cuda':
        from numba import cuda
        return cuda.jit(device=True)
    raise ValueError('unknown target %r' % target)
