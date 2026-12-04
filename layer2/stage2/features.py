"""
features.py -- Layer 2, Stage 2.  Per-state features of 6D states (criteria section 2.4).

    R1, R2        ranges
    Delta         psi_1 - psi_2, wrapped to [-pi, pi)
    dQ            distance to the mirror formation, ||pi_1 - Rf pi_2|| / sqrt 2, in coarse cells
    U1, U2, Vt    V_RA1(pi_i(x), T) and their min
    m             |U1 - U2| / delta
    U1psi, U2psi  bandit-angle derivatives
    H1, H2, s1, s2  pair Hamiltonians and slacks
    opp           opposite demand, U1psi * U2psi < 0
    rho           seed rate rho*
    amb           kink proxy on either pair
    frozen1, frozen2  |U_i - l_1(pi_i)| <= delta

All of them read one snapshot, V_RA1(., T), at the horizon T asked for.
"""

import numpy as np

import _stage1  # noqa: F401
import fields as F
import flags as G
import derivs as D
import seed as SD

# Coarse-cell units for dQ on every grid, so the feature means the same thing on both grids.
DR_COARSE = 12.0 / 100.5
DPHI_COARSE = 2.0 * np.pi / 102


def delta_angle(x):
    """Delta = psi_1 - psi_2, wrapped."""
    x = np.asarray(x, float)
    return F.SIM.wrap(x[:, 2] - x[:, 5])


def mirror_distance(x, dR=DR_COARSE, dphi=DPHI_COARSE):
    """Distance from x to the fixed set of Q, R_1 = R_2, phi_2 = -phi_1, psi_2 = -psi_1, in cells."""
    x = np.asarray(x, float)
    dr = (x[:, 0] - x[:, 3]) / dR
    dp = F.SIM.wrap(x[:, 1] + x[:, 4]) / dphi
    ds = F.SIM.wrap(x[:, 2] + x[:, 5]) / dphi
    return np.sqrt(dr ** 2 + dp ** 2 + ds ** 2) / np.sqrt(2.0)


def pair_terms(pf, P, y, T):
    """U, the three partials, H and s at pair states y, horizon T."""
    U = F.v_ra1(pf, y, T)
    U_R, U_phi, U_psi = P.at(y, T)
    H = SD.pair_hamiltonian(y, U_R, U_phi, U_psi)
    return dict(U=U, U_R=U_R, U_phi=U_phi, U_psi=U_psi, H=H, s=SD.slack(H))


def frozen_at_target(y, U, delta):
    """The pair's value is its current margin: U = l_1(y) to within delta."""
    y = np.asarray(y, float)
    return np.abs(U - F.E.ell(y[:, 0], y[:, 1], y[:, 2])) <= delta


def state_features(pf, P, x, T, delta, with_kink=True):
    """Every feature of 6D states x at horizon T (a dict of arrays)."""
    y1, y2 = G.split_state(x)
    p1, p2 = pair_terms(pf, P, y1, T), pair_terms(pf, P, y2, T)
    out = dict(R1=y1[:, 0], R2=y2[:, 0], Delta=delta_angle(x), dQ=mirror_distance(x),
               U1=p1['U'], U2=p2['U'], Vt=np.minimum(p1['U'], p2['U']),
               m=np.abs(p1['U'] - p2['U']) / delta,
               U1R=p1['U_R'], U2R=p2['U_R'], U1phi=p1['U_phi'], U2phi=p2['U_phi'],
               U1psi=p1['U_psi'], U2psi=p2['U_psi'], H1=p1['H'], H2=p2['H'], s1=p1['s'], s2=p2['s'],
               opp=SD.opposite_demand(p1['U_psi'], p2['U_psi']),
               rho=SD.seed_rate(p1['U_psi'], p2['U_psi'], p1['s'], p2['s']),
               frozen1=frozen_at_target(y1, p1['U'], delta), frozen2=frozen_at_target(y2, p2['U'], delta))
    if with_kink:
        out['amb'] = D.demand_ambiguous(pf, T, y1) | D.demand_ambiguous(pf, T, y2)
    return out


def bands(feat, c, tau, delta):
    """Equal-margin band E_c, seed band Sigma_c, strong seed band Sigma'_c."""
    E = feat['m'] <= c
    return dict(E=E, Sigma=E & (feat['rho'] > 0), Sigma_strong=E & (feat['rho'] * tau > delta))


def subset(feat, mask):
    """Features restricted to a mask."""
    return {k: v[mask] for k, v in feat.items()}


FLOAT_KEYS = ('R1', 'R2', 'Delta', 'dQ', 'U1', 'U2', 'Vt', 'm', 'U1R', 'U2R', 'U1phi', 'U2phi',
              'U1psi', 'U2psi', 'H1', 'H2', 's1', 's2', 'rho')
BOOL_KEYS = ('opp', 'frozen1', 'frozen2', 'amb')


def pack(feat, suffix):
    """Features as compact arrays for the sample file: float32 and bool, keys suffixed by tau."""
    out = {}
    for k in FLOAT_KEYS:
        out['%s_%s' % (k, suffix)] = np.asarray(feat[k], np.float32)
    for k in BOOL_KEYS:
        if k in feat:
            out['%s_%s' % (k, suffix)] = np.asarray(feat[k], bool)
    return out
