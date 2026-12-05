"""
pred6d.py -- Layer 2, Stage 4.  The Stage 4 predictions of Stage 3's analysis
(Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md, bars copied into tests/CRITERIA.md Part 6):

    M1   no valley: on the mirror formation the ridge statistic r is rarely below -0.25
    M2   the ridge flattens at seeds (median r on seeds below non-seeds, by R bin, bootstrap)
    S1   mirror seeds beat stacked starts
    E4a  G42 respects B4 (no IN for {a} or {a,b} where the bandit escapes both attackers)
    E4b  cooperation favors the Thales geometry |Delta| > 2 beta, on the trimmed gap

Slice nodes y are G42 pair-grid nodes with R in [1, 10] and y in Omega; x_Q(y) = (y, Rf y) and
x_P(y) = (y, y) are G42 nodes, read directly.  h = dpsi.  The ridge statistic

    N(y) = 1/2 [V(x_Q + h e_psibar) + V(x_Q - h e_psibar)] - V(x_Q),   r(y) = -N(y) / (h |U_psi(y)|),

with +-h e_psibar shifting both psi indices by +-1, V = G42's V_Q^II(., tau) ({a,b}), and U_psi the
pair-1 bandit-angle derivative of the 101x102 field (Stage 2's features).  Stage 1 labels use the 6D
delta; rho* and B4 use Stage 3's delta = 0.1194.
"""

import math

import numpy as np

import accept6d as AC                                   # also puts layer2/stage1-3 on the path
import certify as S1                                    # noqa: E402  (layer2/stage1)
import derivs as D                                      # noqa: E402  (layer2/stage2)
import flags as G                                       # noqa: E402
import lookup6d as LK
import longrange as LR                                  # noqa: E402  (layer2/stage3)
import slices as SL                                     # noqa: E402

DELTA_S = 0.1194
R_LO, R_HI = 1.0, 10.0
R_BINS = ((1.0, 4.0), (4.0, 7.0), (7.0, 10.0))           # the last is closed: [7, 10]
UPSI_MIN, R_VALLEY, M1_SHARE, M1_MIN = 0.1, -0.25, 0.10, 1000
M2_MIN_CLASS, M2_MIN_BINS, BOOT_N, BOOT_SEED = 50, 2, 1000, 1130
S1_Z, S1_MIN = 2.0, 20
E4B_MIN = 100
TWO_BETA = math.pi / 2


# ---------------------------------------------------------------------------
# Slice nodes
# ---------------------------------------------------------------------------

def slice_pairs(g, r_lo=R_LO, r_hi=R_HI, lo_open=False):
    """(a, k, l) of pair-grid nodes with R in [r_lo, r_hi] (or (r_lo, r_hi]) and y in Omega."""
    rows = AC.real_rows(g)
    R = g.R64[rows]
    rows = rows[((R > r_lo) if lo_open else (R >= r_lo)) & (R <= r_hi + 1e-12)]
    a, k, l = np.meshgrid(rows, np.arange(g.n_phi), np.arange(g.n_phi), indexing='ij')
    om = AC.in_omega(AC.pair_states(g, rows))
    return a[om], k[om], l[om]


def xq(a, k, l, n, dpsi=0, dphi=0):
    """Full-grid index of x_Q(y) = (y, Rf y), both psi (or phi) indices shifted by dpsi (dphi)."""
    return (a, (k + dphi) % n, (l + dpsi) % n, a, (n - k + dphi) % n, (n - l + dpsi) % n)


def xp(a, k, l):
    return (a, k, l, a, k, l)


def live(g, idx):
    """All four target functions positive at 6D nodes (both pairs in Omega)."""
    x = LK.node_states(g, idx)
    return AC.in_omega(x[:, :3]) & AC.in_omega(x[:, 3:])


# ---------------------------------------------------------------------------
# Bars
# ---------------------------------------------------------------------------

