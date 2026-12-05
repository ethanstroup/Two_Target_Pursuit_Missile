"""
certify6d.py -- Layer 2, Stage 4.  Certified classes of a 6D value and their shares (decisions doc
sections 4, 6, 10; Formulation v0.4 sections 6.2, 8).  Test U6 (tests/CRITERIA.md, Part 5).

CLASSES at tolerance delta, by the set's type:
    reach sets ({a}, {a,b}):    IN where V < -delta,  OUT where V > delta
    avoid sets (the other four): IN where V > delta,   OUT where V < -delta
    TIE where |V| <= delta (the tie-or-graze class)
SHARES are counted over the real nodes of the full grid (ghost rows excluded).  A half-layout array
stores phi_1 indices 0 .. n/2; a stored node with phi_1 index in 1 .. n/2-1 stands for itself and its
Rf image (weight 2), one with phi_1 index 0 or n/2 has weight 1 (its Rf image is another stored node).
REGIONS: 'all' (every real node) and 'R10' (R_1 <= 10 and R_2 <= 10; Formulation v0.4 section 9 item 13).
DELTA SWEEP: delta = c * dR, c in DELTA_CELLS = (0, 0.5, 1, 2); c = 1 is the tolerance of record.

    python certify6d.py --grid G42                      all six sets at tau 2, 4, 5, 6
    python certify6d.py --grid G30 --sets ab ac --taus 6
reads the snapshots in config.out_dir(grid, set) and prints the shares.  Each snapshot is read one
R_1 row at a time, each row with one sequential read (snapread.py; 0.57 GB per row at G42 in
float64); memory-mapped reads ran at 8-48 MB/s on PACE scratch.

OUTPUT, in $AE8900_STAGE4_OUT (or --out).  While it runs, certify_<grid>.<job>.part.json holds the
snapshots done so far (<job> is $SLURM_JOB_ID, else pid<process id>), rewritten after each one.
When the run completes, its results are merged into certify_<grid>.json: an entry with the same
(set, tau, layout) is replaced, every other entry is kept, and the progress file is removed.  So a
rerun, or a run of a few snapshots (--sets ab ac --taus 9,12), refreshes or extends the file and
never shrinks it, and a run that is killed leaves certify_<grid>.json as it was.  Each result
carries the seconds of its snapshot and of the reads alone (read_s, read_GB).
"""

import argparse
import json
import os
import sys
import time

import numpy as np

import config as CFG
import grid6d as G6
import io6d
import march as MA
import snapread as SR

IN, TIE, OUT = 1, 0, -1
CLASS_NAMES = {IN: 'IN', TIE: 'TIE', OUT: 'OUT'}
DELTA_CELLS = (0.0, 0.5, 1.0, 2.0)
R_REGION = 10.0


# ---------------------------------------------------------------------------
# One job each
# ---------------------------------------------------------------------------

def kind_of(set_name):
    """'reach' or 'avoid' (config.SETS)."""
    return CFG.SETS[set_name][1]


def classify(V, kind, delta):
    """int8 array of IN (1), TIE (0), OUT (-1).  NaN is refused."""
    V = np.asarray(V)
    if np.isnan(V).any():
        raise ValueError('classify: NaN in V')
    sign = -1.0 if kind == 'reach' else 1.0            # a reach set is IN below -delta
    W = sign * V
    out = np.zeros(V.shape, np.int8)
    out[W > delta] = IN
    out[W < -delta] = OUT
    return out


