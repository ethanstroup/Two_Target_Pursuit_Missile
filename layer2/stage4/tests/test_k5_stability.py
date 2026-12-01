"""
test_k5_stability.py -- Layer 2, Stage 4, test K5: stability of the six production solves
(tests/CRITERIA.md, Part 4).  Reads each set's run record and snapshot sidecars from
config.out_dir(grid, set) ($AE8900_STAGE4_OUT/<grid>/<set>/); runs no solve.

    python layer2/stage4/tests/run_tests.py K5        G30 (scored before the G42 runs are submitted)
    python layer2/stage4/tests/run_tests.py K5G42     the same rows on G42

K5.1  each run complete to tau = 6, float64, half layout, monitor on, 24 interval ends, no NaN
K5.2  V nonincreasing: the monitor's max (V(tau_k) - V(tau_k-1)) <= 1e-11 at every interval end
K5.3  snapshots at tau = 2, 4, 5, 6 with sidecars (kind, grid, layout, dtype, tau, expected steps)

AE8900_K5_HARNESS=1: harness check only, on runs of a 5x8 grid (run_set.py --grid 5x8 --device cpu);
scores nothing that counts.
"""

import json
import os
import sys

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import grid6d as G6
import io6d
import march as MA

HARNESS = os.environ.get('AE8900_K5_HARNESS') == '1'
EPS = 1e-11
TAU_END = 6.0
SNAPS = (2.0, 4.0, 5.0, 6.0)
N_INTERVALS = int(round(TAU_END / CFG.MARCH_INTERVAL))


def expected_steps(g, tau):
    dt, n, t = G6.dt(g), 0, 0.0
    while t < tau - 1e-12:
        nxt = min(t + CFG.MARCH_INTERVAL, tau)
        n += len(MA.interval_substeps(t, nxt, dt, dtype=g.dtype))
        t = nxt
    return n


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'K5'
    grid = '5x8' if HARNESS else {'K5': 'G30', 'K5G42': 'G42'}[name]
    rec = C.Recorder(name, 'Stability of the six production solves (%s, float64, half domain, tau = 6)%s'
                     % (grid, ' HARNESS CHECK ONLY' if HARNESS else ''))
    g = G6.make((5, 8) if HARNESS else grid, dtype=np.float64)
    want_taus = [round(CFG.MARCH_INTERVAL * k, 6) for k in range(1, N_INTERVALS + 1)]

    ok1, ok3, worst2, notes1, notes2, notes3 = True, True, 0.0, [], [], []
    for s in CFG.SETS:
        out = CFG.out_dir(grid, s)
        stem = '%s_%s_half' % (s, grid)
        path = os.path.join(out, 'run_%s.json' % stem)
        if not os.path.exists(path):
            ok1, ok3, worst2 = False, False, float('inf')
            notes1.append('%s: no run record at %s' % (s, path))
            continue
        r = json.load(open(path))
        hist = r.get('history', [])
        taus = sorted(round(h['tau'], 6) for h in hist)
        nan_march = sum(int(h.get('nan', 1)) for h in hist)
        nan_mon = sum(int(h.get('n_increase_nan', 1)) for h in hist)
        has_mon = all('max_increase' in h for h in hist)
        good = (r.get('complete') is True and r.get('tau_end') == TAU_END and r.get('dtype') == 'float64'
                and r.get('layout') == 'half' and r.get('monitor') is True and taus == want_taus
                and nan_march == 0 and nan_mon == 0 and has_mon)
        ok1 &= good
        notes1.append('%s: %s (complete %s, %d interval ends, NaN %d / %d)'
                      % (s, 'ok' if good else 'FAILS', r.get('complete'), len(taus), nan_march, nan_mon))

        inc = [h['max_increase'] if h.get('max_increase') is not None else float('nan') for h in hist] or [float('inf')]
        w = C.worst(*inc)
        worst2 = C.worst(worst2, w)
        npos = max((int(h.get('n_increase_pos', 0)) for h in hist), default=0)
        notes2.append('%s %.2e' % (s, w))
        rec.report('%s: largest increase %.3e; most nodes with an increase > 0 in one interval: %d of %d'
                   % (s, w, npos, r.get('stored_nodes', -1)), '')

        for tau in SNAPS:
            p = os.path.join(out, 'V_%s_tau%s.npy' % (stem, MA.tau_tag(tau)))
            try:
                sd = io6d.sidecar(p)
                e = expected_steps(g, tau)
                good = (os.path.exists(p) and sd['kind'] == 'snapshot' and sd['grid'] == grid and sd['layout'] == 'half'
                        and sd['dtype'] == 'float64' and abs(sd['tau'] - tau) < 1e-12 and sd['steps'] == e)
                if not good:
                    notes3.append('%s tau %g: sidecar %s' % (s, tau, {k: sd.get(k) for k in
                                                                      ('kind', 'grid', 'layout', 'dtype', 'tau', 'steps')}))
            except Exception as ex:                        # noqa: BLE001
                good = False
                notes3.append('%s tau %g: %s' % (s, tau, ex))
            ok3 &= good

        at = {round(h['tau'], 6): h for h in hist}
        rec.report('%s: min V / max V at tau 2, 4, 5, 6: %s' % (s, ', '.join(
            '%+.4f / %+.4f' % (at[t]['minV'], at[t]['maxV']) if t in at else 'missing' for t in SNAPS)), '')
        segs = r.get('segments', [])
        sps = [h['s_per_substep'] for h in hist if h.get('substeps')]
        rec.report('%s: %d segment(s); GPU %s; median %.3f s per substep; wall %s'
                   % (s, len(segs), ', '.join(sorted(set(str(x.get('gpu')) for x in segs))),
                      float(np.median(sps)) if sps else float('nan'),
                      ', '.join('%.0f s' % x.get('wall_s', float('nan')) for x in segs)), '')
        for x in segs[1:]:
            rec.report('%s: restart from %s at step %s (tau %s); the monitor does not cover the span from the '
                       'last interval end before the stop to this point' % (s, x.get('start'), x.get('steps0'),
                                                                           x.get('tau0')), '')

    rec.check('K5.1', 'six runs complete to tau = 6 (float64, half, monitor on), 24 interval ends, no NaN',
              'ok' if ok1 else 'fails', 'exact', ok1, '; '.join(notes1))
    rec.check('K5.2', 'V nonincreasing: max over sets and interval ends of max (V(tau_k) - V(tau_k-1))',
              worst2, '%g absolute' % EPS, worst2 <= EPS, '; '.join(notes2))
    rec.check('K5.3', 'snapshots at tau = 2, 4, 5, 6 with correct sidecars, six sets', 'ok' if ok3 else 'fails',
              'exact', ok3, '; '.join(notes3) or 'all 24 present')
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
