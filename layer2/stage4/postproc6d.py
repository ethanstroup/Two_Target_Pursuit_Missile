"""
postproc6d.py -- Layer 2, Stage 4.  One pass over the production snapshots for the results that come
after the acceptance tests, and for the dashboard (tests/CRITERIA.md Part 7, report-only; code test U7).

PARTS
  partition   At every tau where all six sets have a snapshot: the joint class of the six sets at each
              real node, as a 3^6 = 729-bin histogram weighted over the full grid (certify6d's phi_1
              weights), per region ('all', 'R10') and delta = c * dR, c in (0.5, 1, 2).  Everything
              of Part 7's R1-R2 is a function of that histogram: the L2 and L5 levels with their
              tie flags (Formulation v0.4 section 5.2), the doctrine region
              (G({a,b}) & G({a,c})) \\ G({a}) and its neighbours, and where {a,b,c,e} and {a,b,c,d,e}
              differ (ColdReview F4.6).  -> post/partition_<grid>.json
  sections    V of every set on the mirror section x_Q(y) = (y, Rf y) and the stacked section
              x_P(y) = (y, y), y over every real pair node, at tau = 0 (the initial value) and every
              snapshot tau; Stage 1's labels at the live section nodes for tau = 2, 4, 5, 6.
              -> post/sections_<grid>.npz (+ .json manifest)
  psym        P symmetry (Part 7 D1): on n random real nodes per set and tau, |V - V o P|, the class
              changes x -> Px at one cell, the nodes with the largest differences, and where the
              differences above 0.01 delta sit by (R_1 row, R_2 row).  -> post/psym_<grid>.json
READS.  Snapshots through snapread: the partition reads one R_1 row of all six sets at a time; the
sections and psym gather all their nodes of one snapshot in one pass (accept6d.read_many).

    python postproc6d.py --grid G42                       every part, every snapshot found
    python postproc6d.py --grid G30 --parts partition --taus 6
Each output is written to <name>.<job>.part.<ext> while it grows and renamed when its part completes,
so a killed run leaves the earlier outputs as they were.
"""

import argparse
import os
import sys
import time

import numpy as np

import accept6d as AC
import certify6d as CT
import config as CFG
import io6d
import lookup6d as LK
import snapread as SR
import targets as TG

SET_ORDER = tuple(CFG.SETS)                       # a, ac, ab, abc, abce, abcde: digit i of the joint code
N_CODES = 3 ** len(SET_ORDER)
DELTA_CELLS = (0.5, 1.0, 2.0)
REGIONS = ('all', 'R10')
LEVELS = {                                         # (outcome, set whose certification gives it), best first
    'L2': (('a', 'a'), ('b', 'ab'), ('c', 'abc'), ('e', 'abce'), ('d', 'abcde')),
    'L5': (('a', 'a'), ('c', 'ac'), ('b', 'abc'), ('e', 'abce'), ('d', 'abcde')),
}
SECTIONS = ('mirror', 'stacked')
EXTRA_TAUS = (9.0, 12.0)                          # the tau-convergence snapshots ({a,b}, {a,c})
NO_LABEL = 127                                    # Stage 1 label at a section node outside Omega


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------

def out_dir(out=None):
    d = os.path.abspath(out or os.path.join(CFG.OUT_ROOT, 'post'))
    os.makedirs(d, exist_ok=True)
    return d


def run_tag():
    return CT.run_tag()


def part_path(final):
    stem, ext = os.path.splitext(final)
    return '%s.%s.part%s' % (stem, run_tag(), ext)


def finish_json(final, obj):
    """Write obj to final through its progress name (a killed run leaves final as it was)."""
    p = part_path(final)
    CT.write_json(p, obj)
    os.replace(p, final)


def save_npz(final, arrays):
    p = part_path(final)
    with open(p, 'wb') as f:
        np.savez(f, **arrays)
    os.replace(p, final)


def snapshot_taus(grid, set_name, taus=None):
    """The snapshot taus of a set that exist on disk (CFG.SNAP_TAUS and the tau-convergence ones)."""
    cand = sorted(set(CFG.SNAP_TAUS) | set(EXTRA_TAUS)) if taus is None else taus
    return [t for t in cand if os.path.exists(CT.snapshot_path(grid, set_name, t))]


