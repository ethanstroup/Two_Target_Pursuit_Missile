"""
checks2.py -- Layer 2, Stage 2.  Checks C1, C3, C4 and C5 of the criteria (section 4).

    C1  Stage 1's 48 shares reproduced on the Stage 2 sample, within 3 combined standard errors
    C2  Stage 1's set checks (run_stage1.set_checks, reused unchanged; not here)
    C3  derivative lookups: (a) nodes, (b) ghost rows, (c) the lattice identity, (d) rho* closed form
    C4  mirror formation pi_2 = Rf pi_1: equal margin and opposite demand, to the field's own asymmetry
    C5  feature invariance under the attacker swap and under reflection of both pairs
"""

import json
import os

import numpy as np

import _stage1  # noqa: F401
import certify as C
import checks as K
import fields as F
import sample as S
import features as FT
import seed as SD

STAGE1_JSON = os.path.join(_stage1.STAGE1, 'stage1_out', 'stage1_%s.json')
N_STAGE1 = 100000        # Stage 1's sample size of record (Stage 1 record section 5)
LABELS = ('in', 'out', 'tie', 'unknown')


# ---------------------------------------------------------------------------
# C1  Stage 1 reproduced
# ---------------------------------------------------------------------------

def combined_z(p1, n1, p2, n2):
    """(p2 - p1) in units of the combined binomial standard error, with the pooled share."""
    pb = (p1 * n1 + p2 * n2) / (n1 + n2)
    se = np.sqrt(pb * (1 - pb) * (1.0 / n1 + 1.0 / n2))
    if se == 0:
        return 0.0 if p1 == p2 else np.inf
    return float((p2 - p1) / se)


def stage1_regression(shares2, n2, grid, taus, n1=N_STAGE1):
    """C1 against stage1_<grid>.json.  shares2: {tau: share_table}.  None if no Stage 1 record."""
    path = STAGE1_JSON % grid
    if not os.path.exists(path):
        return None
    rec = json.load(open(path))
    rows = []
    for tau in taus:
        tag = 'tau=%g' % tau
        if tag not in rec.get('shares', {}):
            continue
        fr1 = rec['shares'][tag]['fractions']
        for U in C.SETS:
            for L in LABELS:
                p1, p2 = fr1[U][L], shares2[tau][U][L]['p']
                rows.append(dict(tau=tau, set=C.SET_NAMES[U], label=L, stage1=p1, stage2=p2,
                                 z=combined_z(p1, n1, p2, n2)))
    z = np.array([abs(r['z']) for r in rows])
    n3, n4 = int((z > 3).sum()), int((z > 4).sum())
    return dict(path=path, n_compared=len(rows), beyond_3=n3, beyond_4=n4,
                max_abs_z=float(z.max()) if z.size else None,
                passed=bool(len(rows) == 48 and n4 == 0 and n3 <= 1), warning=bool(n3 == 1 and n4 == 0),
                worst=sorted(rows, key=lambda r: -abs(r['z']))[:5])


# ---------------------------------------------------------------------------
# C3  derivative lookups
# ---------------------------------------------------------------------------

def real_node_states(pf):
    """States of every node on the real rows (R > 0)."""
    g = pf.geom
    n_real = int((pf.R > 0).sum())
    first = len(pf.R) - n_real
    idx = np.arange(first * pf.n_phi ** 2, len(pf.R) * pf.n_phi ** 2)
    y = g.node_states(idx)
    y[:, 0] = pf.R[np.unravel_index(idx, (len(pf.R), pf.n_phi, pf.n_phi))[0]]
    return idx, y


def node_check(pf, P, T):
    """C3a: at real nodes the lookup returns the stored central difference."""
    idx, y = real_node_states(pf)
    worst = 0.0
    for A, look in zip(P.arrays(T), P.at(y, T)):
        a = A.reshape(-1)[idx].astype(float)
        worst = max(worst, float(np.max(np.abs(look - a) / (1.0 + np.abs(a)))))
    return worst