def phi1_weights(n_phi, layout):
    """Weight of each stored phi_1 index for counts over the full grid."""
    if layout == 'full':
        return np.ones(n_phi, np.int64)
    w = np.full(n_phi // 2 + 1, 2, np.int64)
    w[0] = w[-1] = 1
    return w


def region_rows(g, region):
    """Array rows (ghost rows excluded) of one pair that a region keeps."""
    real = np.arange(g.n_ghost, g.n_Rt)
    if region == 'all':
        return real
    if region == 'R10':
        return real[g.R64[real] <= R_REGION + 1e-12]
    raise ValueError('region %r' % region)


def stored_shape(g, layout):
    return g.shape if layout == 'full' else g.half_shape


def count_classes(V, kind, deltas, g, layout, regions=('all', 'R10')):
    """{region: {delta: {'IN': n, 'TIE': n, 'OUT': n}}}, weighted counts over full-grid real nodes.

    V is the stored array (full or half layout), in memory or a snapread.Snapshot; read one R_1 row at a time."""
    if tuple(V.shape) != tuple(stored_shape(g, layout)):
        raise ValueError('V has shape %s, a %s layout of %s needs %s' % (V.shape, layout, g, stored_shape(g, layout)))
    w = phi1_weights(g.n_phi, layout)
    sign = -1.0 if kind == 'reach' else 1.0
    rows = {r: region_rows(g, r) for r in regions}
    union = np.unique(np.concatenate([rows[r] for r in regions]))
    acc = {r: {d: np.zeros(2, np.int64) for d in deltas} for r in regions}    # weighted (#W > d, #W < -d)
    total = {r: 0 for r in regions}
    for a1 in union:                                                # each R_1 row is read once
        W = sign * np.asarray(SR.read_row(V, a1)[:, :, union], dtype=np.float64)   # (k1, l1, a2, k2, l2)
        if np.isnan(W).any():
            raise ValueError('NaN in V at R_1 row %d' % a1)
        for r in regions:
            if a1 not in rows[r]:
                continue
            sel = np.searchsorted(union, rows[r])
            Wr = W if sel.size == union.size else W[:, :, sel]
            total[r] += int(Wr[0].size * w.sum())
            for d in deltas:
                acc[r][d][0] += int(np.dot(w, np.count_nonzero((Wr > d).reshape(Wr.shape[0], -1), axis=1)))
                acc[r][d][1] += int(np.dot(w, np.count_nonzero((Wr < -d).reshape(Wr.shape[0], -1), axis=1)))
    out = {}
    for r in regions:
        out[r] = {}
        for d in deltas:
            n_in, n_out = int(acc[r][d][0]), int(acc[r][d][1])
            out[r][d] = dict(IN=n_in, OUT=n_out, TIE=total[r] - n_in - n_out, total=total[r])
    return out


def shares(path, delta_cells=DELTA_CELLS, regions=('all', 'R10')):
    """Counts and shares for one snapshot file (io6d format), with its sidecar's identity."""
    side = io6d.sidecar(path)
    V = SR.Snapshot(path)
    g = G6.make((int(side['n_R']), int(side['n_phi'])), dtype=V.dtype)
    kind = kind_of(side['set'])
    deltas = [c * g.dR64 for c in delta_cells]
    counts = count_classes(V, kind, deltas, g, side['layout'], regions)
    res = dict(path=os.path.abspath(path), set=side['set'], type=kind, grid=side['grid'], tau=side['tau'],
               layout=side['layout'], steps=side['steps'], dtype=str(V.dtype), dR=g.dR64,
               code=side.get('code'), regions={}, read_s=V.read_s, read_GB=V.read_bytes / 1e9)
    for region, by_d in counts.items():
        res['regions'][region] = []
        for c, d in zip(delta_cells, deltas):
            n = by_d[d]
            res['regions'][region].append(dict(cells=c, delta=d, total=n['total'],
                                               **{k: n[k] for k in ('IN', 'TIE', 'OUT')},
                                               **{'share_' + k: n[k] / n['total'] for k in ('IN', 'TIE', 'OUT')}))
    return res


def snapshot_path(grid, set_name, tau, layout='half'):
    stem = '%s_%s_%s' % (set_name, grid, layout)
    return os.path.join(CFG.out_dir(grid, set_name), 'V_%s_tau%s.npy' % (stem, MA.tau_tag(tau)))


def write_json(path, obj):
    tmp = '%s.tmp-%d' % (path, os.getpid())
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def table_line(r, region='all', cells=1.0):
    row = [x for x in r['regions'][region] if x['cells'] == cells][0]
    return ('%-6s tau %4.1f  %-4s  IN %6.2f %%  TIE %6.2f %%  OUT %6.2f %%'
            % (r['set'], r['tau'], region, 100 * row['share_IN'], 100 * row['share_TIE'], 100 * row['share_OUT']))


def result_key(r):
    """A result's identity in certify_<grid>.json: (set, tau, layout)."""
    return (r['set'], round(float(r['tau']), 9), r['layout'])


def merge_results(old, new):
    """old's results with each (set, tau, layout) that new holds replaced by new's, in set and tau order."""
    keep = {result_key(r): r for r in old}
    keep.update({result_key(r): r for r in new})
    order = {s: i for i, s in enumerate(CFG.SETS)}
    return sorted(keep.values(), key=lambda r: (order.get(r['set'], len(order)), float(r['tau']), r['layout']))


def run_tag():
    """This run's name in its progress file: the Slurm job id on PACE, else the process id."""
    return os.environ.get('SLURM_JOB_ID') or 'pid%d' % os.getpid()


def read_json(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def finish(dest, grid, results, missing, code, tag):
    """Merge this completed run's results into dest (certify_<grid>.json), keeping every other entry."""
    old = read_json(dest)
    run = dict(job=tag, code=code, finished=time.strftime('%Y-%m-%d %H:%M:%S'),
               snapshots=[[r['set'], r['tau']] for r in results], missing=missing)
    write_json(dest, dict(grid=grid, delta_cells=DELTA_CELLS, regions=['all', 'R10'], code=code,
                          results=merge_results(old.get('results', []), results), missing=missing,
                          runs=old.get('runs', []) + [run]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--grid', required=True)
    ap.add_argument('--sets', nargs='*', default=list(CFG.SETS))
    ap.add_argument('--taus', default=','.join('%g' % t for t in CFG.SNAP_TAUS))
    ap.add_argument('--layout', default='half', choices=('full', 'half'))
    ap.add_argument('--out', default=None, help='folder for certify_<grid>.json (default $AE8900_STAGE4_OUT)')
    a = ap.parse_args(argv)
    taus = [float(t) for t in a.taus.split(',') if t.strip()]
    out = os.path.abspath(a.out or CFG.OUT_ROOT)
    os.makedirs(out, exist_ok=True)
    dest = os.path.join(out, 'certify_%s.json' % a.grid)
    tag, code = run_tag(), io6d.code_version()
    part = os.path.join(out, 'certify_%s.%s.part.json' % (a.grid, tag))
    results, missing = [], []
    for s in a.sets:
        for tau in taus:
            p = snapshot_path(a.grid, s, tau, a.layout)
            if not os.path.exists(p):
                missing.append(p)
                continue
            t0 = time.time()
            r = shares(p)
            r.update(seconds=time.time() - t0, job=tag, certify_code=code)
            results.append(r)
            print('%s   R10: IN %.2f %%  TIE %.2f %%   (%.0f s; read %.1f GB in %.0f s, %.0f MB/s)' % (
                table_line(r), 100 * r['regions']['R10'][2]['share_IN'], 100 * r['regions']['R10'][2]['share_TIE'],
                r['seconds'], r['read_GB'], r['read_s'], 1e3 * r['read_GB'] / max(r['read_s'], 1e-9)), flush=True)
            write_json(part, dict(grid=a.grid, delta_cells=DELTA_CELLS, regions=['all', 'R10'], code=code, job=tag,
                                  complete=False, results=results, missing=missing))
    for p in missing:
        print('missing: %s' % p)
    finish(dest, a.grid, results, missing, code, tag)
    if os.path.exists(part):
        os.remove(part)
    print('merged %d results into %s' % (len(results), dest))
    return 0 if results and not missing else 1


if __name__ == '__main__':
    sys.exit(main())