# ---------------------------------------------------------------------------
# Joint classes of the six sets
# ---------------------------------------------------------------------------

def joint_code(classes):
    """int16 code sum_i (class_i + 1) 3^i over SET_ORDER; classes is a list of int8 arrays."""
    code = np.zeros(classes[0].shape, np.int16)
    for i, c in enumerate(classes):
        code += (c.astype(np.int16) + 1) * np.int16(3 ** i)
    return code


def decode(code):
    """{set: class} of one joint code."""
    out = {}
    for s in SET_ORDER:
        out[s] = code % 3 - 1
        code //= 3
    return out


def weighted_bincount(code, w):
    """729-bin histogram of code (k1h, ...) with weight w[k1] per stored phi_1 index."""
    h = np.zeros(N_CODES, np.int64)
    for k in range(code.shape[0]):
        h += w[k] * np.bincount(code[k].ravel(), minlength=N_CODES).astype(np.int64)
    return h


def joint_histograms(arrs, g, deltas, regions=REGIONS):
    """{region: {delta: hist}} over the full grid's real nodes; arrs = {set: half-layout array or Snapshot}."""
    w = CT.phi1_weights(g.n_phi, 'half')
    rows = {r: CT.region_rows(g, r) for r in regions}
    union = np.unique(np.concatenate([rows[r] for r in regions]))
    hist = {r: {d: np.zeros(N_CODES, np.int64) for d in deltas} for r in regions}
    for a1 in union:                                               # one R_1 row of every set at a time
        V = {s: np.asarray(SR.read_row(arrs[s], a1)[:, :, union], np.float64) for s in SET_ORDER}
        for d in deltas:
            code = joint_code([CT.classify(V[s], CT.kind_of(s), d) for s in SET_ORDER])
            for r in regions:
                if a1 not in rows[r]:
                    continue
                sel = np.searchsorted(union, rows[r])
                hist[r][d] += weighted_bincount(code if sel.size == union.size else code[:, :, sel], w)
    return hist


# ---------------------------------------------------------------------------
# What the histogram says (Part 7, R1 and R2)
# ---------------------------------------------------------------------------

def level_of(cls, order):
    """(outcome the team can guarantee, tie flag): the first certified set of the ordering; the flag
    is set when a better level's set is TIE (the 'or better by a tie or graze' class, v0.4 section 5.2)."""
    tie = False
    for outcome, s in order:
        if cls[s] == CT.IN:
            return outcome, tie
        tie = tie or cls[s] == CT.TIE
    return 'f', tie


def levels(hist, order):
    """{outcome: {'clean': n, 'tie': n}} for one ordering."""
    out = {o: dict(clean=0, tie=0) for o, _ in order}
    out['f'] = dict(clean=0, tie=0)
    for code in np.flatnonzero(hist):
        o, tie = level_of(decode(int(code)), order)
        out[o]['tie' if tie else 'clean'] += int(hist[code])
    return out


def count_where(hist, pred):
    return int(sum(int(hist[c]) for c in np.flatnonzero(hist) if pred(decode(int(c)))))


def summary(hist):
    """Derived counts of Part 7 R1 and R2 from one joint histogram."""
    IN, TIE, OUT = CT.IN, CT.TIE, CT.OUT
    total = int(hist.sum())
    inner = lambda c: c['abc'] == IN and c['a'] != IN                      # G(abc) \ G(a), where L2 and L5 differ
    res = dict(total=total, levels={L: levels(hist, o) for L, o in LEVELS.items()})
    res['doctrine'] = dict(
        a_out=count_where(hist, lambda c: c['ab'] == IN and c['ac'] == IN and c['a'] == OUT),
        a_tie=count_where(hist, lambda c: c['ab'] == IN and c['ac'] == IN and c['a'] == TIE))
    res['inside_abc_not_a'] = dict(
        total=count_where(hist, inner),
        ab_and_ac=count_where(hist, lambda c: inner(c) and c['ab'] == IN and c['ac'] == IN),
        ab_only=count_where(hist, lambda c: inner(c) and c['ab'] == IN and c['ac'] != IN),
        ac_only=count_where(hist, lambda c: inner(c) and c['ab'] != IN and c['ac'] == IN),
        neither=count_where(hist, lambda c: inner(c) and c['ab'] != IN and c['ac'] != IN))
    pairs = {}
    for x in (IN, TIE, OUT):
        for y in (IN, TIE, OUT):
            if x != y:
                n = count_where(hist, lambda c, x=x, y=y: c['abce'] == x and c['abcde'] == y)
                pairs['%s/%s' % (CT.CLASS_NAMES[x], CT.CLASS_NAMES[y])] = n
    res['abce_vs_abcde'] = dict(differ=sum(pairs.values()), pairs=pairs)
    return res