def m1(r, pop):
    n = int(pop.sum())
    share = float(np.mean(r[pop] < R_VALLEY)) if n else None
    return dict(n=n, share=share, inconclusive=n < M1_MIN,
                passed=(n >= M1_MIN) and share is not None and share <= M1_SHARE)


def boot_diff_se(s, t, rng, n=BOOT_N):
    """Bootstrap standard error of median(s) - median(t)."""
    d = np.empty(n)
    for i in range(n):
        d[i] = np.median(rng.choice(s, s.size)) - np.median(rng.choice(t, t.size))
    return float(np.std(d, ddof=1))


def m2(r, pop, rho, R, tau):
    rng = np.random.default_rng(BOOT_SEED)
    seed = pop & (rho * tau > DELTA_S)
    non = pop & (rho == 0)
    bins = []
    for lo, hi in R_BINS:
        inb = (R >= lo) & ((R <= hi + 1e-12) if hi == R_BINS[-1][1] else (R < hi))
        s, t = r[seed & inb], r[non & inb]
        row = dict(lo=lo, hi=hi, n_seed=int(s.size), n_non=int(t.size), qualifies=bool(s.size >= M2_MIN_CLASS and t.size >= M2_MIN_CLASS))
        if row['qualifies']:
            row['diff'] = float(np.median(s) - np.median(t))
            row['se'] = boot_diff_se(s, t, rng)
            row['passed'] = bool(row['diff'] < -2 * row['se'])
        bins.append(row)
    q = [b for b in bins if b['qualifies']]
    return dict(bins=bins, qualifying=len(q), inconclusive=len(q) < M2_MIN_BINS,
                passed=len(q) >= M2_MIN_BINS and all(b['passed'] for b in q))


def s1(q_in, p_in, pop):
    b = int((pop & q_in & ~p_in).sum())
    c = int((pop & p_in & ~q_in).sum())
    z = (b - c) / math.sqrt(b + c) if (b + c) else None
    return dict(n=int(pop.sum()), b=b, c=c, z=z, inconclusive=(b + c) < S1_MIN,
                passed=(b + c) >= S1_MIN and z is not None and z >= S1_Z)


def e4b(coop, base, absdelta):
    """P(|Delta| > 2 beta | coop) against p + 2 sqrt(p (1 - p) / n), p on the base population."""
    n = int(coop.sum())
    p = float(np.mean(absdelta[base] > TWO_BETA))
    q = float(np.mean(absdelta[coop] > TWO_BETA)) if n else None
    bar = p + 2 * math.sqrt(p * (1 - p) / n) if n else None
    return dict(n=n, p_base=p, p_coop=q, bar=bar, inconclusive=n < E4B_MIN,
                passed=n >= E4B_MIN and q is not None and q >= bar)


# ---------------------------------------------------------------------------
# The slice part: M1, M2, S1 (and report-only items) at one tau
# ---------------------------------------------------------------------------

