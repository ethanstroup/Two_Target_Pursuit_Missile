# Layer 2 Stage 4: test results

Written by `run_tests.py` from the records in `results/`. Criteria: `CRITERIA.md` (Part 3, G2,
was written after its run; see the note there). Dispositions of failing checks (U3.3, K2.1) are in the decisions doc,
`Overview/Layer2/Layer2_Stage4_Decisions_2026-11-19.md` §8.

Environments:

- U1, U2, U3, U4, U5, C1, K1, K2, K3: Python 3.13.18, numpy 2.5.3, numba 0.68.1, jax 0.11.2, hj_reachability 0.7.0; Linux-6.18.44-fc-v880-x86_64-with-glibc2.39.
- G1, G2, K5, K5G42, E123, PRED, A1, A2, A3, A4, A6, A7: Python 3.11.18, numpy 2.4.6, numba 0.68.1, jax 0.10.2, hj_reachability 0.7.0; Linux-5.14.0-687.64.1.el9_8.x86_64-x86_64-with-glibc2.34.
- P1: Python 3.13.18, numpy 2.5.3, numba 0.68.1, jax 0.11.2, hj_reachability 0.7.0; Linux-6.18.44-fc-v1045-x86_64-with-glibc2.39.
- U6, L1, U7, U8: Python 3.13.18, numpy 2.5.3, numba 0.68.1, jax 0.11.2, hj_reachability 0.7.0; Linux-6.18.44-fc-v1252-x86_64-with-glibc2.39.
- G8, C8, O8 (PACE job 16732961, `sims_score.sbatch`; a second scoring, job 16732988, gave the same records): Python 3.11.18, numpy 2.4.6, numba 0.68.1, jax 0.10.2, hj_reachability 0.7.0; Linux-5.14.0-687.64.1.el9_8.x86_64-x86_64-with-glibc2.34.
- K4 (PACE job 16822599, `k4.sbatch`, 24 cores; the first submission, job 16732983, hit its 12 h limit during the second set and left no record): Python 3.11.18, numpy 2.4.6, numba 0.68.1, jax 0.10.2, hj_reachability 0.7.0; Linux-5.14.0-687.64.1.el9_8.x86_64-x86_64-with-glibc2.34.

Each record below also carries its own versions in `results/<test>.json`.

U6 and L1 were rerun on 2026-12-04 (night) after the snapshot reads were made sequential (`snapread.py`); every check value is the same as in their first runs (records of the reruns in `results/workspace_2026-12-04_reads/`, of the first runs in `results/workspace_2026-12-04/`).

E123 and PRED ran on PACE (job 16670663, `accept.sbatch L1 E123 PRED`, 2026-12-04, before the change to sequential reads, which leaves every result bitwise the same); records in `results/tests_accept_16670663/`. L1 ran there too, in jobs 16669991 and 16670663, with every check value equal to the workspace run's. E123 passes; PRED fails on M1 and E4b, neither of them inconclusive. Readings of the two fails: decisions doc §8.

A1, A2, A3, A4, A6 and A7 ran on PACE with sequential reads, each in its own job (16698897 to 16698902, 2026-12-05), after `certify.sbatch G42` and the $\tau$-convergence runs; records in `results/tests_accept_<job>/`. The first submissions (16683651 to 16683655) left empty logs for A1 to A4, and A7 stopped there on a missing $\tau=9$ snapshot while the $\tau$-convergence runs were still going; they hold no record. All six pass (A3 and A6 report or classify only).

| Test | Result | Finished | Wall |
|---|---|---|---|
| U1 Index maps and ghost refresh | **PASS** | 2026-11-28 12:26:24 | 30 s |
| U2 WENO5 against hj_reachability WENO5, float32 | **PASS** | 2026-11-28 12:26:33 | 7 s |
| U3 Hamiltonian and Lax-Friedrichs rate | **FAIL** | 2026-11-28 12:26:38 | 4 s |
| U4 Recipe functions and the six sets' arrays | **PASS** | 2026-11-28 12:41:02 | 61 s |
| U5 Time step and WENO5 convergence | **PASS** | 2026-11-28 12:27:00 | 21 s |
| C1 CUDA variant in the Numba CUDA simulator | **PASS** | 2026-11-28 12:50:50 | 586 s |
| K1 Pair 1 only against hj_reachability 3D (G20, tau = 1) | **PASS** | 2026-11-28 13:37:22 | 2792 s |
| K2 Half domain against full domain (G20, set abce, tau = 0.5) | **FAIL** | 2026-11-28 19:15:49 | 2566 s |
| K3 P and Rf symmetry of the six values (G20, tau = 0.5) | **PASS** | 2026-11-28 21:14:40 | 7130 s |
| G1 CUDA variant on a GPU against the CPU build (G20) | **PASS** | 2026-11-30 13:35:50 | 477 s |
| G2 float64 build on a GPU (G20) | **PASS** | 2026-11-30 21:11:51 | 918 s |
| P1 run_set.py end to end (7x10 CPU, 3x8 in the CUDA simulator) | **PASS** | 2026-11-30 22:26:21 | 1039 s |
| U6 certify6d.py: classes, weights, counts (7x10, float64) | **PASS** | 2026-12-04 21:40:02 | 69 s |
| L1 lookup6d.py: multilinear 6D lookup (7x10, float64) | **PASS** | 2026-12-04 21:40:04 | 1 s |
| K5 Stability of the six production solves (G30, float64, half domain, tau = 6) | **PASS** | 2026-12-01 21:32:31 | 4 s |
| K5G42 Stability of the six production solves (G42, float64, half domain, tau = 6) | **PASS** | 2026-12-04 10:47:08 | 11 s |
| E123 Stage 2's enrichment test on G42 (tau = 6) | **PASS** | 2026-12-04 20:34:04 | 90 s |
| PRED Stage 4 predictions M1, M2, S1, E4a, E4b (G42, tau = 6) | **FAIL** | 2026-12-04 20:39:54 | 347 s |
| A1 R2 -> infinity regression at tau = 2 (G42) | **PASS** | 2026-12-05 21:27:01 | 272 s |
| A2 Nesting of the carried sets (G42, tau = 2, 4, 5, 6) | **PASS** | 2026-12-05 21:55:51 | 2000 s |
| A3 P symmetry on random real nodes (G42, tau = 6), report-only | **PASS** | 2026-12-05 21:24:59 | 151 s |
| A4 Stage 1's pairwise bounds as inclusions (G42, tau = 2, 4, 5, 6) | **PASS** | 2026-12-05 21:37:39 | 910 s |
| A6 Zero band on two grids, thin or fat (G42 against G30), classification | **PASS** | 2026-12-05 23:30:08 | 0 s |
| A7 Convergence in horizon, {a,b} and {a,c} (G42, tau = 6, 9, 12) | **PASS** | 2026-12-05 21:30:24 | 474 s |
| U7 postproc6d.py: partitions, sections, P diagnostic (7x10, float64) | **PASS** | 2026-12-06 16:11:16 | 6 s |
| U8 sim6d.py: lookup, laws, rollout, stack (9x14, float64) | **PASS** | 2026-12-06 17:04:35 | 59 s |
| G8 guarantee: certified IN starts, 6D team law against 6D and Stage 1 bandit laws (G42, tau 6, delta one cell) | **PASS** | 2026-12-06 21:39:15 | 0 s |
| C8 converse: certified OUT starts, 6D bandit law against 6D and Stage 1 team laws (G42, tau 6, delta one cell) | **FAIL** | 2026-12-06 21:39:17 | 0 s |
| O8 outcome classifier on every G8 and C8 run (G42, tau 6, delta one cell) | **PASS** | 2026-12-06 21:39:20 | 0 s |
| K4 custom kernel against hj_reachability 6D (G20, float64, tau = 2, sets a abce) | **PASS** | 2026-12-09 00:52:03 | 37752 s |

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

## U4. Recipe functions and the six sets' arrays: PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| U4.1 | float64 recipe == functions(), I II IV V, r and r~, 200000 samples (30% on a tie grid) | 0.000e+00 (sign-class differences 0) | exact; same sign classes | pass |
| U4.2 | float32 recipe == functions() of the float32-rounded inputs | 0.000e+00 | exact | pass |
| U4.3 | check-8 first-touch entries (7072): recipe == functions(), and sign_class | 0.000e+00 (class differences 0) | exact; same classes | pass |
| U4.4 | six sets on G20, full layout: V(x,0) and obstacle at 20000 random real nodes vs functions() of independently evaluated inputs (float32) | 0.000e+00 (sign-class differences 0) | 1e-6 absolute; same sign classes | pass |
| U4.5 | both layouts, every set: no NaN, ghost refresh idempotent, half == full stored half on real pair-1 rows, half pair-1 ghost rows == full at their half-map source | bitwise | bitwise | pass |
| U4.6 | config.SETS recipe, type and role per the section 4 table | exact | exact | pass |

Reported, not scored:

- reference file SHA-256: 9a2728af2fcd1608cd8099d219eb121af8ef205cd716763459a3b364bbb25482
- reference check 7: {'cases': 12725, 'r_lt_e': 0, 'live_violations': 0}
- reference check 8: {'entries': 9371, 'g_nonzero': 0, 'psi_pos_not_fav': 0, 'r_pos_not_unf': 0, 'fav_with_r_pos': 0, 'unclassified': 1433, 'unclassified_unexplained': 0, 'single_zero_pair_mismatch': 0, 'fav': 6737, 'unf': 1986, 'und': 648}
- random inputs: exact zeros among the 1600000 values: 96644
- continuation field: 101x102_T10_pole at horizon 6
- a: V(x,0) min -0.7854 max 9.0000; obstacle min -9.0000 max 0.7854
- ac: V(x,0) min -0.7854 max 9.0000; obstacle min -9.0000 max 0.7854
- ab: V(x,0) min -0.7854 max 9.0000; obstacle min -9.0000 max 0.7854
- abc: V(x,0) min -0.7854 max 9.0000; obstacle min -9.0000 max 0.7854
- abce: V(x,0) min -0.7854 max 9.0000; obstacle min -9.0000 max 0.7854
- abcde: V(x,0) min -0.7854 max 9.0000; obstacle min -9.0000 max 0.7854
- U4.4 bitwise-equal values: 240000 of 240000
- U4.5 max |half - full stored half| on pair-1 ghost rows (the data's Rf asymmetry; not scored): 0.000e+00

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

## C1. CUDA variant in the Numba CUDA simulator: PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| C1.1 | one RK3 step, CUDABackend (simulator) == CPUBackend, full layout, grid (3, 6), both roles | bitwise (role 0: 0 differing nodes (159 s); role 1: 0 differing nodes (91 s)) | bitwise | pass |
| C1.2 | one RK3 step, half layout, grid (3, 8), bandit role | bitwise (0 differing nodes (289 s)) | bitwise | pass |
| C1.3 | CUDA ghost refresh kernels == ghosts.refresh_full / refresh_half | bitwise (full (3, 6) True; half (3, 8) True; full (3, 8) True) | bitwise | pass |
| C1.4 | CUDABackend.stats() == host (nanmin, nanmax, NaN count), 3 NaNs planted | (-4.013730525970459, 4.423092365264893, 3) | exact (-4.013730525970459, 4.423092365264893, 3) | pass |

Reported, not scored:

- simulator: NUMBA_ENABLE_CUDASIM=1, cuda.is_available() True
- numba-cuda: 0.30.4

## K1. Pair 1 only against hj_reachability 3D (G20, tau = 1): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| K1.1 | 6D value independent of pair 2 (every node vs pair-2 indices (3, 0, 0)), every interval end | 0.000e+00 | exact (0) | pass |
| K1.2 | max |V6D - V3D| over real pair-1 rows, every interval end | 1.240e-05 | 1e-4 absolute | pass |
| K1.3 | certified class at delta = 0.585, every real pair-1 node and interval end | 0 (opposite strict signs 0) | 0 differences | pass |
| K1.4 | no NaN; ghost rows = mirror (second refresh changes nothing); io6d snapshot reads back | NaN 0, ghosts True, snapshot True | bitwise | pass |

Reported, not scored:

- 6D pair-1 slice of V(x,0) equals the 3D initial value (ghost rows by the pole rule): True
- tau = 0.25: max |V6D - V3D| = 2.861e-06 (relative to max |V| 3.179e-07); nodes above 1e-6: 286; certified-class differences 0
- tau = 0.50: max |V6D - V3D| = 1.240e-05 (relative to max |V| 1.378e-06); nodes above 1e-6: 1022; certified-class differences 0
- tau = 0.75: max |V6D - V3D| = 1.240e-05 (relative to max |V| 1.378e-06); nodes above 1e-6: 977; certified-class differences 0
- tau = 1.00: max |V6D - V3D| = 1.240e-05 (relative to max |V| 1.378e-06); nodes above 1e-6: 1018; certified-class differences 0
- substeps per interval: [37, 37, 37, 37]
- kernel dt 0.00683625694; hj euler_step dt on the reference grid at CFL 0.375 0.00683625694 (float32); relative difference: 0.000e+00
- seconds per 6D substep, last interval (the first includes compilation): 1.760e+01
- wall: 6D march 2782 s, 3D reference 3 s

## K2. Half domain against full domain (G20, set abce, tau = 0.5): FAIL

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| K2.1 | max |V_half - V_full| over every stored node, every interval end | 1.180e-05 | 1e-5 absolute | **FAIL** |
| K2.2 | certified class at delta = 0.585, stored nodes with real rows, tau = 0.50 | 0 | 0 differences | pass |
| K2.3 | no NaN in either solve at any interval end | 0 | exact (0) | pass |

Reported, not scored:

- tau = 0.25: max |V_half - V_full| = 2.861e-06; nodes above 1e-6: 438; full solve Rf asymmetry 3.576e-06
- tau = 0.50: max |V_half - V_full| = 1.180e-05; nodes above 1e-6: 7968; full solve Rf asymmetry 1.168e-05
- seconds per substep, last interval (the first includes compilation): full 15.13, half 17.40

## K3. P and Rf symmetry of the six values (G20, tau = 0.5): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| K3.1 | max |V(x) - V(Px)| at tau = 0.5, each set (worst of 6) | 1.121e-05 (a 6.2e-06, ac 4.2e-06, ab 8.3e-06, abc 4.3e-06, abce 1.1e-05, abcde 1.1e-05) | 1e-4 absolute | pass |
| K3.2 | max |V(x) - V(Rf x)| at tau = 0.5, each set (worst of 6) | 1.520e-05 (a 4.9e-06, ac 5.7e-06, ab 7.4e-06, abc 5.4e-06, abce 1.2e-05, abcde 1.5e-05) | 1e-4 absolute | pass |
| K3.3 | no NaN in any solve, any interval end | 0 | exact (0) | pass |

Reported, not scored:

- a inputs: V(x,0) P 0.000e+00 Rf 0.000e+00; obstacle P 0.000e+00 Rf 0.000e+00
- a (I, reach, role 0): tau 0.25 P 2.861e-06 Rf 2.861e-06; tau 0.50 P 6.199e-06 Rf 4.888e-06; Q asymmetry 7.391e-06; min V -0.9101, max V 9.0000; certified shares (V<-d, tie, V>d) [0.0165, 0.3266, 0.6569]; 74 substeps, 1395 s
- ac inputs: V(x,0) P 0.000e+00 Rf 0.000e+00; obstacle P 0.000e+00 Rf 0.000e+00
- ac (I, avoid, role 1): tau 0.25 P 2.503e-06 Rf 2.861e-06; tau 0.50 P 4.172e-06 Rf 5.722e-06; Q asymmetry 4.292e-06; min V -0.8928, max V 9.0000; certified shares (V<-d, tie, V>d) [0.0261, 0.3267, 0.6472]; 74 substeps, 1150 s
- ab inputs: V(x,0) P 0.000e+00 Rf 0.000e+00; obstacle P 0.000e+00 Rf 0.000e+00
- ab (II, reach, role 0): tau 0.25 P 3.815e-06 Rf 3.815e-06; tau 0.50 P 8.345e-06 Rf 7.391e-06; Q asymmetry 1.013e-05; min V -0.9121, max V 9.0000; certified shares (V<-d, tie, V>d) [0.0204, 0.3339, 0.6457]; 74 substeps, 1144 s
- abc inputs: V(x,0) P 0.000e+00 Rf 0.000e+00; obstacle P 0.000e+00 Rf 0.000e+00
- abc (II, avoid, role 1): tau 0.25 P 2.384e-06 Rf 2.861e-06; tau 0.50 P 4.292e-06 Rf 5.364e-06; Q asymmetry 5.007e-06; min V -0.8903, max V 9.0000; certified shares (V<-d, tie, V>d) [0.0149, 0.3237, 0.6614]; 74 substeps, 1145 s
- abce inputs: V(x,0) P 0.000e+00 Rf 0.000e+00; obstacle P 0.000e+00 Rf 0.000e+00
- abce (IV, avoid, role 1): tau 0.25 P 2.265e-06 Rf 3.576e-06; tau 0.50 P 1.121e-05 Rf 1.168e-05; Q asymmetry 1.192e-05; min V -0.8008, max V 9.0000; certified shares (V<-d, tie, V>d) [0.0002, 0.0519, 0.9479]; 74 substeps, 1137 s
- abcde inputs: V(x,0) P 0.000e+00 Rf 0.000e+00; obstacle P 0.000e+00 Rf 0.000e+00
- abcde (V, avoid, role 1): tau 0.25 P 2.265e-06 Rf 3.576e-06; tau 0.50 P 1.121e-05 Rf 1.520e-05; Q asymmetry 1.502e-05; min V -0.8008, max V 9.0000; certified shares (V<-d, tie, V>d) [0.0002, 0.0506, 0.9492]; 74 substeps, 1120 s

## G1. CUDA variant on a GPU against the CPU build (G20): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| G1.1 | one RK3 step of set abce on G20, GPU vs CPU, full and half layouts | 9.537e-07 (full: 9.537e-07, GPU 0.068 s per substep; half: 9.537e-07, GPU 0.041 s per substep) | 1e-5 absolute | pass |
| G1.2 | CUDA ghost refresh kernels == ghosts.py, G20, both layouts | bitwise (full True; half True) | bitwise | pass |
| G1.3 | K1's 6D march to tau = 0.5, GPU vs CPU: max |diff|; certified-class differences | 1.240e-05 (class differences 0) | 1e-4 absolute; 0 class differences | pass |

Reported, not scored:

- device: NVIDIA H100 80GB HBM3, compute capability ComputeCapability(major=9, minor=0)
- G1.3 wall: CPU 309 s, GPU 5 s (both include compilation)
- G1.3 GPU seconds per substep, last interval: 2.676e-04

## G2. float64 build on a GPU (G20): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| G2.1 | one RK3 step of set abce, float64, GPU vs CPU, full and half layouts | 1.776e-15 (full: 1.776e-15, 0.111 s per substep; half: 1.776e-15, 0.074 s per substep) | 1e-12 absolute | pass |
| G2.2 | CUDA ghost refresh kernels == ghosts.py, float64, both layouts | bitwise (full True; half True) | bitwise | pass |
| G2.3 | K1's 6D march to tau = 0.5, float64, GPU vs CPU: max |diff|; certified-class differences | 7.772e-15 (class differences 0; wall CPU 299 s, GPU 7 s) | 1e-10 absolute; 0 class differences | pass |
| G2.4 | K2 on the GPU, float64, set abce to tau = 2: max |V_half - V_full|, every stored node and interval end; certified-class differences at the end | 1.204e-12 (class differences 0) | 1e-10 absolute; 0 class differences | pass |
| G2.5 | K3 on the GPU, float64, six sets to tau = 2: P and Rf asymmetry, worst set and interval end | 9.139e-13 (P 9.139e-13, Rf 6.176e-13; a P 1.7e-13 Rf 3.1e-13, ac P 2.9e-13 Rf 4.2e-13, ab P 2.8e-13 Rf 2.0e-13, abc P 9.1e-13 Rf 5.1e-13, abce P 1.9e-13 Rf 5.7e-13, abcde P 2.1e-13 Rf 6.2e-13) | 1e-10 absolute | pass |
| G2.6 | no NaN in any solve at any interval end | 0 | exact (0) | pass |

Reported, not scored:

- device: NVIDIA H200, compute capability ComputeCapability(major=9, minor=0)
- G2.4 full solve: 296 substeps, 37 s, 0.111 s per substep (last interval)
- G2.4 half solve: 296 substeps, 24 s, 0.073 s per substep (last interval)
- G2.4 tau = 0.25: max |V_half - V_full| = 1.132e-14
- G2.4 tau = 0.50: max |V_half - V_full| = 4.374e-14
- G2.4 tau = 0.75: max |V_half - V_full| = 1.185e-13
- G2.4 tau = 1.00: max |V_half - V_full| = 7.239e-14
- G2.4 tau = 1.25: max |V_half - V_full| = 2.434e-13
- G2.4 tau = 1.50: max |V_half - V_full| = 4.329e-13
- G2.4 tau = 1.75: max |V_half - V_full| = 4.359e-13
- G2.4 tau = 2.00: max |V_half - V_full| = 1.204e-12
- G2.5 a (I, reach): tau 0.25 P 7.105e-15 Rf 7.105e-15; tau 0.50 P 1.088e-14 Rf 2.065e-14; tau 0.75 P 1.865e-14 Rf 4.907e-14; tau 1.00 P 4.041e-14 Rf 1.446e-13; tau 1.25 P 8.860e-14 Rf 3.060e-13; tau 1.50 P 1.190e-13 Rf 1.601e-13; tau 1.75 P 1.368e-13 Rf 2.069e-13; tau 2.00 P 1.710e-13 Rf 2.207e-13; 296 substeps, 57 s
- G2.5 ac (I, avoid): tau 0.25 P 4.885e-15 Rf 7.994e-15; tau 0.50 P 8.882e-15 Rf 2.043e-14; tau 0.75 P 1.266e-14 Rf 2.598e-14; tau 1.00 P 2.065e-14 Rf 5.329e-14; tau 1.25 P 3.003e-14 Rf 8.571e-14; tau 1.50 P 7.772e-14 Rf 1.213e-13; tau 1.75 P 1.362e-13 Rf 2.331e-13; tau 2.00 P 2.920e-13 Rf 4.249e-13; 296 substeps, 58 s
- G2.5 ab (II, reach): tau 0.25 P 5.329e-15 Rf 1.066e-14; tau 0.50 P 1.021e-14 Rf 2.376e-14; tau 0.75 P 2.198e-14 Rf 1.044e-13; tau 1.00 P 3.375e-14 Rf 8.527e-14; tau 1.25 P 5.485e-14 Rf 7.994e-14; tau 1.50 P 1.019e-13 Rf 1.283e-13; tau 1.75 P 2.116e-13 Rf 1.956e-13; tau 2.00 P 2.756e-13 Rf 1.950e-13; 296 substeps, 57 s
- G2.5 abc (II, avoid): tau 0.25 P 4.441e-15 Rf 9.104e-15; tau 0.50 P 8.438e-15 Rf 1.199e-14; tau 0.75 P 1.243e-14 Rf 1.976e-14; tau 1.00 P 3.153e-14 Rf 4.735e-14; tau 1.25 P 4.752e-14 Rf 8.371e-14; tau 1.50 P 1.033e-13 Rf 1.299e-13; tau 1.75 P 3.486e-13 Rf 2.542e-13; tau 2.00 P 9.139e-13 Rf 5.056e-13; 296 substeps, 57 s
- G2.5 abce (IV, avoid): tau 0.25 P 4.219e-15 Rf 1.132e-14; tau 0.50 P 2.087e-14 Rf 4.308e-14; tau 0.75 P 1.579e-13 Rf 1.243e-13; tau 1.00 P 9.548e-14 Rf 7.905e-14; tau 1.25 P 6.639e-14 Rf 1.616e-13; tau 1.50 P 1.597e-13 Rf 2.796e-13; tau 1.75 P 1.894e-13 Rf 3.193e-13; tau 2.00 P 1.769e-13 Rf 5.669e-13; 296 substeps, 55 s
- G2.5 abcde (V, avoid): tau 0.25 P 4.885e-15 Rf 1.066e-14; tau 0.50 P 1.044e-14 Rf 3.486e-14; tau 0.75 P 2.753e-14 Rf 8.482e-14; tau 1.00 P 4.730e-14 Rf 1.135e-13; tau 1.25 P 5.551e-14 Rf 1.732e-13; tau 1.50 P 2.084e-13 Rf 2.831e-13; tau 1.75 P 1.283e-13 Rf 3.590e-13; tau 2.00 P 1.814e-13 Rf 6.176e-13; 296 substeps, 59 s

## P1. run_set.py end to end (7x10 CPU, 3x8 in the CUDA simulator): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| P1.1 | fresh run: exit 0, snapshots at 0.5 and 1 only, no checkpoint, sidecars, run record | ok (exit 0; snapshots ['V_abce_7x10_half_tau0.50.npy', 'V_abce_7x10_half_tau1.00.npy']; checkpoints 0; tau 0.5 steps 14 (expected 14); tau 1 steps 28 (expected 28)) | exact | pass |
| P1.2 | snapshots at 0.5 and 1 == the direct march | bitwise (tau 0.5: True (max |diff| 0.000e+00); tau 1: True (max |diff| 0.000e+00)) | bitwise | pass |
| P1.7 | monitor (max increase, counts > 0, > 1e-11, NaN) == numpy recomputation, 4 interval ends | equal (tau 0.25: record (1.1102230246251565e-16, 916, 0, 0), numpy (1.1102230246251565e-16, 916, 0, 0); tau 0.5: record (0.0, 0, 0, 0), numpy (0.0, 0, 0, 0); tau 0.75: record (2.7755575615628914e-17, 36, 0, 0), numpy (2.7755575615628914e-17, 36, 0, 0); tau 1: record (2.7755575615628914e-17, 12, 0, 0), numpy (2.7755575615628914e-17, 12, 0, 0)) | exact | pass |
| P1.5 | rerun in the finished folder: exit 0, no file added, removed or changed | unchanged (exit 0; ['already complete to tau = 1: /tmp/p1_0gi8y324/p11/run_abce_7x10_half.json (nothing done)']) | exact | pass |
| P1.4 | restart auto from the tau = 0.5 snapshot: picks it; tau = 1 == P1.1, same steps | bitwise (exit 0; picked True; steps 28 (expected 28)) | bitwise | pass |
| P1.3 | restart from a checkpoint inside (0.25, 0.5): tau = 1 == P1.1, same steps | bitwise (first run exit 0; 6 checkpoints strictly inside (0.25, 0.5); resumed at step 11; exit 0; steps 28 (expected 28)) | bitwise | pass |
| P1.6 | NaN planted after substep 5: returns 2, a why=nan checkpoint, no snapshot, segment exit nan; a second run refuses (exit 2) and changes nothing | ok (return 2; nan checkpoints ['ckpt_abce_7x10_half_s0000007.json']; snapshots []; segment exit nan; second run exit 2, folder unchanged True) | exact | pass |
| P1.8 | GPU path in the CUDA simulator (3x8, tau 0.25) == the same run on the CPU | bitwise (exit gpu 0, cpu 0; device cuda, steps 4 / 4, max |diff| 0.000e+00; wall gpu 576 s, cpu 63 s) | bitwise | pass |

Reported, not scored:

- P1.1 run_set wall: 68 s
- P1.7 largest increase over an interval (7x10, float64): 1.110e-16

## U6. certify6d.py: classes, weights, counts (7x10, float64): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| U6.1 | classify == np.where chain, both types, every c, edges at 0 and +-delta (+-1 ulp) | equal (8000056 values) | exact | pass |
| U6.2 | half phi_1 weights sum to n_phi; real-node totals in both layouts, regions all and R10 | ok (weights [1, 2, 2, 2, 2, 1] (sum 10); totals full (490000, 250000), half (490000, 250000); expected (490000, 250000) with n10 = 5) | exact | pass |
| U6.3 | weighted IN/TIE/OUT counts == brute force over every full-grid real node (half via half_index, and full), both types, every c, both regions | equal (32 comparisons) | exact | pass |
| U6.4 | shares(path) of a run_set snapshot == count_classes on the array; sidecar identity carried | equal (run_set exit 0; counts equal True; identity True; at c = 1: IN 0.7054, TIE 0.2946, OUT 0.0000) | exact | pass |

## L1. lookup6d.py: multilinear 6D lookup (7x10, float64): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| L1.1 | lookup at node coordinates == stored value, both layouts (1e4 nodes each) | 1.078e-15 (full 1.08e-15; half 8.98e-16) | 1e-12 of max|V| | pass |
| L1.2 | full layout against scipy RegularGridInterpolator (periodic padding), 1e5 states incl. wrap cells | 8.982e-16 (max|V| 4.944) | 1e-12 of max|V| | pass |
| L1.3 | Rf-symmetric array: half-layout lookup == full-layout lookup, 1e5 states | 0.000e+00 | 1e-12 of max|V| | pass |
| L1.4 | NaN for some R_i < 0 or R_i > 12, finite otherwise | ok (NaN 500 of 500 refused, finite 500 of 500 others) | exact | pass |

## K5. Stability of the six production solves (G30, float64, half domain, tau = 6): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| K5.1 | six runs complete to tau = 6 (float64, half, monitor on), 24 interval ends, no NaN | ok (a: ok (complete True, 24 interval ends, NaN 0 / 0); ac: ok (complete True, 24 interval ends, NaN 0 / 0); ab: ok (complete True, 24 interval ends, NaN 0 / 0); abc: ok (complete True, 24 interval ends, NaN 0 / 0); abce: ok (complete True, 24 interval ends, NaN 0 / 0); abcde: ok (complete True, 24 interval ends, NaN 0 / 0)) | exact | pass |
| K5.2 | V nonincreasing: max over sets and interval ends of max (V(tau_k) - V(tau_k-1)) | 1.110e-16 (a 1.11e-16; ac 1.11e-16; ab 1.11e-16; abc 1.11e-16; abce 1.11e-16; abcde 1.11e-16) | 1e-11 absolute | pass |
| K5.3 | snapshots at tau = 2, 4, 5, 6 with correct sidecars, six sets | ok (all 24 present) | exact | pass |

Reported, not scored:

- a: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 4359078 of 499392000
- a: min V / max V at tau 2, 4, 5, 6: -0.8747 / +9.0000, -0.8747 / +9.0000, -0.8747 / +9.0000, -0.8747 / +9.0000
- a: 1 segment(s); GPU NVIDIA H200; median 0.488 s per substep; wall 1313 s
- ac: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 3037714 of 499392000
- ac: min V / max V at tau 2, 4, 5, 6: -0.8746 / +9.0000, -0.8746 / +9.0000, -0.8746 / +9.0000, -0.8746 / +9.0000
- ac: 1 segment(s); GPU NVIDIA H200; median 0.781 s per substep; wall 2033 s
- ab: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 4421371 of 499392000
- ab: min V / max V at tau 2, 4, 5, 6: -0.8693 / +9.0000, -0.8693 / +9.0000, -0.8693 / +9.0000, -0.8693 / +9.0000
- ab: 1 segment(s); GPU NVIDIA H200; median 0.486 s per substep; wall 933 s
- abc: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 2951617 of 499392000
- abc: min V / max V at tau 2, 4, 5, 6: -0.8654 / +9.0000, -0.8654 / +9.0000, -0.8654 / +9.0000, -0.8654 / +9.0000
- abc: 1 segment(s); GPU NVIDIA H200; median 0.490 s per substep; wall 1167 s
- abce: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 372056 of 499392000
- abce: min V / max V at tau 2, 4, 5, 6: -0.8009 / +9.0000, -0.8009 / +9.0000, -0.8009 / +9.0000, -0.8009 / +9.0000
- abce: 1 segment(s); GPU NVIDIA H200; median 0.496 s per substep; wall 1041 s
- abcde: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 316428 of 499392000
- abcde: min V / max V at tau 2, 4, 5, 6: -0.8009 / +9.0000, -0.8009 / +9.0000, -0.8009 / +9.0000, -0.8009 / +9.0000
- abcde: 1 segment(s); GPU NVIDIA H200; median 0.496 s per substep; wall 1124 s

## K5G42. Stability of the six production solves (G42, float64, half domain, tau = 6): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| K5.1 | six runs complete to tau = 6 (float64, half, monitor on), 24 interval ends, no NaN | ok (a: ok (complete True, 24 interval ends, NaN 0 / 0); ac: ok (complete True, 24 interval ends, NaN 0 / 0); ab: ok (complete True, 24 interval ends, NaN 0 / 0); abc: ok (complete True, 24 interval ends, NaN 0 / 0); abce: ok (complete True, 24 interval ends, NaN 0 / 0); abcde: ok (complete True, 24 interval ends, NaN 0 / 0)) | exact | pass |
| K5.2 | V nonincreasing: max over sets and interval ends of max (V(tau_k) - V(tau_k-1)) | 1.110e-16 (a 1.11e-16; ac 1.11e-16; ab 1.11e-16; abc 1.11e-16; abce 1.11e-16; abcde 1.11e-16) | 1e-11 absolute | pass |
| K5.3 | snapshots at tau = 2, 4, 5, 6 with correct sidecars, six sets | ok (all 24 present) | exact | pass |

Reported, not scored:

- a: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 31641031 of 3155556096
- a: min V / max V at tau 2, 4, 5, 6: -0.8468 / +9.0000, -0.8468 / +9.0000, -0.8468 / +9.0000, -0.8468 / +9.0000
- a: 1 segment(s); GPU NVIDIA H200; median 3.024 s per substep; wall 9906 s
- ac: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 19939257 of 3155556096
- ac: min V / max V at tau 2, 4, 5, 6: -0.8442 / +9.0000, -0.8442 / +9.0000, -0.8442 / +9.0000, -0.8442 / +9.0000
- ac: 1 segment(s); GPU NVIDIA H200; median 3.043 s per substep; wall 25363 s
- ab: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 32186523 of 3155556096
- ab: min V / max V at tau 2, 4, 5, 6: -0.8459 / +9.0000, -0.8459 / +9.0000, -0.8459 / +9.0000, -0.8459 / +9.0000
- ab: 1 segment(s); GPU NVIDIA H200; median 3.019 s per substep; wall 10735 s
- abc: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 29643953 of 3155556096
- abc: min V / max V at tau 2, 4, 5, 6: -0.8431 / +9.0000, -0.8431 / +9.0000, -0.8431 / +9.0000, -0.8431 / +9.0000
- abc: 1 segment(s); GPU NVIDIA H200; median 3.047 s per substep; wall 10658 s
- abce: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 2270422 of 3155556096
- abce: min V / max V at tau 2, 4, 5, 6: -0.8012 / +9.0000, -0.8012 / +9.0000, -0.8012 / +9.0000, -0.8012 / +9.0000
- abce: 1 segment(s); GPU NVIDIA H200; median 3.122 s per substep; wall 10289 s
- abcde: largest increase 1.110e-16; most nodes with an increase > 0 in one interval: 2576331 of 3155556096
- abcde: min V / max V at tau 2, 4, 5, 6: -0.8012 / +9.0000, -0.8012 / +9.0000, -0.8012 / +9.0000, -0.8012 / +9.0000
- abcde: 1 segment(s); GPU NVIDIA H200; median 3.123 s per substep; wall 10264 s

## E123. Stage 2's enrichment test on G42 (tau = 6): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| E1 | cooperation states (gap states G42 labels IN for {a,b}) | 271 (gap 817848, cooperation 271; P(Sigma_1 | coop) 0.23247232472324722, P(Sigma_1 | gap) 0.0129; bins [0,1) 83/32614, [1,2) 49/32399, [2,4) 67/62543, [4,inf) 72/690292) | >= 100 (else inconclusive) | pass |
| E2 | P(Sigma_1 | coop) / P(Sigma_1 | gap) | 1.805e+01 (0.2325 against 0.0129) | >= 2 | pass |
| E3 | share in [0,1) >= 2 x share in [4,inf), and no rise > 2 combined binomial SE | ok (shares 0.0025, 0.0015, 0.0011, 0.0001; rises in SE -2.92, -1.84, -17.04) | as stated | pass |

Reported, not scored:

- Sigma'_1 (rho* tau > 0.1194): share among cooperation states / among gap states: 0.22140221402214022 / 0.0121
- rho* of cooperation states, 10/50/90 %: [0.0, 0.17653842270374298, 0.4808254837989807]
- c=0.5: P(E_c & rho* > 0 | coop) / P(... | gap): 0.11070110701107011 / 0.0064
- c=2: P(E_c & rho* > 0 | coop) / P(... | gap): 0.35424354243542433 / 0.0256
- G_a^V: states, labeled IN for {a} by G42: 816376, 236
- G30 (report-only): gap 817848, cooperation 65; P(Sigma_1 | coop) 0.4, P(Sigma_1 | gap) 0.0129; bins [0,1) 36/32614, [1,2) 10/32399, [2,4) 14/62543, [4,inf) 5/690292

## PRED. Stage 4 predictions M1, M2, S1, E4a, E4b (G42, tau = 6): FAIL

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| M1 | no valley: share of Q_gap nodes (|U_psi| >= 0.1) with r < -0.25 | 3.031e-01 (n 33802; slice nodes 46896, live 46124, Q_gap 39946) | <= 0.10, n >= 1000 | **FAIL** |
| M2 | the ridge flattens at seeds: median r seeds - non-seeds < -2 bootstrap SE in every qualifying R bin, >= 2 bins | pass ([1,4] seeds 3408 non 254, diff -0.049 se 0.009 ok; [4,7] seeds 8932 non 4974, diff -0.162 se 0.016 ok; [7,10] seeds 7680 non 8274, diff -0.379 se 0.006 ok) | as stated | pass |
| S1 | mirror seeds beat stacked starts: (b - c) / sqrt(b + c) | 1.833e+01 (population 21340, b 336, c 0) | >= 2, b + c >= 20 | pass |
| E4a | Stage 2 sample, B4 TRUE, R1, R2 <= 10: states G42 labels IN for {a} or {a,b} | 0 (population 28720 of 96799 B4 states) | 0 | pass |
| E4b | P(|Delta| > 2 beta | coop^LR) against p + 2 sqrt(p (1 - p) / n) | 5.646e-01 (n 271, p 0.5586, bar 0.6189134041664661) | >= bar, n >= 100 | **FAIL** |

Reported, not scored:

- S1 on non-seeds (rho* = 0): {'n': 17520, 'b': 22, 'c': 0, 'z': 4.69041575982343, 'inconclusive': False, 'passed': True}
- median r along psibar on seeds / non-seeds; Spearman(r, rho*): -0.21885754821633915 / 0.016805870010162916; -0.6608925105065268
- median r along the team normal phi_1 + phi_2: -3.520e-02
- stacked gain: share of x_P outside the 1v1 win set that G42 labels IN for {a,b}: 0.0057653127573800336 of 46138
- E4b against the untrimmed G_ab: {'n': 271, 'p_base': 0.49690651563615734, 'p_coop': 0.5645756457564576, 'bar': 0.5576510269189785, 'inconclusive': False, 'passed': True}
- E4a on R in (10, 12]: {'n': 68079, 'violations': 0}
- tau = 4: M1 fail (share 0.2773402806560483, n 33778); M2 pass; S1 pass (z 16.186414056238643)
- R in (10, 12]: M1 fail (share 0.22950232724668815, n 11172); M2 INCONCLUSIVE

## A1. R2 -> infinity regression at tau = 2 (G42): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| A1 | interior contradictions, 6D class vs 3D class at pi_1, worst set (slab R2 > 10.746, 5 rows) | 0.000e+00 (a: 0 interior / 0 near contradictions, mismatch 759326 (759326 near) of 532075320; ac: 0 interior / 0 near contradictions, mismatch 1464300 (1464300 near) of 532075320; ab: 0 interior / 0 near contradictions, mismatch 763520 (763520 near) of 532075320; abc: 0 interior / 0 near contradictions, mismatch 760312 (760312 near) of 532075320; abce: 0 interior / 0 near contradictions, mismatch 0 (0 near) of 532075320; abcde: 0 interior / 0 near contradictions, mismatch 0 (0 near) of 532075320) | 0 | pass |

Reported, not scored:

- G42 a: mismatch share 1.427e-03 of slab nodes with pi_1 in Omega, 100.0 % of it near the 3D boundary; contradictions near the boundary 0
- G42 ac: mismatch share 2.752e-03 of slab nodes with pi_1 in Omega, 100.0 % of it near the 3D boundary; contradictions near the boundary 0
- G42 ab: mismatch share 1.435e-03 of slab nodes with pi_1 in Omega, 100.0 % of it near the 3D boundary; contradictions near the boundary 0
- G42 abc: mismatch share 1.429e-03 of slab nodes with pi_1 in Omega, 100.0 % of it near the 3D boundary; contradictions near the boundary 0
- G42 abce: mismatch share 0.000e+00 of slab nodes with pi_1 in Omega, 0.0 % of it near the 3D boundary; contradictions near the boundary 0
- G42 abcde: mismatch share 0.000e+00 of slab nodes with pi_1 in Omega, 0.0 % of it near the 3D boundary; contradictions near the boundary 0
- G30 (report-only), slab R2 > 10.985, 3 rows: a: 0 interior / 0 near contradictions, mismatch 209702 (209702 near) of 64508400; ac: 0 interior / 0 near contradictions, mismatch 286200 (286200 near) of 64508400; ab: 0 interior / 0 near contradictions, mismatch 208686 (208686 near) of 64508400; abc: 0 interior / 0 near contradictions, mismatch 210596 (210596 near) of 64508400; abce: 0 interior / 0 near contradictions, mismatch 0 (0 near) of 64508400; abcde: 0 interior / 0 near contradictions, mismatch 0 (0 near) of 64508400

## A2. Nesting of the carried sets (G42, tau = 2, 4, 5, 6): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| A2 | same-type violations (IN smaller set & certified OUT of larger), worst inclusion and tau | 0.000e+00 (tau 2: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0; tau 4: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0; tau 5: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0; tau 6: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0) | 0 | pass |

Reported, not scored:

- G42 tau 2 same type, IN-small & TIE-large (share of real nodes): a<ab 8.751e-06, ac<abc 5.525e-05, abc<abce 1.857e-06, abce<abcde 7.257e-07
- G42 tau 2 cross type (report-only): violations, IN-small & TIE-large: a<ac 0, 5.761e-04, ab<abc 0, 4.412e-05
- G42 tau 2 same type on R10: violations: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0
- G42 tau 4 same type, IN-small & TIE-large (share of real nodes): a<ab 1.024e-05, ac<abc 1.506e-04, abc<abce 1.846e-06, abce<abcde 8.519e-07
- G42 tau 4 cross type (report-only): violations, IN-small & TIE-large: a<ac 0, 6.425e-04, ab<abc 0, 7.136e-05
- G42 tau 4 same type on R10: violations: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0
- G42 tau 5 same type, IN-small & TIE-large (share of real nodes): a<ab 1.056e-05, ac<abc 1.912e-04, abc<abce 1.848e-06, abce<abcde 8.656e-07
- G42 tau 5 cross type (report-only): violations, IN-small & TIE-large: a<ac 0, 6.641e-04, ab<abc 0, 8.645e-05
- G42 tau 5 same type on R10: violations: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0
- G42 tau 6 same type, IN-small & TIE-large (share of real nodes): a<ab 1.064e-05, ac<abc 2.809e-04, abc<abce 1.846e-06, abce<abcde 8.706e-07
- G42 tau 6 cross type (report-only): violations, IN-small & TIE-large: a<ac 0, 6.778e-04, ab<abc 0, 9.602e-05
- G42 tau 6 same type on R10: violations: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0
- G30 tau 2 (report-only): violations same type / cross type: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0, a<ac 0, ab<abc 0
- G30 tau 4 (report-only): violations same type / cross type: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0, a<ac 0, ab<abc 0
- G30 tau 5 (report-only): violations same type / cross type: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0, a<ac 0, ab<abc 0
- G30 tau 6 (report-only): violations same type / cross type: a<ab 0, ac<abc 0, abc<abce 0, abce<abcde 0, a<ac 0, ab<abc 0

## A3. P symmetry on random real nodes (G42, tau = 6), report-only: PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|

Reported, not scored:

- a: max |V(x) - V(Px)| 3.652e-03, mean 4.733e-07 over 1000000 nodes
- ac: max |V(x) - V(Px)| 3.447e-02, mean 3.020e-06 over 1000000 nodes
- ab: max |V(x) - V(Px)| 4.797e-03, mean 6.067e-07 over 1000000 nodes
- abc: max |V(x) - V(Px)| 2.019e-02, mean 1.212e-06 over 1000000 nodes
- abce: max |V(x) - V(Px)| 1.938e-02, mean 5.389e-06 over 1000000 nodes
- abcde: max |V(x) - V(Px)| 2.173e-02, mean 5.411e-06 over 1000000 nodes

## A4. Stage 1's pairwise bounds as inclusions (G42, tau = 2, 4, 5, 6): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| A4 | contradictions as a share of the states Stage 1 certifies, worst set and tau | 0.000e+00 (tau 2 a 0/34739; tau 2 ac 0/866917; tau 2 ab 0/34621; tau 2 abc 0/867328; tau 2 abce 0/993255; tau 2 abcde 0/993255; tau 4 a 0/41391; tau 4 ac 0/860467; tau 4 ab 0/41855; tau 4 abc 0/860978; tau 4 abce 0/993241; tau 4 abcde 0/993241; tau 5 a 0/41834; tau 5 ac 0/860162; tau 5 ab 0/42357; tau 5 abc 0/860685; tau 5 abce 0/993241; tau 5 abcde 0/993241; tau 6 a 0/41834; tau 6 ac 0/860162; tau 6 ab 0/42357; tau 6 abc 0/860685; tau 6 abce 0/993241; tau 6 abcde 0/993241) | 0.001 | pass |

Reported, not scored:

- tau 2 a: Stage 1 IN 0.0191 OUT 0.0156 | 6D IN 0.0191 OUT 0.8434 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 2 ac: Stage 1 IN 0.8513 OUT 0.0156 | 6D IN 0.8499 OUT 0.0188 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 2 ab: Stage 1 IN 0.0207 OUT 0.0139 | 6D IN 0.0211 OUT 0.8414 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 2 abc: Stage 1 IN 0.8534 OUT 0.0139 | 6D IN 0.8553 OUT 0.0167 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 2 abce: Stage 1 IN 0.9933 OUT 0.0000 | 6D IN 0.9941 OUT 0.0001 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 2 abcde: Stage 1 IN 0.9933 OUT 0.0000 | 6D IN 0.9941 OUT 0.0001 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- A9 tau 2 (report-only, needs value equality off the zero level set): B3 fires at 0 states, of which 6D IN for {a,b,c,d,e}: 0
- tau 4 a: Stage 1 IN 0.0246 OUT 0.0168 | 6D IN 0.0252 OUT 0.8214 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 4 ac: Stage 1 IN 0.8437 OUT 0.0168 | 6D IN 0.8424 OUT 0.0226 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 4 ab: Stage 1 IN 0.0268 OUT 0.0151 | 6D IN 0.0275 OUT 0.8198 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 4 abc: Stage 1 IN 0.8459 OUT 0.0151 | 6D IN 0.8480 OUT 0.0204 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 4 abce: Stage 1 IN 0.9932 OUT 0.0000 | 6D IN 0.9940 OUT 0.0001 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 4 abcde: Stage 1 IN 0.9932 OUT 0.0000 | 6D IN 0.9941 OUT 0.0001 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- A9 tau 4 (report-only, needs value equality off the zero level set): B3 fires at 0 states, of which 6D IN for {a,b,c,d,e}: 0
- tau 5 a: Stage 1 IN 0.0251 OUT 0.0168 | 6D IN 0.0260 OUT 0.8131 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 5 ac: Stage 1 IN 0.8434 OUT 0.0168 | 6D IN 0.8420 OUT 0.0229 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 5 ab: Stage 1 IN 0.0273 OUT 0.0151 | 6D IN 0.0283 OUT 0.8116 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 5 abc: Stage 1 IN 0.8456 OUT 0.0151 | 6D IN 0.8476 OUT 0.0206 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 5 abce: Stage 1 IN 0.9932 OUT 0.0000 | 6D IN 0.9940 OUT 0.0001 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 5 abcde: Stage 1 IN 0.9932 OUT 0.0000 | 6D IN 0.9941 OUT 0.0001 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- A9 tau 5 (report-only, needs value equality off the zero level set): B3 fires at 0 states, of which 6D IN for {a,b,c,d,e}: 0
- tau 6 a: Stage 1 IN 0.0251 OUT 0.0168 | 6D IN 0.0264 OUT 0.8051 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 6 ac: Stage 1 IN 0.8434 OUT 0.0168 | 6D IN 0.8419 OUT 0.0229 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 6 ab: Stage 1 IN 0.0273 OUT 0.0151 | 6D IN 0.0288 OUT 0.8037 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 6 abc: Stage 1 IN 0.8456 OUT 0.0151 | 6D IN 0.8474 OUT 0.0207 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 6 abce: Stage 1 IN 0.9932 OUT 0.0000 | 6D IN 0.9940 OUT 0.0001 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- tau 6 abcde: Stage 1 IN 0.9932 OUT 0.0000 | 6D IN 0.9941 OUT 0.0001 | contradictions 0 (IN/OUT 0, OUT/IN 0), |V|/delta min None median None max None; CONFLICT 0
- A9 tau 6 (report-only, needs value equality off the zero level set): B3 fires at 0 states, of which 6D IN for {a,b,c,d,e}: 0

## A6. Zero band on two grids, thin or fat (G42 against G30), classification: PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|

Reported, not scored:

- tau 6 all (of record): a: TIE 0.3172 / 0.2427, r 0.765 -> thin; ac: TIE 0.2737 / 0.2020, r 0.738 -> thin; ab: TIE 0.3179 / 0.2449, r 0.770 -> thin; abc: TIE 0.2683 / 0.2008, r 0.748 -> thin; abce: TIE 0.0328 / 0.0227, r 0.692 -> thin; abcde: TIE 0.0307 / 0.0201, r 0.655 -> thin
- tau 6 R10: a: TIE 0.3920 / 0.2935, r 0.749 -> thin; ac: TIE 0.3301 / 0.2383, r 0.722 -> thin; ab: TIE 0.3928 / 0.2965, r 0.755 -> thin; abc: TIE 0.3233 / 0.2370, r 0.733 -> thin; abce: TIE 0.0505 / 0.0331, r 0.655 -> thin; abcde: TIE 0.0472 / 0.0292, r 0.619 -> thin
- tau 2 all: a: TIE 0.2671 / 0.1990, r 0.745 -> thin; ac: TIE 0.2615 / 0.1931, r 0.738 -> thin; ab: TIE 0.2707 / 0.2035, r 0.752 -> thin; abc: TIE 0.2562 / 0.1918, r 0.749 -> thin; abce: TIE 0.0328 / 0.0227, r 0.693 -> thin; abcde: TIE 0.0306 / 0.0201, r 0.655 -> thin
- tau 2 R10: a: TIE 0.3261 / 0.2371, r 0.727 -> thin; ac: TIE 0.3160 / 0.2280, r 0.721 -> thin; ab: TIE 0.3315 / 0.2437, r 0.735 -> thin; abc: TIE 0.3093 / 0.2266, r 0.733 -> thin; abce: TIE 0.0504 / 0.0330, r 0.655 -> thin; abcde: TIE 0.0471 / 0.0292, r 0.619 -> thin
- tau 4 all: a: TIE 0.2991 / 0.2263, r 0.757 -> thin; ac: TIE 0.2727 / 0.2014, r 0.739 -> thin; ab: TIE 0.3009 / 0.2295, r 0.763 -> thin; abc: TIE 0.2670 / 0.2000, r 0.749 -> thin; abce: TIE 0.0328 / 0.0227, r 0.693 -> thin; abcde: TIE 0.0307 / 0.0201, r 0.655 -> thin
- tau 4 R10: a: TIE 0.3700 / 0.2738, r 0.740 -> thin; ac: TIE 0.3288 / 0.2375, r 0.722 -> thin; ab: TIE 0.3719 / 0.2778, r 0.747 -> thin; abc: TIE 0.3217 / 0.2361, r 0.734 -> thin; abce: TIE 0.0505 / 0.0331, r 0.655 -> thin; abcde: TIE 0.0472 / 0.0292, r 0.619 -> thin
- tau 5 all: a: TIE 0.3085 / 0.2348, r 0.761 -> thin; ac: TIE 0.2733 / 0.2017, r 0.738 -> thin; ab: TIE 0.3097 / 0.2375, r 0.767 -> thin; abc: TIE 0.2677 / 0.2004, r 0.749 -> thin; abce: TIE 0.0328 / 0.0227, r 0.692 -> thin; abcde: TIE 0.0307 / 0.0201, r 0.655 -> thin
- tau 5 R10: a: TIE 0.3820 / 0.2845, r 0.745 -> thin; ac: TIE 0.3296 / 0.2379, r 0.722 -> thin; ab: TIE 0.3832 / 0.2879, r 0.751 -> thin; abc: TIE 0.3226 / 0.2365, r 0.733 -> thin; abce: TIE 0.0505 / 0.0331, r 0.655 -> thin; abcde: TIE 0.0472 / 0.0292, r 0.619 -> thin
- rule: h = 0.7531: thin if r <= 0.802, fat if r >= 0.926

## A7. Convergence in horizon, {a,b} and {a,c} (G42, tau = 6, 9, 12): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| A7.1 | flips (certified IN <-> certified OUT) between tau = 6 and 12, share of real nodes, worst set | 0.000e+00 (ab: flips 0.000e+00, IN 0.0812 -> 0.0857; ac: flips 0.000e+00, IN 0.6977 -> 0.6964) | 0.001 | pass |
| A7.2 | |change of the IN share| between tau = 6 and 12, worst set | 4.487e-03 | 0.005 (0.5 pp) | pass |

Reported, not scored:

- ab all: IN share at tau 6, 9, 12: 0.0812, 0.0836, 0.0857; flips 6-9 0.000e+00, 9-12 0.000e+00, 6-12 0.000e+00
- ab R10: IN share at tau 6, 9, 12: 0.0988, 0.1019, 0.1045; flips 6-9 0.000e+00, 9-12 0.000e+00, 6-12 0.000e+00
- ac all: IN share at tau 6, 9, 12: 0.6977, 0.6969, 0.6964; flips 6-9 0.000e+00, 9-12 0.000e+00, 6-12 0.000e+00
- ac R10: IN share at tau 6, 9, 12: 0.6435, 0.6427, 0.6421; flips 6-9 0.000e+00, 9-12 0.000e+00, 6-12 0.000e+00

## U7. postproc6d.py: partitions, sections, P diagnostic (7x10, float64): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| U7.1 | joint histograms against brute force over every full-grid real node | equal (8 histograms (2 regions x 4 deltas), 490000 nodes) | equal | pass |
| U7.2 | levels, doctrine split, regions inside {a,b,c}\{a}, {a,b,c,e} vs {a,b,c,d,e}: summary vs node by node | equal (at delta 0.05, all: L2 levels {'a': 65946, 'b': 10048, 'c': 350781, 'e': 59865, 'd': 0, 'f': 3360}; doctrine {'a_out': 176, 'a_tie': 1590}; abce/abcde differ 4) | equal | pass |
| U7.3 | sections at every set and snapshot tau against read_nodes on np.load arrays | bitwise (48 section arrays) | bitwise | pass |
| U7.4 | tau = 0 sections against targets.set_arrays (the production initial value) | bitwise (12 arrays) | bitwise | pass |
| U7.5 | P diagnostic against read_nodes on np.load arrays (same nodes) | equal (20000 nodes per snapshot) | equal | pass |
| U7.6 | Stage 1 labels on the sections: NO_LABEL exactly outside Omega | exact (48 label arrays) | exact | pass |

## U8. sim6d.py: lookup, laws, rollout, stack (9x14, float64): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| U8.1a | lookup_many vs lookup6d.lookup, / max|V| | 0.000e+00 | 1e-12 | pass |
| U8.1b | grad3 vs lookup6d differences at +-dphi, / max|V| | 0.000e+00 | 1e-12 | pass |
| U8.1c | NaN exactly where lookup6d gives NaN | True | True | pass |
| U8.2 avoid  | rollout6 = sim2v1.rollout (avoid greater threat): {'outcome': True, 't_e': True, 'simul': True, 'left_grid': True} | True | all equal | pass |
| U8.2 pursue | rollout6 = sim2v1.rollout (pursue nearest): {'outcome': True, 't_e': True, 'simul': True, 'left_grid': True} | True | all equal | pass |
| U8.3a | Stack6 arrays = snapshot cast to float32; tau 0 = set_arrays | True | bitwise | pass |
| U8.3b | Stack6.k = nearest stored horizon (Stage 1 Gradients.k rule) | True | exact | pass |
| U8.4a | O8 classifier on U8.2's runs (breaks) | 0 | 0 | pass |
| U8.4b | O8 classifier on 6D runs of the six sets (breaks) | 0 | 0 | pass |
| U8.5 | recorded poses vs simulated pair states (R, wrapped angles) | 4.189e-06 (float32 frames; every frame while both attackers live) | 1e-5 | pass |

Reported, not scored:

- U8.1 states (NaN in lookup6d): 100000 (5000)
- U8.2 avoid greater threat outcomes: {'a': 65, 'b': 6, 'c': 162, 'e': 55, 'f': 12}
- U8.2 pursue nearest outcomes: {'a': 137, 'b': 81, 'c': 2, 'e': 7, 'f': 73}
- U8.4 a outcomes (6D team vs 6D bandit): {'a': 40, 'b': 1, 'c': 98, 'e': 57, 'f': 4}
- U8.4 a starts IN at one cell / in the set among them: 0 / 0
- U8.4 ac outcomes (6D team vs 6D bandit): {'a': 35, 'b': 1, 'c': 134, 'e': 20, 'f': 10}
- U8.4 ac starts IN at one cell / in the set among them: 7 / 7
- U8.4 ab outcomes (6D team vs 6D bandit): {'a': 35, 'b': 3, 'c': 99, 'e': 57, 'f': 6}
- U8.4 ab starts IN at one cell / in the set among them: 0 / 0
- U8.4 abc outcomes (6D team vs 6D bandit): {'a': 47, 'c': 123, 'e': 22, 'f': 8}
- U8.4 abc starts IN at one cell / in the set among them: 7 / 7
- U8.4 abce outcomes (6D team vs 6D bandit): {'a': 40, 'c': 133, 'e': 26, 'f': 1}
- U8.4 abce starts IN at one cell / in the set among them: 86 / 86
- U8.4 abcde outcomes (6D team vs 6D bandit): {'a': 40, 'c': 133, 'e': 26, 'f': 1}
- U8.4 abcde starts IN at one cell / in the set among them: 86 / 86

## G8. guarantee: certified IN starts, 6D team law against 6D and Stage 1 bandit laws (G42, tau 6, delta one cell): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| G8 a | failures (runs outside the set, not separated) | 0 (12560 runs (1000 + 256 starts x 10 laws), 353 separated) | 0 | pass |
| G8 ac | failures (runs outside the set, not separated) | 0 (12190 runs (1000 + 219 starts x 10 laws), 7087 separated) | 0 | pass |
| G8 ab | failures (runs outside the set, not separated) | 0 (11470 runs (1000 + 147 starts x 10 laws), 326 separated) | 0 | pass |
| G8 abc | failures (runs outside the set, not separated) | 0 (11010 runs (1000 + 101 starts x 10 laws), 7080 separated) | 0 | pass |
| G8 abce | failures (runs outside the set, not separated) | 0 (10140 runs (1000 + 14 starts x 10 laws), 7475 separated) | 0 | pass |
| G8 abcde | failures (runs outside the set, not separated) | 0 (10140 runs (1000 + 14 starts x 10 laws), 7472 separated) | 0 | pass |

Reported, not scored:

- G8 a by stratum and law: G8/6D: 1000 runs, 0 fail, 40 separated (34 of them outside the set); G8/avoid A1: 1000 runs, 0 fail, 39 separated (34 of them outside the set); G8/avoid A2: 1000 runs, 0 fail, 42 separated (37 of them outside the set); G8/kill A1: 1000 runs, 0 fail, 32 separated (27 of them outside the set); G8/kill A2: 1000 runs, 0 fail, 29 separated (22 of them outside the set); G8/avoid greater threat: 1000 runs, 0 fail, 38 separated (33 of them outside the set); G8/kill weaker: 1000 runs, 0 fail, 29 separated (24 of them outside the set); G8/pursue nearest: 1000 runs, 0 fail, 35 separated (26 of them outside the set); G8/random: 1000 runs, 0 fail, 34 separated (30 of them outside the set); G8/zero: 1000 runs, 0 fail, 35 separated (32 of them outside the set); G8gap/6D: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid A1: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid A2: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill A1: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill A2: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid greater threat: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill weaker: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/pursue nearest: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/random: 256 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/zero: 256 runs, 0 fail, 0 separated (0 of them outside the set)
- G8 a outcomes: {'a': 12261, 'b': 6, 'c': 199, 'e': 94}
- G8 a start pools (main, G8gap): 26486, 256 of the candidates
- G8 ac by stratum and law: G8/6D: 1000 runs, 0 fail, 619 separated (4 of them outside the set); G8/avoid A1: 1000 runs, 0 fail, 899 separated (2 of them outside the set); G8/avoid A2: 1000 runs, 0 fail, 906 separated (6 of them outside the set); G8/kill A1: 1000 runs, 0 fail, 576 separated (11 of them outside the set); G8/kill A2: 1000 runs, 0 fail, 576 separated (8 of them outside the set); G8/avoid greater threat: 1000 runs, 0 fail, 830 separated (0 of them outside the set); G8/kill weaker: 1000 runs, 0 fail, 578 separated (13 of them outside the set); G8/pursue nearest: 1000 runs, 0 fail, 444 separated (15 of them outside the set); G8/random: 1000 runs, 0 fail, 752 separated (4 of them outside the set); G8/zero: 1000 runs, 0 fail, 796 separated (5 of them outside the set); G8gap/6D: 219 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid A1: 219 runs, 0 fail, 31 separated (0 of them outside the set); G8gap/avoid A2: 219 runs, 0 fail, 23 separated (0 of them outside the set); G8gap/kill A1: 219 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill A2: 219 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid greater threat: 219 runs, 0 fail, 43 separated (0 of them outside the set); G8gap/kill weaker: 219 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/pursue nearest: 219 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/random: 219 runs, 0 fail, 7 separated (0 of them outside the set); G8gap/zero: 219 runs, 0 fail, 7 separated (0 of them outside the set)
- G8 ac outcomes: {'a': 2323, 'b': 5, 'c': 9799, 'e': 63}
- G8 ac start pools (main, G8gap): 841601, 219 of the candidates
- G8 ab by stratum and law: G8/6D: 1000 runs, 0 fail, 36 separated (28 of them outside the set); G8/avoid A1: 1000 runs, 0 fail, 38 separated (30 of them outside the set); G8/avoid A2: 1000 runs, 0 fail, 38 separated (32 of them outside the set); G8/kill A1: 1000 runs, 0 fail, 30 separated (23 of them outside the set); G8/kill A2: 1000 runs, 0 fail, 27 separated (21 of them outside the set); G8/avoid greater threat: 1000 runs, 0 fail, 36 separated (29 of them outside the set); G8/kill weaker: 1000 runs, 0 fail, 29 separated (22 of them outside the set); G8/pursue nearest: 1000 runs, 0 fail, 31 separated (18 of them outside the set); G8/random: 1000 runs, 0 fail, 31 separated (27 of them outside the set); G8/zero: 1000 runs, 0 fail, 30 separated (27 of them outside the set); G8gap/6D: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid A1: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid A2: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill A1: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill A2: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid greater threat: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill weaker: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/pursue nearest: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/random: 147 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/zero: 147 runs, 0 fail, 0 separated (0 of them outside the set)
- G8 ab outcomes: {'a': 10989, 'b': 224, 'c': 173, 'e': 84}
- G8 ab start pools (main, G8gap): 28786, 147 of the candidates
- G8 abc by stratum and law: G8/6D: 1000 runs, 0 fail, 619 separated (4 of them outside the set); G8/avoid A1: 1000 runs, 0 fail, 897 separated (2 of them outside the set); G8/avoid A2: 1000 runs, 0 fail, 904 separated (5 of them outside the set); G8/kill A1: 1000 runs, 0 fail, 573 separated (10 of them outside the set); G8/kill A2: 1000 runs, 0 fail, 577 separated (8 of them outside the set); G8/avoid greater threat: 1000 runs, 0 fail, 829 separated (0 of them outside the set); G8/kill weaker: 1000 runs, 0 fail, 577 separated (13 of them outside the set); G8/pursue nearest: 1000 runs, 0 fail, 444 separated (10 of them outside the set); G8/random: 1000 runs, 0 fail, 742 separated (1 of them outside the set); G8/zero: 1000 runs, 0 fail, 793 separated (5 of them outside the set); G8gap/6D: 101 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid A1: 101 runs, 0 fail, 34 separated (0 of them outside the set); G8gap/avoid A2: 101 runs, 0 fail, 28 separated (0 of them outside the set); G8gap/kill A1: 101 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill A2: 101 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid greater threat: 101 runs, 0 fail, 41 separated (0 of them outside the set); G8gap/kill weaker: 101 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/pursue nearest: 101 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/random: 101 runs, 0 fail, 10 separated (0 of them outside the set); G8gap/zero: 101 runs, 0 fail, 12 separated (0 of them outside the set)
- G8 abc outcomes: {'a': 1132, 'b': 15, 'c': 9805, 'e': 58}
- G8 abc start pools (main, G8gap): 847148, 101 of the candidates
- G8 abce by stratum and law: G8/6D: 1000 runs, 0 fail, 708 separated (0 of them outside the set); G8/avoid A1: 1000 runs, 0 fail, 908 separated (0 of them outside the set); G8/avoid A2: 1000 runs, 0 fail, 903 separated (0 of them outside the set); G8/kill A1: 1000 runs, 0 fail, 628 separated (0 of them outside the set); G8/kill A2: 1000 runs, 0 fail, 627 separated (0 of them outside the set); G8/avoid greater threat: 1000 runs, 0 fail, 874 separated (0 of them outside the set); G8/kill weaker: 1000 runs, 0 fail, 696 separated (0 of them outside the set); G8/pursue nearest: 1000 runs, 0 fail, 517 separated (0 of them outside the set); G8/random: 1000 runs, 0 fail, 781 separated (0 of them outside the set); G8/zero: 1000 runs, 0 fail, 784 separated (0 of them outside the set); G8gap/6D: 14 runs, 0 fail, 1 separated (0 of them outside the set); G8gap/avoid A1: 14 runs, 0 fail, 14 separated (0 of them outside the set); G8gap/avoid A2: 14 runs, 0 fail, 14 separated (0 of them outside the set); G8gap/kill A1: 14 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill A2: 14 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid greater threat: 14 runs, 0 fail, 14 separated (0 of them outside the set); G8gap/kill weaker: 14 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/pursue nearest: 14 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/random: 14 runs, 0 fail, 6 separated (0 of them outside the set); G8gap/zero: 14 runs, 0 fail, 0 separated (0 of them outside the set)
- G8 abce outcomes: {'a': 864, 'c': 7557, 'e': 1719}
- G8 abce start pools (main, G8gap): 994033, 14 of the candidates
- G8 abcde by stratum and law: G8/6D: 1000 runs, 0 fail, 708 separated (0 of them outside the set); G8/avoid A1: 1000 runs, 0 fail, 908 separated (0 of them outside the set); G8/avoid A2: 1000 runs, 0 fail, 902 separated (0 of them outside the set); G8/kill A1: 1000 runs, 0 fail, 627 separated (0 of them outside the set); G8/kill A2: 1000 runs, 0 fail, 626 separated (0 of them outside the set); G8/avoid greater threat: 1000 runs, 0 fail, 874 separated (0 of them outside the set); G8/kill weaker: 1000 runs, 0 fail, 695 separated (0 of them outside the set); G8/pursue nearest: 1000 runs, 0 fail, 520 separated (0 of them outside the set); G8/random: 1000 runs, 0 fail, 779 separated (0 of them outside the set); G8/zero: 1000 runs, 0 fail, 784 separated (0 of them outside the set); G8gap/6D: 14 runs, 0 fail, 1 separated (0 of them outside the set); G8gap/avoid A1: 14 runs, 0 fail, 14 separated (0 of them outside the set); G8gap/avoid A2: 14 runs, 0 fail, 14 separated (0 of them outside the set); G8gap/kill A1: 14 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/kill A2: 14 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/avoid greater threat: 14 runs, 0 fail, 14 separated (0 of them outside the set); G8gap/kill weaker: 14 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/pursue nearest: 14 runs, 0 fail, 0 separated (0 of them outside the set); G8gap/random: 14 runs, 0 fail, 6 separated (0 of them outside the set); G8gap/zero: 14 runs, 0 fail, 0 separated (0 of them outside the set)
- G8 abcde outcomes: {'a': 856, 'c': 7565, 'e': 1719}
- G8 abcde start pools (main, G8gap): 994052, 14 of the candidates

## C8. converse: certified OUT starts, 6D bandit law against 6D and Stage 1 team laws (G42, tau 6, delta one cell): FAIL

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| C8 a | failures (runs inside the set, not separated) | 0 (12000 runs (1000 + 500 starts x 8 laws), 8279 separated) | 0 | pass |
| C8 ac | failures (runs inside the set, not separated) | 0 (8728 runs (1000 + 91 starts x 8 laws), 5005 separated) | 0 | pass |
| C8 ab | failures (runs inside the set, not separated) | 1 (12000 runs (1000 + 500 starts x 8 laws), 8192 separated) | 0 | **FAIL** |
| C8 abc | failures (runs inside the set, not separated) | 0 (9008 runs (1000 + 126 starts x 8 laws), 5223 separated) | 0 | pass |
| C8 abce | failures (runs inside the set, not separated) | 0 (832 runs (81 + 23 starts x 8 laws), 0 separated) | 0 | pass |
| C8 abcde | failures (runs inside the set, not separated) | 0 (832 runs (81 + 23 starts x 8 laws), 0 separated) | 0 | pass |

Reported, not scored:

- C8 a by stratum and law: C8/6D: 1000 runs, 0 fail, 472 separated (4 of them inside the set); C8/kill/kill: 1000 runs, 0 fail, 543 separated (8 of them inside the set); C8/safe/safe: 1000 runs, 0 fail, 994 separated (0 of them inside the set); C8/kill/safe: 1000 runs, 0 fail, 923 separated (6 of them inside the set); C8/safe/kill: 1000 runs, 0 fail, 914 separated (5 of them inside the set); C8/pursue/pursue: 1000 runs, 0 fail, 93 separated (4 of them inside the set); C8/random/random: 1000 runs, 0 fail, 756 separated (1 of them inside the set); C8/straight/straight: 1000 runs, 0 fail, 768 separated (1 of them inside the set); C8inf/6D: 500 runs, 0 fail, 217 separated (1 of them inside the set); C8inf/kill/kill: 500 runs, 0 fail, 295 separated (7 of them inside the set); C8inf/safe/safe: 500 runs, 0 fail, 497 separated (0 of them inside the set); C8inf/kill/safe: 500 runs, 0 fail, 471 separated (5 of them inside the set); C8inf/safe/kill: 500 runs, 0 fail, 469 separated (5 of them inside the set); C8inf/pursue/pursue: 500 runs, 0 fail, 61 separated (7 of them inside the set); C8inf/random/random: 500 runs, 0 fail, 402 separated (1 of them inside the set); C8inf/straight/straight: 500 runs, 0 fail, 404 separated (1 of them inside the set)
- C8 a outcomes: {'a': 56, 'b': 6, 'c': 11408, 'e': 509, 'f': 21}
- C8 a start pools (main, C8inf): 804677, 1440284 of the candidates
- C8 ac by stratum and law: C8/6D: 1000 runs, 0 fail, 443 separated (29 of them inside the set); C8/kill/kill: 1000 runs, 0 fail, 403 separated (28 of them inside the set); C8/safe/safe: 1000 runs, 0 fail, 958 separated (46 of them inside the set); C8/kill/safe: 1000 runs, 0 fail, 665 separated (33 of them inside the set); C8/safe/kill: 1000 runs, 0 fail, 710 separated (33 of them inside the set); C8/pursue/pursue: 1000 runs, 0 fail, 63 separated (24 of them inside the set); C8/random/random: 1000 runs, 0 fail, 734 separated (30 of them inside the set); C8/straight/straight: 1000 runs, 0 fail, 754 separated (31 of them inside the set); C8inf/6D: 91 runs, 0 fail, 5 separated (0 of them inside the set); C8inf/kill/kill: 91 runs, 0 fail, 8 separated (0 of them inside the set); C8inf/safe/safe: 91 runs, 0 fail, 88 separated (0 of them inside the set); C8inf/kill/safe: 91 runs, 0 fail, 47 separated (0 of them inside the set); C8inf/safe/kill: 91 runs, 0 fail, 54 separated (0 of them inside the set); C8inf/pursue/pursue: 91 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/random/random: 91 runs, 0 fail, 37 separated (0 of them inside the set); C8inf/straight/straight: 91 runs, 0 fail, 36 separated (0 of them inside the set)
- C8 ac outcomes: {'a': 98, 'b': 55, 'c': 156, 'e': 8182, 'f': 237}
- C8 ac start pools (main, C8inf): 22576, 91 of the candidates
- C8 ab by stratum and law: C8/6D: 1000 runs, 1 fail, 402 separated (4 of them inside the set); C8/kill/kill: 1000 runs, 0 fail, 545 separated (8 of them inside the set); C8/safe/safe: 1000 runs, 0 fail, 997 separated (0 of them inside the set); C8/kill/safe: 1000 runs, 0 fail, 925 separated (6 of them inside the set); C8/safe/kill: 1000 runs, 0 fail, 915 separated (5 of them inside the set); C8/pursue/pursue: 1000 runs, 0 fail, 93 separated (4 of them inside the set); C8/random/random: 1000 runs, 0 fail, 750 separated (3 of them inside the set); C8/straight/straight: 1000 runs, 0 fail, 768 separated (1 of them inside the set); C8inf/6D: 500 runs, 0 fail, 198 separated (1 of them inside the set); C8inf/kill/kill: 500 runs, 0 fail, 295 separated (7 of them inside the set); C8inf/safe/safe: 500 runs, 0 fail, 497 separated (0 of them inside the set); C8inf/kill/safe: 500 runs, 0 fail, 471 separated (5 of them inside the set); C8inf/safe/kill: 500 runs, 0 fail, 469 separated (5 of them inside the set); C8inf/pursue/pursue: 500 runs, 0 fail, 61 separated (7 of them inside the set); C8inf/random/random: 500 runs, 0 fail, 402 separated (1 of them inside the set); C8inf/straight/straight: 500 runs, 0 fail, 404 separated (1 of them inside the set)
- C8 ab |V|/delta of failing starts (min, median): 1.454, 1.454
- C8 ab outcomes: {'a': 59, 'c': 11430, 'e': 500, 'f': 11}
- C8 ab start pools (main, C8inf): 803190, 1440477 of the candidates
- C8 abc by stratum and law: C8/6D: 1000 runs, 0 fail, 472 separated (31 of them inside the set); C8/kill/kill: 1000 runs, 0 fail, 430 separated (30 of them inside the set); C8/safe/safe: 1000 runs, 0 fail, 973 separated (49 of them inside the set); C8/kill/safe: 1000 runs, 0 fail, 683 separated (35 of them inside the set); C8/safe/kill: 1000 runs, 0 fail, 734 separated (36 of them inside the set); C8/pursue/pursue: 1000 runs, 0 fail, 69 separated (25 of them inside the set); C8/random/random: 1000 runs, 0 fail, 736 separated (31 of them inside the set); C8/straight/straight: 1000 runs, 0 fail, 754 separated (33 of them inside the set); C8inf/6D: 126 runs, 0 fail, 5 separated (0 of them inside the set); C8inf/kill/kill: 126 runs, 0 fail, 7 separated (0 of them inside the set); C8inf/safe/safe: 126 runs, 0 fail, 113 separated (0 of them inside the set); C8inf/kill/safe: 126 runs, 0 fail, 62 separated (0 of them inside the set); C8inf/safe/kill: 126 runs, 0 fail, 69 separated (0 of them inside the set); C8inf/pursue/pursue: 126 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/random/random: 126 runs, 0 fail, 57 separated (0 of them inside the set); C8inf/straight/straight: 126 runs, 0 fail, 59 separated (0 of them inside the set)
- C8 abc outcomes: {'a': 106, 'c': 164, 'e': 8442, 'f': 296}
- C8 abc start pools (main, C8inf): 20331, 126 of the candidates
- C8 abce by stratum and law: C8/6D: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/kill/kill: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/safe/safe: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/kill/safe: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/safe/kill: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/pursue/pursue: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/random/random: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/straight/straight: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/6D: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/kill/kill: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/safe/safe: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/kill/safe: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/safe/kill: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/pursue/pursue: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/random/random: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/straight/straight: 23 runs, 0 fail, 0 separated (0 of them inside the set)
- C8 abce outcomes: {'f': 832}
- C8 abce start pools (main, C8inf): 81, 23 of the candidates
- C8 abcde by stratum and law: C8/6D: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/kill/kill: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/safe/safe: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/kill/safe: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/safe/kill: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/pursue/pursue: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/random/random: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8/straight/straight: 81 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/6D: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/kill/kill: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/safe/safe: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/kill/safe: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/safe/kill: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/pursue/pursue: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/random/random: 23 runs, 0 fail, 0 separated (0 of them inside the set); C8inf/straight/straight: 23 runs, 0 fail, 0 separated (0 of them inside the set)
- C8 abcde outcomes: {'f': 832}
- C8 abcde start pools (main, C8inf): 81, 23 of the candidates

## O8. outcome classifier on every G8 and C8 run (G42, tau 6, delta one cell): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| O8 | runs where outcome f differs from both pairs first touching l_B | 0 (110910 runs of G8 and C8, six sets) | 0 | pass |

Reported, not scored:

- O8 a G8 breaks: 0 of 12560 runs
- O8 a C8 breaks: 0 of 12000 runs
- O8 ac G8 breaks: 0 of 12190 runs
- O8 ac C8 breaks: 0 of 8728 runs
- O8 ab G8 breaks: 0 of 11470 runs
- O8 ab C8 breaks: 0 of 12000 runs
- O8 abc G8 breaks: 0 of 11010 runs
- O8 abc C8 breaks: 0 of 9008 runs
- O8 abce G8 breaks: 0 of 10140 runs
- O8 abce C8 breaks: 0 of 832 runs
- O8 abcde G8 breaks: 0 of 10140 runs
- O8 abcde C8 breaks: 0 of 832 runs

## K4. custom kernel against hj_reachability 6D (G20, float64, tau = 2, sets a abce): PASS

| # | Check | Value | Bound | Result |
|---|---|---|---|---|
| K4.1 | max |V_kernel - V_hjr| over real nodes, every interval end, both sets | 7.383e-13 | 1e-06 absolute | pass |
| K4.2 | nodes with opposite strict certified classes at delta = 0.585 | 0 | 0 | pass |
| K4.3 | certified-class differences at delta (one side TIE) | 0 | 0 | pass |
| K4.4 | no NaN in either solve | 0 | 0 | pass |

Reported, not scored:

- a tau = 0.25: max |V_kernel - V_hjr| 3.020e-14 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- a tau = 0.50: max |V_kernel - V_hjr| 2.842e-14 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- a tau = 0.75: max |V_kernel - V_hjr| 7.661e-14 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- a tau = 1.00: max |V_kernel - V_hjr| 2.112e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- a tau = 1.25: max |V_kernel - V_hjr| 3.135e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- a tau = 1.50: max |V_kernel - V_hjr| 2.522e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- a tau = 1.75: max |V_kernel - V_hjr| 4.108e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- a tau = 2.00: max |V_kernel - V_hjr| 3.846e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- a dt: kernel 0.00683625741065, hj euler_step 0.00683625741065 (relative difference 0.0e+00)
- a wall: kernel 759 s (296 substeps), hj_reachability 18031 s
- a kernel classes at tau 2 (-1: V < -delta, 0: TIE, 1: V > delta): {'-1': 2496573, '0': 39075358, '1': 61734965}
- abce tau = 0.25: max |V_kernel - V_hjr| 1.776e-14 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- abce tau = 0.50: max |V_kernel - V_hjr| 5.040e-14 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- abce tau = 0.75: max |V_kernel - V_hjr| 1.763e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- abce tau = 1.00: max |V_kernel - V_hjr| 2.738e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- abce tau = 1.25: max |V_kernel - V_hjr| 4.088e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- abce tau = 1.50: max |V_kernel - V_hjr| 5.562e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- abce tau = 1.75: max |V_kernel - V_hjr| 6.775e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- abce tau = 2.00: max |V_kernel - V_hjr| 7.383e-13 (of max |V| 9.000e+00); class differences 0; opposite strict 0
- abce dt: kernel 0.00683625741065, hj euler_step 0.00683625741065 (relative difference 0.0e+00)
- abce wall: kernel 769 s (296 substeps), hj_reachability 17996 s
- abce kernel classes at tau 2 (-1: V < -delta, 0: TIE, 1: V > delta): {'-1': 20291, '0': 5453520, '1': 97833085}
