"""
fine.py -- Layer 2, Stage 2.  The fine-grid pass, report-only (criteria section 7).

1. The same 6D states, their features read again from the 201x204 field.  On G_ab (coarse labels):
   P(fine | coarse) and P(coarse | fine) for the sign of U_{i,psi}, opposite demand and Sigma_1,
   the band at the coarse delta so its absolute width is the same; and m_fine - m_coarse.
2. Team-side replicate: Stage 1's team rows on the fine field at one fine cell, against the coarse
   team side at half a coarse cell (equal absolute delta, Stage 1 section 5b).
"""

import numpy as np

import _stage1  # noqa: F401
import certify as C
import flags as G
import features as FT

Q = (0.01, 0.1, 0.5, 0.9, 0.99)


def conditional(a, b):
    """P(a | b) and P(b | a) for boolean arrays."""
    pa_b = float(np.mean(a[b])) if b.any() else None
    pb_a = float(np.mean(b[a])) if a.any() else None
    return pa_b, pb_a


def agreement(fc, ff, mask, tau, delta_c, c=1.0):
    """Coarse against fine features on one population."""
    out = {}
    for i in (1, 2):
        sc, sf = fc['U%dpsi' % i][mask] > 0, ff['U%dpsi' % i][mask] > 0
        out['sign_U%dpsi_agree' % i] = float(np.mean(sc == sf))
    pf_c, pc_f = conditional(ff['opp'][mask], fc['opp'][mask])
    out['opposite'] = dict(fine_given_coarse=pf_c, coarse_given_fine=pc_f,
                           coarse=float(np.mean(fc['opp'][mask])), fine=float(np.mean(ff['opp'][mask])))
    # the fine features' m is in fine cells; restate it in coarse cells for the same absolute band
    ff_c = dict(ff)
    ff_c['m'] = np.abs(ff['U1'] - ff['U2']) / delta_c
    bc, bf = FT.bands(fc, c, tau, delta_c), FT.bands(ff_c, c, tau, delta_c)
    for k in ('E', 'Sigma', 'Sigma_strong'):
        p1, p2 = conditional(bf[k][mask], bc[k][mask])
        out[k] = dict(fine_given_coarse=p1, coarse_given_fine=p2,
                      coarse=float(np.mean(bc[k][mask])), fine=float(np.mean(bf[k][mask])))
    dm = ff_c['m'][mask] - fc['m'][mask]
    out['m_fine_minus_coarse_quantiles'] = {str(q): float(np.quantile(dm, q)) for q in Q} if dm.size else None
    return out


def team_side(pf, x, tau, Tc, delta):
    """Stage 1's team rows only; returns the closed team-side labels."""
    in_k, _ = C.certify(pf, x, tau, Tc, delta)
    return in_k


def replicate(pf_c, pf_f, x, tau, Tc):
    """Team-side shares on the fine grid at one fine cell and on the coarse grid at half a cell."""
    lf = team_side(pf_f, x, tau, Tc, pf_f.cell)
    lc = team_side(pf_c, x, tau, Tc, 0.5 * pf_c.cell)
    fr = lambda lab: {U: {name: float(np.mean(lab[U] == code)) for code, name in
                          ((G.TRUE, 'in'), (G.TIE, 'tie'), (G.FALSE, 'undecided'))} for U in C.SETS}
    return dict(delta_fine=pf_f.cell, delta_coarse=0.5 * pf_c.cell, fine=fr(lf), coarse=fr(lc))
