"""
test_k3_symmetry.py -- Layer 2, Stage 4, test K3: P and Rf invariance of the six values on full-domain
solves (tests/CRITERIA.md, Part 2).

Each set from targets.set_arrays, its own role, the full layout.  P exchanges the pairs; Rf negates all
four angles.  Maxima over every stored node.

Horizon: AE8900_K_TAU (default 0.5; the PACE confirmation run sets 2).  Grid: AE8900_K_GRID
(default G20).  Sets: AE8900_K3_SETS (default all six, comma-separated; fewer is a harness check).
"""

import os
import sys
import time

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import grid6d as G6
import march as MA
import rhs_kernel as RK
import rk3
import targets as TG

TAU = float(os.environ.get('AE8900_K_TAU', '0.5'))
GRID = os.environ.get('AE8900_K_GRID', 'G20')
SETS = [s for s in os.environ.get('AE8900_K3_SETS', ','.join(CFG.SETS)).split(',') if s]


def asym(V):
    return C.max_abs_diff(V, C.p_image(V)), C.max_abs_diff(V, C.rf_image(V))


def main():
    rec = C.Recorder('K3', 'P and Rf symmetry of the six values (%s, tau = %g)' % (GRID, TAU))
    g = C.make_grid(GRID)
    delta = CFG.delta(GRID) if GRID in CFG.GRIDS else float(g.dR64)
    gh = g.n_ghost
    field = TG.load_field()
    ns = RK.build(g.dtype, 'cpu')                         # compiled once, reused for every set
    P_end, R_end, nan = {}, {}, 0
    for s in SETS:
        rho, kind, role = CFG.SETS[s]
        V0, OB = TG.set_arrays(s, g, 'full', field=field)
        p0, r0 = asym(V0)
        po, ro = asym(OB)
        rec.report('%s inputs: V(x,0) P %.3e Rf %.3e; obstacle P %.3e Rf %.3e' % (s, p0, r0, po, ro), '')
        be = rk3.CPUBackend(g, 'full', role, V0, OB, ns=ns)
        del V0
        seen = {}

        def on_interval(tau, m):
            V = m.be.get_V()
            seen[round(tau, 6)] = asym(V) + (int(np.isnan(V).sum()),)

        m = MA.March(be, s, GRID, snap_taus=(), checkpoint_s=0, log_every=50, on_interval=on_interval, write=False)
        t0 = time.time()
        res = m.run(TAU)
        V = be.get_V()
        real = V[gh:, :, :, gh:]
        q = C.max_abs_diff(V, C.p_image(C.rf_image(V)))
        last = round(res['tau'], 6)
        P_end[s], R_end[s] = seen[last][0], seen[last][1]
        nan += sum(v[2] for v in seen.values())
        shares = [float(np.mean(real < -delta)), float(np.mean(np.abs(real) <= delta)), float(np.mean(real > delta))]
        rec.report('%s (%s, %s, role %d): %s; Q asymmetry %.3e; min V %.4f, max V %.4f; certified shares '
                   '(V<-d, tie, V>d) %s; %d substeps, %.0f s'
                   % (s, rho, kind, role, '; '.join('tau %.2f P %.3e Rf %.3e' % (t, a, b) for t, (a, b, _n) in sorted(seen.items())),
                      q, float(V.min()), float(V.max()), [round(x, 4) for x in shares], res['steps'], time.time() - t0), '')
        del be, V, real, OB
    k31, k32 = C.worst(*P_end.values()), C.worst(*R_end.values())
    rec.check('K3.1', 'max |V(x) - V(Px)| at tau = %g, each set (worst of %d)' % (TAU, len(SETS)), k31, '1e-4 absolute',
              k31 <= 1e-4, ', '.join('%s %.1e' % kv for kv in P_end.items()))
    rec.check('K3.2', 'max |V(x) - V(Rf x)| at tau = %g, each set (worst of %d)' % (TAU, len(SETS)), k32,
              '1e-4 absolute', k32 <= 1e-4, ', '.join('%s %.1e' % kv for kv in R_end.items()))
    rec.check('K3.3', 'no NaN in any solve, any interval end', nan, 'exact (0)', nan == 0)
    if len(SETS) != len(CFG.SETS):
        rec.report('HARNESS CHECK ONLY: %d of 6 sets' % len(SETS), SETS)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
