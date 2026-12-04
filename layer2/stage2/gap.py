"""
gap.py -- Layer 2, Stage 2.  The gap table, the populations, and the location histograms.

Criteria sections 2.2 and 3.  Labels are Stage 1's (certify.certify).  Populations at each tau:

    G_ab     UNKNOWN for {a,b}                                     of record at tau = 6
    G_a^V    UNKNOWN for {a}, win_1(tau) and win_2(tau) both FALSE   the part BanditBounds 3 speaks to
    G_a^P    UNKNOWN for {a}, the rest (some win TRUE or TIE)        partner protection
    G_ac, G_abc   UNKNOWN for the avoid sets                        report-only

Bins are the criteria's, fixed before any run.
"""

import numpy as np

import _stage1  # noqa: F401
import certify as C
import flags as G
import features as FT

POPULATIONS = ('G_ab', 'G_a_V', 'G_a_P', 'G_ac', 'G_abc', 'all')

BINS = {
    'R1': np.linspace(0.0, 12.0, 25),
    'R2': np.linspace(0.0, 12.0, 25),
    'Rmin': np.linspace(0.0, 12.0, 25),
    'Rmax': np.linspace(0.0, 12.0, 25),
    'absDelta_deg': np.linspace(0.0, 180.0, 37),
    'dQ': np.array([0, 1, 2, 4, 8, 16, 32, 64, np.inf], float),
    'm': np.array([0, 0.25, 0.5, 1, 2, 4, 8, 16, np.inf], float),
    'rho_pos': np.array([0, 0.03, 0.1, 0.3, 1, 3, np.inf], float),
}
C_SWEEP = (0.25, 0.5, 1.0, 2.0, 4.0)
TWO_BETA = np.pi / 2


def share_table(labels):
    """Share of each label per set, with its binomial standard error."""
    n = len(next(iter(labels.values())))
    out = {}
    for U in C.SETS:
        out[U] = {}
        for code, name in C.LABEL_NAMES.items():
            p = float(np.mean(labels[U] == code))
            out[U][name] = dict(p=p, se=float(np.sqrt(p * (1 - p) / n)))
    return out


def win_flags(pf, x, tau, delta):
    """win_1(tau), win_2(tau): the flags T5 reads for {a}."""
    y1, y2 = G.split_state(x)
    return G.win_flag(pf, y1, tau, delta), G.win_flag(pf, y2, tau, delta)


def populations(labels, w1, w2):
    """Masks of the populations of section 2.2."""
    unk = {U: labels[U] == C.UNKNOWN for U in C.SETS}
    no_win = (w1 == G.FALSE) & (w2 == G.FALSE)
    return dict(G_ab=unk['ab'], G_a_V=unk['a'] & no_win, G_a_P=unk['a'] & ~no_win,
                G_ac=unk['ac'], G_abc=unk['abc'], all=np.ones(len(w1), bool))


def counts(values, edges):
    c, _ = np.histogram(values, bins=edges)
    return [int(v) for v in c]


def location(feat, mask):
    """The fixed histograms of criteria section 3 item 3 for one population."""
    f = {k: v[mask] for k, v in feat.items()}
    n = int(mask.sum())
    Rmin, Rmax = np.minimum(f['R1'], f['R2']), np.maximum(f['R1'], f['R2'])
    absD = np.degrees(np.abs(f['Delta']))
    rho = f['rho']
    out = dict(n=n)
    for key, vals in (('R1', f['R1']), ('R2', f['R2']), ('Rmin', Rmin), ('Rmax', Rmax),
                      ('absDelta_deg', absD), ('dQ', f['dQ']), ('m', f['m'])):
        out[key] = dict(edges=[float(e) for e in BINS[key]], counts=counts(vals, BINS[key]))
    joint, _, _ = np.histogram2d(f['R1'], f['R2'], bins=[BINS['R1'], BINS['R2']])
    out['R1R2'] = dict(edges=[float(e) for e in BINS['R1']], counts=joint.astype(int).tolist())
    out['rho'] = dict(zero=int((rho == 0).sum()),
                      edges=[float(e) for e in BINS['rho_pos']],
                      counts=counts(rho[rho > 0], BINS['rho_pos']))
    out['share_absDelta_le_2beta'] = float(np.mean(np.abs(f['Delta']) <= TWO_BETA)) if n else None
    out['share_opposite_demand'] = float(np.mean(f['opp'])) if n else None
    return out


def band_shares(feat, mask, tau, delta, cs=C_SWEEP):
    """Shares of E_c, Sigma_c, Sigma'_c within a population, and the kink proxy inside Sigma_c."""
    out = {}
    n = max(int(mask.sum()), 1)
    for c in cs:
        b = FT.bands(feat, c, tau, delta)
        sig = b['Sigma'] & mask
        rec = dict(E=float((b['E'] & mask).sum() / n), Sigma=float(sig.sum() / n),
                   Sigma_strong=float((b['Sigma_strong'] & mask).sum() / n))
        if 'amb' in feat:
            rec['kink_in_Sigma'] = float(feat['amb'][sig].mean()) if sig.any() else None
        out['%g' % c] = rec
    return out


def slack_check(feat, mask):
    """Median s_i / |U_{i,psi}| on frozen-at-target pairs and on the rest (criteria section 3 item 5)."""
    r, fz = [], []
    for i in (1, 2):
        a = np.abs(feat['U%dpsi' % i][mask])
        ok = a > 1e-9
        r.append((feat['s%d' % i][mask][ok] / a[ok]))
        fz.append(feat['frozen%d' % i][mask][ok])
    r, fz = np.concatenate(r), np.concatenate(fz)
    med = lambda v: float(np.median(v)) if v.size else None
    return dict(frozen_pairs=int(fz.sum()), other_pairs=int((~fz).sum()),
                median_ratio_frozen=med(r[fz]), median_ratio_other=med(r[~fz]),
                share_slack_pos_frozen=float(np.mean(r[fz] > 0)) if fz.any() else None,
                share_slack_pos_other=float(np.mean(r[~fz] > 0)) if (~fz).any() else None)
