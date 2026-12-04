"""
run_stage3.py -- Layer 2, Stage 3: long-range escape and the two slices, from the 3D fields.

Criteria: Overview/Layer2/Layer2_Stage3_Criteria_2026-11-30.md (pre-registered, amended the same
day: self-contained, builds only on Stages 1 and 2).  Roadmap section 6.

    1  sample        Stage 2's 10^6 states and labels; rows B4, T2L, T4L, T5L; trimmed gap table
                     (section 5 item 1) and C-L2
    2  B4 location   shares by min R and |Delta|; G_ab^LR located as Stage 2 did; the share of
                     G_ab with min R > R_*(delta) that B4 removes (section 5 item 2)
    3  beyond grid   LR1 on pair states with R in [12, 24] (section 5 item 3)
    4  C-L1          LR1 against every node and horizon of the T12 stacks (coarse; fine if present)
    5  mirror slice  labels, features, B4, classes; C-Q1, C-Q2 (section 5 item 4)
    6  stacked slice labels, features; C-P1 (section 5 item 5)
    7  B4 map        share of bandit headings for which B4 holds, equal ranges, (R, |Delta|)

No jax: nothing here imports sim2v1.  The simulation checks C-L3, C-L4 are lr_sim.py; the Thales
script C-T is thales_check.py; the figures are plot_stage3.py.

Usage:  python run_stage3.py              101x102 of record; C-L1 also on 201x204 if present
        python run_stage3.py --quick      2 x 10^4 sample states, every 4th R row on the slices
Output: stage3_out/stage3_<grid>.{log,json} and stage3_<grid>_slices.npz (not committed).
"""

import argparse
import json
import os
import sys
import time

import numpy as np

import _paths  # noqa: F401
import certify as C
import checks as K
import fields as F
import flags as G
import run_stage1 as R1          # Tee; jax-free at import
import derivs as D
import gap as GP
import run_stage2 as R2          # load_field and the sample file's path; jax-free at import
import longrange as LR
import slices as SL

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stage3_out')
TC = 6.0
TAU_RECORD = 6.0
RHO_EDGES = GP.BINS['rho_pos']
RMIN_EDGES = np.linspace(0.0, 12.0, 25)
DELTA_EDGES_DEG = np.linspace(0.0, 180.0, 37)


# ---------------------------------------------------------------------------
# 1-2  The Stage 2 sample with the new rows
# ---------------------------------------------------------------------------

def load_sample(grid, n=None):
    """Stage 2's sample file: states, labels at each stored tau, and the packed tau = 6 features."""
    path = os.path.join(R2.OUT, 'stage2_%s_sample.npz' % grid)
    z = np.load(path)
    sl = slice(None) if n is None else slice(0, n)
    x = z['x'][sl]
    labs = {}
    for key in z.files:
        if key.startswith('label_'):
            U, tau = key[len('label_'):].rsplit('_tau', 1)
            labs.setdefault(float(tau), {})[U] = z[key][sl]
    feat = {k[:-len('_tau6')]: z[k][sl] for k in z.files if k.endswith('_tau6')}
    return x, labs, feat, path


def share_table(lab):
    """Stage 2's share table, plus the CONFLICT share (zero by C-L2)."""
    out = GP.share_table(lab)
    for U in C.SETS:
        out[U]['conflict'] = dict(p=float(np.mean(lab[U] == C.CONFLICT)), se=0.0)
    return out


def new_rows(pf, x, b4, tau, delta):
    """B4 and the LR1 rows on the sample at one tau, and their closed sides."""
    rows_in = LR.lr1_rows(pf, x, tau, delta)
    rows_out = {'B4': b4}
    new_in, new_out = LR.new_sides(rows_in, rows_out, len(x))
    return rows_in, rows_out, new_in, new_out


def row_counts(rows_in, rows_out):
    return {k: int((v == G.TRUE).sum()) for k, v in list(rows_in.items()) + list(rows_out.items())}


