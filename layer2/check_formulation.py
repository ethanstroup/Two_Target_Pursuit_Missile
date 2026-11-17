"""Layer 2 formulation checks (2v1, D&S sign convention).

Backs the claims in Overview/Layer2/Layer2_Formulation_2026-11-10.md:
  1. The team-dominance order on the six outcomes (n, b) has exactly five
     linear extensions; their proper prefixes are eight distinct up-sets.
  2. Every linear extension is realized by a utility u(n) + k [B dead] with
     u increasing; only two of them restrict to the 1v1 ordering
     (win alone > draw > mutual kill > die alone) once one attacker is lost,
     and those are exactly the (u, k) with k < u(1) - u(0).
  3. The five terminal recipes r_I..r_V, written as min/max of the four
     6D target functions and the 1v1 continuation values, are <= 0 exactly
     on the first-entry states whose outcome lies in the up-set (all 15
     shot patterns x 4 continuation outcomes, random magnitudes).
  4. The discriminator g_U = min(-e, r_U) is > 0 exactly on unfavorable
     first entries.
  5. As R2 -> infinity each of the eight guarantee sets reduces to a named
     Layer 1 set (W1, K1, Surv1 = complement of K1 o S, complement of W2, all).
  6. Isaacs' condition: min over team of max over bandit of the control
     terms equals max-min (the Hamiltonian is separable).

Run: python layer2/check_formulation.py   (a few seconds)
"""
import itertools

import numpy as np

RNG = np.random.default_rng(0)

# outcome = (n surviving attackers, bandit alive 0/1)
OUT = {'a': (2, 0), 'b': (1, 0), 'c': (2, 1), 'd': (0, 0), 'e': (1, 1), 'f': (0, 1)}
NAME = {v: k for k, v in OUT.items()}
ONE_V_ONE = ['win', 'draw', 'mutual', 'die']          # 1v1 order, best first
AFTER_LOSS = {'win': (1, 0), 'mutual': (0, 0), 'draw': (1, 1), 'die': (0, 1)}


# ---------------------------------------------------------------- 1. order
def dominates(x, y):
    """Team weakly prefers x to y on every axis: more attackers, bandit dead."""
    return x[0] >= y[0] and x[1] <= y[1]


def linear_extensions():
    keys = list(OUT)
    exts = []
    for perm in itertools.permutations(keys):
        ok = all(not (dominates(OUT[perm[j]], OUT[perm[i]]) and OUT[perm[i]] != OUT[perm[j]])
                 for i in range(6) for j in range(i + 1, 6))
        if ok:
            exts.append(''.join(perm))
    return exts


def prefixes(exts):
    return sorted({frozenset(e[:m]) for e in exts for m in range(1, 6)},
                  key=lambda s: (len(s), sorted(s)))


def check_order():
    exts = linear_extensions()
    pre = prefixes(exts)
    print(f'[1] linear extensions ({len(exts)}): {exts}')
    print(f'[1] distinct proper prefixes ({len(pre)}): '
          f'{[("".join(sorted(p))) for p in pre]}')
    return exts, pre


# ------------------------------------------------------- 2. utility models
def order_from_utility(u, k):
    score = {key: u[n] + k * (1 - b) for key, (n, b) in OUT.items()}
    return ''.join(sorted(OUT, key=lambda key: -score[key]))


def restricts_to_1v1(ext):
    tail = [NAME[AFTER_LOSS[o]] for o in ONE_V_ONE]
    return [c for c in ext if c in tail] == tail


def check_utilities(exts, n=200000):
    seen = {}
    for _ in range(n):
        inc = np.sort(RNG.uniform(0, 3, 3))
        u, k = {0: inc[0], 1: inc[1], 2: inc[2]}, RNG.uniform(0, 4)
        ext = order_from_utility(u, k)
        cond = bool(k < u[1] - u[0])
        seen.setdefault(ext, set()).add((restricts_to_1v1(ext), cond))
    print(f'[2] extensions realized by u(n) + k[B dead]: {sorted(seen) == sorted(exts)}')
    for ext in exts:
        print(f'[2]   {ext}: restricts to 1v1 order = {restricts_to_1v1(ext)}; '
              f'(restricts, k < u1-u0) pairs seen = {sorted(seen[ext])}')


# --------------------------------------------- 3-4. terminal recipes on 6D
def semantics(pattern, cont):
    """Outcome at first entry. pattern = (A1, A2, B1, B2) shot flags."""
    a1, a2, b1, b2 = pattern
    if a1 or a2:
        return (2 - b1 - b2, 0)
    if b1 and b2:
        return (0, 1)
    j = 1 if b1 else 0
    return AFTER_LOSS[cont[j]]


def signed(flag):
    """A target-function value: <= 0 inside the set."""
    return -RNG.uniform(0.05, 2) if flag else RNG.uniform(0.05, 2)


def sign_for(cont, which):
    """Sign of the 1v1 continuation value at a live post-state."""
    neg = {'VRA': cont == 'win', 'VK': cont in ('win', 'mutual'),
           'VK_S': cont in ('mutual', 'die'), 'VRA_S': cont == 'die'}[which]
    return -RNG.uniform(0.05, 2) if neg else RNG.uniform(0.05, 2)