def mirror_rows(A, n_ghost=3):
    """What the ghost rows of A must hold (pole.mirror_rows, in numpy)."""
    half = A.shape[1] // 2
    src = A[2 * n_ghost - 1:n_ghost - 1:-1]
    return np.roll(np.roll(src, half, axis=1), half, axis=2)


def ghost_check(pf, P, T):
    """C3b: angular partials mirror exactly; V_R's ghost rows 1, 2 are its negated mirror."""
    VR, V1, V2 = P.arrays(T)
    snap = np.abs(pf.field(T)[:3].astype(float) - mirror_rows(pf.field(T))).max()
    return dict(V_phi1=float(np.abs(V1[:3] - mirror_rows(V1)).max()),
                V_phi2=float(np.abs(V2[:3] - mirror_rows(V2)).max()),
                V_R=float(np.abs(VR[1:3] + mirror_rows(VR)[1:3]).max()),
                snapshot=float(snap))


def lattice_identity(pf, P, T, rng, n=100000):
    """C3c: a partial's lookup equals the central difference of the value lookup at one cell."""
    g = pf.geom
    y = np.stack([rng.uniform(1.0, pf.R_max - 2 * g.dR, n), rng.uniform(-np.pi, np.pi, n),
                  rng.uniform(-np.pi, np.pi, n)], -1)
    V = pf.field(T)
    look = P.at(y, T)
    worst = {}
    for name, col, h, part in (('V_R', 0, g.dR, look[0]), ('V_phi1', 1, g.dphi, look[1]),
                               ('V_phi2', 2, g.dphi, look[2])):
        yp, ym = y.copy(), y.copy()
        yp[:, col] += h
        ym[:, col] -= h
        if col:
            yp[:, col], ym[:, col] = F.SIM.wrap(yp[:, col]), F.SIM.wrap(ym[:, col])
        cd = (F.lookup(pf, V, yp) - F.lookup(pf, V, ym)) / (2 * h)
        worst[name] = float(np.max(np.abs(part - cd) / (1.0 + np.abs(part))))
    return worst


def seed_rate_check(rng, n=100000):
    """C3d: rho*'s closed form against a scan over sigma_B."""
    u1, u2 = rng.normal(0, 1, n), rng.normal(0, 1, n)
    s1 = np.where(rng.uniform(size=n) < 0.5, 0.0, np.abs(rng.normal(0, 1, n)))
    s2 = np.where(rng.uniform(size=n) < 0.5, 0.0, np.abs(rng.normal(0, 1, n)))
    closed, scan = SD.seed_rate(u1, u2, s1, s2), SD.seed_rate_scan(u1, u2, s1, s2)
    tol = 1e-3 * (np.abs(u1) + np.abs(u2))
    err = np.abs(closed - scan)
    sign_bad = ((scan > tol) & (closed <= 0)) | ((closed > tol) & (scan <= 0))
    ratio = s1 / np.abs(u1) + s2 / np.abs(u2)
    criterion = SD.opposite_demand(u1, u2) & (ratio < 2)
    off_edge = np.abs(ratio - 2) > 1e-9
    return dict(max_err_over_tol=float((err / tol).max()), sign_mismatch=int(sign_bad.sum()),
                criterion_mismatch=int(((closed > 0) != criterion)[off_edge].sum()),
                passed=bool((err <= tol).all() and not sign_bad.any()))


# ---------------------------------------------------------------------------
# C4  mirror formation
# ---------------------------------------------------------------------------

L_MAX = 2.0 / 0.45


