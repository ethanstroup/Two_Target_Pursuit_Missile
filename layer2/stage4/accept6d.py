"""
accept6d.py -- Layer 2, Stage 4.  The acceptance tests of tests/CRITERIA.md Part 6, as functions.
The scripts tests/test_a*.py, test_e123.py and test_pred.py call them and score the results.

    regression(grid, tau)       A1  6D classes on the R_2 slab against the 3D classes at pi_1
    nesting(grid, tau)          A2  violations of the carried-set inclusions
    p_asymmetry(grid, set, tau) A3  max |V(x) - V(Px)| on random real nodes (report-only)
    bounds(grid, taus)          A4, A9  Stage 1's labels against the 6D classes at sampled nodes
    zero_band(c30, c42, tau)    A6  TIE shares on two grids, thin or fat
    horizon(grid, set, taus)    A7  classes at tau = 6, 9, 12: IN shares and flips
    enrichment(grid, ...)       E1-E3  cooperation states in Stage 2's gap

Every count is over the full grid's real nodes: a half-layout array is read either through Part 5's
phi_1 weights (row sweeps) or through indexmaps.half_index at full-grid indices (samples).  Snapshots
are the production runs in config.out_dir(grid, set); the 3D field is Stage 1's T12 stack in
config.M5_OUT.

READS.  Snapshots are opened as snapread.Snapshot, not memory-mapped (memory-mapped reads ran at
8-48 MB/s on PACE scratch).  Row sweeps read each stored R_1 row with one sequential read; samples
are gathered per R_1 row, one read per row that holds any of them (read_many: all the index sets of
one snapshot in one pass).  The values are the file's bytes, so the results are bitwise those of
the memory-mapped reads.  E1-E3 and the predictions' sample part load the whole array (load=True).
"""

import os
import sys

import numpy as np

import certify6d as CT
import config as CFG
import grid6d as G6
import indexmaps as IM
import io6d
import lookup6d as LK
import snapread as SR

STAGE2 = os.path.join(CFG.ROOT, 'layer2', 'stage2')
STAGE3 = os.path.join(CFG.ROOT, 'layer2', 'stage3')
for _p in (STAGE3, STAGE2, CFG.STAGE1):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import certify as S1                                    # noqa: E402  (layer2/stage1)
import fields as F                                      # noqa: E402

T_C = 6.0
HARNESS = os.environ.get('AE8900_ACCEPT_HARNESS') == '1'      # small stand-in runs: scores nothing
R_MASK = 0.45                                           # Omega's R floor (Stage 1 sample.py)
SAME_TYPE = (('a', 'ab'), ('ac', 'abc'), ('abc', 'abce'), ('abce', 'abcde'))
CROSS_TYPE = (('a', 'ac'), ('ab', 'abc'))
REACH_3D = ('a', 'ab')                                  # 3D limit read from V_RA1
AVOID_3D = ('ac', 'abc')                                # 3D limit read from V_RA2
ALL_3D = ('abce', 'abcde')                              # 3D limit is all of Omega


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------

def snapshot(grid, set_name, tau, load=False):
    """(V, sidecar, grid object) of a production snapshot (half layout).  V is a snapread.Snapshot,
    read by R_1 row, or with load=True the whole array in memory."""
    p = CT.snapshot_path(grid, set_name, tau)
    side = io6d.sidecar(p)
    V = np.load(p, allow_pickle=False) if load else SR.Snapshot(p)
    g = G6.make((int(side['n_R']), int(side['n_phi'])), dtype=V.dtype)
    if side['layout'] != 'half' or side['set'] != set_name or abs(side['tau'] - tau) > 1e-9:
        raise ValueError('%s: sidecar %s' % (p, {k: side[k] for k in ('set', 'tau', 'layout')}))
    return V, side, g


def field(T_run=12):
    """Stage 1's PairField on the 101x102 pole grid (T12 stack: T4 needs horizon 12)."""
    return F.load('101x102', T_run=T_run, path=CFG.M5_OUT)


def tubes(pf):
    return F.load_tubes(pf, path=CFG.M5_OUT)


def delta_of(g):
    return g.dR64


def grids():
    """(grid of record, second grid): G42 and G30, or the harness's stand-ins."""
    return os.environ.get('AE8900_ACCEPT_GRID', 'G42'), os.environ.get('AE8900_ACCEPT_GRID2', 'G30')


