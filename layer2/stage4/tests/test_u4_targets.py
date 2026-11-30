"""
test_u4_targets.py -- Layer 2, Stage 4, test U4: the recipe functions and the six sets' arrays
(tests/CRITERIA.md, Part 2).

Reference: functions() of layer2_check_formulation_v03.py in this folder, a verbatim copy of the
project's claude/layer2_check_formulation_v03.py (its p is v0.4's r~).  Recipe III is not carried.
"""

import hashlib
import io
import os
import sys
from contextlib import redirect_stdout
from fractions import Fraction as Fr

import _common as C                                       # sets the import paths
import numpy as np

import config as CFG
import grid6d as G6
import indexmaps as IM
import targets as TG

import layer2_check_formulation_v03 as REF

RECIPES = TG.RECIPES                                      # I, II, IV, V
GRID = os.environ.get('AE8900_U4_GRID', 'G20')
N_RANDOM = 200000
N_NODES = 20000


def ref_values(rho, lA1, lA2, lB1, lB2, W11, W12, W21, W22):
    """functions() of the reference on one sample (any numeric type)."""
    r, p = REF.functions({1: lA1, 2: lA2}, {1: lB1, 2: lB2}, {1: W11, 2: W12}, {1: W21, 2: W22})
    return r[rho], p[rho]


def sign(x):
    return np.sign(np.asarray(x, dtype=np.float64))


def random_inputs(rng, n):
    X = rng.uniform(-2, 2, size=(n, 8))
    pick = rng.random(n) < 0.3
    vals = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])
    X[pick] = vals[rng.integers(0, 5, size=(int(pick.sum()), 8))]
    return X                                              # columns lA1 lA2 lB1 lB2 W11 W12 W21 W22


def vector(rho, X):
    return TG.recipe(rho, *(X[:, j] for j in range(8)))


def scalar(rho, X):
    out = np.array([ref_values(rho, *(float(v) for v in row)) for row in X])
    return out[:, 0], out[:, 1]


def exact_max(a, b):
    """max |a - b| (0 exactly when equal as numbers); inf on NaN."""
    return C.worst(np.abs(np.asarray(a, np.float64) - np.asarray(b, np.float64)))


def first_touch_entries():
    """Every exact-first-touch input of the reference's check 8, as float64 rows (lA1..W22)."""
    rows = []
    pos = [Fr(3, 10), Fr(1), Fr(5, 2)]
    import itertools
    for m in range(1, 5):
        for Z in itertools.combinations(REF.NAMES, m):
            for mags in itertools.product(pos, repeat=4 - m):
                it = iter(mags)
                val = {nm: (Fr(0) if nm in Z else next(it)) for nm in REF.NAMES}
                lA, lB = {1: val['A1'], 2: val['A2']}, {1: val['B1'], 2: val['B2']}
                for rho in REF.TERMINAL:
                    if rho == 'III':
                        continue
                    for V in REF.values_for(REF.FIELD[rho], lA, lB):
                        W1 = V if REF.FIELD[rho] == 'V1' else {1: Fr(1), 2: Fr(1)}
                        W2 = V if REF.FIELD[rho] == 'V2' else {1: Fr(1), 2: Fr(1)}
                        rows.append((rho, [lA[1], lA[2], lB[1], lB[2], W1[1], W1[2], W2[1], W2[2]]))
    return rows