def log_shares(log, tab, tau, n):
    log('   tau=%g  (n = %d)' % (tau, n))
    for U in C.SETS:
        r = tab[U]
        log('      %-12s in %6.2f%%   out %6.2f%%   tie %6.2f%%   unknown %6.2f%% +- %.3f   conflict %d'
            % (C.SET_NAMES[U], 100 * r['in']['p'], 100 * r['out']['p'], 100 * r['tie']['p'],
               100 * r['unknown']['p'], 100 * r['unknown']['se'], round(r['conflict']['p'] * n)))


def binned_share(values, mask, edges):
    """Per bin: count of states and the share of them with mask."""
    k = np.digitize(values, edges) - 1
    out = []
    for b in range(len(edges) - 1):
        sel = k == b
        n = int(sel.sum())
        out.append(dict(lo=float(edges[b]), hi=float(edges[b + 1]), n=n,
                        share=float(mask[sel].mean()) if n else None))
    return out


def b4_location(x, b4, gab, feat, r_star):
    """Section 5 item 2."""
    t = b4 == G.TRUE
    Rmin = np.minimum(x[:, 0], x[:, 3])
    absD = np.degrees(np.abs(F.SIM.wrap(x[:, 2] - x[:, 5])))
    far = gab & (Rmin > r_star)
    gab_lr = gab & ~t
    out = dict(b4_share=float(t.mean()), by_Rmin=binned_share(Rmin, t, RMIN_EDGES),
               by_absDelta=binned_share(absD, t, DELTA_EDGES_DEG),
               far_gap=dict(r_star=r_star, n=int(far.sum()), removed=int((far & t).sum()),
                            share_removed=float((far & t).sum() / max(far.sum(), 1))),
               G_ab=int(gab.sum()), G_ab_LR=int(gab_lr.sum()))
    have = all(k in feat for k in ('R1', 'R2', 'Delta', 'dQ', 'm', 'rho', 'opp'))
    if have:
        f = {k: np.asarray(v, float) if v.dtype != bool else v for k, v in feat.items()}
        out['location_G_ab_LR'] = GP.location(f, gab_lr)
        out['location_G_ab'] = GP.location(f, gab)
    if gab_lr.any():
        out['G_ab_LR_absDelta_gt_2beta'] = float(np.mean(np.abs(F.SIM.wrap(x[gab_lr, 2] - x[gab_lr, 5])) > np.pi / 2))
        out['G_ab_absDelta_gt_2beta'] = float(np.mean(np.abs(F.SIM.wrap(x[gab, 2] - x[gab, 5])) > np.pi / 2))
    return out


# ---------------------------------------------------------------------------
# 3-4  LR1 beyond the grid, and C-L1 on the fields
# ---------------------------------------------------------------------------

def beyond_grid(rng, delta, n=100000):
    """Section 5 item 3: pair states with R in [12, 24], both roles."""
    y = np.stack([rng.uniform(12.0, 24.0, n), rng.uniform(-np.pi, np.pi, n),
                  rng.uniform(-np.pi, np.pi, n)], -1)
    kap = LR.kappa(delta)
    ma, mb = LR.lr1_margin(y[:, 0], y[:, 1]), LR.lr1_margin(y[:, 0], y[:, 2])
    return dict(n=n, attacker_certified=float(np.mean(ma > kap)), bandit_certified=float(np.mean(mb > kap)),
                min_margin_over_kappa=float(min(ma.min(), mb.min()) - kap),
                worst_threshold=float(kap + np.pi))


def field_check(pf, delta):
    """
    C-L1 on one snapshot stack: at every real node and stored horizon T > 0, where the attacker
    escapes (M_1(y; phi_1) > kappa) read V_RA2(y, T) = V(S y, T); where the bandit escapes
    (M_1(y; phi_2) > kappa) read V_RA1(y, T).  Fail if any is below -delta.
    """
    kap = LR.kappa(delta)
    _, P = pf.geom.coords()
    real = pf.R > 0
    RR, P1, P2 = np.meshgrid(pf.R[real], P, P, indexing='ij')
    att = LR.lr1_margin(RR, P1) > kap
    ban = LR.lr1_margin(RR, P2) > kap
    rec = dict(n_att=int(att.sum()), n_ban=int(ban.sum()), below=0, tie_band=0,
               min_att=np.inf, min_ban=np.inf, horizons=0)
    for T in pf.horizons:
        if T <= 0:
            continue
        V = pf.field(T)[real].astype(float)
        V2 = np.swapaxes(V, 1, 2)                      # V_RA2 = V_RA1 o S
        va, vb = V2[att], V[ban]
        for v, key in ((va, 'min_att'), (vb, 'min_ban')):
            rec['below'] += int((v < -delta).sum())
            rec['tie_band'] += int((np.abs(v) <= delta).sum())
            rec[key] = min(rec[key], float(v.min()) if v.size else np.inf)
        rec['horizons'] += 1
    rec['passed'] = rec['below'] == 0
    return rec


