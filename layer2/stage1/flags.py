"""
flags.py -- Layer 2, Stage 1.  Split a 6D state into its two pairs and read each pair's flags.

Roadmap section 4, steps 2-3, with the reporting convention of 2026-11-16: a flag is certified by
strict sign beyond the tolerance delta, and a value within delta of zero is its own class.

Flags are three-valued (Kleene logic), so that a rule built from them is three-valued too:

    TRUE  =  1    certified
    TIE   =  0    within delta of zero: tie or graze / unknown
    FALSE = -1    certified the other way, or no field at that state

AND is min and OR is max.  A rule that comes out TIE is one whose verdict turns on a value within
delta of zero; that is the 'tie or graze' class.  'No field' (R > 12, outside the far field) is
FALSE, so it can never certify anything; `off_grid` reports where it happened.

    win_i(T)  = { V_RA1(pi_i(x), T) < -delta }   A_i kills the bandit and survives, within T
    safe_i(T) = { V_RA2(pi_i(x), T) >  delta }   A_i is not killed, within T

and, for the bandit rows B1-B3,

    kill_i(T) = { V_RA2(pi_i(x), T) < -delta }       the bandit kills A_i and survives, within T
    tube_i(T) = { V_co[h](pi_i(x), T) > delta }      h stays above delta on [0, T], any controls:
                h = l_1 (B1), V_RA1(., T_c) (B2), -V_RA2(., T_c) (B3)
"""

import numpy as np

import fields as F

TRUE, TIE, FALSE = 1, 0, -1


def split_state(x):
    """6D state (N, 6) = (R_1, phi_1, psi_1, R_2, phi_2, psi_2) -> pair states y_1, y_2 (N, 3)."""
    x = np.asarray(x, float)
    return x[:, 0:3], x[:, 3:6]


def join_state(y1, y2):
    return np.concatenate([np.asarray(y1, float), np.asarray(y2, float)], axis=1)


def sign_class(v, delta):
    """TRUE where v > delta, FALSE where v < -delta or NaN, TIE otherwise."""
    v = np.asarray(v, float)
    out = np.where(v > delta, TRUE, np.where(v < -delta, FALSE, TIE)).astype(np.int8)
    out[np.isnan(v)] = FALSE
    return out


def win_flag(pf, y, T, delta):
    """win(T) at pair states y."""
    flag = sign_class(-F.v_ra1(pf, y, T), delta)
    flag[F.far_field(y, T, delta)] = FALSE
    return flag


def safe_flag(pf, y, T, delta):
    """safe(T) at pair states y."""
    flag = sign_class(F.v_ra2(pf, y, T), delta)
    flag[F.far_field(y, T, delta)] = TRUE
    return flag


def kill_flag(pf, y, T, delta):
    """kill(T) = {V_RA2(y, T) < -delta}: the bandit kills this attacker and survives, within T."""
    flag = sign_class(-F.v_ra2(pf, y, T), delta)
    flag[F.far_field(y, T, delta)] = FALSE
    return flag


def tube_flag(tb, y, T, delta):
    """
    tube(T) = {V_co[h](y, T) > delta}: along every play of this pair on [0, T], under any turn
    controls, h stays above delta.  h is l_1 (B1: no shot), V_RA1(., T_c) (B2: the bandit is
    safe from this attacker in the continuation) or -V_RA2(., T_c) (B3: the bandit kills it in
    the continuation).  The far-field rule of fields.TUBES decides it beyond the grid.
    """
    flag = sign_class(F.lookup(tb, tb.field(T), y), delta)
    flag[F.far_field(y, T + getattr(tb, 'far_extra', 0.0), delta)] = getattr(tb, 'far_value', TRUE)
    return flag


def off_grid(pf, y, T, delta):
    """Pair states with no field and not decided by the far-field rule."""
    y = np.asarray(y)
    return (y[:, 0] > pf.R_max) & ~F.far_field(y, T, delta)


def pair_flags(pf, x, win_T, safe_T, delta):
    """
    win_i and safe_i for both pairs of 6D states x, at the horizons asked for.
    Returns {('win', i, T): flags, ('safe', i, T): flags, ('off', i, T): mask} with i = 1, 2.
    """
    out = {}
    for i, y in enumerate(split_state(x), start=1):
        for T in sorted(set(win_T)):
            out[('win', i, T)] = win_flag(pf, y, T, delta)
        for T in sorted(set(safe_T)):
            out[('safe', i, T)] = safe_flag(pf, y, T, delta)
        for T in sorted(set(win_T) | set(safe_T)):
            out[('off', i, T)] = off_grid(pf, y, T, delta)
    return out


def AND(*a):
    return np.minimum.reduce([np.asarray(v, np.int8) for v in a])


def OR(*a):
    return np.maximum.reduce([np.asarray(v, np.int8) for v in a])