def slice_part(grid, tau, pf, tbs, P, r_lo=R_LO, r_hi=R_HI, lo_open=False):
    V, _, g = AC.snapshot(grid, 'ab', tau)
    n, d6, h = g.n_phi, AC.delta_of(g), g.dphi64
    a, k, l = slice_pairs(g, r_lo, r_hi, lo_open)
    iq, ip = xq(a, k, l, n), xp(a, k, l)
    iqp, iqm = xq(a, k, l, n, dpsi=1), xq(a, k, l, n, dpsi=-1)
    ifp, ifm = xq(a, k, l, n, dphi=1), xq(a, k, l, n, dphi=-1)
    lv = live(g, iqp) & live(g, iqm)
    x_q, x_p = LK.node_states(g, iq), LK.node_states(g, ip)
    lab_q = SL.labels(pf, tbs, x_q, tau, d6)['ab']
    lab_p = SL.labels(pf, tbs, x_p, tau, d6)['ab']
    feat = SL.features(pf, P, x_q, tau, DELTA_S, with_kink=False)
    upsi, rho = feat['U1psi'], feat['rho']
    vq, vp, vqp, vqm, vfp, vfm = AC.read_many(V, g, [iq, ip, iqp, iqm, ifp, ifm])     # one pass over V
    N = 0.5 * (vqp + vqm) - vq
    with np.errstate(divide='ignore', invalid='ignore'):
        r = -N / (h * np.abs(upsi))
    Nphi = 0.5 * (vfp + vfm) - vq
    R = g.R64[a]
    q_unk, p_unk = lab_q == S1.UNKNOWN, lab_p == S1.UNKNOWN
    pop1 = lv & q_unk & (np.abs(upsi) >= UPSI_MIN)
    q_in, p_in = vq < -d6, vp < -d6
    pop_s1 = q_unk & p_unk & (rho * tau > DELTA_S)
    pop_s1_non = q_unk & p_unk & (rho == 0)
    win1 = G.win_flag(pf, x_p[:, :3], tau, d6) == G.TRUE
    out = dict(grid=grid, tau=tau, delta_6d=d6, h=h, n_slice=int(a.size), n_live=int(lv.sum()),
               n_qgap=int((lv & q_unk).sum()), M1=m1(r, pop1), M2=m2(r, pop1, rho, R, tau),
               S1=s1(q_in, p_in, pop_s1),
               report=dict(S1_nonseeds=s1(q_in, p_in, pop_s1_non),
                           r_phi_median=float(np.median(-Nphi[pop1] / (h * np.abs(upsi[pop1])))) if pop1.any() else None,
                           r_median_seed=float(np.median(r[pop1 & (rho > 0)])) if (pop1 & (rho > 0)).any() else None,
                           r_median_nonseed=float(np.median(r[pop1 & (rho == 0)])) if (pop1 & (rho == 0)).any() else None,
                           r_rho_spearman=spearman(r[pop1], rho[pop1]),
                           stacked_gain=float(np.mean(p_in[~win1])) if (~win1).any() else None,
                           stacked_n_outside_win=int((~win1).sum())))
    return out


def spearman(u, v):
    if u.size < 3:
        return None
    ru = np.argsort(np.argsort(u)).astype(float)
    rv = np.argsort(np.argsort(v)).astype(float)
    return float(np.corrcoef(ru, rv)[0, 1])


# ---------------------------------------------------------------------------
# The sample part: E4a, E4b on Stage 2's sample
# ---------------------------------------------------------------------------

def sample_part(grid, tau=6.0, path=None, r_hi=10.0):
    z = np.load(path or AC.sample2_path())
    x = z['x']
    b4 = LR.b4_row(x, DELTA_S)[0] == G.TRUE
    gab = z['label_ab_tau%g' % tau] == S1.UNKNOWN
    absd = np.abs(z['Delta_tau%g' % tau].astype(np.float64))
    near = (x[:, 0] <= r_hi) & (x[:, 3] <= r_hi)
    far = ~near
    lab = {}
    for s in ('ab', 'a'):
        V, _, g = AC.snapshot(grid, s, tau, load=True)
        need = b4 | (gab if s == 'ab' else False)
        v = np.full(len(x), np.nan)
        v[need] = LK.lookup(V, g, 'half', x[need])
        del V
        lab[s] = v < -AC.delta_of(g)
    in_any = lab['a'] | lab['ab']
    lr = gab & ~b4
    return dict(grid=grid, tau=tau, n=len(x), n_b4=int(b4.sum()),
                E4a=dict(n=int((b4 & near).sum()), violations=int((b4 & near & in_any).sum()),
                         passed=int((b4 & near & in_any).sum()) == 0),
                E4b=e4b(lr & lab['ab'], lr, absd),
                report=dict(E4b_untrimmed=e4b(gab & lab['ab'], gab, absd),
                            E4a_far=dict(n=int((b4 & far).sum()), violations=int((b4 & far & in_any).sum()))))


def fields_for_slices():
    pf = AC.field()
    return pf, AC.tubes(pf), D.Partials(pf, cache_max=2)