def n_sample(default=10 ** 6):
    return int(os.environ.get('AE8900_ACCEPT_N', default)) if HARNESS else default


def save(name, obj):
    """Write a result dict to $AE8900_STAGE4_OUT/accept/<name>.json (atomic)."""
    out = os.path.join(CFG.OUT_ROOT, 'accept')
    os.makedirs(out, exist_ok=True)
    CT.write_json(os.path.join(out, name + '.json'), obj)


def slab_override():
    """A harness grid's slab lies beyond R = 12; the harness may lower it to exercise the code."""
    v = os.environ.get('AE8900_ACCEPT_SLAB')
    return float(v) if (HARNESS and v) else None


# ---------------------------------------------------------------------------
# Pair grid helpers
# ---------------------------------------------------------------------------

def real_rows(g):
    return np.arange(g.n_ghost, g.n_Rt)


def pair_states(g, rows=None):
    """Pair states (R, phi, psi) of every node with an array row in `rows`, shape (len(rows), n, n, 3)."""
    rows = real_rows(g) if rows is None else np.asarray(rows)
    R, P, S = np.meshgrid(g.R64[rows], g.phi64, g.phi64, indexing='ij')
    return np.stack([R, P, S], -1)


def in_omega(y):
    """Omega for pair states y (..., 3): R >= 0.45 and both target functions positive."""
    y = np.asarray(y, float)
    R, a, b = y[..., 0], y[..., 1], y[..., 2]
    return (R >= R_MASK) & (F.E.ell(R, a, b) > 0) & (F.E.ell(R, b, a) > 0)


def slab_threshold(pf, delta, tau):
    """2 tau + max(Rbar_0, R_*(delta)), R_* from the horizon-T_c field (Formulation v0.4 section 8 item 1)."""
    import prechecks
    r_star = prechecks.outer_radius(pf, pf.field(T_C), delta)
    return 2.0 * tau + max(F.RBAR0, r_star), r_star


def classes_3d(pf, y, set_name, tau, delta):
    """The 3D certified class at pair states y (N, 3) of the R_2 -> infinity limit of one set."""
    if set_name in ALL_3D:
        return np.full(len(y), CT.IN, np.int8)
    if set_name in REACH_3D:
        return CT.classify(F.v_ra1(pf, y, tau), 'reach', delta)
    if set_name in AVOID_3D:
        return CT.classify(F.v_ra2(pf, y, tau), 'avoid', delta)
    raise ValueError(set_name)


def near_boundary(cls):
    """Nodes whose 27-node neighborhood (R +-1 clipped, angles +-1 periodic) holds more than one class."""
    lo = cls.astype(np.int16).copy()
    hi = lo.copy()
    for ax, periodic in ((0, False), (1, True), (2, True)):
        nlo, nhi = lo.copy(), hi.copy()
        for s in (-1, 1):
            if periodic:
                rl, rh = np.roll(lo, s, axis=ax), np.roll(hi, s, axis=ax)
            else:
                idx = np.clip(np.arange(lo.shape[ax]) - s, 0, lo.shape[ax] - 1)
                rl, rh = np.take(lo, idx, axis=ax), np.take(hi, idx, axis=ax)
            nlo, nhi = np.minimum(nlo, rl), np.maximum(nhi, rh)
        lo, hi = nlo, nhi
    return lo != hi


def half_maps(n):
    """Stored (k1, l1, k2, l2) of every full-grid angle quadruple, each of shape (n, n, n, n)."""
    k1, l1, k2, l2 = np.meshgrid(*(np.arange(n),) * 4, indexing='ij')
    return IM.to_half(k1, l1, k2, l2, n)


# ---------------------------------------------------------------------------
# A1: the R_2 -> infinity regression
# ---------------------------------------------------------------------------

