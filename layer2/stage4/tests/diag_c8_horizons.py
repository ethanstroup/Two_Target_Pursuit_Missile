"""
diag_c8_horizons.py -- Layer 2, Stage 4.  Diagnostic for C8's one failure (decisions doc section 8,
2026-12-08): is it the stored-horizon spacing of the 6D laws?  Not a registered test; its reading rule
was written in the decisions doc before the run.

The 6D laws steer by the value at the stored horizon nearest the 2v1 phase's time left (sim_m5's rule).
Production stored tau = 2, 4, 5, 6 (and tau = 0 comes from the recipe), so the horizon a law reads can be
off by up to 1.  This script reads {a,b} from a second march of the same solve with a snapshot every 0.25
(pace/submit_c8diag.sh) and plays G8 and C8 for {a,b} with four horizon tables, each a subset of one
stack held in memory:
    P  0, 2, 4, 5, 6           production
    I  0, 1, 2, ..., 6         every integer
    H  0, 0.5, 1, ..., 6       every half
    Q  0, 0.25, 0.5, ..., 6    every march interval
The starts, laws, dt and failure rule are production's (simrun6d.py, tests/test_s8_sims.py).

Checks before reading anything (the rule in the decisions doc): the second march's tau = 2, 4, 5, 6
snapshots against production's (max difference over every stored node, row by row; they must agree to
1e-10), and table P's runs against production's S8 file (start 454 must fail as it did; every other
run's outcome is compared and reported).

    python tests/diag_c8_horizons.py --grid G42 --set ab --fine-root $WORK/c8diag --prod-root $WORK
    (--tables P,I,H to leave out Q and hold 13 arrays instead of 25; --skip-compare when the snapshot
    comparison has already passed, as in job 16873078, which then ran out of time reading the stack)
The fine march is read from <fine-root>/<grid>/<set>/ (config.out_dir with OUT_ROOT = fine-root), the
production snapshots from <prod-root>/<grid>/<set>/, the starts and the tau = 0 cache from
<prod-root>/sims/.  Writes <fine-root>/<table>/S8_<grid>_<set>.npz/.json per table and
<fine-root>/C8DIAG_<grid>_<set>.json.
"""

import argparse
import copy
import json
import os
import sys
import time

import _common as C                                       # noqa: F401  (sets the import paths)
import numpy as np

import certify6d as CT
import config as CFG
import sim6d as S6
import simrun6d as SR
import snapread as RD

TABLES = {'P': (2.0, 4.0, 5.0, 6.0),
          'I': tuple(float(k) for k in range(1, 7)),
          'H': tuple(0.5 * k for k in range(1, 13)),
          'Q': tuple(0.25 * k for k in range(1, 25))}


def log(msg):
    print('[%s] %s' % (time.strftime('%H:%M:%S'), msg), flush=True)


def snapshot_path(root, grid, set_name, tau):
    """certify6d.snapshot_path under another OUT_ROOT."""
    keep = CFG.OUT_ROOT
    CFG.OUT_ROOT = root
    try:
        return CT.snapshot_path(grid, set_name, tau)
    finally:
        CFG.OUT_ROOT = keep


def compare_snapshots(fine_root, prod_root, grid, set_name, taus):
    """Max |fine - production| over every stored node (in the stored dtype), per tau, row by row."""
    out = {}
    for tau in taus:
        a = RD.Snapshot(snapshot_path(fine_root, grid, set_name, tau))
        b = RD.Snapshot(snapshot_path(prod_root, grid, set_name, tau))
        if a.shape != b.shape or a.dtype != b.dtype:
            out['%g' % tau] = dict(error='shape or dtype differ: %s %s against %s %s' % (a.shape, a.dtype, b.shape, b.dtype))
            continue
        worst, n_diff = 0.0, 0
        for a1 in range(a.shape[0]):
            ra, rb = a.row(a1), b.row(a1)
            d = np.abs(ra.astype(np.float64) - rb.astype(np.float64))
            worst = max(worst, float(np.nanmax(d)))
            n_diff += int(np.count_nonzero(ra != rb))
        out['%g' % tau] = dict(max_abs_diff=worst, nodes_differing=n_diff, bitwise_equal=n_diff == 0)
        log('   snapshot tau %g: max |fine - production| %.3g, %d stored nodes differ' % (tau, worst, n_diff))
    return out


def substack(stack, taus):
    """The stack restricted to tau = 0 and `taus` (the arrays are shared, not copied)."""
    idx = [0] + [int(np.flatnonzero(np.isclose(stack.taus, t))[0]) for t in taus]
    s = copy.copy(stack)
    s.taus = stack.taus[idx].copy()
    s.arrays = [stack.arrays[i] for i in idx]
    s._cache = (None, None)
    return s


def failures(res, set_name, want_in):
    """test_s8_sims.py's rule: G8 fails outside the set, C8 inside it, separated runs excluded."""
    ins = np.isin(res['outcome'], list(set_name))
    sep = res['simul'] | res['left_grid']
    return (~ins if want_in else ins) & ~sep, sep


def summarize(res, set_name, want_in, laws, strata):
    fail, sep = failures(res, set_name, want_in)
    rows = [dict(stratum=strata[int(res['stratum'][i])], start=int(res['start'][i]), law=laws[int(res['law'][i])],
                 outcome=str(res['outcome'][i]), t_e=float(res['t_e'][i])) for i in np.flatnonzero(fail)]
    u, c = np.unique(res['outcome'], return_counts=True)
    return dict(runs=int(res['outcome'].size), failures=int(fail.sum()), separated=int(sep.sum()),
                outcomes=dict(zip(u.tolist(), c.tolist())), failing_runs=rows)