def continuation_values(l1, l2, cont):
    """V^{RA_1}, V^{K_1} at y and at S(y). l1 = l1(y), l2 = l2(y) = l1(Sy)'s mirror.

    Off the live set the obstacle and initial bounds force each sign:
      V^{RA_1}(y) in [-l2, max(l1, -l2)],  V^{K_1}(y) in [min(-l2, l1), l1].
    """
    if l1 > 0 and l2 > 0:
        return {w: sign_for(cont, w) for w in ('VRA', 'VK', 'VK_S', 'VRA_S')}
    v = {}
    v['VRA'] = abs(l2) if l2 <= 0 else -abs(l1)          # l2>0 implies l1<=0 here
    v['VK'] = -abs(l1) if l1 <= 0 else abs(l2)
    v['VK_S'] = -abs(l2) if l2 <= 0 else abs(l1)          # S swaps l1 and l2
    v['VRA_S'] = abs(l1) if l1 <= 0 else -abs(l2)
    return v


def recipes(lA, lB, cv):
    """cv[j] = continuation values of pair j's 1v1 state."""
    k = min(lA)
    no_double = max(k, -max(lB))
    single = lambda key, f: min(max(lB[i], f(cv[1 - i][key])) for i in range(2))
    return {'I': max(k, -lB[0], -lB[1]),
            'II': min(no_double, single('VRA', lambda v: v)),
            'III': min(k, single('VK', lambda v: v)),
            'IV': min(no_double, single('VK_S', lambda v: -v)),
            'V': min(k, single('VRA_S', lambda v: -v))}


RECIPE_OF = {'a': 'I', 'ac': 'I', 'ab': 'II', 'abc': 'II', 'abd': 'III',
             'abcd': 'III', 'abce': 'IV', 'abcde': 'V'}


def check_recipes(pre, draws=40, swap=None):
    """swap=(recipe, other) replaces one recipe by another: a negative control."""
    bad, bad_g, n = 0, 0, 0
    for pattern in itertools.product([0, 1], repeat=4):
        if not any(pattern):
            continue
        for cont in itertools.product(ONE_V_ONE, repeat=2):
            for _ in range(draws):
                lA = [signed(pattern[0]), signed(pattern[1])]
                lB = [signed(pattern[2]), signed(pattern[3])]
                cv = [continuation_values(lA[j], lB[j], cont[j]) for j in range(2)]
                r = recipes(lA, lB, cv)
                if swap:
                    r[swap[0]] = r[swap[1]]
                e = min(lA + lB)
                out = NAME[semantics(pattern, cont)]
                for U in pre:
                    key = ''.join(sorted(U))
                    ru = r[RECIPE_OF[key]]
                    bad += (ru <= 0) != (out in U)
                    bad_g += (min(-e, ru) > 0) != (out not in U)
                n += 1
    if swap:
        print(f'[3] negative control, recipe {swap[0]} replaced by {swap[1]}: {bad} mismatches')
        return
    print(f'[3] recipe sign == semantics over {n} entries x {len(pre)} up-sets: '
          f'{bad} mismatches')
    print(f'[4] g_U = min(-e, r_U) > 0 exactly on unfavorable entries: {bad_g} mismatches')


# -------------------------------------------------- 5. R2 -> infinity limit
LAYER1_NAME = {frozenset(): 'empty', frozenset({'win'}): 'W1',
               frozenset({'win', 'mutual'}): 'K1',
               frozenset({'win', 'draw'}): 'Surv1 = (K1 o S)^c',
               frozenset({'win', 'mutual', 'draw'}): '(W1 o S)^c = W2^c',
               frozenset(ONE_V_ONE): 'all of Omega'}


def check_far_limit(pre):
    # A2 inert: never shoots, never shot; after A1's loss the 1v1 vs A2 is a draw.
    to_team = {'win': (2, 0), 'mutual': (1, 0), 'die': (1, 1), 'draw': (2, 1)}
    for U in pre:
        induced = frozenset(o for o, t in to_team.items() if NAME[t] in U)
        print(f'[5] {"".join(sorted(U)):6s} -> {LAYER1_NAME[induced]}')


# ------------------------------------------------------------- 6. Isaacs
def check_isaacs(n=20000):
    worst = 0.0
    corners = (-1.0, 1.0)
    for _ in range(n):
        p1, p2, pb1, pb2 = RNG.normal(size=4)
        term = lambda s1, s2, sb: p1 * s1 + p2 * s2 + (pb1 + pb2) * sb
        minmax = min(max(term(s1, s2, sb) for sb in corners)
                     for s1 in corners for s2 in corners)
        maxmin = max(min(term(s1, s2, sb) for s1 in corners for s2 in corners)
                     for sb in corners)
        closed = -abs(p1) - abs(p2) + abs(pb1 + pb2)
        worst = max(worst, abs(minmax - maxmin), abs(minmax - closed))
    print(f'[6] |minmax - maxmin|, |minmax - closed form| over {n} costates: {worst:.1e}')


def main():
    exts, pre = check_order()
    check_utilities(exts)
    check_recipes(pre)
    check_recipes(pre, draws=5, swap=('II', 'III'))
    check_recipes(pre, draws=5, swap=('IV', 'V'))
    check_far_limit(pre)
    check_isaacs()


if __name__ == '__main__':
    main()