def regression(grid, tau=2.0, sets=tuple(CFG.SETS), pf=None, slab=None):
    """Per set: interior and near-boundary contradictions and mismatches on the slab, pi_1 in Omega."""
    pf = pf or field()
    V0, _, g = snapshot(grid, sets[0], tau)
    d = delta_of(g)
    thr, r_star = slab_threshold(pf, d, tau) if slab is None else (slab, None)
    rows = real_rows(g)
    srows = rows[g.R64[rows] > thr]
    y1 = pair_states(g)                                             # (nr, n, n, 3), full angles
    om1 = in_omega(y1)
    n = g.n_phi
    K1h, L1h, K2h, L2h = half_maps(n)
    out = dict(grid=grid, tau=tau, delta=d, slab=thr, r_star=r_star, slab_rows=[int(a) for a in srows],
               slab_R=[float(g.R64[a]) for a in srows], sets={})
    if srows.size == 0:
        return out
    for s in sets:
        V, _, _ = snapshot(grid, s, tau)
        c3 = classes_3d(pf, y1.reshape(-1, 3), s, tau, d).reshape(om1.shape)
        near = near_boundary(c3)
        acc = dict(total=0, mismatch=0, mismatch_near=0, contra_interior=0, contra_near=0)
        kind = CT.kind_of(s)
        for i, a1 in enumerate(rows):
            blk = np.asarray(SR.read_row(V, a1)[:, :, srows], np.float64)   # (k1h, l1h, s, k2, l2)
            blk = np.moveaxis(blk, 2, -1)                               # (k1h, l1h, k2, l2, s)
            v = blk[K1h, L1h, K2h, L2h]                                 # (n, n, n, n, s): full angles
            c6 = CT.classify(v, kind, d)
            ok = om1[i][:, :, None, None, None]
            c3b = c3[i][:, :, None, None, None]
            nb = near[i][:, :, None, None, None]
            mis = (c6 != c3b) & ok
            con = (((c6 == CT.IN) & (c3b == CT.OUT)) | ((c6 == CT.OUT) & (c3b == CT.IN))) & ok
            nb_full = np.broadcast_to(nb, mis.shape)
            acc['total'] += int(np.broadcast_to(ok, mis.shape).sum())
            acc['mismatch'] += int(mis.sum())
            acc['mismatch_near'] += int((mis & nb_full).sum())
            acc['contra_interior'] += int((con & ~nb_full).sum())
            acc['contra_near'] += int((con & nb_full).sum())
        out['sets'][s] = acc
    return out


# ---------------------------------------------------------------------------
# A2: nesting
# ---------------------------------------------------------------------------

def nesting(grid, tau, pairs=SAME_TYPE + CROSS_TYPE, regions=('all', 'R10')):
    """Per inclusion (small, large): weighted counts of IN-small & OUT-large and IN-small & TIE-large."""
    sets = sorted({s for p in pairs for s in p})
    arrs, g = {}, None
    for s in sets:
        arrs[s], _, g = snapshot(grid, s, tau)
    d = delta_of(g)
    w = CT.phi1_weights(g.n_phi, 'half')
    rows = {r: CT.region_rows(g, r) for r in regions}
    union = np.unique(np.concatenate([rows[r] for r in regions]))
    acc = {r: {p: dict(violations=0, in_tie=0, in_small=0) for p in pairs} for r in regions}
    total = {r: 0 for r in regions}
    for a1 in union:
        cls = {s: CT.classify(np.asarray(SR.read_row(arrs[s], a1)[:, :, union], np.float64), CT.kind_of(s), d)
               for s in sets}
        for r in regions:
            if a1 not in rows[r]:
                continue
            sel = np.searchsorted(union, rows[r])
            total[r] += int(cls[sets[0]][0][:, sel].size * w.sum())
            for (sm, lg) in pairs:
                a, b = cls[sm][:, :, sel], cls[lg][:, :, sel]
                ins = a == CT.IN
                for key, m in (('violations', ins & (b == CT.OUT)), ('in_tie', ins & (b == CT.TIE)), ('in_small', ins)):
                    acc[r][(sm, lg)][key] += int(np.dot(w, np.count_nonzero(m.reshape(m.shape[0], -1), axis=1)))
    return dict(grid=grid, tau=tau, delta=d, total=total,
                regions={r: {'%s<%s' % p: v for p, v in acc[r].items()} for r in regions})


# ---------------------------------------------------------------------------
# Sampling real nodes
# ---------------------------------------------------------------------------

