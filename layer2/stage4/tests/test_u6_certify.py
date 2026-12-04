"""
test_u6_certify.py -- Layer 2, Stage 4, test U6: certify6d.py (tests/CRITERIA.md, Part 5).

Grid 7x10, float64.  U6.4 writes one small snapshot with run_set.py (CPU, about 1 min) in a temporary
folder; it needs the M5 continuation field (AE8900_M5_OUT) for set abce.
"""

import os
import shutil
import subprocess
import sys
import tempfile

import _common as C                                       # sets the import paths
import numpy as np

import certify6d as CT
import grid6d as G6
import indexmaps as IM
import io6d
import march as MA

N_R, N_PHI = 7, 10
SEED = 20261204


def ref_class(V, kind, d):
    """Independent of certify6d: the definition written out as a where chain."""
    if kind == 'reach':
        return np.where(V < -d, 1, np.where(V > d, -1, 0))
    return np.where(V > d, 1, np.where(V < -d, -1, 0))


def brute_counts(V, kind, d, g, layout, region):
    """Count classes over every real node of the full grid, each read through its stored node."""
    rows = CT.region_rows(g, region)
    n = g.n_phi
    a1, k1, l1, a2, k2, l2 = np.meshgrid(rows, np.arange(n), np.arange(n), rows, np.arange(n), np.arange(n),
                                         indexing='ij')
    if layout == 'half':
        a1, k1, l1, a2, k2, l2 = IM.half_index((a1, k1, l1, a2, k2, l2), n)
    vals = V[a1, k1, l1, a2, k2, l2]
    cl = ref_class(vals, kind, d)
    return {'IN': int((cl == 1).sum()), 'TIE': int((cl == 0).sum()), 'OUT': int((cl == -1).sum()),
            'total': int(cl.size)}


def main():
    rec = C.Recorder('U6', 'certify6d.py: classes, weights, counts (7x10, float64)')
    rng = np.random.default_rng(SEED)
    g = G6.make((N_R, N_PHI), dtype=np.float64)
    deltas = [c * g.dR64 for c in CT.DELTA_CELLS]

    # ---- U6.1 classify ------------------------------------------------------------------------------
    ok1, n_checked = True, 0
    for d in deltas:
        edge = np.array([0.0, d, -d, np.nextafter(d, np.inf), np.nextafter(d, -np.inf),
                         np.nextafter(-d, np.inf), np.nextafter(-d, -np.inf)])
        V = np.concatenate([rng.normal(0.0, 2 * g.dR64, 10 ** 6), edge])
        for kind in ('reach', 'avoid'):
            got = CT.classify(V, kind, d)
            ok1 &= bool(np.array_equal(got, ref_class(V, kind, d)))
            n_checked += V.size
    rec.check('U6.1', 'classify == np.where chain, both types, every c, edges at 0 and +-delta (+-1 ulp)',
              'equal' if ok1 else 'differs', 'exact', ok1, '%d values' % n_checked)

    # ---- U6.2 weights and regions --------------------------------------------------------------------
    w = CT.phi1_weights(N_PHI, 'half')
    n10 = int(np.sum(g.R64[g.n_ghost:] <= 10.0))
    want_all, want_10 = (N_R * N_PHI ** 2) ** 2, (n10 * N_PHI ** 2) ** 2
    got = {}
    for layout in ('full', 'half'):
        Z = np.zeros(CT.stored_shape(g, layout))
        c = CT.count_classes(Z, 'reach', [0.0], g, layout)
        got[layout] = (c['all'][0.0]['total'], c['R10'][0.0]['total'])
    ok2 = (int(w.sum()) == N_PHI and got['full'] == (want_all, want_10) and got['half'] == (want_all, want_10))
    rec.check('U6.2', 'half phi_1 weights sum to n_phi; real-node totals in both layouts, regions all and R10',
              'ok' if ok2 else 'differs', 'exact', ok2,
              'weights %s (sum %d); totals full %s, half %s; expected (%d, %d) with n10 = %d'
              % (w.tolist(), w.sum(), got['full'], got['half'], want_all, want_10, n10))

    # ---- U6.3 counts against brute force -------------------------------------------------------------
    ok3, notes = True, []
    for layout in ('half', 'full'):
        V = rng.normal(0.0, 1.5 * g.dR64, CT.stored_shape(g, layout))
        for kind in ('reach', 'avoid'):
            c = CT.count_classes(V, kind, deltas, g, layout)
            for region in ('all', 'R10'):
                for d in deltas:
                    b = brute_counts(V, kind, d, g, layout, region)
                    same = c[region][d] == b
                    ok3 &= same
                    if not same:
                        notes.append('%s %s %s d=%.4f: %s vs %s' % (layout, kind, region, d, c[region][d], b))
    rec.check('U6.3', 'weighted IN/TIE/OUT counts == brute force over every full-grid real node '
              '(half via half_index, and full), both types, every c, both regions',
              'equal' if ok3 else 'differs', 'exact', ok3, '; '.join(notes[:5]) or '32 comparisons')

    # ---- U6.4 from a run_set.py snapshot -------------------------------------------------------------
    tmp = tempfile.mkdtemp(prefix='u6_')
    try:
        p = subprocess.run([sys.executable, '-u', os.path.join(C.STAGE4, 'run_set.py'), '--set', 'abce',
                            '--grid', '%dx%d' % (N_R, N_PHI), '--device', 'cpu', '--dtype', 'float64',
                            '--tau', '0.5', '--snap-taus', '', '--restart', 'none', '--out', tmp],
                           cwd=C.STAGE4, capture_output=True, text=True)
        path = os.path.join(tmp, 'V_abce_%dx%d_half_tau%s.npy' % (N_R, N_PHI, MA.tau_tag(0.5)))
        r = CT.shares(path)
        A, side = io6d.load(path)
        c = CT.count_classes(A, 'avoid', deltas, g, 'half')
        same = all(
            {k: row[k] for k in ('IN', 'TIE', 'OUT', 'total')} == c[region][d]
            for region in ('all', 'R10') for row, d in zip(r['regions'][region], deltas))
        ident = (r['set'] == side['set'] == 'abce' and r['grid'] == side['grid'] and r['tau'] == side['tau'] == 0.5
                 and r['layout'] == side['layout'] == 'half' and r['steps'] == side['steps'] and r['type'] == 'avoid')
        ok4 = p.returncode == 0 and same and ident
        row = r['regions']['all'][2]
        rec.check('U6.4', 'shares(path) of a run_set snapshot == count_classes on the array; sidecar identity carried',
                  'equal' if ok4 else 'differs', 'exact', ok4,
                  'run_set exit %d; counts equal %s; identity %s; at c = 1: IN %.4f, TIE %.4f, OUT %.4f'
                  % (p.returncode, same, ident, row['share_IN'], row['share_TIE'], row['share_OUT']))
        if p.returncode:
            print(p.stdout[-2000:], p.stderr[-2000:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