# ---------------------------------------------------------------------------
# 5-6  The slices
# ---------------------------------------------------------------------------

def slice_rows(R, every):
    """Real-row R values kept on a slice: all, or every `every`-th row (quick runs)."""
    rows = np.unique(R)
    return rows[::every] if every > 1 else rows


def mirror_slice(pf, tubes, P, y, taus, delta, log):
    """Section 5 item 4, C-Q1 and C-Q2."""
    xQ = SL.mirror_states(y)
    xS = G.join_state(SL.reflect_pair(y), y)                       # (Rf y, y): the swap of x_Q
    b4 = SL.b4_on_slice(xQ, delta)
    out, labs, feats = {}, {}, {}
    for tau in taus:
        lab = SL.labels(pf, tubes, xQ, tau, delta, TC)
        labs[tau] = lab
        q1 = SL.mirror_node_check(pf, P, y, tau)
        q2 = SL.swap_check(lab, SL.labels(pf, tubes, xS, tau, delta, TC))
        feat = SL.features(pf, P, xQ, tau, delta)
        feats[tau] = feat
        gab = lab['ab'] == C.UNKNOWN
        gl = gab & (b4 != G.TRUE)                                  # gap['seed'..'rho'] are over this
        rho = feat['rho']
        rec = dict(n=int(len(y)), shares={U: {n_: float(np.mean(lab[U] == c)) for c, n_ in C.LABEL_NAMES.items()}
                                           for U in C.SETS},
                   gap=dict(n=int(gab.sum()), b4=float(np.mean(b4[gab] == G.TRUE)) if gab.any() else None,
                            seed=float(np.mean(rho[gl] > 0)) if gl.any() else None,
                            seed_strong=float(np.mean(rho[gl] * tau > delta)) if gl.any() else None,
                            frozen=float(np.mean(feat['frozen1'][gl])) if gl.any() else None,
                            kink=float(np.mean(feat['amb'][gl])) if gl.any() else None,
                            rho=dict(zero=int((rho[gl] == 0).sum()), edges=[float(e) for e in RHO_EDGES],
                                     counts=GP.counts(rho[gl][rho[gl] > 0], RHO_EDGES))),
                   classes=SL.class_shares(SL.classes(lab['ab'], b4, rho)),
                   C_Q1=q1, C_Q2=dict(differences=q2, passed=not any(q2.values())))
        out['tau=%g' % tau] = rec
        g = rec['gap']
        log('   tau=%g  n %d;  {a,b}: in %.2f%% out %.2f%% tie %.2f%% unknown %.2f%%;  in the gap: B4 %s;  '
            'in the gap without B4: seed %s (strong %s), frozen %s, kink %s'
            % (tau, rec['n'], 100 * rec['shares']['ab']['in'], 100 * rec['shares']['ab']['out'],
               100 * rec['shares']['ab']['tie'], 100 * rec['shares']['ab']['unknown'],
               pct(g['b4']), pct(g['seed']), pct(g['seed_strong']), pct(g['frozen']), pct(g['kink'])))
        log('           C-Q1 e_T %.1e: U %.1e (bar %.1e), U_psi %.1e (bar %.1e)  %s;   C-Q2 swap %s  %s'
            % (q1['e_T'], q1['got']['U'], q1['bar']['U'], q1['got']['U_psi'], q1['bar']['U_psi'],
               'PASS' if q1['passed'] else 'FAIL', q2, 'PASS' if not any(q2.values()) else 'FAIL'))
    return out, labs, feats, b4