def sample_nodes(g, n, rng, omega=True):
    """n full-grid index tuples, uniform with replacement over real nodes (both pair states in Omega)."""
    rows = real_rows(g)
    if omega:
        ok = in_omega(pair_states(g)).reshape(-1)
        pool = np.flatnonzero(ok)
    else:
        pool = np.arange(len(rows) * g.n_phi ** 2)
    p1 = pool[rng.integers(0, pool.size, n)]
    p2 = pool[rng.integers(0, pool.size, n)]
    a1, k1, l1 = np.unravel_index(p1, (len(rows), g.n_phi, g.n_phi))
    a2, k2, l2 = np.unravel_index(p2, (len(rows), g.n_phi, g.n_phi))
    return (rows[a1], k1, l1, rows[a2], k2, l2)


def stored_flat(V, g, idx):
    """Stored flat indices (half layout) of full-grid index tuples."""
    return np.ravel_multi_index(LK.stored_index(idx, g, 'half'), V.shape).reshape(-1)


def read_many(V, g, idx_list):
    """float64 values at several full-grid index tuples of one snapshot, each stored R_1 row read once."""
    flats = [stored_flat(V, g, idx) for idx in idx_list]
    vals = np.asarray(SR.gather(V, np.concatenate(flats)), np.float64)
    return np.split(vals, np.cumsum([f.size for f in flats])[:-1])


def read_sorted(V, g, idx):
    """float64 values at full-grid index tuples (one index set; read_many for several)."""
    return read_many(V, g, [idx])[0]


# ---------------------------------------------------------------------------
# A3: P symmetry (report-only)
# ---------------------------------------------------------------------------

def p_asymmetry(grid, set_name, tau, n=10 ** 6, seed=1204):
    V, _, g = snapshot(grid, set_name, tau)
    idx = sample_nodes(g, n, np.random.default_rng(seed), omega=False)
    pidx = idx[3:] + idx[:3]
    v, pv = read_many(V, g, [idx, pidx])
    d = np.abs(v - pv)
    return dict(grid=grid, set=set_name, tau=tau, n=n, max_abs=float(np.max(d)), mean_abs=float(np.mean(d)))


# ---------------------------------------------------------------------------
# A4, A9: Stage 1's bounds at sampled nodes
# ---------------------------------------------------------------------------

def stage1_labels(pf, tbs, x, tau, delta):
    """Stage 1 labels {set: int8} and its info, T4 at its proved horizon tau + T_c."""
    return S1.certify(pf, x, tau, T_C, delta, None, tubes=tbs)


def bounds(grid, taus=(2.0, 4.0, 5.0, 6.0), n=10 ** 6, seed=1204, pf=None, tbs=None, sets=tuple(CFG.SETS)):
    """Per tau and set: Stage 1 certified counts, contradictions with |V|/delta, CONFLICTs; A9 counts."""
    pf = pf or field()
    tbs = tbs if tbs is not None else tubes(pf)
    _, _, g = snapshot(grid, sets[0], taus[0])
    d = delta_of(g)
    idx = sample_nodes(g, n, np.random.default_rng(seed), omega=True)
    x = LK.node_states(g, idx)
    out = dict(grid=grid, delta=d, n=n, seed=seed, tubes=sorted(tbs), taus={})
    for tau in taus:
        lab, info = stage1_labels(pf, tbs, x, tau, d)
        res = {}
        b3 = info.get('rows_out', {}).get('B3')
        for s in sets:
            V, _, _ = snapshot(grid, s, tau)
            v = read_sorted(V, g, idx)
            c6 = CT.classify(v, CT.kind_of(s), d)
            l1 = lab[s]
            cert = (l1 == S1.IN) | (l1 == S1.OUT)
            con = ((l1 == S1.IN) & (c6 == CT.OUT)) | ((l1 == S1.OUT) & (c6 == CT.IN))
            r = np.abs(v[con]) / d
            res[s] = dict(certified=int(cert.sum()), stage1_in=int((l1 == S1.IN).sum()),
                          stage1_out=int((l1 == S1.OUT).sum()), conflict=int((l1 == S1.CONFLICT).sum()),
                          contradictions=int(con.sum()),
                          in_out=int(((l1 == S1.IN) & (c6 == CT.OUT)).sum()),
                          out_in=int(((l1 == S1.OUT) & (c6 == CT.IN)).sum()),
                          ratio_min=float(r.min()) if r.size else None,
                          ratio_median=float(np.median(r)) if r.size else None,
                          ratio_max=float(r.max()) if r.size else None,
                          share_6d_in=float(np.mean(c6 == CT.IN)), share_6d_out=float(np.mean(c6 == CT.OUT)),
                          share_s1_in=float(np.mean(l1 == S1.IN)), share_s1_out=float(np.mean(l1 == S1.OUT)))
            if s == 'abcde':
                fired = (np.asarray(b3) == 1) if b3 is not None else np.zeros(n, bool)
                res[s]['a9_b3_fires'] = int(fired.sum())
                res[s]['a9_b3_and_6d_in'] = int((fired & (c6 == CT.IN)).sum())
        out['taus']['%g' % tau] = res
    return out


