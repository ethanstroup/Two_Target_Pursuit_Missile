"""
thales_check.py -- Layer 2, Stage 3: check C-T, the script behind criteria section 3.

    1  Thales identity    |B - M|^2 - |A_1 - A_2|^2 / 4 = p_1 . p_2, p_i = A_i - B   (sympy, exact)
       chart form         p_1 . p_2 = R_1 R_2 cos(psi_1 - psi_2), p_i = R_i (cos psi_i, -sin psi_i)
                          (Formulation section 2's chart; sympy, exact)
    2  formation flight   theta_1 = theta_2 = 0 and sigma_1 = sigma_2 = sigma_B: the body-frame field
                          is a rotation, so |p_i|^2, p_1 . p_2 and theta_i are constant (sympy, exact);
                          the pair dynamics (sim_m5.rk4) to t = 10 under a varying sigma_B keep R_1,
                          R_2 and Delta within 1e-10
    3  simple motion      on the Thales circle, max over v_1, v_2 of min over v_B of d/dt(r - |B - M|)
                          against |cos(t/2)| + |sin(t/2)| - 1, brute force on a 0.25 deg grid, 1e-4

Bars (criteria section 6, C-T): identities exact; formation drift <= 1e-10; closed form <= 1e-4.
No jax.  Usage: python thales_check.py   Output: stage3_out/thales_check.{log,json}
"""

import json
import os
import sys

import numpy as np
import sympy as sp

import _paths  # noqa: F401
import fields as F
import run_stage1 as R1

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stage3_out')


def thales_identity():
    """Residuals of the two identities (0 when exact)."""
    b1, b2, a1, a2, c1, c2 = sp.symbols('b1 b2 a1 a2 c1 c2', real=True)
    B, A1, A2 = sp.Matrix([b1, b2]), sp.Matrix([a1, a2]), sp.Matrix([c1, c2])
    M = (A1 + A2) / 2
    lhs = (B - M).dot(B - M) - (A1 - A2).dot(A1 - A2) / 4
    plain = sp.simplify(lhs - (A1 - B).dot(A2 - B))
    R1_, R2_, q1, q2 = sp.symbols('R1 R2 psi1 psi2', real=True)
    p1 = sp.Matrix([R1_ * sp.cos(q1), -R1_ * sp.sin(q1)])
    p2 = sp.Matrix([R2_ * sp.cos(q2), -R2_ * sp.sin(q2)])
    chart = sp.simplify(p1.dot(p2) - R1_ * R2_ * sp.cos(q1 - q2))
    return dict(plain=str(plain), chart=str(chart), passed=bool(plain == 0 and chart == 0))


def formation_symbolic():
    """Body-frame field with theta_i = 0 and sigma_i = sigma_B: invariants' time derivatives."""
    x1, e1, x2, e2, sB = sp.symbols('xi1 eta1 xi2 eta2 sigma_B', real=True)
    th = 0
    f = {x1: sp.cos(th) - 1 + sB * e1, e1: sp.sin(th) - sB * x1,
         x2: sp.cos(th) - 1 + sB * e2, e2: sp.sin(th) - sB * x2}
    rate = lambda g: sp.simplify(sum(sp.diff(g, v) * f[v] for v in f))
    out = {'d|p1|^2': rate(x1 ** 2 + e1 ** 2), 'd|p2|^2': rate(x2 ** 2 + e2 ** 2),
           'd(p1.p2)': rate(x1 * x2 + e1 * e2), 'd(p1 x p2)': rate(x1 * e2 - e1 * x2),
           'dtheta_i': sp.simplify(sB - sB)}
    return dict({k: str(v) for k, v in out.items()}, passed=bool(all(v == 0 for v in out.values())))


def formation_numeric(rng, n=50, T=10.0, h=2.5e-3):
    """Pair dynamics in formation: start with phi_i = psi_i + pi, fly sigma_i = sigma_B(t)."""
    worst = 0.0
    for _ in range(n):
        R = rng.uniform(1.0, 12.0, 2)
        psi = rng.uniform(-np.pi, np.pi, 2)
        y = [np.array([[R[i], F.SIM.wrap(psi[i] + np.pi), psi[i]]]) for i in (0, 1)]
        D0 = F.SIM.wrap(y[0][0, 2] - y[1][0, 2])
        w, c = rng.uniform(0.2, 2.0), rng.uniform(-np.pi, np.pi)
        for k in range(int(round(T / h))):
            sB = np.array([np.sin(w * k * h + c)])
            y = [F.SIM.rk4(y[i], sB, sB, h) for i in (0, 1)]
        D1 = F.SIM.wrap(y[0][0, 2] - y[1][0, 2])
        worst = max(worst, abs(y[0][0, 0] - R[0]), abs(y[1][0, 0] - R[1]), abs(F.SIM.wrap(D1 - D0)))
    return dict(runs=n, T=T, worst_drift=float(worst), passed=bool(worst <= 1e-10))


def simple_motion(rng, n=400, step_deg=0.25):
    """Brute-force max-min rate on the Thales circle against the closed form."""
    ang = np.radians(np.arange(-180.0, 180.0, step_deg))
    V = np.stack([np.cos(ang), np.sin(ang)], 1)
    worst = 0.0
    for _ in range(n):
        A1, A2 = rng.normal(size=(2, 2)) * 4
        r = np.linalg.norm(A1 - A2) / 2
        tB = rng.uniform(-np.pi, np.pi)
        e = np.array([np.cos(tB), np.sin(tB)])
        u = (A1 - A2) / (2 * r)
        val = (V @ (0.5 * (u + e))).max() + (V @ (0.5 * (e - u))).max() + (-(V @ e)).min()
        th = np.arccos(np.clip(u @ e, -1, 1))
        closed = abs(np.cos(th / 2)) + abs(np.sin(th / 2)) - 1
        worst = max(worst, abs(val - closed))
    return dict(geometries=n, grid_deg=step_deg, worst=float(worst), passed=bool(worst <= 1e-4))


def main():
    os.makedirs(OUT, exist_ok=True)
    log = R1.Tee(os.path.join(OUT, 'thales_check.log'))
    rng = np.random.default_rng(1130)
    rec = dict(thales=thales_identity(), formation_symbolic=formation_symbolic(),
               formation_numeric=formation_numeric(rng), simple_motion=simple_motion(rng))
    for k, v in rec.items():
        log('   %-19s %s  %s' % (k, {a: b for a, b in v.items() if a != 'passed'}, 'PASS' if v['passed'] else 'FAIL'))
    rec['passed'] = all(v['passed'] for v in rec.values())
    log('C-T: %s' % ('PASS' if rec['passed'] else 'FAIL'))
    json.dump(rec, open(os.path.join(OUT, 'thales_check.json'), 'w'), indent=1, default=float)
    return 0 if rec['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
