"""
targets.py -- Layer 2, Stage 4.  The target functions, the continuation lookups, the recipe functions
r_rho and r~_rho, and the initial value and obstacle of each of the six carried sets.

Spec: decisions doc section 4 (Formulation v0.4 sections 2, 3 and 6.1-6.2).

PER PAIR (pair i's real rows, (n_R, n, n), float64, then cast to the build dtype):
    lA_i = ell_1(R_i, phi_i, psi_i)        ell.py with the sdist weights; A_i is player 1
    lB_i = ell_1(R_i, psi_i, phi_i)        = ell_2 o pi_i, ell_2 = ell_1 o S (S swaps the two angles)
    W1_i = V_RA1(R_i, phi_i, psi_i)        the M5 pole field at horizon T_c = 6 (Stage 1's fields.py,
    W2_i = V_RA2(R_i, phi_i, psi_i)        multilinear, periodic, pole ghost rows); V_RA2 = V_RA1 o S
ell is never evaluated at R < 0 and no lookup is made there: the ghost rows of every 6D array are
filled last by the mirror rule (ghosts.py).  hat-ell = ell at every node (decisions doc section 4,
max |ell_1| = 9.000 < 10 on every grid's real rows).

RECIPES (exactly the forms of layer2_check_formulation_v03.functions, v0.4's names: r~ is the
script's p).  k = min(lA_1, lA_2), mB = max(lB_1, lB_2), and (i shot, j survives) in ((1,2), (2,1)):
    I    r  = max(k, -lB_1, -lB_2)                         r~ = min(lB_1, lB_2)
    II   r  = min(max(k, -mB), min_i max(lB_i,  W1_j))     r~ = min(mB, min_i max(lB_i, -W1_j))
    IV   r  = min(max(k, -mB), min_i max(lB_i, -W2_j))     r~ = min(mB, min_i max(lB_i,  W2_j))
    V    r  = min(k, min_i max(lB_i, -W2_j))               r~ = min_i max(lB_i, W2_j)
Only min, max and negation: each commutes with rounding to the build dtype, so combining the float32
pair tables gives the float32 rounding of the float64 result exactly.

SETS (config.SETS):  reach  V(x, 0) = max(r, -r~),  obstacle -r~;
                     avoid  V(x, 0) = max(r~, -r),  obstacle -r.
Built on the host in chunks of one pair-1 row, then the ghost rows are refreshed.  `set_arrays`
returns them in the full or half layout; only the obstacle stays resident during a march.
"""

import sys

import numpy as np

import config as CFG
import ghosts as GH

RECIPES = ('I', 'II', 'IV', 'V')
LAYOUTS = ('full', 'half')


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------

def _stage1_fields():
    if CFG.STAGE1 not in sys.path:
        sys.path.insert(0, CFG.STAGE1)
    import fields as F                                     # layer2/stage1 (adds layer1 paths)
    return F


def _ell():
    for p in (CFG.LAYER1_COMMON,):
        if p not in sys.path:
            sys.path.insert(0, p)
    import ell as E
    if E.SCALING != 'sdist':
        raise RuntimeError('targets need ell.py with the sdist weights, not %r' % E.SCALING)
    return E


def load_field(path=None):
    """(PairField, V_RA1 at T_c): the M5 pole run Stage 1's fields.load() reads (config.M5_FIELD)."""
    F = _stage1_fields()
    pf = F.load(path=path or CFG.M5_OUT)
    return pf, pf.field(CFG.T_C)


def pair_nodes(g, k_range=None):
    """Real-row pair nodes (R, phi, psi) as float64 arrays on (n_R, nk, n); phi indices k_range."""
    R = g.R64[g.n_ghost:]
    ph = g.phi64 if k_range is None else g.phi64[k_range]
    return np.meshgrid(R, ph, g.phi64, indexing='ij')


def pair_tables(g, field=None, k_range=None, need_field=True):
    """
    Per-pair inputs on the real rows (n_R, nk, n), float64: dict lA, lB and (if need_field) W1, W2.
    `field` is (pf, V) from load_field(); loaded if None and need_field.
    """
    E = _ell()
    R, P, S = pair_nodes(g, k_range)
    out = dict(lA=E.ell(R, P, S), lB=E.ell(R, S, P))
    if need_field:
        F = _stage1_fields()
        pf, V = load_field() if field is None else field
        y = np.stack([R.ravel(), P.ravel(), S.ravel()], 1)
        out['W1'] = F.lookup(pf, V, y).reshape(R.shape)
        out['W2'] = F.lookup(pf, V, F.mirror(y)).reshape(R.shape)
        bad = int(np.isnan(out['W1']).sum() + np.isnan(out['W2']).sum())
        if bad:
            raise ValueError('%d continuation lookups are NaN (beyond the field\'s R_max?)' % bad)
    return out


# ---------------------------------------------------------------------------
# Recipe functions, vectorized (any dtype; numpy broadcasting)
# ---------------------------------------------------------------------------