# ---------------------------------------------------------------------------
# A6: zero band
# ---------------------------------------------------------------------------

def tie_share(cert, set_name, tau, region='all', cells=1.0):
    for r in cert['results']:
        if r['set'] == set_name and abs(r['tau'] - tau) < 1e-9:
            row = [x for x in r['regions'][region] if x['cells'] == cells][0]
            return row['share_TIE'], r['dR']
    return None, None


def thin_or_fat(r, h):
    """M5's two-grid fallback rule carried to cell ratio h (CRITERIA Part 6, A6)."""
    if r is None:
        return None
    if r <= h + 0.2 * (1 - h):
        return 'thin'
    if r >= 1 - 0.3 * (1 - h):
        return 'fat'
    return 'inconclusive'


def zero_band(cert_coarse, cert_fine, tau, region='all', sets=tuple(CFG.SETS)):
    out = {}
    for s in sets:
        vc, hc = tie_share(cert_coarse, s, tau, region)
        vf, hf = tie_share(cert_fine, s, tau, region)
        if vc is None or vf is None:
            out[s] = None
            continue
        h = hf / hc
        r = vf / vc if vc > 0 else None
        out[s] = dict(v_coarse=vc, v_fine=vf, h=h, r=r, verdict=thin_or_fat(r, h),
                      thin_max=h + 0.2 * (1 - h), fat_min=1 - 0.3 * (1 - h))
    return out


# ---------------------------------------------------------------------------
# A7: convergence in horizon
# ---------------------------------------------------------------------------

def horizon(grid, set_name, taus=(6.0, 9.0, 12.0), regions=('all', 'R10')):
    """IN, TIE, OUT shares at each tau and flips between each pair of taus, weighted, per region."""
    arrs, g = {}, None
    for t in taus:
        arrs[t], _, g = snapshot(grid, set_name, t)
    d = delta_of(g)
    kind = CT.kind_of(set_name)
    w = CT.phi1_weights(g.n_phi, 'half')
    rows = {r: CT.region_rows(g, r) for r in regions}
    union = np.unique(np.concatenate([rows[r] for r in regions]))
    pairs = [(taus[i], taus[j]) for i in range(len(taus)) for j in range(i + 1, len(taus))]
    cnt = {r: {t: np.zeros(3, np.int64) for t in taus} for r in regions}
    flips = {r: {p: 0 for p in pairs} for r in regions}
    total = {r: 0 for r in regions}

    def wsum(m):
        return int(np.dot(w, np.count_nonzero(m.reshape(m.shape[0], -1), axis=1)))

    for a1 in union:
        cls = {t: CT.classify(np.asarray(SR.read_row(arrs[t], a1)[:, :, union], np.float64), kind, d) for t in taus}
        for r in regions:
            if a1 not in rows[r]:
                continue
            sel = np.searchsorted(union, rows[r])
            c = {t: cls[t][:, :, sel] for t in taus}
            total[r] += int(c[taus[0]][0].size * w.sum())
            for t in taus:
                cnt[r][t] += [wsum(c[t] == CT.IN), wsum(c[t] == CT.TIE), wsum(c[t] == CT.OUT)]
            for (p, q) in pairs:
                flips[r][(p, q)] += wsum(((c[p] == CT.IN) & (c[q] == CT.OUT)) | ((c[p] == CT.OUT) & (c[q] == CT.IN)))
    out = dict(grid=grid, set=set_name, delta=d, regions={})
    for r in regions:
        T = total[r]
        out['regions'][r] = dict(
            total=T, shares={'%g' % t: dict(IN=cnt[r][t][0] / T, TIE=cnt[r][t][1] / T, OUT=cnt[r][t][2] / T) for t in taus},
            flips={'%g-%g' % p: flips[r][p] / T for p in pairs})
    return out


