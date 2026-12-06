"""
test_u7_postproc.py -- Layer 2, Stage 4.  Test U7 (tests/CRITERIA.md, Part 7): postproc6d.py against
brute force and the production initial value, on the stand-in runs of all six sets on 7x10
(float64, tau = 2, 4, 5, 6) in $AE8900_STAGE4_OUT, as harness_accept_brute.py uses them.
"""

import os
import sys

import _common as C                                       # sets the import paths
import numpy as np

import accept6d as AC
import certify6d as CT
import indexmaps as IM
import lookup6d as LK
import postproc6d as PP
import targets as TG

GRID = os.environ.get('AE8900_U7_GRID', '7x10')
N_PSYM = 20000


def full_grid_nodes(g):
    """Index tuple of every full-grid real node."""
    rows = AC.real_rows(g)
    p = np.meshgrid(rows, np.arange(g.n_phi), np.arange(g.n_phi), indexing='ij')
    p = [q.ravel() for q in p]
    i1, i2 = np.meshgrid(np.arange(p[0].size), np.arange(p[0].size), indexing='ij')
    i1, i2 = i1.ravel(), i2.ravel()
    return (p[0][i1], p[1][i1], p[2][i1], p[0][i2], p[1][i2], p[2][i2])


def brute_classes(W, g, idx, d):
    return {s: CT.classify(LK.read_nodes(W[s], g, 'half', idx), CT.kind_of(s), d) for s in PP.SET_ORDER}


def brute_summary(cls, keep):
    """R1 and R2 node by node, with code separate from postproc6d.summary."""
    IN, TIE, OUT = CT.IN, CT.TIE, CT.OUT
    c = {s: v[keep] for s, v in cls.items()}
    out = dict(total=int(keep.sum()), levels={})
    for L, order in PP.LEVELS.items():
        isin = np.stack([c[s] == IN for _, s in order])                   # (5, N)
        istie = np.stack([c[s] == TIE for _, s in order])
        j = np.where(isin.any(0), isin.argmax(0), len(order))             # first certified level, 5 = f
        before = np.vstack([np.zeros((1, istie.shape[1]), bool), np.cumsum(istie, 0) > 0])   # any TIE before j
        tie = before[j, np.arange(j.size)]
        names = [o for o, _ in order] + ['f']
        out['levels'][L] = {names[q]: dict(clean=int(((j == q) & ~tie).sum()), tie=int(((j == q) & tie).sum()))
                            for q in range(len(names))}
    both = (c['ab'] == IN) & (c['ac'] == IN)
    out['doctrine'] = dict(a_out=int((both & (c['a'] == OUT)).sum()), a_tie=int((both & (c['a'] == TIE)).sum()))
    inner = (c['abc'] == IN) & (c['a'] != IN)
    ab, ac = c['ab'] == IN, c['ac'] == IN
    out['inside_abc_not_a'] = dict(total=int(inner.sum()), ab_and_ac=int((inner & ab & ac).sum()),
                                   ab_only=int((inner & ab & ~ac).sum()), ac_only=int((inner & ~ab & ac).sum()),
                                   neither=int((inner & ~ab & ~ac).sum()))
    pairs = {}
    for x in (IN, TIE, OUT):
        for y in (IN, TIE, OUT):
            if x != y:
                pairs['%s/%s' % (CT.CLASS_NAMES[x], CT.CLASS_NAMES[y])] = int(((c['abce'] == x) & (c['abcde'] == y)).sum())
    out['abce_vs_abcde'] = dict(differ=sum(pairs.values()), pairs=pairs)
    return out


