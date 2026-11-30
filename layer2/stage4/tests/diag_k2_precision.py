"""
diag_k2_precision.py -- Layer 2, Stage 4.  Diagnostic for test K2's result (not a registered test).

K2.1 failed on G20 at tau = 0.5: max |V_half - V_full| = 1.180e-5 against 1e-5, with the full solve's
own Rf asymmetry at 1.168e-5.  This script asks whether that difference is float32 round-off
(the full solve drifting off Rf symmetry, which the half domain enforces exactly) or a defect of the
half domain: it repeats K2's two solves in float32 and in float64 and reports, per dtype,
max |V_half - V_full|, the full solve's Rf asymmetry, and where the largest difference sits.

    python layer2/stage4/tests/diag_k2_precision.py [grid] [tau] [dtypes]
    e.g.  ... 9x14 0.5 float32,float64        (default)
          ... G20 0.5 float64                 (about 1.5 h and 6 GB on the 2-core workspace)

A half-domain defect would leave a float64 difference far above float64 round-off; round-off
amplification shrinks it by roughly the ratio of the two epsilons.
"""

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

SET = 'abce'


def solve(g, layout, field, ns, tau):
    rho, kind, role = CFG.SETS[SET]
    V0, OB = TG.set_arrays(SET, g, layout, field=field)
    be = rk3.CPUBackend(g, layout, role, V0, OB, ns=ns)
    del V0
    m = MA.March(be, SET, g.name, snap_taus=(), checkpoint_s=0, log_every=0, write=False, log=lambda *a: None)
    t0 = time.time()
    m.run(tau)
    V = be.get_V()
    return (V[:, :g.n_phi // 2 + 1].copy() if layout == 'full' else V.copy()), \
        (C.max_abs_diff(V, C.rf_image(V)) if layout == 'full' else None), time.time() - t0


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else '9x14'
    tau = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    dtypes = (sys.argv[3] if len(sys.argv) > 3 else 'float32,float64').split(',')
    field = TG.load_field()
    for dn in dtypes:
        dt = np.dtype(dn)
        g = G6.make(name, dtype=dt) if name in CFG.GRIDS else G6.make(tuple(int(v) for v in name.split('x')), dtype=dt)
        ns = RK.build(dt, 'cpu')
        Hf, rf, wf = solve(g, 'full', field, ns, tau)
        Hh, _, wh = solve(g, 'half', field, ns, tau)
        d = np.abs(Hh.astype(np.float64) - Hf.astype(np.float64))
        k = np.unravel_index(int(np.argmax(d)), d.shape)
        print('%s %s tau %g: max |V_half - V_full| %.3e; full Rf asymmetry %.3e; eps %.1e; at stored node %s '
              '(V_full %.6f, V_half %.6f); nodes above 1e-6: %d; wall %.0f + %.0f s'
              % (name, dn, tau, d.max(), rf, np.finfo(dt).eps, tuple(int(i) for i in k), Hf[k], Hh[k],
                 int(np.sum(d > 1e-6)), wf, wh), flush=True)
        del Hf, Hh, d
    return 0


if __name__ == '__main__':
    sys.exit(main())
