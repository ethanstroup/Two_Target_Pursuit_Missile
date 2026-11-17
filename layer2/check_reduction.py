"""Layer 2 state-reduction checks (2v1, D&S sign convention).

Backs the claims in Overview/Layer2/Layer2_StateReduction_2026-11-05.md:
  1. Rf, P and Q = Rf o P are symmetries of the six-state dynamics; the
     target-set range bounds are even in the aspect angle.
  2. The LOS separation Delta = psi1 - psi2 is free of sigma_B.
  3. The control Lie algebra has full rank 6 (no control-independent
     invariant, so no further exact continuous reduction).
  4. The Q-fixed set is invariant under mirror team play with a straight
     bandit, and on it any Q-invariant V has V_psi1 + V_psi2 = 0.
  5. |a + b| = |a| + |b| exactly when ab >= 0 (one-nose vs two-nose term).

Run: python layer2/check_reduction.py   (about 1 min)
"""
import numpy as np
import sympy as sp

R1, P1, S1, R2, P2, S2 = sp.symbols('R1 phi1 psi1 R2 phi2 psi2', real=True)
U1, U2, UB = sp.symbols('sigma1 sigma2 sigmaB', real=True)
X = sp.Matrix([R1, P1, S1, R2, P2, S2])
RNG = np.random.default_rng(0)


def pair_rates(R, phi, psi, sigma, sigma_b):
    los = (sp.sin(phi) + sp.sin(psi)) / R
    return [-(sp.cos(phi) + sp.cos(psi)), los + sigma, los + sigma_b]


def dynamics(x, s1, s2, sb):
    sub = dict(zip(X, x))
    sub.update({U1: s1, U2: s2, UB: sb})
    rates = pair_rates(R1, P1, S1, U1, UB) + pair_rates(R2, P2, S2, U2, UB)
    return sp.Matrix(rates).subs(sub, simultaneous=True)


def symmetry_maps():
    rf = sp.diag(1, -1, -1, 1, -1, -1)
    perm = sp.zeros(6)
    for i, j in [(0, 3), (1, 4), (2, 5), (3, 0), (4, 1), (5, 2)]:
        perm[i, j] = 1
    return {'Rf': (rf, -U1, -U2, -UB),
            'P': (perm, U2, U1, UB),
            'Q': (rf * perm, -U2, -U1, -UB)}


def check_symmetries(F):
    for name, (A, s1, s2, sb) in symmetry_maps().items():
        res = sp.simplify(dynamics(list(A * X), s1, s2, sb) - A * F)
        print(f'[1] {name} equivariant: {res == sp.zeros(6, 1)}')
    x = sp.symbols('x', real=True)
    rmin = sp.Rational(55, 100) + sp.Rational(30, 100) * sp.cos(x)
    rmax = 3 + sp.pi - sp.Abs(x + sp.sin(x))
    even = [sp.simplify(g.subs(x, -x) - g) == 0 for g in (rmin, rmax)]
    print(f'[1] Rmin, Rmax even in aspect: {even}')


def check_separation(F):
    d_delta = sp.simplify(F[2] - F[5])
    print(f'[2] dDelta/dt = {d_delta}; contains sigmaB: {d_delta.has(UB)}')


def random_state():
    return [RNG.uniform(0.3, 12), *RNG.uniform(-np.pi, np.pi, 2),
            RNG.uniform(0.3, 12), *RNG.uniform(-np.pi, np.pi, 2)]


def lie_bracket(a, b):
    return b.jacobian(X) * a - a.jacobian(X) * b


def check_lie_rank(F, n=2000):
    f0 = F.subs({U1: 0, U2: 0, UB: 0})
    g = [sp.Matrix([0, 1, 0, 0, 0, 0]), sp.Matrix([0, 0, 0, 0, 1, 0]),
         sp.Matrix([0, 0, 1, 0, 0, 1])]
    span = sp.Matrix.hstack(*(g + [lie_bracket(f0, gi) for gi in g]))
    fn = sp.lambdify(list(X), span, 'numpy')
    ranks = [np.linalg.matrix_rank(np.array(fn(*random_state()), float), tol=1e-9)
             for _ in range(n)]
    print(f'[3] rank of {{g, [f0,g]}} over {n} states: min {min(ranks)}, max {max(ranks)}')


def check_fixed_set_invariance(F):
    fix = {R2: R1, P2: -P1, S2: -S1}
    Ff = F.subs(fix).subs({U2: -U1, UB: 0})
    res = sp.simplify(sp.Matrix([Ff[3] - Ff[0], Ff[4] + Ff[1], Ff[5] + Ff[2]]))
    leave = sp.simplify((F.subs(fix).subs({U2: -U1}))[2] + (F.subs(fix).subs({U2: -U1}))[5])
    print(f'[4] Q-fixed set invariant (sigma2=-sigma1, sigmaB=0): {res == sp.zeros(3, 1)};'
          f' d(psi1+psi2)/dt otherwise = {leave}')


def q_invariant_test_function():
    w = np.random.default_rng(1).normal(size=(6, 6))
    c = np.random.default_rng(2).normal(size=6)
    q = np.array(symmetry_maps()['Q'][0], float)

    def base(v):
        y = np.array([v[0] / 10, v[3] / 10, np.sin(v[1]), np.sin(v[2]),
                      np.sin(v[4]), np.sin(v[5])])
        return c @ y + 0.3 * y @ w @ y

    return lambda v: base(v) + base(q @ v)


def central_gradient(fn, v, h=1e-6):
    e = np.eye(len(v))
    return np.array([(fn(v + h * e[k]) - fn(v - h * e[k])) / (2 * h) for k in range(len(v))])


def check_fixed_set_gradient(n=200):
    V = q_invariant_test_function()
    worst, mags = 0.0, []
    for _ in range(n):
        r, ph, ps = RNG.uniform(0.5, 10), *RNG.uniform(-np.pi, np.pi, 2)
        gv = central_gradient(V, np.array([r, ph, ps, r, -ph, -ps]))
        worst = max(worst, abs(gv[2] + gv[5]), abs(gv[1] + gv[4]), abs(gv[0] - gv[3]))
        mags.append(abs(gv[2]))
    print(f'[4] fixed set: max |V_psi1+V_psi2|, |V_phi1+V_phi2|, |V_R1-V_R2| = {worst:.1e}'
          f' (median |V_psi1| = {np.median(mags):.2f}, so not vacuous)')


def check_bandit_term(n=100000):
    a, b = RNG.normal(size=(2, n))
    same = np.isclose(np.abs(a + b), np.abs(a) + np.abs(b))
    print(f'[5] |a+b| = |a|+|b| exactly when ab >= 0: {np.array_equal(same, a * b >= 0)}')


def main():
    F = dynamics(list(X), U1, U2, UB)
    check_symmetries(F)
    check_separation(F)
    check_lie_rank(F)
    check_fixed_set_invariance(F)
    check_fixed_set_gradient()
    check_bandit_term()


if __name__ == '__main__':
    main()