# ---------------------------------------------------------------------------
# E1-E3: Stage 2's enrichment test
# ---------------------------------------------------------------------------

E3_BINS = (0.0, 1.0, 2.0, 4.0, np.inf)


def sample2_path():
    return os.path.join(STAGE2, 'stage2_out', 'stage2_101x102_sample.npz')


def coop_labels(V, g, x):
    """G42 IN for {a,b} (a reach set) at states x: V < -delta through the lookup."""
    v = LK.lookup(V, g, 'half', x)
    if np.isnan(v).any():
        raise ValueError('lookup gave NaN at %d sample states' % int(np.isnan(v).sum()))
    return v < -delta_of(g), v


DELTA_S2 = 0.1194                                       # Stage 2's delta (101x102 cell)


def band_shares(coop, m, rho, c):
    """P(E_c & rho* > 0 | coop) and P(E_c & rho* > 0 | gap)."""
    band = (m <= c) & (rho > 0)
    return (float(band[coop].mean()) if coop.any() else None), float(band.mean())


def enrichment(grid='G42', path=None, tau=6.0):
    """E1-E3 quantities on Stage 2's sample (criteria section 6), with the report-only variants."""
    z = np.load(path or sample2_path())
    gap = z['label_ab_tau%g' % tau] == S1.UNKNOWN
    x = z['x'][gap]
    m = z['m_tau%g' % tau][gap].astype(np.float64)
    rho = z['rho_tau%g' % tau][gap].astype(np.float64)
    V, _, g = snapshot(grid, 'ab', tau, load=True)
    coop, _ = coop_labels(V, g, x)
    del V
    n_c = int(coop.sum())
    p_c, p_g = band_shares(coop, m, rho, 1.0)
    bins = []
    for lo, hi in zip(E3_BINS[:-1], E3_BINS[1:]):
        b = (m >= lo) & (m < hi)
        nb, kb = int(b.sum()), int((coop & b).sum())
        bins.append(dict(lo=lo, hi=hi, n=nb, coop=kb, share=kb / nb if nb else None))
    strong = (m <= 1.0) & (rho * tau > DELTA_S2)
    variants = {}
    for c in (0.5, 2.0):
        pc, pg = band_shares(coop, m, rho, c)
        variants['c=%g' % c] = dict(p_coop=pc, p_gap=pg)
    # G_a^V: UNKNOWN for {a} with win_1 and win_2 both FALSE (U_i > delta of Stage 2)
    ga = ((z['label_a_tau%g' % tau] == S1.UNKNOWN) & (z['U1_tau%g' % tau] > DELTA_S2)
          & (z['U2_tau%g' % tau] > DELTA_S2))
    Va, _, _ = snapshot(grid, 'a', tau, load=True)
    va = LK.lookup(Va, g, 'half', z['x'][ga])
    del Va
    return dict(grid=grid, tau=tau, delta=delta_of(g), n_gap=int(gap.sum()), n_coop=n_c,
                p_sigma1_coop=p_c, p_sigma1_gap=p_g, bins=bins,
                sigma1_strong_coop=float(strong[coop].mean()) if n_c else None,
                sigma1_strong_gap=float(strong.mean()), variants=variants,
                rho_coop_quantiles=[float(q) for q in np.quantile(rho[coop], [0.1, 0.5, 0.9])] if n_c else None,
                ga_v=dict(n=int(ga.sum()), in_6d=int(np.sum(va < -delta_of(g)))))


def rise_z(prev, cur):
    """(cur - prev share) in combined binomial standard errors, pooled share (Stage 2 checks2.py's form)."""
    n1, n2 = prev['n'], cur['n']
    if not n1 or not n2:
        return None
    pb = (prev['coop'] + cur['coop']) / (n1 + n2)
    se = np.sqrt(pb * (1 - pb) * (1.0 / n1 + 1.0 / n2))
    d = cur['share'] - prev['share']
    if se == 0:
        return 0.0 if d == 0 else float(np.inf) * np.sign(d)
    return float(d / se)


def e3_monotone(bins):
    """True if no bin's share exceeds the previous one's by more than 2 combined binomial standard errors."""
    zs = [rise_z(p, c) for p, c in zip(bins[:-1], bins[1:])]
    return all(z is None or z <= 2.0 for z in zs), zs