def main():
    rec = C.Recorder('U4', 'Recipe functions and the six sets\' arrays')
    path = os.path.join(C.TESTS, 'layer2_check_formulation_v03.py')
    rec.report('reference file SHA-256', hashlib.sha256(open(path, 'rb').read()).hexdigest())
    buf = io.StringIO()
    with redirect_stdout(buf):
        c7, c8 = REF.check7(), REF.check8()
    rec.report('reference check 7', c7)
    rec.report('reference check 8', c8)

    # U4.1, U4.2: random samples
    rng = np.random.default_rng(20261128)
    X = random_inputs(rng, N_RANDOM)
    X32 = X.astype(np.float32)
    e1, s1, e2 = 0.0, 0, 0.0
    for rho in RECIPES:
        r, rt = vector(rho, X)
        R, RT = scalar(rho, X)
        e1 = C.worst(e1, exact_max(r, R), exact_max(rt, RT))
        s1 += int(np.sum(sign(r) != sign(R)) + np.sum(sign(rt) != sign(RT)))
        r32, rt32 = vector(rho, X32)
        if r32.dtype != np.float32 or rt32.dtype != np.float32:
            e2 = float('inf')
        R32, RT32 = scalar(rho, X32.astype(np.float64))
        e2 = C.worst(e2, exact_max(r32, R32), exact_max(rt32, RT32))
    rec.check('U4.1', 'float64 recipe == functions(), I II IV V, r and r~, %d samples (30%% on a tie grid)'
              % N_RANDOM, e1 if s1 == 0 else float('inf'), 'exact; same sign classes', e1 == 0 and s1 == 0,
              'sign-class differences %d' % s1)
    rec.check('U4.2', 'float32 recipe == functions() of the float32-rounded inputs', e2, 'exact', e2 == 0)
    zeros = int(np.sum(X == 0))
    rec.report('random inputs: exact zeros among the %d values' % X.size, zeros)

    # U4.3: the exact-first-touch entries of check 8
    rows = first_touch_entries()
    e3, cls = 0.0, 0
    for rho in RECIPES:
        sel = [r_ for (q, r_) in rows if q == rho]
        Fx = np.array([[float(v) for v in r_] for r_ in sel])
        r, rt = vector(rho, Fx)
        R, RT = [], []
        for r_ in sel:
            a, b = ref_values(rho, *r_)
            R.append(float(a))
            RT.append(float(b))
        e3 = C.worst(e3, exact_max(r, R), exact_max(rt, RT))
        for k in range(len(sel)):
            cls += REF.sign_class(r[k], rt[k]) != REF.sign_class(R[k], RT[k])
    rec.check('U4.3', 'check-8 first-touch entries (%d): recipe == functions(), and sign_class' % len(rows),
              e3 if cls == 0 else float('inf'), 'exact; same classes', e3 == 0 and cls == 0, 'class differences %d' % cls)

    # U4.4, U4.5: the six sets on the grid
    g = C.make_grid(GRID)
    field = TG.load_field()
    pf, V6 = field
    F = TG._stage1_fields()
    E = TG._ell()
    rec.report('continuation field', '%s at horizon %g' % (pf.tag, CFG.T_C))
    n, gh = g.n_phi, g.n_ghost
    idx = np.stack([rng.integers(gh, g.n_Rt, N_NODES), rng.integers(0, n, N_NODES), rng.integers(0, n, N_NODES),
                    rng.integers(gh, g.n_Rt, N_NODES), rng.integers(0, n, N_NODES), rng.integers(0, n, N_NODES)])
    R1, P1, S1 = g.R64[idx[0]], g.phi64[idx[1]], g.phi64[idx[2]]
    R2, P2, S2 = g.R64[idx[3]], g.phi64[idx[4]], g.phi64[idx[5]]
    lA1, lB1 = E.ell(R1, P1, S1), E.ell(R1, S1, P1)
    lA2, lB2 = E.ell(R2, P2, S2), E.ell(R2, S2, P2)
    y1, y2 = np.stack([R1, P1, S1], 1), np.stack([R2, P2, S2], 1)
    W11, W12 = F.v_ra1(pf, y1, CFG.T_C), F.v_ra1(pf, y2, CFG.T_C)
    W21, W22 = F.v_ra2(pf, y1, CFG.T_C), F.v_ra2(pf, y2, CFG.T_C)
    e4, s4, bit4, tot4 = 0.0, 0, 0, 0
    e5_ok = True
    notes5 = []
    gdiff = [0.0]
    ghost_idx = tuple(np.meshgrid(np.arange(gh), np.arange(n // 2 + 1), np.arange(n), np.arange(g.n_Rt),
                                  np.arange(n), np.arange(n), indexing='ij'))
    for set_name, (rho, kind, role) in CFG.SETS.items():
        V0, OB = TG.set_arrays(set_name, g, 'full', field=field)
        refV, refO = np.empty(N_NODES), np.empty(N_NODES)
        for q in range(N_NODES):
            r, rt = ref_values(rho, lA1[q], lA2[q], lB1[q], lB2[q], W11[q], W12[q], W21[q], W22[q])
            if kind == 'reach':
                refV[q], refO[q] = max(r, -rt), -rt
            else:
                refV[q], refO[q] = max(rt, -r), -r
        refV32, refO32 = refV.astype(np.float32), refO.astype(np.float32)
        gotV, gotO = V0[tuple(idx)], OB[tuple(idx)]
        e4 = C.worst(e4, np.abs(gotV.astype(np.float64) - refV32), np.abs(gotO.astype(np.float64) - refO32))
        s4 += int(np.sum(sign(gotV) != sign(refV32)) + np.sum(sign(gotO) != sign(refO32)))
        bit4 += int(np.sum(gotV.view(np.uint32) == refV32.view(np.uint32)) +
                    np.sum(gotO.view(np.uint32) == refO32.view(np.uint32)))
        tot4 += 2 * N_NODES
        # U4.5 on this set
        H0, HO = TG.set_arrays(set_name, g, 'half', field=field)
        for name, A, lay in (('V0 full', V0, 'full'), ('obstacle full', OB, 'full'),
                             ('V0 half', H0, 'half'), ('obstacle half', HO, 'half')):
            if np.isnan(A).any():
                e5_ok = False
                notes5.append('%s %s has NaN' % (set_name, name))
            B = A.copy()
            TG.refresh(B, lay)
            if not np.array_equal(A.view(np.uint32), B.view(np.uint32)):
                e5_ok = False
                notes5.append('%s %s changes on a second refresh' % (set_name, name))
        # half == full's stored half wherever the pair-1 row is real; on the pair-1 ghost rows the half
        # layout holds the value of its source node read through the Rf map (Amendment P2-1)
        for name, A, B in (('V0', V0, H0), ('obstacle', OB, HO)):
            Ah = A[:, :n // 2 + 1]
            if not np.array_equal(Ah[gh:].view(np.uint32), B[gh:].view(np.uint32)):
                e5_ok = False
                notes5.append('%s %s: half != full stored half on real pair-1 rows' % (set_name, name))
            src = IM.half_index(IM.M1(ghost_idx, n, gh), n)
            if not np.array_equal(B[ghost_idx].view(np.uint32), A[src].view(np.uint32)):
                e5_ok = False
                notes5.append('%s %s: half ghost != full at the half source' % (set_name, name))
            gdiff[0] = max(gdiff[0], C.max_abs_diff(Ah[:gh], B[:gh]))
        rec.report('%s: V(x,0) min %.4f max %.4f; obstacle min %.4f max %.4f'
                   % (set_name, V0.min(), V0.max(), OB.min(), OB.max()), '')
        del V0, OB, H0, HO
    rec.check('U4.4', 'six sets on %s, full layout: V(x,0) and obstacle at %d random real nodes vs functions() of '
              'independently evaluated inputs (float32)' % (GRID, N_NODES), e4 if s4 == 0 else float('inf'),
              '1e-6 absolute; same sign classes', e4 <= 1e-6 and s4 == 0, 'sign-class differences %d' % s4)
    rec.report('U4.4 bitwise-equal values', '%d of %d' % (bit4, tot4))
    rec.check('U4.5', 'both layouts, every set: no NaN, ghost refresh idempotent, half == full stored half on real '
              'pair-1 rows, half pair-1 ghost rows == full at their half-map source',
              'bitwise' if e5_ok else '; '.join(notes5[:6]), 'bitwise', e5_ok)
    rec.report('U4.5 max |half - full stored half| on pair-1 ghost rows (the data\'s Rf asymmetry; not scored)',
               gdiff[0])

    # U4.6: the set table
    table = {'a': ('I', 'reach'), 'ac': ('I', 'avoid'), 'ab': ('II', 'reach'), 'abc': ('II', 'avoid'),
             'abce': ('IV', 'avoid'), 'abcde': ('V', 'avoid')}
    ok6 = set(CFG.SETS) == set(table) and all(
        CFG.SETS[s][:2] == table[s] and CFG.SETS[s][2] == (CFG.ROLE_TEAM if table[s][1] == 'reach' else CFG.ROLE_BANDIT)
        for s in table)
    rec.check('U4.6', 'config.SETS recipe, type and role per the section 4 table', 'exact' if ok6 else str(CFG.SETS),
              'exact', ok6)
    return rec.finish()


if __name__ == '__main__':
    sys.exit(main())