def stacked_slice(pf, tubes, P, y, taus, delta, log):
    """Section 5 item 5 and C-P1."""
    xP = SL.stacked_states(y)
    out = {}
    for tau in taus:
        lab = SL.labels(pf, tubes, xP, tau, delta, TC)
        feat = SL.features(pf, P, xP, tau, delta)
        p1 = SL.stacked_check(lab, feat)
        p1['passed'] = p1['rho_nonzero'] == 0 and p1['a_vs_ab_IN'] == 0
        out['tau=%g' % tau] = dict(n=int(len(y)),
                                   shares={U: {n_: float(np.mean(lab[U] == c)) for c, n_ in C.LABEL_NAMES.items()}
                                           for U in C.SETS},
                                   kink=float(np.mean(feat['amb'])), C_P1=p1)
        log('   tau=%g  n %d;  {a}: in %.2f%%;  {a,b}: in %.2f%% out %.2f%% unknown %.2f%%;  kink %.2f%%;'
            '  C-P1 rho* != 0: %d, IN {a} vs {a,b}: %d  %s'
            % (tau, len(y), 100 * out['tau=%g' % tau]['shares']['a']['in'],
               100 * out['tau=%g' % tau]['shares']['ab']['in'], 100 * out['tau=%g' % tau]['shares']['ab']['out'],
               100 * out['tau=%g' % tau]['shares']['ab']['unknown'], 100 * out['tau=%g' % tau]['kink'],
               p1['rho_nonzero'], p1['a_vs_ab_IN'], 'PASS' if p1['passed'] else 'FAIL'))
    return out


# ---------------------------------------------------------------------------
# 7  The B4 region for equal ranges
# ---------------------------------------------------------------------------

def b4_map(delta, R_edges=np.linspace(6.0, 12.0, 61), D_deg=np.linspace(0.0, 180.0, 37), n_head=360):
    """
    Equal ranges R, separation |Delta|, the attackers symmetric about the bandit's tail when its
    heading offset is 0: the share of bandit headings (offset uniform on the circle) for which B4
    holds, and the closed-form boundary for offset 0, |Delta| = 2 arccos(kappa / R).
    """
    kap = LR.kappa(delta)
    off = np.linspace(-np.pi, np.pi, n_head, endpoint=False)
    share = np.zeros((len(R_edges), len(D_deg)))
    for a, R in enumerate(R_edges):
        for b, Dd in enumerate(np.radians(D_deg)):
            psi1 = F.SIM.wrap(np.pi - Dd / 2 + off)
            psi2 = F.SIM.wrap(-(np.pi - Dd / 2) + off)
            x = np.stack([np.full(n_head, R), np.zeros(n_head), psi1,
                          np.full(n_head, R), np.zeros(n_head), psi2], -1)
            share[a, b] = float(np.mean(LR.lr2_margin(x, 721)[0] > kap))
    with np.errstate(invalid='ignore'):
        bound = np.degrees(2 * np.arccos(np.clip(kap / R_edges, -1, 1)))
    return dict(R=R_edges.tolist(), absDelta_deg=D_deg.tolist(), share=share.tolist(),
                boundary_offset0_deg=bound.tolist(), kappa=kap,
                R_at_2beta=float(kap / np.cos(np.pi / 4)))


def pct(v):
    return '-' if v is None else '%.2f%%' % (100 * v)


