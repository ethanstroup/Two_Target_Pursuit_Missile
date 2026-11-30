"""
smoke_restart.py -- Layer 2, Stage 4.  Smoke check of march.py's checkpoint and restart (not a
pre-registered test; run by hand, about 2 min):

    python layer2/stage4/tests/smoke_restart.py [grid]          default 5x10 (n_R x n_phi)

Marches set {a,b,c,e} to tau = 0.5 straight through, then again with a checkpoint after every
substep, resumes a fresh backend (V zeroed) from a checkpoint in the middle of the first interval,
and finishes the march.  Prints whether the resumed result equals the straight one bitwise, and
whether the tau = 0.5 snapshot reads back with its sidecar.
"""

import os
import shutil
import sys
import tempfile

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import io6d
import march as MA
import rk3
import targets as TG


def main():
    g = C.make_grid(sys.argv[1] if len(sys.argv) > 1 else '5x10')
    field = TG.load_field()
    V0, OB = TG.set_arrays('abce', g, 'full', field=field)
    role = CFG.SETS['abce'][2]
    d = tempfile.mkdtemp(prefix='restart_')
    quiet = lambda *a: None                               # noqa: E731
    try:
        be = rk3.CPUBackend(g, 'full', role, V0, OB)
        m = MA.March(be, 'abce', 'smoke', out_dir=os.path.join(d, 'a'), snap_taus=(0.5,), checkpoint_s=0, log=quiet)
        straight = m.run(0.5)
        ref = be.get_V().copy()
        be2 = rk3.CPUBackend(g, 'full', role, V0, OB, ns=be.ns)
        m2 = MA.March(be2, 'abce', 'smoke', out_dir=os.path.join(d, 'b'), snap_taus=(), checkpoint_s=1e-9,
                      keep=10 ** 6, log_every=0, log=quiet)
        m2.run(0.25)
        cks = sorted(p for p in os.listdir(os.path.join(d, 'b')) if p.endswith('.npy'))
        mid = os.path.join(d, 'b', cks[len(cks) // 2])
        be3 = rk3.CPUBackend(g, 'full', role, np.zeros_like(V0), OB, ns=be.ns)
        m3 = MA.March(be3, 'abce', 'smoke', out_dir=os.path.join(d, 'c'), snap_taus=(), checkpoint_s=0, log=print)
        m3.resume(mid)
        at = m3.steps
        m3.run(0.5)
        same = np.array_equal(be3.get_V().view(np.uint32), ref.view(np.uint32))
        A, meta = io6d.load(m.snapshot_path(0.5))
        snap = np.array_equal(A.view(np.uint32), ref.view(np.uint32)) and meta['steps'] == straight['steps']
        print('grid %s: %d substeps; resumed from %s (step %s): bitwise equal %s; snapshot reads back %s'
              % (g.name, straight['steps'], os.path.basename(mid), at, same, snap))
        return 0 if same and snap else 1
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