def partition(grid, taus=None, regions=REGIONS, delta_cells=DELTA_CELLS, log=print):
    """Part 'partition' for one grid: histograms and summaries at every tau with all six snapshots."""
    if taus is None:
        taus = [t for t in CFG.SNAP_TAUS if all(t in snapshot_taus(grid, s) for s in SET_ORDER)]
    out = dict(grid=grid, set_order=list(SET_ORDER), code='sum_i (class_i + 1) 3^i, class IN 1 / TIE 0 / OUT -1',
               delta_cells=list(delta_cells), regions=list(regions), taus={}, code_version=io6d.code_version())
    for tau in taus:
        t0 = time.time()
        arrs, g = {}, None
        for s in SET_ORDER:
            arrs[s], _, g = AC.snapshot(grid, s, tau)
        deltas = [c * g.dR64 for c in delta_cells]
        hist = joint_histograms(arrs, g, deltas, regions)
        res = {}
        for r in regions:
            res[r] = {}
            for c, d in zip(delta_cells, deltas):
                res[r]['%g' % c] = dict(delta=d, hist=[int(v) for v in hist[r][d]], summary=summary(hist[r][d]))
        out['taus']['%g' % tau] = dict(results=res, seconds=time.time() - t0,
                                       read_GB=sum(a.read_bytes for a in arrs.values()) / 1e9)
        s1 = res['all']['1']['summary']
        log('partition %s tau %g: doctrine %d (+%d with {a} TIE) of %d; abce/abcde differ at %d   (%.0f s)'
            % (grid, tau, s1['doctrine']['a_out'], s1['doctrine']['a_tie'], s1['total'],
               s1['abce_vs_abcde']['differ'], time.time() - t0))
    return out


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------

def rf_perm(n):
    """Angle index k -> (n - k) mod n (the reflection Rf)."""
    return (n - np.arange(n)) % n


def section_index(g, section):
    """Full-grid index tuple of a section over (real rows, n, n), flattened C-order."""
    a, k, l = np.meshgrid(AC.real_rows(g), np.arange(g.n_phi), np.arange(g.n_phi), indexing='ij')
    a, k, l = a.ravel(), k.ravel(), l.ravel()
    if section == 'mirror':
        r = rf_perm(g.n_phi)
        return (a, k, l, a, r[k], r[l])
    if section == 'stacked':
        return (a, k, l, a, k, l)
    raise ValueError(section)


def section_shape(g):
    return (g.n_Rt - g.n_ghost, g.n_phi, g.n_phi)


def stored_pair_indices(g, section):
    """(k1, l1, k2, l2) on (real rows, n, n) of the node the half layout stores for each section node:
    the node itself where its phi_1 index is at most n/2, else its Rf image (indexmaps.half_index)."""
    n, r = g.n_phi, rf_perm(g.n_phi)
    _, k, l = np.meshgrid(np.arange(g.n_Rt - g.n_ghost), np.arange(n), np.arange(n), indexing='ij')
    k2, l2 = (r[k], r[l]) if section == 'mirror' else (k, l)
    flip = k > n // 2
    pick = lambda q: np.where(flip, r[q], q)                                       # noqa: E731
    return pick(k), pick(l), pick(k2), pick(l2)