def main():
    rec = C.Recorder('U7', 'postproc6d.py: partitions, sections, P diagnostic (%s, float64)' % GRID)
    W, g = {}, None
    for s in PP.SET_ORDER:
        _, _, g = AC.snapshot(GRID, s, 6.0)
        W[s] = np.load(CT.snapshot_path(GRID, s, 6.0))
    deltas = [c * g.dR64 for c in PP.DELTA_CELLS] + [0.05]      # 0.05: every class occurs on 7x10
    idx = full_grid_nodes(g)
    x = LK.node_states(g, idx)
    keep = {'all': np.ones(idx[0].size, bool), 'R10': (x[:, 0] <= 10 + 1e-12) & (x[:, 3] <= 10 + 1e-12)}

    # U7.1, U7.2
    arrs = {s: AC.snapshot(GRID, s, 6.0)[0] for s in PP.SET_ORDER}
    hist = PP.joint_histograms(arrs, g, deltas)
    bad1, bad2, n1 = [], [], 0
    for d, cname in zip(deltas, list(PP.DELTA_CELLS) + ['delta 0.05']):
        cls = brute_classes(W, g, idx, d)
        code = PP.joint_code([cls[s] for s in PP.SET_ORDER])
        for r in PP.REGIONS:
            hb = np.bincount(code[keep[r]].ravel(), minlength=PP.N_CODES)
            n1 += 1
            if not np.array_equal(hb, hist[r][d]):
                bad1.append('%s c=%s' % (r, cname))
            if PP.summary(hist[r][d]) != brute_summary(cls, keep[r]):
                bad2.append('%s c=%s' % (r, cname))
    s1 = PP.summary(hist['all'][deltas[3]])
    rec.check('U7.1', 'joint histograms against brute force over every full-grid real node', 'equal' if not bad1 else bad1,
              'equal', not bad1, '%d histograms (2 regions x 4 deltas), %d nodes' % (n1, idx[0].size))
    rec.check('U7.2', 'levels, doctrine split, regions inside {a,b,c}\\{a}, {a,b,c,e} vs {a,b,c,d,e}: summary vs node by node',
              'equal' if not bad2 else bad2, 'equal', not bad2,
              'at delta 0.05, all: L2 levels %s; doctrine %s; abce/abcde differ %d' % (
                  {k: v['clean'] + v['tie'] for k, v in s1['levels']['L2'].items()}, s1['doctrine'],
                  s1['abce_vs_abcde']['differ']))

    # U7.3 - U7.6
    arrays, manifest, psym = PP.gather_pass(GRID, ['sections', 'psym'], N_PSYM, log=lambda m: None)
    bad3, n3 = [], 0
    for s in PP.SET_ORDER:
        for tau in PP.snapshot_taus(GRID, s):
            A = np.load(CT.snapshot_path(GRID, s, tau))
            for sec in PP.SECTIONS:
                want = LK.read_nodes(A, g, 'half', PP.section_index(g, sec)).reshape(PP.section_shape(g))
                got = arrays['%s_%s_tau%s' % (sec, s, PP.tag(tau))]
                n3 += 1
                if not (want.dtype == got.dtype and want.tobytes() == got.tobytes()):
                    bad3.append('%s %s tau %g' % (sec, s, tau))
    rec.check('U7.3', 'sections at every set and snapshot tau against read_nodes on np.load arrays',
              'bitwise' if not bad3 else bad3, 'bitwise', not bad3, '%d section arrays' % n3)
    bad4 = []
    for s in PP.SET_ORDER:
        V0, _ = TG.set_arrays(s, g, 'half', dtype=np.float64)
        for sec in PP.SECTIONS:
            want = LK.read_nodes(V0, g, 'half', PP.section_index(g, sec)).reshape(PP.section_shape(g))
            if want.tobytes() != np.asarray(arrays['%s_%s_tau0' % (sec, s)], np.float64).tobytes():
                bad4.append('%s %s' % (sec, s))
    rec.check('U7.4', 'tau = 0 sections against targets.set_arrays (the production initial value)',
              'bitwise' if not bad4 else bad4, 'bitwise', not bad4, '12 arrays')
    rng = np.random.default_rng(psym['seed'])
    sidx = AC.sample_nodes(g, N_PSYM, rng, omega=False)
    pidx = sidx[3:] + sidx[:3]
    bad5 = []
    for s in PP.SET_ORDER:
        for tau in PP.snapshot_taus(GRID, s):
            A = np.load(CT.snapshot_path(GRID, s, tau))
            v, pv = LK.read_nodes(A, g, 'half', sidx), LK.read_nodes(A, g, 'half', pidx)
            got = psym['runs']['%s tau %g' % (s, tau)]
            want = PP.psym_stats(v, pv, sidx, g, CT.kind_of(s), psym['delta'])
            cc = int((CT.classify(v, CT.kind_of(s), psym['delta']) != CT.classify(pv, CT.kind_of(s), psym['delta'])).sum())
            if got != want or got['max_abs'] != float(np.abs(v - pv).max()) or got['class_changes'] != cc:
                bad5.append('%s tau %g' % (s, tau))
    rec.check('U7.5', 'P diagnostic against read_nodes on np.load arrays (same nodes)', 'equal' if not bad5 else bad5,
              'equal', not bad5, '%d nodes per snapshot' % N_PSYM)
    bad6 = []
    for sec in PP.SECTIONS:
        sx = LK.node_states(g, PP.section_index(g, sec))
        live = (AC.in_omega(sx[:, :3]) & AC.in_omega(sx[:, 3:])).reshape(PP.section_shape(g))
        for k, a in arrays.items():
            if k.startswith('s1_%s_' % sec) and not np.array_equal(a == PP.NO_LABEL, ~live):
                bad6.append(k)
    n6 = sum(1 for k in arrays if k.startswith('s1_'))
    rec.check('U7.6', 'Stage 1 labels on the sections: NO_LABEL exactly outside Omega', 'exact' if not bad6 else bad6,
              'exact', not bad6 and n6 == 2 * 6 * 4, '%d label arrays' % n6)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
