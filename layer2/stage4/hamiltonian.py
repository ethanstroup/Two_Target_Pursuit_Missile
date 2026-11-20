"""
hamiltonian.py -- Layer 2, Stage 4.  The 6D Hamiltonian for both roles and the Lax-Friedrichs rate
at one node.

Dynamics, per pair i (decisions doc section 3), with LR_i = (sin phi_i + sin psi_i) / R_i:
    R_i-dot = -C_i,   phi_i-dot = LR_i + sigma_i,   psi_i-dot = LR_i + sigma_B,   C_i = cos phi_i + cos psi_i.

The Hamiltonian is computed the way hj_reachability's ControlAndDisturbanceAffineDynamics does it
(dynamics.py): pick the extreme controls from the sign of p . G, then H = p . f(x, u*, d*).
    ROLE_TEAM    team reaches: sigma_1, sigma_2 minimize, sigma_B maximizes
                 sigma_i* = -1 if p_phi_i > 0 else +1;   sigma_B* = -1 if p_psi_1 + p_psi_2 < 0 else +1
                 H = sum_i [-p_R_i C_i + (p_phi_i + p_psi_i) LR_i] - |p_phi_1| - |p_phi_2| + |p_psi_1 + p_psi_2|
    ROLE_BANDIT  bandit reaches: sigma_B minimizes, sigma_1, sigma_2 maximize; the three
                 absolute-value terms change sign.
Ties (a zero switching function) pick +1, as Box.extreme_point does; H is the same either way.

Lax-Friedrichs, in time remaining tau (resolved [CONFIRM], decisions doc section 3).  hj_reachability's
euler_step for a backward march has time_direction = -1 and computes
    dvalues_dt = -min(0, td * [td * H(p_bar) - alpha . (p+ - p-) / 2]),   V <- V + (-dtau) * dvalues_dt,
so per unit tau the increment is
    rate = min(0, H_hat),   H_hat = H(x, p_bar) + (alpha . (p+ - p-)) / 2,   p_bar = (p- + p+) / 2.
The dissipation enters with a PLUS sign in tau (diffusive forward in tau).  `lf_rate` returns `rate`;
the RK3 stage is V + dtau * rate.

Arguments are per pair: C, LR from grid6d.pair_tables and the bounds aR = |C|, aA = |LR| + 1; the
gradient components in axis order (R_1, phi_1, psi_1, R_2, phi_2, psi_2).
"""

import numpy as np

import config as CFG
from _jit import device_jit

ROLE_TEAM = CFG.ROLE_TEAM
ROLE_BANDIT = CFG.ROLE_BANDIT


class _NS:
    pass


def build(dtype=CFG.DTYPE, target='cpu'):
    """Compile ham_team, ham_bandit, ham(role, ...) and lf_rate(role, ...) for one dtype and target."""
    jit = device_jit(target)
    t = np.dtype(dtype).type
    one, mone, zero, two = t(1.0), t(-1.0), t(0.0), t(2.0)
    team = ROLE_TEAM

    @jit
    def h_dot(C1, LR1, C2, LR2, pR1, pf1, ps1, pR2, pf2, ps2, u1, u2, d):
        """p . f(x, u, d), in axis order, as hj_reachability's grad_value @ f."""
        return (pR1 * (-C1) + pf1 * (LR1 + u1) + ps1 * (LR1 + d)
                + pR2 * (-C2) + pf2 * (LR2 + u2) + ps2 * (LR2 + d))

    @jit
    def ham_team(C1, LR1, C2, LR2, pR1, pf1, ps1, pR2, pf2, ps2):
        u1 = mone if pf1 > zero else one
        u2 = mone if pf2 > zero else one
        d = mone if (ps1 + ps2) < zero else one
        return h_dot(C1, LR1, C2, LR2, pR1, pf1, ps1, pR2, pf2, ps2, u1, u2, d)

    @jit
    def ham_bandit(C1, LR1, C2, LR2, pR1, pf1, ps1, pR2, pf2, ps2):
        u1 = mone if pf1 < zero else one
        u2 = mone if pf2 < zero else one
        d = mone if (ps1 + ps2) > zero else one
        return h_dot(C1, LR1, C2, LR2, pR1, pf1, ps1, pR2, pf2, ps2, u1, u2, d)

    @jit
    def ham(role, C1, LR1, C2, LR2, pR1, pf1, ps1, pR2, pf2, ps2):
        if role == team:
            return ham_team(C1, LR1, C2, LR2, pR1, pf1, ps1, pR2, pf2, ps2)
        return ham_bandit(C1, LR1, C2, LR2, pR1, pf1, ps1, pR2, pf2, ps2)

    @jit
    def lf_hat(role, C1, LR1, aR1, aA1, C2, LR2, aR2, aA2,
               l0, l1, l2, l3, l4, l5, r0, r1, r2, r3, r4, r5):
        """H_hat = H(x, p_bar) + (alpha . (p+ - p-)) / 2, time-remaining form."""
        Hb = ham(role, C1, LR1, C2, LR2,
                 (l0 + r0) / two, (l1 + r1) / two, (l2 + r2) / two,
                 (l3 + r3) / two, (l4 + r4) / two, (l5 + r5) / two)
        diss = (aR1 * (r0 - l0) + aA1 * (r1 - l1) + aA1 * (r2 - l2)
                + aR2 * (r3 - l3) + aA2 * (r4 - l4) + aA2 * (r5 - l5)) / two
        return Hb + diss

    @jit
    def lf_rate(role, C1, LR1, aR1, aA1, C2, LR2, aR2, aA2,
                l0, l1, l2, l3, l4, l5, r0, r1, r2, r3, r4, r5):
        """min(0, H_hat): the clipped rate of change of V per unit tau (backwards_reachable_tube)."""
        return min(lf_hat(role, C1, LR1, aR1, aA1, C2, LR2, aR2, aA2,
                          l0, l1, l2, l3, l4, l5, r0, r1, r2, r3, r4, r5), zero)

    ns = _NS()
    ns.dtype = np.dtype(dtype)
    ns.h_dot, ns.ham_team, ns.ham_bandit, ns.ham = h_dot, ham_team, ham_bandit, ham
    ns.lf_hat, ns.lf_rate = lf_hat, lf_rate
    return ns
