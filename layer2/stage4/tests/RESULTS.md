# Layer 2 Stage 4: test results

Written by `run_tests.py` from the records in `results/`. Criteria: `CRITERIA.md` (Part 3, G2,
was written after its run; see the note there). Dispositions of failing checks (U3.3, K2.1) are in the decisions doc,
`Overview/Layer2/Layer2_Stage4_Decisions_2026-11-19.md` §8.

Environments:

- U1, U2, U3, U4, U5, C1, K1, K2, K3: Python 3.13.18, numpy 2.5.3, numba 0.68.1, jax 0.11.2, hj_reachability 0.7.0; Linux-6.18.44-fc-v880-x86_64-with-glibc2.39.
- G1: Python 3.11.18, numpy 2.4.6, numba 0.68.1, jax 0.10.2, hj_reachability 0.7.0; Linux-5.14.0-687.64.1.el9_8.x86_64-x86_64-with-glibc2.34.
- P1: Python 3.13.18, numpy 2.5.3, numba 0.68.1, jax 0.11.2, hj_reachability 0.7.0; Linux-6.18.44-fc-v1045-x86_64-with-glibc2.39.

Each record below also carries its own versions in `results/<test>.json`.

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
| P1 run_set.py end to end (7x10 CPU, 3x8 in the CUDA simulator) | **PASS** | 2026-11-30 22:26:21 | 1039 s |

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