def same_as_production(res, prod, test):
    """Runs whose outcome differs from production's S8 file, and the largest end-time difference."""
    if prod is None or '%s__outcome' % test not in prod.files:
        return dict(error='no production %s record' % test)
    po = prod['%s__outcome' % test]
    if po.shape != res['outcome'].shape:
        return dict(error='run counts differ: %d against %d' % (res['outcome'].size, po.size))
    dt = np.abs(prod['%s__t_end' % test] - res['t_end'])
    return dict(outcome_differs=int(np.count_nonzero(po != res['outcome'])), max_t_end_diff=float(np.nanmax(dt)))


def start_rows(res, stratum_id, start, laws):
    m = (res['stratum'] == stratum_id) & (res['start'] == start)
    return {laws[int(res['law'][i])]: dict(outcome=str(res['outcome'][i]), t_e=float(res['t_e'][i]),
                                           separated=bool(res['simul'][i] or res['left_grid'][i]))
            for i in np.flatnonzero(m)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--grid', default='G42')
    ap.add_argument('--set', default='ab')
    ap.add_argument('--fine-root', required=True)
    ap.add_argument('--prod-root', default=CFG.OUT_ROOT)
    ap.add_argument('--tables', default='P,I,H,Q')
    ap.add_argument('--start', type=int, default=454, help='the failing C8 start (main stratum)')
    ap.add_argument('--skip-compare', default='', metavar='NOTE',
                    help='skip check 1 (already passed), recording NOTE in its place')
    a = ap.parse_args(argv)
    grid, set_name = a.grid, a.set
    fine, prod = os.path.abspath(a.fine_root), os.path.abspath(a.prod_root)
    names = [t.strip() for t in a.tables.split(',') if t.strip()]
    taus = sorted(set().union(*(TABLES[n] for n in names)))
    t0 = time.time()
    out = dict(grid=grid, set=set_name, fine_root=fine, prod_root=prod, tables={n: [0.0] + list(TABLES[n]) for n in names},
               start=a.start, dt=SR.DT_TEST)

    if a.skip_compare:
        log('check 1 skipped: %s' % a.skip_compare)
        out['snapshots_vs_production'] = dict(skipped=a.skip_compare)
    else:
        log('check 1: the fine march against production at tau 2, 4, 5, 6')
        out['snapshots_vs_production'] = compare_snapshots(fine, prod, grid, set_name, TABLES['P'])

    log('stack %s from %s, horizons %s' % (set_name, fine, taus))
    CFG.OUT_ROOT = fine                                   # Stack6 reads config.out_dir(grid, set)
    stack = S6.Stack6(grid, set_name, taus=taus, dtype=np.float32, log=log,
                      tau0_path=os.path.join(prod, 'sims', 'tau0_%s_%s_f32.npy' % (grid, set_name)))
    gr = SR.S2.Gradients(SR.AC.field())
    st = SR.load_starts(grid, set_name, out=os.path.join(prod, 'sims'))
    pz = os.path.join(prod, 'sims', 'S8_%s_%s.npz' % (grid, set_name))
    prod_s8 = np.load(pz) if os.path.exists(pz) else None
    c8_laws, g8_laws = [n for n, _, _ in SR.C8_TEAMS], list(SR.G8_BANDITS)

    out['results'] = {}
    for n in names:
        sub = substack(stack, TABLES[n])
        log('table %s: horizons %s' % (n, sub.taus.tolist()))
        c8, g8 = SR.run_c8(sub, gr, st), SR.run_g8(sub, gr, st)
        SR.save_runs(grid, set_name, {'G8': (g8, g8_laws, ('G8', 'G8gap')), 'C8': (c8, c8_laws, ('C8', 'C8inf'))},
                     sub, st, out=os.path.join(fine, n))
        empty = dict(runs=0, failures=0, separated=0, outcomes={}, failing_runs=[], note='no starts')
        r = dict(C8=summarize(c8, set_name, False, c8_laws, ('C8', 'C8inf')) if c8 is not None else empty,
                 G8=summarize(g8, set_name, True, g8_laws, ('G8', 'G8gap')) if g8 is not None else empty,
                 start=start_rows(c8, 0, a.start, c8_laws) if c8 is not None else {})
        if n == 'P':
            r['C8_vs_production'] = same_as_production(c8, prod_s8, 'C8') if c8 is not None else dict(note='no starts')
            r['G8_vs_production'] = same_as_production(g8, prod_s8, 'G8') if g8 is not None else dict(note='no starts')
        out['results'][n] = r
        log('   C8: %d failures of %d runs (%d separated); G8: %d failures of %d; start %d under 6D: %s' % (
            r['C8']['failures'], r['C8']['runs'], r['C8']['separated'], r['G8']['failures'], r['G8']['runs'],
            a.start, r['start'].get('6D')))
    out['wall_s'] = time.time() - t0
    path = os.path.join(fine, 'C8DIAG_%s_%s.json' % (grid, set_name))
    with open(path + '.tmp', 'w') as f:
        json.dump(out, f, indent=1)
    os.replace(path + '.tmp', path)
    log('written %s (%.0f s)' % (path, out['wall_s']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
