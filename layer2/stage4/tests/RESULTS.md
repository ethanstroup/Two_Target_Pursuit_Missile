# Layer 2 Stage 4: results of tests U1, U2, U3, U5

Written by `run_tests.py` from the records in `results/`. Criteria, fixed before the first run:
`CRITERIA.md`.

Environment: Python 3.13.18, numpy 2.5.3, numba 0.68.1, jax 0.11.2, hj_reachability 0.7.0; Linux-6.18.44-fc-v726-x86_64-with-glibc2.39.

| Test | Result | Finished | Wall |
|---|---|---|---|
| U1 Index maps and ghost refresh | **PASS** | 2026-11-19 21:01:53 | 26 s |
| U2 WENO5 against hj_reachability WENO5, float32 | **PASS** | 2026-11-19 21:01:59 | 5 s |
| U3 Hamiltonian and Lax-Friedrichs rate | **FAIL** | 2026-11-19 21:02:04 | 4 s |
| U5 Time step and WENO5 convergence | **PASS** | 2026-11-19 21:02:16 | 12 s |

## U1. Index maps and ghost refresh: PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| U1.1 | pole map M_i is an involution on rows 0-5 (tiny, G20, G30) | exact | exact | pass |
| U1.2 | pole.fill ghost values equal the M source, real rows untouched (G20, G30) | 4152 ghost nodes, bitwise equal | bitwise | pass |
| U1.3 | R_{2-m} = -R_{3+m} (float32), real rows at (m+1/2) dR, last at 12 | exact | exact | pass |
| U1.4 | Rf, P, Q involutions; Klein group table | 4046656 tuples, exact | exact | pass |
| U1.5 | M_i o Rf = Rf o M_i; P M_1 P = M_2; M_1 M_2 = M_2 M_1 | exact | exact | pass |
| U1.6 | half-domain map and the section 5 reach rule (host and device) | exact | exact | pass |
| U1.7 | quarter packing is a bijection, N <= 54 | exact | exact | pass |
| U1.8 | full refresh: numpy = Numba, real untouched, every ghost node = its source, = pole.fill per pair | np=numba True, real True, sources True, pole.fill True | bitwise | pass |
| U1.9 | half refresh (Numba and numpy) = full refresh restricted, Rf-symmetric input | input symmetric True; bitwise equal | bitwise | pass |

Reported, not scored:

- U1.6 n_phi=6, m=3 (= n/2, fixed plane): to_half returns the un-negated node: True

## U2. WENO5 against hj_reachability WENO5, float32: PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| U2.1 | derived constants == hj_reachability _diff_coefficients, _substencil_coefficients, chol(quad form), WENO_EPS | exact | exact (float64) | pass |
| U2.2 | constants == ENO3 coefficients, ideal weights (0.1,0.6,0.3), Jiang-Shu forms (L L^T) | 4.996e-16 | 1e-12 | pass |
| U2.3 | array-relative error, worst of 4740 arrays (1540 lines of ell_1), left and right | 4.341e-07 (worst: G50 periodic scale1e2 n=50) | 1e-6 each array | pass |

Reported, not scored:

- bitwise identical outputs: 135798 of 309696 (43.8488%)

## U3. Hamiltonian and Lax-Friedrichs rate: FAIL

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| U3.1 | bang-bang: 5-level control grid == {-1,1}^3 brute force, both roles | 2.037e-16 | 1e-12 | pass |
| U3.2 | kernel H float64 vs brute force, both roles | 3.210e-16 | 1e-12 | pass |
| U3.3 | kernel H float32 vs float64 brute force, both roles | 3.030e-05 | 1e-5 | **FAIL** |
| U3.4 | kernel H float32 vs hj_reachability hamiltonian (float32), both roles | 7.434e-06 | 1e-5 | pass |
| U3.5 | kernel alpha float32 vs hj_reachability partial_max_magnitudes | 6.543e-07 | 1e-6 | pass |
| U3.6 | kernel min(0, H_hat) float32 vs float64 formula, both roles | 1.027e-06 | 1e-5 | pass |
| U3.7 | kernel min(0, H_hat) vs hj_reachability euler_step composition, both roles | 6.927e-07 | 1e-5 | pass |
| U3.8 | negative control: reversed dissipation sign vs hj_reachability must FAIL 1e-5 (min over roles) | 1.000e+00 | > 1e-5 | pass |

Reported, not scored:

- team reaches U3.3 diagnostics: samples above 1e-5: 1 of 100000; worst sample 86733, p = [-0.     -0.     -0.     -3.1214 -0.     -0.    ], C = (-5.8657e-01, -1.0031e-03)
- team reaches U3.3 arithmetic only: float32 kernel vs float64 H of the float32-rounded C, LR, err/scale: 2.331e-07
- team reaches U3.3 against the input-rounding scale (|cos|+|cos| and (|sin|+|sin|)/|R|+1 per row): 2.335e-07
- team reaches: samples with zero scale (all gradient components 0): 169
- team reaches: max |H| over samples, max |rate|: [1973.3174618908024, 3080.529114036554]
- bandit reaches U3.3 diagnostics: samples above 1e-5: 1 of 100000; worst sample 86733, p = [-0.     -0.     -0.     -3.1214 -0.     -0.    ], C = (-5.8657e-01, -1.0031e-03)
- bandit reaches U3.3 arithmetic only: float32 kernel vs float64 H of the float32-rounded C, LR, err/scale: 2.389e-07
- bandit reaches U3.3 against the input-rounding scale (|cos|+|cos| and (|sin|+|sin|)/|R|+1 per row): 2.312e-07
- bandit reaches: samples with zero scale (all gradient components 0): 169
- bandit reaches: max |H| over samples, max |rate|: [1895.2111376684961, 3028.96047993583]
- Isaacs: |min-max - max-min| / scale, both roles: 0.000e+00
- samples per role: 100000

## U5. Time step and WENO5 convergence: PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| U5.1 | grid6d dt vs 0.75 / max over every 6D node (float64 brute force), G20 and G30 | 9.668e-08 | 1e-6 | pass |
| U5.2 | grid6d 6D dt vs hj_reachability euler_step on the 3D pole grid at CFL 0.375, G20 and G30 | 6.812e-08 | 1e-6 | pass |
| U5.3 | order, exp(R/2), extrapolated axis, interior, 101->201 and 201->401, left and right | 4.841e+00 | >= 4.5 | pass |
| U5.4 | order, sin(phi+0.3) + cos(2 phi)/2, periodic, 100->200 and 200->400, left and right | 4.706e+00 | >= 2.8 | pass |
| U5.5 | 6D flat-array gather == 1D line routine, every axis (G20 random nodes; all nodes of (9, 6, 8, 7, 10, 4)) | 1691520 comparisons, bitwise equal | bitwise | pass |

Reported, not scored:

- G20 dt: kernel 0.00683625694, brute force 0.00683625741, hj 3D at CFL 0.375 0.00683625648 (float32)
- G30 dt: kernel 0.00351672457, brute force 0.00351672423, hj 3D at CFL 0.375 0.00351672457 (float32)
- G20 dt 0.006836; substeps per 0.25: 37; to tau = 6: 888 (doc section 2: small); ceil(6/dt) = 878
- G30 dt 0.003517; substeps per 0.25: 72; to tau = 6: 1728 (doc section 2: 1787); ceil(6/dt) = 1707
- G42 dt 0.001934; substeps per 0.25: 130; to tau = 6: 3120 (doc section 2: 3210); ceil(6/dt) = 3102
- G50 dt 0.001321; substeps per 0.25: 190; to tau = 6: 4560 (doc section 2: 4676); ceil(6/dt) = 4542
- U5.3 orders left  (21->31 ... 201->401): [3.76, 4.22, 4.432, 4.658, 4.841, 4.923]
- U5.3 orders right (21->31 ... 201->401): [3.887, 4.336, 4.529, 4.725, 4.875, 4.941]
- U5.3 errors left/right at n_R 401: [1.6864618146428256e-08, 1.7070163949028938e-08]
- U5.3 orders of the max error including the end nodes: [0.923, 0.945, 0.957, 0.972, 0.986, 0.993]
- U5.4 orders left  (22->30 ... 200->400): [4.557, 4.898, 4.995, 5.013, 5.005, 4.706]
- U5.4 orders right (22->30 ... 200->400): [4.69, 4.913, 5.007, 5.02, 5.007, 4.717]
- G20 float32 build: max error exp(R/2) interior 1.699e-02, periodic 9.067e-03
- G30 float32 build: max error exp(R/2) interior 3.683e-03, periodic 2.117e-03
- G42 float32 build: max error exp(R/2) interior 1.111e-03, periodic 4.053e-04
- G50 float32 build: max error exp(R/2) interior 4.277e-04, periodic 1.693e-04