def initial_sections(g, set_name, tables):
    """{section: V(x, 0)} from the recipe at the section nodes, evaluated where the half layout stores
    each node (so that, like the snapshots, a node with phi_1 index above n/2 carries V0 at its Rf image)."""
    rho, kind = CFG.SETS[set_name][0], CFG.SETS[set_name][1]
    m = np.arange(g.n_Rt - g.n_ghost)[:, None, None]
    out = {}
    for sec in SECTIONS:
        k1, l1, k2, l2 = stored_pair_indices(g, sec)
        t1 = {key: v[m, k1, l1] for key, v in tables.items()}
        t2 = {key: v[m, k2, l2] for key, v in tables.items()}
        args = (t1['lA'], t2['lA'], t1['lB'], t2['lB'])
        if rho != 'I':
            args += (t1['W1'], t2['W1'], t1['W2'], t2['W2'])
        rr, rt = TG.recipe(rho, *args)
        out[sec] = np.asarray(TG.start_and_obstacle(kind, rr, rt)[0], np.float64)
    return out


def live_mask(g, idx):
    x = LK.node_states(g, idx)
    return AC.in_omega(x[:, :3]) & AC.in_omega(x[:, 3:])


# ---------------------------------------------------------------------------
# P symmetry (Part 7 D1)
# ---------------------------------------------------------------------------

def psym_stats(v, pv, idx, g, kind, delta, top=20):
    d = np.abs(v - pv)
    c, pc = CT.classify(v, kind, delta), CT.classify(pv, kind, delta)
    rows = AC.real_rows(g)
    big = d > 0.01 * delta
    a1 = np.searchsorted(rows, idx[0][big])
    a2 = np.searchsorted(rows, idx[3][big])
    where = np.zeros((rows.size, rows.size), np.int64)
    np.add.at(where, (a1, a2), 1)
    k = min(top, d.size)
    worst = np.argpartition(-d, k - 1)[:k]
    worst = worst[np.argsort(-d[worst])]
    x = LK.node_states(g, tuple(i[worst] for i in idx))
    return dict(n=int(d.size), max_abs=float(d.max()), mean_abs=float(d.mean()),
                quantiles={q: float(np.quantile(d, float(q))) for q in ('0.99', '0.999', '0.9999')},
                above={'%g' % f: int((d > f * delta).sum()) for f in (0.001, 0.01, 0.1, 1.0)},
                class_changes=int((c != pc).sum()),
                certified_flips=int((((c == CT.IN) & (pc == CT.OUT)) | ((c == CT.OUT) & (pc == CT.IN))).sum()),
                where_above_0p01_delta=where.tolist(),
                worst=[dict(index=[int(i[j]) for i in idx], state=[float(s) for s in x[m]],
                            v=float(v[j]), pv=float(pv[j])) for m, j in enumerate(worst)])


# ---------------------------------------------------------------------------
# One pass per snapshot: sections and psym
# ---------------------------------------------------------------------------

def gather_pass(grid, parts, n_psym, seed=1206, with_stage1=True, log=print):
    """Sections and psym for every set and snapshot tau of a grid."""
    _, _, g = AC.snapshot(grid, SET_ORDER[0], snapshot_taus(grid, SET_ORDER[0])[0])
    d = AC.delta_of(g)
    sec_idx = {sec: section_index(g, sec) for sec in SECTIONS}
    arrays, manifest = {}, dict(grid=grid, n_R=g.n_R, n_phi=g.n_phi, delta=d, dR=g.dR64, sections=list(SECTIONS),
                                shape=list(section_shape(g)), sets={}, stage1_codes=None,
                                code_version=io6d.code_version())
    psym = dict(grid=grid, delta=d, n=n_psym, seed=seed, rows_R=[float(g.R64[a]) for a in AC.real_rows(g)], runs={})
    if 'sections' in parts:
        arrays['R'] = g.R64[AC.real_rows(g)]
        arrays['phi'] = g.phi64
        for sec in SECTIONS:
            arrays['live_%s' % sec] = live_mask(g, sec_idx[sec]).reshape(section_shape(g))
        tables = TG.pair_tables(g)
        for s in SET_ORDER:
            for sec, v0 in initial_sections(g, s, tables).items():
                arrays['%s_%s_tau0' % (sec, s)] = v0
    rng = np.random.default_rng(seed)
    pidx_cache = None
    for s in SET_ORDER:
        taus = snapshot_taus(grid, s)
        manifest['sets'][s] = dict(type=CT.kind_of(s), recipe=CFG.SETS[s][0], taus=[0.0] + taus)
        for tau in taus:
            t0 = time.time()
            V, side, _ = AC.snapshot(grid, s, tau)
            lists, names = [], []
            if 'sections' in parts:
                lists += [sec_idx[sec] for sec in SECTIONS]
                names += list(SECTIONS)
            if 'psym' in parts:
                if pidx_cache is None:
                    idx = AC.sample_nodes(g, n_psym, rng, omega=False)
                    pidx_cache = (idx, idx[3:] + idx[:3])
                lists += list(pidx_cache)
                names += ['x', 'Px']
            vals = dict(zip(names, AC.read_many(V, g, lists)))
            if 'sections' in parts:
                for sec in SECTIONS:
                    arrays['%s_%s_tau%s' % (sec, s, tag(tau))] = vals[sec].reshape(section_shape(g))
            if 'psym' in parts:
                psym['runs']['%s tau %g' % (s, tau)] = psym_stats(vals['x'], vals['Px'], pidx_cache[0], g,
                                                                    CT.kind_of(s), d)
            log('gather %s %s tau %g: %.1f GB in %.0f s%s' % (
                grid, s, tau, V.read_bytes / 1e9, time.time() - t0,
                ('; P: max %.2e, class changes %d of %d' % (psym['runs']['%s tau %g' % (s, tau)]['max_abs'],
                                                           psym['runs']['%s tau %g' % (s, tau)]['class_changes'],
                                                           n_psym)) if 'psym' in parts else ''))
    if 'sections' in parts and with_stage1:
        stage1_sections(g, sec_idx, arrays, manifest, log)
    return arrays, manifest, psym


