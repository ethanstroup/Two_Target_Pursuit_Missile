"""
seed.py -- Layer 2, Stage 2.  The pair Hamiltonian, its slack, and the seed rate rho*.

Criteria section 2.3-2.4, from BanditBounds section 3.5.  For pair i, with L = (sin phi + sin psi) / R
and the attacker minimizing (Formulation section 2, one pair):

    H_i = -U_R (cos phi + cos psi) + (U_phi + U_psi) L - |U_phi| + |U_psi|,     s_i = max(0, H_i)

Against the team's best control, pair i's margin falls at rate |U_psi| - U_psi sigma_B - s_i.  The
seed rate is the least worst-pair rate one turn rate can achieve, floored at zero:

    rho* = max(0, min_{|sigma_B| <= 1} max_i (|U_{i,psi}| - U_{i,psi} sigma_B - s_i))

With opposite signs it is max(0, (2ab - b s_1 - a s_2) / (a + b)), a = |U_{1,psi}|, b = |U_{2,psi}|;
with same signs one turn rate zeroes both rates, so rho* = 0.  rho* > 0 exactly at BanditBounds'
seeds: opposite signs and s_1 / a + s_2 / b < 2.
"""

import numpy as np


def pair_hamiltonian(y, U_R, U_phi, U_psi):
    """H_i at pair states y = (R, phi, psi) with the given partials."""
    y = np.asarray(y, float)
    R, ph, ps = y[:, 0], y[:, 1], y[:, 2]
    L = (np.sin(ph) + np.sin(ps)) / R
    return -U_R * (np.cos(ph) + np.cos(ps)) + (U_phi + U_psi) * L - np.abs(U_phi) + np.abs(U_psi)


def slack(H):
    """s = H^+ : how far pair i's value is from moving with the horizon."""
    return np.maximum(0.0, H)


def opposite_demand(u1, u2):
    """The two pairs ask the bandit to turn opposite ways."""
    return np.asarray(u1) * np.asarray(u2) < 0


def seed_rate(u1, u2, s1, s2):
    """rho*, closed form.  Symmetric in the pairs to round-off (the sum is formed in a fixed order)."""
    a, b = np.abs(u1), np.abs(u2)
    opp = opposite_demand(u1, u2)
    den = np.where(opp, a + b, 1.0)
    num = 2.0 * a * b - (b * s1 + a * s2)
    return np.where(opp, np.maximum(0.0, num / den), 0.0)


def seed_rate_scan(u1, u2, s1, s2, n=2001, chunk=2000):
    """rho* by brute force over sigma_B in [-1, 1] (check C3d), in chunks to bound memory."""
    u1, u2, s1, s2 = (np.asarray(v, float) for v in (u1, u2, s1, s2))
    sig = np.linspace(-1.0, 1.0, n)[None, :]
    out = np.empty(len(u1))
    for a in range(0, len(u1), chunk):
        b = slice(a, a + chunk)
        r1 = np.abs(u1[b])[:, None] - u1[b][:, None] * sig - s1[b][:, None]
        r2 = np.abs(u2[b])[:, None] - u2[b][:, None] * sig - s2[b][:, None]
        out[b] = np.maximum(0.0, np.maximum(r1, r2).min(axis=1))
    return out