def main():
    ap = argparse.ArgumentParser(description='Layer 2 Stage 3: long-range escape and the slices.')
    ap.add_argument('--grid', default='101x102')
    ap.add_argument('--fine-grid', default='201x204')
    ap.add_argument('--T-run', type=float, default=12)
    ap.add_argument('--taus', type=float, nargs='+', default=[4.0, 6.0])
    ap.add_argument('--seed', type=int, default=1130)
    ap.add_argument('--no-fine', action='store_true', help='skip C-L1 on the fine stack')
    ap.add_argument('--quick', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    stem = os.path.join(OUT, 'stage3_%s%s' % (a.grid, '_quick' if a.quick else ''))
    log = R1.Tee(stem + '.log')
    t0 = time.time()
    pf = R2.load_field(a.grid, a.T_run)
    tubes = F.load_tubes(pf)
    P = D.Partials(pf)
    delta = pf.cell
    kap = LR.kappa(delta)
    rng = np.random.default_rng(a.seed)
    log('Layer 2 Stage 3   %s   %s   tubes %s   taus %s, T_c %g, delta %.4f, kappa %.4f'
        % (time.strftime('%Y-%m-%d %H:%M'), pf.tag, {r: tb.tag for r, tb in tubes.items()} or 'none',
           a.taus, TC, delta, kap))
    rec = dict(grid=a.grid, field=pf.tag, tubes={r: tb.tag for r, tb in tubes.items()}, delta=delta,
               kappa=kap, taus=a.taus, Tc=TC, seed=a.seed, quick=a.quick, n_theta=LR.N_THETA,
               criteria='Layer2_Stage3_Criteria_2026-11-30.md')
    checks = {}

    log('== 1  the Stage 2 sample with B4, T2L, T4L, T5L')
    x, stored, feat6, path = load_sample(a.grid, 20000 if a.quick else None)
    log('   %s: %d states, stored taus %s' % (os.path.basename(path), len(x), sorted(stored)))
    t1 = time.time()
    b4, M_B, theta = LR.b4_row(x, delta)
    log('   B4: %d states (%.2f%%), %.0f s' % ((b4 == G.TRUE).sum(), 100 * np.mean(b4 == G.TRUE), time.time() - t1))
    rec['sample'] = dict(path=os.path.basename(path), n=int(len(x)), b4=int((b4 == G.TRUE).sum()))
    trimmed = {}
    for tau in a.taus:
        if tau not in stored:
            log('   tau=%g: no stored labels, skipped' % tau)
            continue
        rows_in, rows_out, new_in, new_out = new_rows(pf, x, b4, tau, delta)
        lab, changes = LR.trimmed_labels(stored[tau], new_in, new_out)
        trimmed[tau] = lab
        tab = share_table(lab)
        conflicts = {U: changes[U]['conflict'] for U in C.SETS}
        rec['sample']['tau=%g' % tau] = dict(rows=row_counts(rows_in, rows_out), changes=changes,
                                            shares=tab, stored_shares=share_table(stored[tau]))
        log_shares(log, tab, tau, len(x))
        log('      rows: %s' % row_counts(rows_in, rows_out))
        log('      labels changed: %s' % {C.SET_NAMES[U]: (c['to_in'], c['to_out'])
                                          for U, c in changes.items() if c['to_in'] or c['to_out']})
        checks['C-L2 tau=%g' % tau] = dict(conflicts=conflicts, passed=not any(conflicts.values()))
        log('      C-L2 conflicts %s  %s' % (conflicts, 'PASS' if not any(conflicts.values()) else 'FAIL'))

    if TAU_RECORD in stored:
        log('== 2  where B4 fires (tau = %g)' % TAU_RECORD)
        gab = stored[TAU_RECORD]['ab'] == C.UNKNOWN
        r_star = K.r_star(pf, delta)
        loc = b4_location(x, b4, gab, feat6, r_star)
        rec['b4_location'] = loc
        log('   G_ab %d -> G_ab^LR %d (%.2f%% -> %.2f%% of the sample);  G_ab with min R > R_* = %.3f: %d, '
            'B4 removes %.1f%%'
            % (loc['G_ab'], loc['G_ab_LR'], 100 * loc['G_ab'] / len(x), 100 * loc['G_ab_LR'] / len(x), r_star,
               loc['far_gap']['n'], 100 * loc['far_gap']['share_removed']))
        log('   |Delta| > 2 beta: G_ab %s, G_ab^LR %s' % (pct(loc.get('G_ab_absDelta_gt_2beta')),
                                                         pct(loc.get('G_ab_LR_absDelta_gt_2beta'))))
        log('   B4 share by |Delta| (5 deg bins): %s'
            % ' '.join('%.0f' % (100 * b['share']) if b['share'] is not None else '-' for b in loc['by_absDelta']))

    log('== 3  LR1 beyond the grid')
    rec['beyond_grid'] = bg = beyond_grid(rng, delta)
    log('   R in [12, 24]: attacker certified %.4f, bandit certified %.4f;  least margin over kappa %.3f;'
        '  worst threshold kappa + pi = %.3f' % (bg['attacker_certified'], bg['bandit_certified'],
                                                 bg['min_margin_over_kappa'], bg['worst_threshold']))

    log('== 4  C-L1: LR1 against the fields')
    c1 = {'coarse ' + pf.tag: field_check(pf, delta)}
    if not a.no_fine:
        try:
            pff = R2.load_field(a.fine_grid, a.T_run)
            c1['fine ' + pff.tag] = field_check(pff, delta)
        except FileNotFoundError as e:
            c1['fine'] = dict(not_run=str(e))
    for k, v in c1.items():
        if 'not_run' in v:
            log('   %s: not run (%s)' % (k, v['not_run']))
        else:
            log('   %s: %d horizons; attacker nodes %d, bandit nodes %d;  below -delta %d, in [-delta, delta] %d;'
                '  min V_RA2 %.4f, min V_RA1 %.4f  %s'
                % (k, v['horizons'], v['n_att'], v['n_ban'], v['below'], v['tie_band'], v['min_att'],
                   v['min_ban'], 'PASS' if v['passed'] else 'FAIL'))
    checks['C-L1'] = dict(fields=c1, passed=all(v.get('passed', True) for v in c1.values()))

    y, _ = SL.omega_nodes(pf)
    if a.quick:
        keep = np.isin(y[:, 0], slice_rows(y[:, 0], 4))
        y = y[keep]
    log('== 5  mirror formation x_Q = (y, Rf y), %d nodes' % len(y))
    mq, labs_q, feats_q, b4_q = mirror_slice(pf, tubes, P, y, a.taus, delta, log)
    rec['mirror'] = mq
    for tau in a.taus:
        checks['C-Q1 tau=%g' % tau] = mq['tau=%g' % tau]['C_Q1']
        checks['C-Q2 tau=%g' % tau] = mq['tau=%g' % tau]['C_Q2']

    log('== 6  stacked attackers x_P = (y, y), %d nodes' % len(y))
    rec['stacked'] = ms = stacked_slice(pf, tubes, P, y, a.taus, delta, log)
    for tau in a.taus:
        checks['C-P1 tau=%g' % tau] = ms['tau=%g' % tau]['C_P1']

    log('== 7  B4 region for equal ranges')
    rec['b4_map'] = bm = b4_map(delta)
    log('   offset-0 boundary |Delta| = 2 arccos(kappa / R) is 2 beta at R = %.3f' % bm['R_at_2beta'])

    rec['checks'] = checks
    verdict = all(v.get('passed', False) for v in checks.values())
    log('== checks: %s' % ', '.join('%s %s' % (k, 'PASS' if v.get('passed') else 'FAIL') for k, v in checks.items()))
    log('   C-L1, C-L2, C-Q1, C-Q2, C-P1: %s   (C-L3, C-L4: lr_sim.py; C-T: thales_check.py)'
        % ('PASS' if verdict else 'FAIL'))
    rec['verdict'] = 'PASS' if verdict else 'FAIL'

    tau_map = TAU_RECORD if TAU_RECORD in labs_q else a.taus[-1]
    cls = SL.classes(labs_q[tau_map]['ab'], b4_q, feats_q[tau_map]['rho'])
    np.savez_compressed(stem + '_slices.npz', y=y.astype(np.float32), mirror_class=cls, tau=tau_map,
                        rho=feats_q[tau_map]['rho'].astype(np.float32), n_phi=pf.n_phi)
    json.dump(rec, open(stem + '.json', 'w'), indent=1, default=float)
    log('wrote %s.json and %s_slices.npz  (%.0f s)' % (stem, stem, time.time() - t0))
    return 0 if verdict else 1


if __name__ == '__main__':
    sys.exit(main())
