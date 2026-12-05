"""
harness_accept_brute.py -- Layer 2, Stage 4.  A harness cross-check, not a registered test: accept6d's
row sweeps (A1 regression, A2 nesting, A7 horizon) and A4's sampled read path against brute force over
every full-grid real node, read through lookup6d.read_nodes from the whole array loaded with np.load
(so independent of snapread.py), with delta lowered to 0.05 so that every class occurs.  Needs
stand-in runs of all six sets on 7x10 (tau = 2, 4, 5, 6) in $AE8900_STAGE4_OUT:

    for s in a ac ab abc abce abcde; do python run_set.py --set $s --grid 7x10 --device cpu; done
    AE8900_ACCEPT_HARNESS=1 python tests/harness_accept_brute.py

Run 2026-12-04 in the cloud workspace: every count equal to brute force.  2026-12-04 (night): the brute-force
side loads the arrays with np.load (accept6d reads through snapread.py since then), and the gather
of several index sets in one pass (read_many, A3 and the predictions) is checked too.
"""
import numpy as np

import _common as C                                       # sets the import paths
import accept6d as AC
import certify6d as CT
import lookup6d as LK

GRID, D = '7x10', 0.05
print(C.versions())
AC.delta_of = lambda g: D
pf = AC.field()
V0, _, g = AC.snapshot(GRID, 'a', 2.0)
rows = AC.real_rows(g); n = g.n_phi
A1, K1, L1, A2, K2, L2 = np.meshgrid(rows, np.arange(n), np.arange(n), rows, np.arange(n), np.arange(n), indexing='ij')
idx = tuple(a.reshape(-1) for a in (A1, K1, L1, A2, K2, L2))
y1 = np.stack([g.R64[idx[0]], g.phi64[idx[1]], g.phi64[idx[2]]], -1)
whole = lambda s, t: AC.snapshot(GRID, s, t, load=True)[0]                 # np.load, all in memory
cls = lambda s, t: CT.classify(LK.read_nodes(whole(s, t), g, 'half', idx), CT.kind_of(s), D)

# A1
slab = 6.0
r = AC.regression(GRID, 2.0, pf=pf, slab=slab)
om = AC.in_omega(y1) & (g.R64[idx[3]] > slab)
c3full = AC.classes_3d(pf, AC.pair_states(g).reshape(-1, 3), 'a', 2.0, D).reshape(len(rows), n, n)
near = AC.near_boundary(c3full)
for s in ('a', 'ac', 'ab'):
    c3 = AC.classes_3d(pf, AC.pair_states(g).reshape(-1, 3), s, 2.0, D).reshape(len(rows), n, n)
    nb = AC.near_boundary(c3)[idx[0] - rows[0], idx[1], idx[2]]
    c3i = c3[idx[0] - rows[0], idx[1], idx[2]]
    c6 = cls(s, 2.0)
    con = (((c6 == CT.IN) & (c3i == CT.OUT)) | ((c6 == CT.OUT) & (c3i == CT.IN))) & om
    mis = (c6 != c3i) & om
    b = dict(total=int(om.sum()), mismatch=int(mis.sum()), mismatch_near=int((mis & nb).sum()),
             contra_interior=int((con & ~nb).sum()), contra_near=int((con & nb).sum()))
    print('A1', s, r['sets'][s] == b, b)

# A2
r = AC.nesting(GRID, 4.0)
reg = {'all': np.ones(idx[0].size, bool), 'R10': (g.R64[idx[0]] <= 10 + 1e-12) & (g.R64[idx[3]] <= 10 + 1e-12)}
C = {s: cls(s, 4.0) for s in ('a', 'ab', 'ac', 'abc', 'abce', 'abcde')}
ok = True
for rg, m in reg.items():
    ok &= r['total'][rg] == int(m.sum())
    for (sm, lg) in AC.SAME_TYPE + AC.CROSS_TYPE:
        a, b = C[sm], C[lg]
        bb = dict(violations=int(((a == CT.IN) & (b == CT.OUT) & m).sum()), in_tie=int(((a == CT.IN) & (b == CT.TIE) & m).sum()),
                  in_small=int(((a == CT.IN) & m).sum()))
        ok &= r['regions'][rg]['%s<%s' % (sm, lg)] == bb
print('A2 match', ok, {k: v for k, v in r['regions']['all'].items()})

# A7
r = AC.horizon(GRID, 'ab', taus=(2.0, 4.0, 6.0))
c = {t: cls('ab', t) for t in (2.0, 4.0, 6.0)}
ok = True
for rg, m in reg.items():
    T = int(m.sum())
    for t in (2.0, 4.0, 6.0):
        for k, cc in (('IN', CT.IN), ('TIE', CT.TIE), ('OUT', CT.OUT)):
            ok &= abs(r['regions'][rg]['shares']['%g' % t][k] - ((c[t] == cc) & m).sum() / T) < 1e-15
    for p, q in ((2.0, 4.0), (2.0, 6.0), (4.0, 6.0)):
        f = ((((c[p] == CT.IN) & (c[q] == CT.OUT)) | ((c[p] == CT.OUT) & (c[q] == CT.IN))) & m).sum() / T
        ok &= abs(r['regions'][rg]['flips']['%g-%g' % (p, q)] - f) < 1e-15
print('A7 match', ok, r['regions']['all']['shares'], r['regions']['all']['flips'])

# A4's read path and A3's P map
rng = np.random.default_rng(5)
sidx = AC.sample_nodes(g, 5000, rng)
V, _, _ = AC.snapshot(GRID, 'abc', 6.0)
W = whole('abc', 6.0)
print('read_sorted == read_nodes', np.array_equal(AC.read_sorted(V, g, sidx), LK.read_nodes(W, g, 'half', sidx)))
pidx = sidx[3:] + sidx[:3]
many = AC.read_many(V, g, [sidx, pidx, sidx])
print('read_many == read_nodes', all(np.array_equal(m, LK.read_nodes(W, g, 'half', i)) for m, i in zip(many, [sidx, pidx, sidx])))
x = LK.node_states(g, sidx)
print('samples in Omega', bool(AC.in_omega(x[:, :3]).all() and AC.in_omega(x[:, 3:]).all()))