def mirror_check(pf, P, T, rng, n=100000):
    """C4 on n states with pi_2 = Rf pi_1."""
    y1 = S.sample_omega(n, rng)
    y2 = y1.copy()
    y2[:, 1], y2[:, 2] = F.SIM.wrap(-y1[:, 1]), F.SIM.wrap(-y1[:, 2])
    a, b = FT.pair_terms(pf, P, y1, T), FT.pair_terms(pf, P, y2, T)
    e = K.reflection_field_error(pf, T)
    g = pf.geom
    got = dict(U=float(np.abs(a['U'] - b['U']).max()),
               U_psi=float(np.abs(a['U_psi'] + b['U_psi']).max()),
               U_phi=float(np.abs(a['U_phi'] + b['U_phi']).max()),
               U_R=float(np.abs(a['U_R'] - b['U_R']).max()),
               H=float(np.abs(a['H'] - b['H']).max()))
    bar = dict(U=e + 1e-6, U_psi=e / g.dphi + 1e-5, U_phi=e / g.dphi + 1e-5, U_R=e / g.dR + 1e-5,
               H=e * (2 / g.dR + (2 * L_MAX + 2) / g.dphi) + 1e-5)
    live = np.abs(a['U_psi']) > 1e-6
    opp = float(np.mean(SD.opposite_demand(a['U_psi'], b['U_psi'])[live]))
    passed = all(got[k] <= bar[k] for k in got) and opp >= 0.999
    return dict(e_T=e, got=got, bar=bar, opposite_share=opp, passed=bool(passed))


# ---------------------------------------------------------------------------
# C5  feature invariance
# ---------------------------------------------------------------------------

def flag_mismatch(fa, fb, tau, delta, near_m, near_rho):
    """Band and seed flags that differ, outside the exemption near each threshold."""
    out = {}
    for c in (0.25, 0.5, 1.0, 2.0, 4.0):
        ba, bb = FT.bands(fa, c, tau, delta), FT.bands(fb, c, tau, delta)
        exempt_m = np.abs(fa['m'] - c) <= near_m
        exempt_r = (np.abs(fa['rho']) <= near_rho) | (np.abs(fa['rho'] * tau - delta) <= near_rho * tau)
        for k in ('E', 'Sigma', 'Sigma_strong'):
            d = ba[k] != bb[k]
            ex = exempt_m if k == 'E' else (exempt_m | exempt_r)
            out['%s_%g' % (k, c)] = int((d & ~ex).sum())
    exempt_r = np.abs(fa['rho']) <= near_rho
    out['opp'] = int(((fa['opp'] != fb['opp']) & ~exempt_r).sum())
    return out


def invariance(pf, P, x, tau, delta):
    """C5: the features under swap (exact up to round-off) and reflection (up to the field's asymmetry)."""
    f0 = FT.state_features(pf, P, x, tau, delta, with_kink=False)
    fs = FT.state_features(pf, P, K.swap(x), tau, delta, with_kink=False)
    fr = FT.state_features(pf, P, K.reflect(x), tau, delta, with_kink=False)
    e = K.reflection_field_error(pf, tau)
    rel = lambda a, b: float(np.max(np.abs(a - b) / (1e-300 + np.maximum(np.abs(a), np.abs(b))))) \
        if np.any(a != b) else 0.0
    swap = dict(m_rel=rel(f0['m'], fs['m']), rho_rel=rel(f0['rho'], fs['rho']),
                flags=flag_mismatch(f0, fs, tau, delta, 1e-12, 1e-12))
    refl = dict(m_max=float(np.abs(f0['m'] - fr['m']).max()), rho_max=float(np.abs(f0['rho'] - fr['rho']).max()),
                flags=flag_mismatch(f0, fr, tau, delta, 2 * e / delta, 1e-4))
    # Under reflection both pairs' U_psi change sign, so opposite demand keeps its value; a flip can
    # only come where one U_psi is near 0, and there rho* is near 0 too (the rho* exemption covers it).
    passed = (swap['m_rel'] <= 1e-12 and swap['rho_rel'] <= 1e-12 and not any(swap['flags'].values())
              and not any(refl['flags'].values()))
    return dict(e_T=e, swap=swap, reflection=refl, passed=bool(passed))