def recipe(rho, lA1, lA2, lB1, lB2, W1_1=None, W1_2=None, W2_1=None, W2_2=None):
    """(r_rho, r~_rho).  Wq_j = V_RAq o pi_j, so the survivor's lookup for 'i shot' is W_j, j != i."""
    mx, mn = np.maximum, np.minimum
    k = mn(lA1, lA2)
    if rho == 'I':
        return mx(mx(k, -lB1), -lB2), mn(lB1, lB2)
    mB = mx(lB1, lB2)
    if rho == 'II':
        r = mn(mx(k, -mB), mn(mx(lB1, W1_2), mx(lB2, W1_1)))
        rt = mn(mB, mn(mx(lB1, -W1_2), mx(lB2, -W1_1)))
        return r, rt
    if rho == 'IV':
        r = mn(mx(k, -mB), mn(mx(lB1, -W2_2), mx(lB2, -W2_1)))
        rt = mn(mB, mn(mx(lB1, W2_2), mx(lB2, W2_1)))
        return r, rt
    if rho == 'V':
        r = mn(k, mn(mx(lB1, -W2_2), mx(lB2, -W2_1)))
        rt = mn(mx(lB1, W2_2), mx(lB2, W2_1))
        return r, rt
    raise ValueError('recipe %r is not carried (v0.4 carries I, II, IV, V)' % rho)


def start_and_obstacle(kind, r, rt):
    """(V(x, 0), obstacle) for a reach- or avoid-type set (decisions doc section 4 table)."""
    if kind == 'reach':
        return np.maximum(r, -rt), -rt
    if kind == 'avoid':
        return np.maximum(rt, -r), -r
    raise ValueError(kind)


# ---------------------------------------------------------------------------
# 6D arrays
# ---------------------------------------------------------------------------

def layout_shape(g, layout):
    if layout == 'full':
        return g.shape
    if layout == 'half':
        return g.half_shape
    raise ValueError(layout)


def refresh(A, layout):
    """Pole ghost rows of a 6D array, in place (ghosts.py, Numba CPU)."""
    return GH.refresh_full(A) if layout == 'full' else GH.refresh_half(A)


def set_arrays(set_name, g, layout='full', field=None, dtype=None, log=None):
    """
    (V0, obstacle) of one of the six sets, in `layout`, dtype g.dtype unless given.  Real rows from
    the recipe; ghost rows (both pairs) by the mirror rule, last.  NaN-free (checked).
    """
    rho, kind, _role = CFG.SETS[set_name]
    dt = np.dtype(dtype or g.dtype)
    n, gh = g.n_phi, g.n_ghost
    nk1 = n if layout == 'full' else n // 2 + 1
    full = pair_tables(g, field, need_field=rho != 'I')
    p2 = {k: v.astype(dt) for k, v in full.items()}                       # (n_R, n, n)
    p1 = {k: v[:, :nk1].astype(dt) for k, v in full.items()}              # (n_R, nk1, n)
    shape = layout_shape(g, layout)
    V0 = np.full(shape, np.nan, dtype=dt)
    OB = np.full(shape, np.nan, dtype=dt)
    nan2 = lambda q: q[None, None, :, :, :]                              # noqa: E731
    for i in range(g.n_R):
        a = gh + i
        b = {k: v[i][:, :, None, None, None] for k, v in p1.items()}     # (nk1, n, 1, 1, 1)
        c = {k: nan2(v) for k, v in p2.items()}                           # (1, 1, n_R, n, n)
        args = (b['lA'], c['lA'], b['lB'], c['lB'])
        if rho in ('II',):
            args += (b['W1'], c['W1'])
        elif rho in ('IV', 'V'):
            args += (None, None, b['W2'], c['W2'])
        r, rt = recipe(rho, *args)
        v0, ob = start_and_obstacle(kind, r, rt)
        V0[a, :, :, gh:] = v0
        OB[a, :, :, gh:] = ob
        if log is not None and i % 10 == 0:
            log('   targets %s: pair-1 row %d of %d' % (set_name, i + 1, g.n_R))
    refresh(V0, layout)
    refresh(OB, layout)
    for name, A in (('V0', V0), ('obstacle', OB)):
        bad = int(np.isnan(A).sum())
        if bad:
            raise RuntimeError('%s of set %s has %d NaN after the ghost fill' % (name, set_name, bad))
    return V0, OB


def pair1_reach_avoid(g, layout='full', dtype=None):
    """
    Test K1's data: M5's reach-avoid problem on pair 1 alone, V(x, 0) = max(ell_1, -ell_2) and
    obstacle -ell_2 at pi_1(x) (A_1 as player 1), constant in pair 2.  Also returns the 3D pair-1
    arrays (n_Rt, nk1, n) with their pole ghost rows, for the 3D reference solve.
    """
    dt = np.dtype(dtype or g.dtype)
    n, gh = g.n_phi, g.n_ghost
    nk1 = n if layout == 'full' else n // 2 + 1
    t = pair_tables(g, need_field=False)
    v3 = np.full(g.pair_shape, np.nan, dtype=dt)
    o3 = np.full(g.pair_shape, np.nan, dtype=dt)
    v3[gh:] = np.maximum(t['lA'], -t['lB']).astype(dt)
    o3[gh:] = (-t['lB']).astype(dt)
    for A in (v3, o3):                                     # pole.fill's rule on the 3D pair grid
        A[:gh] = np.roll(np.roll(A[2 * gh - 1:gh - 1:-1], n // 2, axis=1), n // 2, axis=2)
    shape = layout_shape(g, layout)
    V0 = np.full(shape, np.nan, dtype=dt)
    OB = np.full(shape, np.nan, dtype=dt)
    V0[gh:, :, :, gh:] = v3[gh:, :nk1, :, None, None, None]
    OB[gh:, :, :, gh:] = o3[gh:, :nk1, :, None, None, None]
    refresh(V0, layout)
    refresh(OB, layout)
    return V0, OB, v3, o3
