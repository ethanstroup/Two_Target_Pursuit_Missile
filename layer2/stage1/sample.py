"""
sample.py -- Layer 2, Stage 1.  Random admissible states.

Omega = {R >= 0.45, ell_1 > 0, ell_2 > 0} (Layer 1), sampled uniformly in the chart (R, phi_1,
phi_2), so shares match Layer 1's node counts.  A 6D start is two independent Omega states:
every such pair is a valid 2v1 geometry (Roadmap section 5, step 1).
"""

import numpy as np

import fields as F
import flags as G

R_MASK = 0.45


def sample_omega(n, rng, R_lo=R_MASK, R_hi=12.0):
    """n pair states in Omega with R in [R_lo, R_hi]."""
    out = np.empty((0, 3))
    while len(out) < n:
        m = 2 * (n - len(out)) + 16
        y = np.stack([rng.uniform(R_lo, R_hi, m), rng.uniform(-np.pi, np.pi, m),
                      rng.uniform(-np.pi, np.pi, m)], -1)
        ok = (F.E.ell(y[:, 0], y[:, 1], y[:, 2]) > 0) & (F.E.ell(y[:, 0], y[:, 2], y[:, 1]) > 0)
        out = np.concatenate([out, y[ok]])
    return out[:n]


def sample_pairs(n, rng, **kw):
    """n 6D states, each two independent Omega states."""
    return G.join_state(sample_omega(n, rng, **kw), sample_omega(n, rng, **kw))