def tag(tau):
    return ('%g' % tau).replace('.', 'p')


def stage1_sections(g, sec_idx, arrays, manifest, log=print):
    """Stage 1 labels of every set at the live section nodes, tau = 2, 4, 5, 6, the 6D delta."""
    pf = AC.field()
    tbs = AC.tubes(pf)
    d = AC.delta_of(g)
    for sec in SECTIONS:
        live = arrays['live_%s' % sec].ravel()
        x = LK.node_states(g, tuple(i[live] for i in sec_idx[sec]))
        for tau in CFG.SNAP_TAUS:
            lab, _ = AC.stage1_labels(pf, tbs, x, tau, d)
            for s in SET_ORDER:
                a = np.full(live.size, NO_LABEL, np.int8)
                a[live] = lab[s]
                arrays['s1_%s_%s_tau%s' % (sec, s, tag(tau))] = a.reshape(section_shape(g))
        log('stage 1 labels on the %s section: %d live nodes' % (sec, int(live.sum())))
    manifest['stage1_codes'] = dict(IN=int(AC.S1.IN), TIE=int(AC.S1.TIE), UNKNOWN=int(AC.S1.UNKNOWN),
                                    OUT=int(AC.S1.OUT), CONFLICT=int(AC.S1.CONFLICT), outside_omega=NO_LABEL)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--grid', required=True)
    ap.add_argument('--parts', nargs='*', default=['partition', 'sections', 'psym'])
    ap.add_argument('--taus', default=None, help='partition taus, e.g. 2,4,5,6 (default: every complete tau)')
    ap.add_argument('--n-psym', type=int, default=10 ** 7)
    ap.add_argument('--no-stage1', action='store_true', help='sections without Stage 1 labels')
    ap.add_argument('--out', default=None, help='folder (default $AE8900_STAGE4_OUT/post)')
    a = ap.parse_args(argv)
    out = out_dir(a.out)
    t0 = time.time()
    if 'partition' in a.parts:
        taus = [float(t) for t in a.taus.split(',')] if a.taus else None
        finish_json(os.path.join(out, 'partition_%s.json' % a.grid), partition(a.grid, taus))
    if 'sections' in a.parts or 'psym' in a.parts:
        arrays, manifest, psym = gather_pass(a.grid, a.parts, a.n_psym, with_stage1=not a.no_stage1)
        if 'sections' in a.parts:
            save_npz(os.path.join(out, 'sections_%s.npz' % a.grid), arrays)
            finish_json(os.path.join(out, 'sections_%s.json' % a.grid), manifest)
        if 'psym' in a.parts:
            finish_json(os.path.join(out, 'psym_%s.json' % a.grid), psym)
    print('postproc6d %s: %s done in %.0f s -> %s' % (a.grid, ', '.join(a.parts), time.time() - t0, out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
