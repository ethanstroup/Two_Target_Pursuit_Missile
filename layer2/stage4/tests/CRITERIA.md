# Layer 2 Stage 4: pre-registered pass criteria, tests U1, U2, U3, U5 (Part 1), U4, K1, K2, K3, C1, G1 (Part 2), G2 (Part 3), P1, K5 (Part 4), U6 (Part 5), and L1 with the acceptance tests (Part 6)

**Written 2026-11-19, before any test in this folder was run.** The criteria below are fixed. A later
session may tighten one; none is loosened after results are seen. Results go to `RESULTS.md`, written
by `run_tests.py`; this file is not edited to record them.

Spec of record: `Overview/Layer2/Layer2_Stage4_Decisions_2026-11-19.md` §3 and §8, with the [CONFIRM]
items resolved against `layer1/M5/reach_avoid.py`, `layer1/M5/pole.py`, `layer1/common/hji.py` and the
installed `hj_reachability` 0.7.0 (laptop `.venv`, byte-identical to the PyPI 0.7.0 used for these runs).

Run all four from the repo root: `python layer2/stage4/tests/run_tests.py`. Each test is its own
script and runs in its own process, so JAX precision settings cannot leak between tests.

**Definitions used below.**

- *Bitwise* means equal as float32 bit patterns (or equal integers), with zero differences allowed.
- For an array of derivatives $d$ against a reference $d^{\mathrm{ref}}$, the *array-relative error*
  is $\max_q|d_q-d^{\mathrm{ref}}_q|\,/\,\max_q|d^{\mathrm{ref}}_q|$.
- For a Hamiltonian value at one sample, the *scale* is
  $S=\sum_k|p_k|\,F_k$, where $F_k$ is the largest $|\dot x_k|$ over controls: $F_{R_i}=|\cos\phi_i+\cos\psi_i|$
  and $F_{\phi_i}=F_{\psi_i}=|L_i|+1$. For $\hat H$ the scale is
  $S'=S(\bar p)+\tfrac12\sum_k\alpha_k|p_k^+-p_k^-|$ with $\bar p=\tfrac12(p^++p^-)$.
  Errors in $H$ and $\hat H$ are reported as error over scale, per sample, maximized over samples.
- *Observed order* between grids with spacings $h_1>h_2$ and errors $e_1,e_2$ is
  $\log(e_1/e_2)/\log(h_1/h_2)$.
- The time step is in time remaining $\tau$, and $\hat H$ is in the form the update uses,
  $V\leftarrow V+\Delta\tau\,\min(0,\hat H)$ with $\hat H=H(x,\bar p)+\tfrac12\sum_k\alpha_k(p_k^+-p_k^-)$
  (resolved [CONFIRM]: the dissipation enters with a plus sign in $\tau$; see the decisions doc §3).

---

## U1. Index maps and ghost refresh (exact)

Grids: G20 and G30 index ranges, plus an exhaustive tiny grid ($n_R=3$, $n_\phi=6$). Array layout per
pair: $n_R+3$ rows, rows 0–2 the ghost rows at $R=-\tfrac52\Delta R,-\tfrac32\Delta R,-\tfrac12\Delta R$,
row $3+m$ the real row $R=(m+\tfrac12)\Delta R$; angle index $k$ at $\phi_k=-\pi+2\pi k/n_\phi$.

| # | Check | Pass |
|---|---|---|
| U1.1 | Pole map $M_i$ (pair $i$: row $a\mapsto5-a$, both of that pair's angles $+n_\phi/2$) is an involution on rows 0–5 | exact, every index tuple tested |
| U1.2 | `pole.fill` (Layer 1, imported) applied to a random float32 3D array gives ghost values equal to the source node named by $M$, for every ghost node, G20 and G30 | bitwise |
| U1.3 | grid6d's $R$ rows satisfy $R_{2-m}=-R_{3+m}$ for $m=0,1,2$ (the rule "ghost row at $-(m+\tfrac12)\Delta R$ copies real row $m$") | exact in float32 |
| U1.4 | $Rf$, $P$, $Q=Rf\circ P$ are involutions; $Rf\circ P=P\circ Rf=Q$, $Rf\circ Q=Q\circ Rf=P$, $P\circ Q=Q\circ P=Rf$ (the group $\{1,Rf,P,Q\}$) | exact: all tuples of the tiny grid, $10^6$ random tuples on G20 and G30 |
| U1.5 | $M_i\circ Rf=Rf\circ M_i$; $P\circ M_1\circ P=M_2$; $M_1\circ M_2=M_2\circ M_1$ where both apply | exact, same samples |
| U1.6 | Half-domain map: the result has $\phi_1$ index in $0,\dots,n_\phi/2$; it is the identity when the $\phi_1$ index is already there and $Rf$ otherwise; the §5 reach rule holds ($\phi_1$ index $-m\to m$ and $n_\phi/2+m\to n_\phi/2-m$, the other three angles negated, $m=1,2,3$) | exact |
| U1.7 | Quarter-domain packing of $(a_1,a_2)$, $a_1\le a_2$, is a bijection onto $0,\dots,N(N+1)/2-1$ with $N=n_R+3$ | exact, $N\le54$ |
| U1.8 | Full-layout ghost refresh on a random float32 G20 6D array: real nodes unchanged; every node with a ghost row in one pair equals its $M_i$ source; nodes with ghost rows in both pairs equal the source under both shifts; equal to `pole.fill` applied along pair 1 for every fixed pair-2 index, then along pair 2. The numpy and Numba versions agree | bitwise |
| U1.9 | Half-layout ghost refresh on an $Rf$-symmetric float32 G20 array equals the full-layout refresh restricted to the stored half | bitwise |

**U1 passes if every row passes.**

## U2. WENO5 against `hj_reachability`'s WENO5 (float32)

Reference: `hj_reachability.finite_differences.upwind_first.WENO5` with JAX in float32 (x64 off),
boundary condition `periodic` or `extrapolate`. Kernel: `weno5.py`'s float32 build, the 1D line
routine.

| # | Check | Pass |
|---|---|---|
| U2.1 | The kernel's WENO5 constants, derived in `weno5.py`, equal `hj_reachability`'s `_diff_coefficients(3)`, `_substencil_coefficients(3)`, the Cholesky factors of `_smoothness_indicator_quad_form(3)`, and `WENO_EPS` | exact in float64 |
| U2.2 | The same constants equal the textbook WENO5 values: ENO3 substencil coefficients $(\tfrac13,-\tfrac76,\tfrac{11}6)$, $(-\tfrac16,\tfrac56,\tfrac13)$, $(\tfrac13,\tfrac56,-\tfrac16)$, $(\tfrac{11}6,-\tfrac76,\tfrac13)$; ideal weights $(0.1,0.6,0.3)$ left and reversed right; $LL^{\mathsf T}$ equal to the Jiang–Shu quadratic forms | $\le10^{-12}$ |
| U2.3 | Left and right derivatives on random 1D data. Lengths and spacings of every grid G20–G50: periodic with $n_\phi$ and $\Delta\phi$; extrapolated with $n_R+3$ and $\Delta R$. Per length and end type: 100 arrays uniform on $[-1,1]$, 100 at scale $10^{-3}$, 100 at scale $10^{2}$, 100 smooth-plus-noise ($\sin$ plus $10^{-3}$ noise), and every 1D line of $\mathcal{l}_1$ on the G20 pole grid along each of its three axes | array-relative error $\le10^{-6}$ for every array, left and right |

Reported, not scored: the share of outputs that are bitwise identical.

**U2 passes if every row passes.**

## U3. Hamiltonian and Lax–Friedrichs

$10^5$ random samples: $|R_i|$ uniform on $[0.1,12]$ with a random sign (ghost rows have $R<0$);
angles uniform on $[-\pi,\pi)$; each gradient component normal times $10^{u}$, $u$ uniform on $[-2,2]$;
in 10 % of samples some components set exactly to 0, and in 5 % $p_{\psi_2}=-p_{\psi_1}$ (ties in
the feedback). $\hat H$ samples draw $p^-$ and $p^+$ independently in the same way.

Brute-force reference, float64: $H$ for team reaches is $\min_{\sigma_1,\sigma_2}\max_{\sigma_B}p\cdot f$, for
bandit reaches $\max_{\sigma_1,\sigma_2}\min_{\sigma_B}p\cdot f$, over $\sigma\in\{-1,1\}^3$.

| # | Check | Pass |
|---|---|---|
| U3.1 | Bang-bang suffices: brute force over $\{-1,-\tfrac12,0,\tfrac12,1\}^3$ equals brute force over $\{-1,1\}^3$, both roles | error/scale $\le10^{-12}$ |
| U3.2 | Kernel $H$, float64 build, against the brute force, both roles | error/scale $\le10^{-12}$ |
| U3.3 | Kernel $H$, float32 build, against the float64 brute force, both roles | error/scale $\le10^{-5}$ |
| U3.4 | Kernel $H$, float32, against `hj_reachability`'s `ControlAndDisturbanceAffineDynamics.hamiltonian` for the §3 dynamics in JAX float32 (team reaches: control `min`, disturbance `max`; bandit reaches: `max`, `min`) | error/scale $\le10^{-5}$ |
| U3.5 | Kernel $\alpha_k$, float32, against `partial_max_magnitudes` of the same class | $\lvert\Delta\alpha\rvert/\max(1,\alpha)\le10^{-6}$, every component |
| U3.6 | Kernel clipped rate $\min(0,\hat H)$, float32, against the float64 formula with brute-force $H(\bar p)$ and exact $\alpha$, both roles | error/$S'$ $\le10^{-5}$ |
| U3.7 | The same against `hj_reachability`'s own composition in `euler_step` for a backward march: time direction $-1$, `lax_friedrichs_numerical_hamiltonian` on the signed Hamiltonian, `backwards_reachable_tube`; the rate is $-$`dvalues_dt` | error/$S'$ $\le10^{-5}$, both roles |
| U3.8 | Negative control: the rate with the dissipation sign reversed (the doc's original $-\tfrac12\sum_k\alpha_k(p_k^+-p_k^-)$) against the same `hj_reachability` composition | must **fail** the U3.7 bound, both roles |

Reported, not scored: max-min equals min-max (Isaacs) on the brute force; absolute errors.

**U3 passes if U3.1–U3.7 pass and U3.8 fails as required.**

## U5. Time step and WENO5 convergence

| # | Check | Grids | Pass |
|---|---|---|---|
| U5.1 | `grid6d`'s $\Delta t$ (float32) against $0.75/\max_x\sum_k\alpha_k(x)/\Delta x_k$ in float64, maximized by brute force over every node of the full 6D grid, ghost rows included | G20, G30 | relative difference $\le10^{-6}$ |
| U5.2 | `grid6d`'s 6D $\Delta t$ against the time step `hj_reachability`'s `euler_step` takes on Layer 1's 3D pole grid (`pole.make_grid`, `hji.TwoTargetPursuit`, float32) with CFL $0.375$: the substep pairing K1 relies on | G20, G30 | relative difference $\le10^{-6}$ |
| U5.3 | Order along a non-periodic axis, kernel float64 build: $f(R)=e^{R/2}$ on the pole layout ($n_R+3$ rows, $R$ from $-\tfrac52\Delta R$ to 12), $n_R\in\{21,31,41,51,101,201,401\}$; $L^\infty$ error of left and right derivatives over nodes at least 3 from each end | 1D | observed order $\ge4.5$ for both pairs $101\to201$ and $201\to401$, left and right |
| U5.4 | Order along a periodic axis, float64 build: $f(\phi)=\sin(\phi+0.3)+\tfrac12\cos2\phi$, $n_\phi\in\{22,30,42,50,100,200,400\}$, $L^\infty$ over all nodes | 1D | observed order $\ge2.8$ for both pairs $100\to200$ and $200\to400$, left and right |
| U5.5 | 6D gather: the per-node, per-axis WENO5 on a flat 6D array (strides, periodic wrap, extrapolation at both $R$ ends of the pole layout) equals the 1D line routine on the extracted line. Random float32 data; G20 full layout at 20,000 random nodes on each of the 6 axes, and every node of an asymmetric shape $(9,6,8,7,10,4)$ | G20 | bitwise |

Why these orders. At nodes away from the ends, WENO5 with the Jiang–Shu weights is fifth order
where the second derivative does not vanish, which holds for $e^{R/2}$. A periodic function has
points with $f''=0$, where these weights lose order (third order is the known result), so the
periodic bound is 2.8. A wrong ideal weight leaves a consistent third-order scheme, which U5.3
catches; a wrong wrap or end rule gives $O(1)$ or first-order errors, which U5.3–U5.5 catch.
Errors next to the extrapolated ends are first or second order by construction; they are reported.

Reported, not scored: substeps per 0.25 interval and to $\tau=6$ on G20–G50 against the decisions
doc §2 table; $\Delta t$ on G42 and G50; observed orders over the coarse grids (G20 → G30 → G42 →
G50); the float32 build's errors on the same functions.

**U5 passes if every row passes.**

---

## Amendments after the first run

Each amendment states what changed, why, and what the first run showed. None changes a tolerance.

**Amendment 1, 2026-11-19, U1.6 (after the first and second runs of U1).** The reach-rule clause
($\phi_1$ index $-m\to m$ and $n_\phi/2+m\to n_\phi/2-m$, other angles negated) is scored for
$m<n_\phi/2$ only. On the tiny grid ($n_\phi=6$) with $m=3$, index $-3$ is the fixed plane
$n_\phi/2$ itself, whose stored representative is the un-negated node; the clause as written does
not apply there. Every planned grid has $n_\phi/2\ge11>3$, so the scored domain covers every
stencil the solver reads. The $n_\phi=6$, $m=3$ case is reported (that `to_half` returns the
un-negated node). First run: U1.6 failed because the harness compared a scalar index against an
array (a harness bug, fixed); second run: U1.6 failed only on $n_\phi=6$, $m=3$, for the reason
above. Every other U1.6 clause, on every grid, matched exactly in both runs.

**Amendment 2, 2026-11-19, U2, U3, U5 metrics (harness only, after the first run of U3).** The first
run printed errors of exactly 0 for U3.1–U3.4 and U3.6–U3.7. Samples with every gradient component 0
have scale 0, the ratio was 0/0 = NaN, and Python's `max(0.0, nan)` returns 0.0, so those checks were
not evaluated. Every metric now goes through `_common.ratio` and `_common.worst`: where the scale is 0
the ratio is 0 only if the error is exactly 0 (otherwise infinite), and any NaN makes the metric
infinite, so a NaN cannot pass a bound. Same guard in U2 and U5. No bound changed. U2 and U5 gave the
same numbers before and after.

**Not amended: U3.3.** With the guard in place U3.3 fails, $3.0\times10^{-5}>10^{-5}$, on 1 sample of
$10^5$ per role. That sample has only $p_{R_2}\ne0$ and $C_2=\cos\phi_2+\cos\psi_2=-1.0\times10^{-3}$, a
near-cancelling sum whose float32 value is off by $3\times10^{-8}$ (one rounding of summands near
0.76); the scale above weights that row by $|C_2|$, not by the size of the summands. Measured against
the float64 Hamiltonian of the float32-rounded $C$ and $L/R$, the kernel's own arithmetic is within
$2.4\times10^{-7}$ of scale. Redefining $F_{R_i}$ as $|\cos\phi_i|+|\cos\psi_i|$ (and $F_{\phi_i}$ as
$(|\sin\phi_i|+|\sin\psi_i|)/|R_i|+1$) would give $2.3\times10^{-7}$, but that is a looser bound chosen
after the result, so it is not applied here; it is left to Ethan. Both diagnostics are reported in
`RESULTS.md`.

---

# Part 2: tests U4, K1, K2, K3, C1, G1

**Written 2026-11-28, before any of these tests was run, and written to the laptop's repo folder
before the first run.** Same rules as Part 1: a later session may tighten a criterion, none is
loosened after results are seen, and a harness bug is recorded as a dated amendment below. Every
metric goes through `_common.ratio` or `_common.worst`, so a NaN cannot pass a bound. Each test is
its own script, run in its own process by `run_tests.py`.

Code under test: `targets.py`, `rhs_kernel.py`, `rk3.py`, `march.py`, `io6d.py` (Part 2), on top of
Part 1's `grid6d`, `indexmaps`, `ghosts`, `weno5`, `hamiltonian`. Spec: decisions doc §3 (scheme),
§4 (the six values), §5 (domains), §7 (outputs), §8 (tests).

**Horizons (pre-registered).** In the cloud workspace (2 cores): K1 to $\tau=1$ (four 0.25
intervals, 148 substeps on G20), K2 and K3 to $\tau=0.5$ (74 substeps). A full G20 solve costs
about 16 s per substep there (about 40 min to $\tau=1$), so K3's six solves are the binding cost.
**PACE confirmation run:** the same three scripts with `AE8900_K_TAU=2` (K1, K2, K3 all to
$\tau=2$, 296 substeps) in a CPU job on `embers` (`pace/k_tests.sbatch`), against the same bounds.
Each horizon's record is kept apart (the PACE job writes to its own results folder).

**Shared definitions.**

- G20: $n_R=21$, $n_\phi=22$; array $(24,22,22,24,22,22)$; $\Delta R=0.5854$; $\Delta t=0.006836$ (37
  substeps per 0.25 interval, the last shortened). $\delta=\Delta R$ (config.delta).
- *Certified class* of a value $V$ at a node: $-1$ if $V<-\delta$, $+1$ if $V>\delta$, $0$ otherwise.
- *Sign class*: $-1$, $0$, $+1$ for $V<0$, $V=0$, $V>0$.
- *Exact* means equal as numbers (so $-0=+0$) with zero differences allowed; *bitwise* means equal
  float32 bit patterns.
- The kernel is the float32 Numba CPU build unless stated (`rk3.CPUBackend`), marched by
  `march.March` with hj_reachability's float32 time loop.

## U4. Recipe functions and the six sets' arrays

Reference: `functions()` of `tests/layer2_check_formulation_v03.py`, a verbatim copy of the project's
`claude/layer2_check_formulation_v03.py` (SHA-256 `9a2728af2fcd1608cd8099d219eb121af8ef205cd716763459a3b364bbb25482`; its checks 7–9 reproduce the
Formulation's recorded output: 12,725 cases, 9,371 entries, 6,737 / 1,986 / 648, 1,433 unclassified).
Its `p` is v0.4's $\tilde r_\rho$. Recipe III is not carried and is not tested.

| # | Check | Pass |
|---|---|---|
| U4.1 | `targets.recipe` in float64 against `functions()`, recipes I, II, IV, V, $r$ and $\tilde r$: $2\times10^5$ random samples with $\mathcal{l}_{A_i},\mathcal{l}_{B_i},W1_j,W2_j$ uniform on $[-2,2]$; in 30 % of samples every input drawn from $\{-1,-\tfrac12,0,\tfrac12,1\}$ (ties and exact zeros) | exact, and identical sign classes |
| U4.2 | The same samples rounded to float32: `targets.recipe` in float32 against `functions()` on the rounded inputs | exact |
| U4.3 | Every exact-first-touch entry of the reference's check 8 (15 zero patterns, its magnitudes and continuation candidates, as float64): `targets.recipe` against `functions()`, and the reference's `sign_class` of the two | exact; identical classes |
| U4.4 | `targets.set_arrays` for each of the six sets on G20, full layout: $V(x,0)$ and the obstacle at 20,000 random nodes with both pairs on real rows, against a reference built per sample: $\mathcal{l}_{A_i},\mathcal{l}_{B_i}$ from `ell.ell` at the node's float64 coordinates, $W1_j,W2_j$ from Stage 1's `fields.v_ra1`/`v_ra2` at horizon 6, `functions()`, then the §4 table (reach: $\max\{r,-\tilde r\}$, $-\tilde r$; avoid: $\max\{\tilde r,-r\}$, $-r$), rounded to float32 | $\lvert\Delta\rvert\le10^{-6}$ absolute, every sample and set; identical sign classes |
| U4.5 | Both layouts, every set, G20: no NaN; refreshing the ghost rows again changes nothing; the half-layout arrays equal the full-layout arrays' stored half ($\phi_1$ indices $0..n_\phi/2$) | bitwise |
| U4.6 | `config.SETS`: recipe and type per set as the §4 table; reach type uses ROLE_TEAM, avoid type ROLE_BANDIT | exact |

Reported: the reference's SHA-256 and checks 7–9; the share of U4.4 samples equal bitwise.

**U4 passes if every row passes.**

## K1. Pair 1 only, against `hj_reachability` in 3D (G20, full layout, $\tau=1$)

Data (`targets.pair1_reach_avoid`): $V(x,0)=\max\{\mathcal{l}_1,-\mathcal{l}_2\}\circ\pi_1$ and obstacle
$-\mathcal{l}_2\circ\pi_1$, M5's reach-avoid problem with $A_1$ as player 1, constant in pair 2; pole ghost
rows filled; team role. Reference: `hj_reachability` 0.7.0, float32 (x64 turned off after importing
Layer 1's `hji.py` and `pole.py`; the grid dtype is asserted), on a 3D `Grid` built directly from
`grid6d`'s float32 $R$ rows (ghost rows included), angles and spacings, boundary conditions
(extrapolate, periodic, periodic) as `pole.make_grid`; dynamics `hji.TwoTargetPursuit()`; settings
`pole.reach_avoid_settings(ell2)` with CFL 0.375; initial value and $\mathcal{l}_2$ the same float32
arrays as the 6D pair-1 slice; marched by `hj.step` from $-\tau_k$ to $-\tau_{k+1}$ per 0.25
interval, as `reach_avoid.march`. Compared at every interval end, $\tau=0.25,0.5,0.75,1$.

| # | Check | Pass |
|---|---|---|
| K1.1 | The 6D value does not depend on pair 2: at every node, equal to the value at the same pair-1 indices and pair-2 indices (3, 0, 0), every interval end | exact |
| K1.2 | $\max\lvert V_{6D}-V_{3D}\rvert$ over real pair-1 rows (pair-2 indices (3, 0, 0)) and every interval end | $\le10^{-4}$ absolute |
| K1.3 | Certified class at $\delta=0.585$ of $V_{6D}$ and $V_{3D}$, every real pair-1 node, every interval end | 0 differences |
| K1.4 | After the march: no NaN; the 6D ghost rows equal their mirror source (refreshing again changes nothing); the $\tau=1$ snapshot written by `io6d` reads back equal to the array in memory, with a sidecar giving $\tau=1$ and the step count | bitwise |

Reported: $\max\lvert\Delta\rvert$ per interval end, also relative to $\max\lvert V\rvert$; nodes with
$\lvert\Delta\rvert>10^{-6}$; nodes with opposite strict certified signs; substeps per interval; the
kernel's $\Delta t$ against the one `euler_step` takes on the reference grid at CFL 0.375; wall times.

**K1 passes if every row passes.**

## K2. Half domain against full domain (G20, $\tau=0.5$)

Set $\{a,b,c,e\}$ (recipe IV, avoid type, bandit role, $V_{RA_2}$ lookups). Initial value and
obstacle from `targets.set_arrays` in each layout; the same kernel and march; layouts `full` and
`half`. Compared at both interval ends, $\tau=0.25$ and $0.5$, on every stored node of the half
layout (ghost rows included) against the full solve restricted to $\phi_1$ indices $0..n_\phi/2$.

| # | Check | Pass |
|---|---|---|
| K2.1 | $\max\lvert V_{\mathrm{half}}-V_{\mathrm{full}}\rvert$ | $\le10^{-5}$ absolute |
| K2.2 | Certified class at $\delta$ at every stored node with real rows in both pairs, $\tau=0.5$ | 0 differences |
| K2.3 | No NaN in either solve at either interval end | exact |

Reported: the full solve's own $Rf$ asymmetry $\max\lvert V(x)-V(Rf\,x)\rvert$ at each interval end
(the half domain cannot agree better than that); seconds per substep in each layout.
The quarter domain is not built (no G50 go), so its half of K2 does not apply.

**K2 passes if every row passes.**

## K3. $P$ and $Rf$ symmetry of the six values (G20, full layout, $\tau=0.5$)

Each of the six sets solved on the full domain from `targets.set_arrays`, its own role. $P$
exchanges the pairs; $Rf$ negates all four angles ($k\mapsto(n_\phi-k)\bmod n_\phi$), `indexmaps`.
Maxima over every stored node.

| # | Check | Pass |
|---|---|---|
| K3.1 | $\max\lvert V(x)-V(Px)\rvert$ at $\tau=0.5$, each set | $\le10^{-4}$ absolute |
| K3.2 | $\max\lvert V(x)-V(Rf\,x)\rvert$ at $\tau=0.5$, each set | $\le10^{-4}$ absolute |
| K3.3 | No NaN in any of the six solves | exact |

Reported: the same two asymmetries of each set's initial value and obstacle (the inputs: $P$-exact
by construction; $Rf$ only to the rounding of the angle nodes and the 3D field's own asymmetry), and
of the solved values at $\tau=0.25$; the $Q=Rf\circ P$ asymmetry at $\tau=0.5$; $\min V$, $\max V$ and
the certified shares per set.

**K3 passes if every row passes.**

## C1. The CUDA variant in Numba's CUDA simulator

Not in the doc's §8 list: added because Numba does not see the GPU in `s4` yet, so the CUDA kernels
are checked here for logic. The simulator (`NUMBA_ENABLE_CUDASIM=1`, numba-cuda 0.30.4) runs the
kernels' Python arithmetic without FMA contraction, so agreement with the CPU build must be bitwise.
Random float32 data, an obstacle below it in about half the nodes.

| # | Check | Pass |
|---|---|---|
| C1.1 | One full RK3 step (`rk3.step`: three stages, obstacle, ghost refresh), `CUDABackend` against `CPUBackend`, full layout, grid $(n_R,n_\phi)=(3,6)$, both roles | bitwise |
| C1.2 | The same, half layout, grid $(3,8)$ (the half map needs $n_\phi/2>3$), bandit role | bitwise |
| C1.3 | The CUDA ghost refresh kernels against `ghosts.refresh_full` and `ghosts.refresh_half` on random arrays of those grids | bitwise |
| C1.4 | `CUDABackend.stats()` against host min, max and NaN count, with NaNs planted | exact |

**C1 passes if every row passes.** This is not a test of GPU arithmetic; G1 is.

## G1. The CUDA variant on a PACE GPU (to run once `pace/check_gpu.sbatch` passes)

`pace/check_cuda_kernel.py`, on an H100 in `s4`. NVVM's default `-fma=1` contracts multiply-adds, so
the GPU matches the CPU to round-off, not bitwise.

| # | Check | Pass |
|---|---|---|
| G1.1 | One RK3 step of set $\{a,b,c,e\}$'s initial data on G20, GPU against the CPU build, full and half layouts | $\max\lvert\Delta\rvert\le10^{-5}$ absolute |
| G1.2 | Ghost refresh kernels against `ghosts.py`, G20, both layouts | bitwise |
| G1.3 | K1's 6D march to $\tau=0.5$ on the GPU against the same march on the CPU build | $\max\lvert\Delta\rvert\le10^{-4}$ absolute; 0 certified-class differences at $\delta$ |

Reported: seconds per substep on the GPU at G20 (full and half).

**G1 passes if every row passes.**

## Part 2 amendments

**Amendment P2-1, 2026-11-28, U4.5 (after a harness check on a toy $5\times10$ grid, before the
registered G20 run).** The clause "the half-layout arrays equal the full-layout arrays' stored half"
is scored, bitwise, on every node whose pair-1 row is real. On the pair-1 ghost rows it cannot hold
bitwise by design: there the half layout's refresh (`ghosts.refresh_half`) reads the mirror source
through the $Rf$ map, so it holds the full array's value at the $Rf$ image of the source, which
differs from the source's own value by the input's $Rf$ asymmetry. On those rows the clause is
replaced by an exact one: each pair-1 ghost node $x$ of the half layout equals the full-layout array
at `indexmaps.half_index(M1(x))`, bitwise. The difference from the full layout on the ghost rows is
reported. The toy run: sets $\{a\}$ and $\{a,c\}$ passed the original clause; the four sets with
$V_{RA}$ lookups failed it on pair-1 ghost rows only, by at most $3.7\times10^{-9}$ (the interpolated
field's own $Rf$ asymmetry). Every other U4 check passed there. No bound changed.

**Note, 2026-11-28 (no criterion changed).** Before any Part 2 test ran, `_jit.py` was changed to
compile CPU device functions with `inline='always'` (2.9 times faster stage loop at G20, output bitwise
identical). Part 1's U1, U2, U3 and U5 were rerun with it, in an environment with Part 1's versions
(numpy 2.5.3, numba 0.68.1, JAX 0.11.2, hj_reachability 0.7.0): every number is identical to the
2026-11-19 record. With JAX 0.12.1 (either build) U3.4 reads $6.2\times10^{-6}$ instead of
$7.4\times10^{-6}$; that is the reference's rounding moving, not the kernel's.

---

# Part 3: test G2 (float64 build on a GPU)

**This Part was written on 2026-11-30 at about 22:00 EST, after G2 ran (job 16405378, started 20:56).**
The decisions doc (§8) records G2 as "registered in CRITERIA Part 3 before any run", but this file
did not contain a Part 3: the laptop copy and the commit G2 ran from (`f7866ce`, committed 20:31)
both end at Part 2. The bounds themselves were fixed before the run: they are the literal
comparisons in `tests/test_g2_float64_gpu.py`, which is in that commit, unchanged since, and the
decisions doc's §8 row gives the same numbers. The table below copies them from the script; no bound
was chosen or changed here. The gap is recorded so that the record does not claim more than it holds.

G20, float64 (`grid6d.make('G20', dtype=float64)`), Numba CUDA build against the Numba CPU build in
float64. NVVM contracts multiply-adds on the GPU (`-fma=1`), so agreement is to round-off; the ghost
refresh is pure copying and must be bitwise. $\delta=\Delta R=0.5854$.

| # | Check | Pass |
|---|---|---|
| G2.1 | One RK3 step of set $\{a,b,c,e\}$'s initial data, GPU against CPU, full and half layouts | $\max\lvert\Delta\rvert\le10^{-12}$ absolute |
| G2.2 | CUDA ghost refresh kernels against `ghosts.refresh_full` and `ghosts.refresh_half` on random float64 arrays | bitwise |
| G2.3 | K1's 6D march (team role, `targets.pair1_reach_avoid`) to $\tau=0.5$, GPU against CPU | $\max\lvert\Delta\rvert\le10^{-10}$ absolute and 0 certified-class differences at $\delta$ |
| G2.4 | K2 on the GPU: set $\{a,b,c,e\}$, half against full, to $\tau=2$, every stored node of the half layout at every interval end; certified classes at $\tau=2$ on nodes with real rows in both pairs | $\max\lvert\Delta\rvert\le10^{-10}$ absolute and 0 class differences |
| G2.5 | K3 on the GPU: each of the six sets on the full layout to $\tau=2$, $\max\lvert V(x)-V(Px)\rvert$ and $\max\lvert V(x)-V(Rf\,x)\rvert$ over every stored node and interval end, worst set | $\le10^{-10}$ absolute |
| G2.6 | No NaN in any solve at any interval end | exact |

Harness check (`AE8900_G2_HARNESS=1`: CPU backend in place of the GPU, $7\times10$ grid, $\tau$ 0.25
and 0.5) scores nothing. **G2 passes if every row passes.**

---

# Part 4: tests P1 (`run_set.py`) and K5 (stability of the production solves)

**Written 2026-11-30, before either test was run, and written to the laptop's repo folder before the
first run.** Same rules as Parts 1 and 2. `run_set.py` was exercised by hand while it was written
(a $7\times10$ grid on the CPU, a $3\times8$ grid in the CUDA simulator); those runs score nothing.
Part 2's definitions (certified class, *exact*, *bitwise*, now meaning equal bit patterns in the
array's own dtype) apply.

## P1. `run_set.py` end to end (cloud workspace, CPU and the CUDA simulator)

Float64 throughout, half domain, set $\{a,b,c,e\}$ (recipe IV: $V_{RA_2}$ lookups, bandit role).
CPU runs on the grid $7\times10$ ($n_R=7$, $n_\phi=10$; $n_\phi/2=5>3$, as the half map needs), each
`run_set.py` call in its own process, output in a temporary folder (`--out`). The *direct march* is
`targets.set_arrays` + `rk3.CPUBackend` + `march.March(..., write=False)` in the test's own process,
on the same grid, set, layout and dtype. *Expected steps* at $\tau$: the sum of
`march.interval_substeps` over the 0.25 intervals up to $\tau$, in float64.

| # | Check | Pass |
|---|---|---|
| P1.1 | Fresh run, `--device cpu --tau 1 --snap-taus 0.5 --restart none`: exit code 0; the folder holds snapshots at $\tau=0.5$ and $1$ and no other snapshot, no checkpoint; each sidecar gives kind snapshot, set `abce`, layout half, dtype float64, its $\tau$ and the expected steps; the run record says complete with $\tau_{\text{end}}=1$ and one history entry per interval end (4) | exact |
| P1.2 | P1.1's $\tau=0.5$ and $\tau=1$ snapshots against the direct march at the same interval ends | bitwise |
| P1.3 | Restart from a checkpoint inside an interval: a run to $\tau=0.5$ with a checkpoint after every substep (`--checkpoint-min 1e-9 --keep 0 --keep-checkpoints`); its checkpoint with the median step count among those strictly inside $(0.25,0.5)$ is copied alone (array and sidecar) to an empty folder; `--restart <that file> --tau 1 --snap-taus 0.5` there: exit 0, and its $\tau=1$ snapshot equals P1.1's, with the same step count | bitwise |
| P1.4 | Restart from a snapshot: P1.1's $\tau=0.5$ snapshot copied alone to an empty folder; `--restart auto --tau 1 --snap-taus 0.5` picks it (the run log names it) and its $\tau=1$ snapshot equals P1.1's, with the same step count | bitwise |
| P1.5 | P1.1's command again in P1.1's finished folder (`--restart auto`): exit 0, and no file in the folder is added, removed or changed (names, sizes, modification times) | exact |
| P1.6 | NaN stop: `run_set.main` in the test's process, fresh, `--tau 1`, with a hook that sets one real node of $V$ to NaN right after the 5th ghost refresh (substep 5, inside the first interval): returns 2; the folder holds a checkpoint whose sidecar says `why: nan`, and no snapshot; the run record's last segment says `exit: nan`. Then `run_set.py --restart auto` on that folder, in its own process: exit 2, and no file in the folder changes | exact |
| P1.7 | The monitor: P1.1's run record, at every interval end $\tau_k$, gives the maximum of $V(\tau_k)-V(\tau_{k-1})$ and the counts of nodes where it is $>0$, $>10^{-11}$ and NaN. Recomputed with numpy over every stored node, $V(\tau_0)$ from `targets.set_arrays` and the others from the direct march | exact (the same numbers) |
| P1.8 | The GPU path in Numba's CUDA simulator (`NUMBA_ENABLE_CUDASIM=1`): `--device gpu`, grid $3\times8$, `--tau 0.25`: exit 0, and its $\tau=0.25$ snapshot equals the same command with `--device cpu` (the simulator runs the kernels without FMA contraction, test C1) | bitwise |

Reported: wall times; the monitor's largest increase in each run.

**P1 passes if every row passes.**

## K5. Stability of the six production solves (G30 first, then G42)

The production runs themselves (`pace/run_set.sbatch`): `run_set.py` defaults, float64, half domain,
GPU, $\tau=6$, monitor on, one run per set. K5 reads each set's run record and snapshot sidecars from
`config.out_dir(grid, set)` (`$AE8900_STAGE4_OUT/<grid>/<set>/`). Registered for G30 (`run_tests.py
K5`), scored before the G42 runs are submitted; the same rows are scored on the G42 runs when they
finish (`run_tests.py K5G42`, its own record).

**Why K5.2 has a tolerance.** The decisions doc (§8) suggested "exact" for $V$ nonincreasing in $\tau$.
In exact arithmetic each RK3 stage only lowers $V$ ($\min(0,\hat H)$) and the obstacle never raises it
above its old value, because $V\ge$ obstacle at every node from $\tau=0$ on (§4: $V(x,0)=\max\{r,-\tilde r\}\ge-\tilde r$
and $\max\{\tilde r,-r\}\ge-r$). In floating point the last stage is $\mathrm{fl}(\tfrac13)V+\mathrm{fl}(\tfrac23)X$,
and $\mathrm{fl}(\tfrac13)+\mathrm{fl}(\tfrac23)=1-2^{-54}$ in float64, so where the rate is clipped to 0 and
$V<0$ the result can round up by an ulp; the second stage's $\tfrac34V$ rounds too. So a node can rise by
a few ulps per substep: at most about $3\,\mathrm{ulp}(9)=5\times10^{-15}$ ($\lvert V\rvert\le9$), and over an
interval (72 substeps on G30, 130 on G42) at most about $7\times10^{-13}$ even if every substep rounded
the same way. The bound $\varepsilon=10^{-11}$ per interval sits above that and $10^{10}$ times below
$\delta$. It was fixed in `run_set.py` (`MONITOR_EPS`) before any run; the hand runs above then showed
increases of up to $1.1\times10^{-16}$ on the $7\times10$ grid.

| # | Check | Pass |
|---|---|---|
| K5.1 | Each of the six sets: the run record says complete, $\tau_{\text{end}}=6$, float64, half layout, monitor on; it has a history entry at each of the 24 interval ends; NaN count 0 at every one (the march's own count, and the monitor's) | exact |
| K5.2 | $V$ nonincreasing in $\tau$: each set, each interval end, the monitor's $\max(V(\tau_k)-V(\tau_{k-1}))$ over every stored node | $\le\varepsilon=10^{-11}$ absolute |
| K5.3 | Each set's snapshots at $\tau=2,4,5,6$ exist with sidecars: kind snapshot, the grid, layout half, dtype float64, their $\tau$, and the expected steps (float64 loop) | exact |

Reported: per set, the number of nodes with any increase $>0$ (largest interval), $\min V$ and $\max V$
at $\tau=2,4,5,6$, wall time and seconds per substep, the GPU, and any restart (its point and the span
from the last interval end before the stop to the restart point, which the monitor does not cover).

**K5 passes if every row passes for all six sets.**

---

# Part 5: test U6 (`certify6d.py`)

**Written 2026-12-04, before `certify6d.py` was run on anything, and written to the laptop's repo
folder before the first run.** Same rules as Parts 1 to 4.

`certify6d.py` turns a 6D value into the classes the acceptance tests read (decisions doc §4, §10;
Formulation v0.4 §6.2, §8):
- **Classes at tolerance $\delta$.** Reach sets ($\{a\}$, $\{a,b\}$): IN where $V<-\delta$, OUT where
  $V>\delta$. Avoid sets (the other four): IN where $V>\delta$, OUT where $V<-\delta$. TIE where
  $\lvert V\rvert\le\delta$ (the tie-or-graze class).
- **Shares** are counted over the real nodes of the full grid; ghost rows are excluded. A half-layout
  array stores $\phi_1$ indices $0,\dots,n_\phi/2$. A stored node with $\phi_1$ index in
  $1,\dots,n_\phi/2-1$ stands for itself and its $Rf$ image (weight 2); one with $\phi_1$ index $0$ or
  $n_\phi/2$ has weight 1, since its $Rf$ image is another stored node.
- **Regions:** `all` (every real node) and `R10` ($R_1\le10$ and $R_2\le10$).
- **$\delta$ sweep:** $\delta=c\,\Delta R$, $c\in\{0,0.5,1,2\}$; $c=1$ is the tolerance of record.

Grid $7\times10$, float64, in the cloud workspace.

| # | Check | Pass |
|---|---|---|
| U6.1 | `classify` against an independent `np.where` chain, both types, on $10^6$ random values plus the values $0$, $\pm\delta$ and $\pm\delta$ one ulp either side, at each $c$ | exact |
| U6.2 | Weights and regions: the half layout's $\phi_1$ weights sum to $n_\phi$; the weighted count of real nodes is $(n_Rn_\phi^2)^2$ in both layouts; region `R10` counts $(n_{10}n_\phi^2)^2$, with $n_{10}$ the number of real rows at $R\le10$ | exact |
| U6.3 | Counts on a random half-layout array of both types, every $c$ and region: `certify6d`'s weighted IN, TIE and OUT counts equal a brute-force count over every real node of the full grid, each read through `indexmaps.half_index`. The same for a random full-layout array read directly | exact (integers) |
| U6.4 | From a file: a half-layout snapshot written by `run_set.py` ($7\times10$, set $\{a,b,c,e\}$, $\tau=0.5$) gives through `certify6d.shares(path)` the same counts as U6.3's function on the array in memory, and the result carries the sidecar's set, grid, $\tau$, layout and step count | exact |

**U6 passes if every row passes.**

---

# Part 6: the 6D lookup (L1) and the Stage 4 acceptance tests (A1–A9, E1–E3, M1, M2, S1, E4)

**Written 2026-12-04, before `lookup6d.py` or any acceptance test was run on anything, and written to
the laptop's repo folder before the first run.** Same rules as Parts 1 to 5. The bars of A1, A2, A4
and A7 were chosen by Ethan on 2026-12-04 from options drafted before any acceptance number
existed; E1–E3 are Stage 2's (`Overview/Layer2/Layer2_Stage2_Criteria_2026-11-28.md` §6) and M1, M2,
S1, E4a, E4b are the Stage 4 predictions (`Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md`),
both pre-registered there and copied here without change. Formulation v0.4 §8 items 5 and 8 (the
guarantee and converse simulations, the outcome classifier) are deferred (Ethan, 2026-12-04): they
get their own criteria if they are built.

**Common definitions.**
- *Grid of record* G42, $\delta=\Delta R=0.29630$; second grid G30, $\delta=0.39344$. Snapshots: the
  production runs in `$WORK/<grid>/<set>/` (float64, half layout), $\tau=2,4,5,6$, and for
  $\{a,b\}$, $\{a,c\}$ at G42 also $\tau=9,12$ (the $\tau$-convergence runs).
- *6D class* at a node: `certify6d.classify` at $c=1$ (IN, TIE, OUT by the set's type, Part 5).
- *Real nodes*: ghost rows excluded; counts over the full grid use Part 5's half-layout weights.
- *Pair state in $\Omega$*: $R\ge0.45$, $\mathcal{l}_1(R,\phi,\psi)>0$ and $\mathcal{l}_1(R,\psi,\phi)>0$
  (Stage 1's `sample.py`).
- *3D field*: `VRAsnap_101x102_T12_pole.npz` through Stage 1's `fields.py` (its $\tau\le10$
  snapshots are bitwise those of the T10 stack the production targets used, decisions doc §4).
- *Contradiction*: certified IN on one side and certified OUT on the other.

## L1. `lookup6d.py` (cloud workspace)

$V$ at a 6D state by multilinear interpolation over the 64 surrounding stored nodes: in $R_i$
between array rows (ghost rows included, so $0<R_i<\tfrac12\Delta R$ reads across the pole), in
each angle periodically; in the half layout every corner is read through `indexmaps.half_index`.
A state with some $R_i<0$ or $R_i>12$ gives NaN. Grid $7\times10$, float64, $10^5$ random states.

| # | Check | Pass |
|---|---|---|
| L1.1 | At node coordinates (both layouts) the lookup returns the stored value | $\le10^{-12}\max\lvert V\rvert$ |
| L1.2 | Full layout, random array: against `scipy.interpolate.RegularGridInterpolator` (linear) on the array padded with one periodic copy of each angle axis, at random states with $R_i\in[R_{\text{ghost},0},12]$, wrap cells included | $\le10^{-12}\max\lvert V\rvert$ |
| L1.3 | An $Rf$-symmetric random full array and its half-layout restriction give the same lookup at random states | $\le10^{-12}\max\lvert V\rvert$ |
| L1.4 | States with some $R_i<0$ or $R_i>12$ give NaN; every other state a finite value | exact |

## A1. $R_2\to\infty$ regression at $\tau=2$ (v0.4 §8 item 1), G42, all six sets

Population: real nodes with pair 2 in the slab $R_2>2\tau+\max\{\bar R_0,R_*(\delta)\}=10.746$
(5 rows; `prechecks.py`) and $\pi_1(x)\in\Omega$. 3D class at $\pi_1(x)$, read at horizon 2 with the
same $\delta$: $\{a\}$, $\{a,b\}$ IN where $V_{RA_1}<-\delta$, OUT where $V_{RA_1}>\delta$;
$\{a,c\}$, $\{a,b,c\}$ IN where $V_{RA_2}>\delta$, OUT where $V_{RA_2}<-\delta$; $\{a,b,c,e\}$,
$\{a,b,c,d,e\}$ IN everywhere ($\Omega$). A node is *near the 3D boundary* when the 3D classes on
its pair-1 G42 neighborhood ($R$ row $\pm1$, each angle $\pm1$ periodically, 27 pair nodes) are not
all equal; otherwise it is *interior*.

| # | Check | Pass |
|---|---|---|
| A1 | Interior contradictions between the 6D class and the 3D class, each set | 0 |

Reported: the mismatch volume (any class disagreement) and how much lies near the 3D boundary;
contradictions near the boundary; the same on G30 (slab 10.985, 3 rows).

## A2. Nesting (v0.4 §8 item 2), G42, $\tau=2,4,5,6$, all real nodes

Same-type inclusions: $\{a\}\subset\{a,b\}$; $\{a,c\}\subset\{a,b,c\}$; $\{a,b,c\}\subset\{a,b,c,e\}$;
$\{a,b,c,e\}\subset\{a,b,c,d,e\}$. A *violation* is a node IN for the smaller set and certified OUT
for the larger.

| # | Check | Pass |
|---|---|---|
| A2 | Violations, each same-type inclusion, each $\tau$ | 0 |

Reported: nodes IN the smaller set and TIE in the larger; the cross-type inclusions
$\{a\}\subset\{a,c\}$ and $\{a,b\}\subset\{a,b,c\}$ counted the same way (report-only, as v0.4
says: a violation there is scheme error or evidence against value equality); all of it on G30 too.

## A3. Symmetry (v0.4 §8 item 3), report-only

The half layout imposes $Rf$ exactly; $P$ was checked in G2.5 at G20 in float64. Reported:
$\max\lvert V(x)-V(Px)\rvert$ on $10^6$ random G42 real nodes at $\tau=6$, each set.

## A4. Stage 1's pairwise bounds as inclusions (v0.4 §8 item 4), G42, $\tau=2,4,5,6$

Sample: $10^6$ real G42 nodes drawn uniformly, with replacement, from the full grid's real nodes
with both pair states in $\Omega$ (seed 1204), each read through `indexmaps.half_index`. Stage 1
labels from `certify.certify` at the node coordinates: the T12 stack, the three tubes (B1–B3,
`fields.load_tubes`), $T_c=6$, T4 at its proved horizon $\tau+T_c$, and $\delta=\Delta R$ of G42 (the
6D $\delta$ on both sides, decisions doc §10).

| # | Check | Pass |
|---|---|---|
| A4 | Each set and $\tau$: contradictions between the Stage 1 label (IN or OUT) and the 6D class, as a share of the states Stage 1 certifies (IN or OUT) for that set | $\le0.1\,\%$ |

Reported: every contradiction's $\lvert V_{6D}\rvert/\delta$ (count, minimum, median, maximum per
set and $\tau$); Stage 1 CONFLICT labels (must be 0, as in Stage 1); the Stage 1 IN and OUT shares
against the 6D IN and OUT shares.

## A6. Zero band (v0.4 §8 item 6), G30 and G42, classification

The zero band of each value is its TIE class at $c=1$ ($\lvert V\rvert\le\Delta R$, one cell), as a
share $v$ of all real nodes, from `certify6d.py` at $\tau=6$. $r=v_{\text{G42}}/v_{\text{G30}}$. M5's
two-grid fallback rule (thin $r\le0.6$, fat $r\ge0.85$) was set for a cell ratio $h=\tfrac12$; carried to
G42/G30's $h=0.29630/0.39344=0.753$ by the same offsets from the ideal ratios $h$ (thin) and 1 (fat):
**thin if $r\le h+0.2(1-h)=0.80$, fat if $r\ge1-0.3(1-h)=0.93$, otherwise inconclusive.** Reported
per set, with $\tau=2,4,5$ and region R10 alongside. A classification, not a pass bar.

## A7. Convergence in horizon (v0.4 §8 item 7), G42, $\{a,b\}$ and $\{a,c\}$

6D classes at $\tau=6$, 9 and 12 on all real nodes. A *flip* is a node certified IN at one $\tau$ and
certified OUT at the other.

| # | Check | Pass |
|---|---|---|
| A7 | Each set, $\tau=6$ against 12: flips as a share of all real nodes; and the change of the IN share | flips $\le0.1\,\%$ and $\lvert\Delta\text{IN}\rvert\le0.5$ percentage points |

Reported: the same for 6 against 9 and 9 against 12, and on R10.

## A9. The f bound against $\mathcal G(\{a,b,c,d,e\})$ (v0.4 §8 item 9), report-only

On A4's sample: states where Stage 1's bandit row B3 fires (f forced, so $\{a,b,c,d,e\}$ excluded)
and the 6D class of $\{a,b,c,d,e\}$ is IN, per $\tau$. Off the zero level set this needs value
equality (v0.4 §7), so a count is reported with that caveat, not scored.

## E1–E3. Stage 2's enrichment test (Stage 2 criteria §6, bars unchanged)

Sample `stage2_101x102_sample.npz`: $G_{ab}$ = Stage 2's label UNKNOWN for $\{a,b\}$ at $\tau=6$;
$m$ and $\rho^*$ from its stored features at $\tau=6$; $\Sigma_1=\{m\le1\}\cap\{\rho^*>0\}$. Label:
G42's $V_Q^{\mathrm{II}}(\cdot,6)$ through L1's lookup at each saved state, IN where $V<-\delta$. A
cooperation state is a $G_{ab}$ state labeled IN.

| # | Bar | Pass if |
|---|---|---|
| E1 | enough cooperation states | at least 100; otherwise inconclusive |
| E2 | enrichment in the seed band | $P(\Sigma_1\mid\text{coop})\ge2\,P(\Sigma_1\mid G_{ab})$ |
| E3 | the cooperation share falls with $m$ | over $[0,1)$, $[1,2)$, $[2,4)$, $[4,\infty)$: the share in $[0,1)$ is at least twice that in $[4,\infty)$, and no bin's share exceeds the previous bin's by more than 2 binomial standard errors |

Report-only as Stage 2 §6 lists (G30; $\Sigma'_1$; $c\in\{0.5,2\}$; $\rho^*$ of cooperation states; $G_a^V$).

## M1, M2, S1, E4a, E4b. The Stage 4 predictions (Predictions doc §1–§3, bars unchanged)

Inputs exactly as the Predictions doc §1 defines them: G42 $V_Q^{\mathrm{II}}(\cdot,6)$ (and
$V_Q^{\mathrm I}$ for E4a), read at the slice nodes $x_Q(y)$, $x_P(y)$, $x_Q\pm h\,e_{\bar\psi}$ directly
(they are G42 nodes) and at Stage 2 sample states through L1's lookup; $U$, $U_\psi$, $s$, $\rho^*$ from
Stage 2's feature code on the $101\times102$ field at $\tau=6$; Stage 1 labels at G42 nodes with
$\delta_{6D}$; B4 from Stage 3's `longrange.b4_row` at $\delta=0.1194$; bootstrap seed 1130. The bars
of Predictions §2 apply as written; the report-only list of §3 is reported.

## Order

L1 passes before E1–E3 and E4 are scored. Nothing here changes a production array.


---

# Part 7. Results after the acceptance tests, and the dashboard's data (registered 2026-12-06, before any run)

Written on 2026-12-06 after every Part 6 test had run, and before `postproc6d.py` ran on any grid,
stand-in or production. R1, R2, D1 and D2 are **report-only**: their definitions are fixed here,
and no bar is attached. U7 checks the code that computes them, with exact bars, on stand-in grids.
Classes are certify6d's (Part 5): IN, TIE, OUT by strict sign at $\delta=c\,\Delta R$, $c=1$ of
record, swept over $c\in\{0.5,1,2\}$; counts are over the full grid's real nodes with Part 5's
$\phi_1$ weights, on the regions `all` and `R10`.

## R1. The $L_2$ and $L_5$ partitions and the doctrine region (Formulation v0.4 §5.2–§5.3)

At every $\tau$ where all six sets have a snapshot (G42 and G30: $\tau=2,4,5,6$), the joint class
of the six sets at each node, kept as a $3^6$-bin histogram. From it:
- **Levels.** Under $L_2$ the team's guaranteed outcome $o^*$ is the first of a, b, c, e, d whose
  set ($\{a\}$, $\{a,b\}$, $\{a,b,c\}$, $\{a,b,c,e\}$, $\{a,b,c,d,e\}$) is IN, else f; under $L_5$ the
  first of a, c, b, e, d with sets $\{a\}$, $\{a,c\}$, $\{a,b,c\}$, $\{a,b,c,e\}$, $\{a,b,c,d,e\}$.
  A node whose better level's set is TIE carries the tie flag ("$o^*$, or better by a tie or
  graze"). Reported: the share of each level, clean and tie-flagged.
- **Doctrine region:** $\{a,b\}$ IN, $\{a,c\}$ IN, $\{a\}$ not IN, split by $\{a\}$ OUT and $\{a\}$ TIE.
- **Inside $\{a,b,c\}$ IN and $\{a\}$ not IN**, where the two partitions can differ: the shares with
  both of $\{a,b\}$, $\{a,c\}$ IN, only $\{a,b\}$, only $\{a,c\}$, and neither.

## R2. Where $\{a,b,c,e\}$ and $\{a,b,c,d,e\}$ differ (ColdReview F4.6)

From the same histogram: the count of nodes whose classes differ between the two sets, by class
pair. F4.6 expects them to differ only on zero level sets, so on the grid only through TIE.

## D1. $P$ symmetry, a diagnostic of A3's result

On $10^7$ random real nodes of each grid (seed 1206, the same nodes for every set and $\tau$), every set and snapshot $\tau$ including 9 and 12: $\max$, mean and
the 99, 99.9, 99.99 % quantiles of $|V-V\circ P|$; the counts above $0.001$, $0.01$, $0.1$ and 1 times
$\delta$; the nodes whose class at one cell changes from $x$ to $Px$, and those that flip between IN
and OUT; the 20 largest differences with their nodes; the count above $0.01\,\delta$ by
($R_1$ row, $R_2$ row). G42 and G30.

## D2. M1 on G30

The Predictions doc's M1 and M2 statistics on G30 at $\tau=6$ and 4, and on $R\in(10,12]$ at
$\tau=6$, by the same code as PRED (`pred6d.slice_part`), with G30's $\delta$. Read against PRED's
G42 values to see whether the valley share moves with resolution. M1's bar is not applied.

## Sections for the dashboard (not a test)

$V$ of every set on the mirror section $x_Q(y)=(y,Rf\,y)$ and the stacked section $x_P(y)=(y,y)$,
$y$ over every real pair node, at $\tau=0$ (the initial value, from the recipes) and at every
snapshot $\tau$; Stage 1's labels at the live section nodes for $\tau=2,4,5,6$ with the 6D $\delta$.

## U7. `postproc6d.py` (cloud workspace, stand-in grid $7\times10$, float64)

| # | Check | Pass if |
|---|---|---|
| U7.1 | the joint histograms (`all`, `R10`; $c=0.5,1,2$, and $\delta=0.05$ so that every class occurs, as in `harness_accept_brute.py`; $\tau=6$) against a brute-force count over every full-grid real node, read through `indexmaps.half_index` from arrays loaded with `np.load` | equal |
| U7.2 | R1's levels ($L_2$, $L_5$, clean and tie), doctrine split, the four regions inside $\{a,b,c\}\setminus\{a\}$, and R2's class pairs, from `summary`, against the same quantities computed node by node with separate code | equal |
| U7.3 | the sections at every set and snapshot $\tau$ against `lookup6d.read_nodes` on the loaded arrays | bitwise |
| U7.4 | the $\tau=0$ sections against `targets.set_arrays` (the production initial value), read at the section nodes | bitwise |
| U7.5 | D1's statistics against the same statistics from `read_nodes` on the loaded arrays | equal |
| U7.6 | Stage 1 labels on the sections: `NO_LABEL` exactly at the nodes outside $\Omega$ | exact |

**After the first run (2026-12-06).** U7.4 failed on the stacked section of the four sets whose
recipe reads the M5 field: `initial_sections` evaluated $V(x,0)$ at the node itself, while the half
layout stores, at a node with $\phi_1$ index above $n/2$, the value at its $Rf$ image, and the field's
lookups are $Rf$-symmetric only to round-off. Fixed in the code (the $\tau=0$ sections are evaluated
where the layout stores each node, as the snapshots are); no bar changed. Then, before the run of
record, U7.1 and U7.2 were tightened by adding $\delta=0.05$.


---

# Part 8. Simulations under the 6D values (registered 2026-12-06, before any run)

Formulation v0.4 §8 items 5 and 8, deferred on 2026-12-04 and taken up on 2026-12-06 (Ethan). Code
`sim6d.py`; Stage 1's simulator (`layer2/stage1/sim2v1.py`) supplies the events, the outcome
table, the pole stepper and the 3D laws, unchanged.

**Laws of a set's value** $V$, at the 2v1 phase's remaining horizon $r=\tau-t$, read from the stored
horizon nearest $r$ among $\tau=0$ (the initial value, from `targets.set_arrays`) and the snapshots
2, 4, 5, 6 (sim_m5's rule), held in memory in float32. Reach set: $\sigma_i=-\operatorname{sign}V_{\phi_i}$,
$\sigma_B=+\operatorname{sign}(V_{\psi_1}+V_{\psi_2})$; avoid set: the opposite signs; ties as sim_m5's
`sign_min` and `sign_max`. The derivatives are differences of the multilinear lookup at $\pm\Delta\phi$.
After one attacker is lost the survivor plays the Layer 1 game for $T_c=6$ with Stage 1's 3D laws at
the continuation's remaining horizon: recipes I and II, the survivor tries to win alone and the
bandit avoids it; recipes IV and V, the survivor plays to survive and the bandit tries to kill it.
**Integration** as Stage 1: RK4 with the pole stepper, $\Delta t=2\times10^{-3}$, touches by
bisection, a simultaneous pattern within $10^{-6}$, $\tau=6$, $T_c=6$. **Grid:** G42 at $\tau=6$,
$\delta=\Delta R$ (one cell).

## G8. Guarantee (v0.4 §8 item 5, as M5 check 11)

- **Starts, per set:** up to 1000 G42 real nodes drawn uniformly (seed 1207) among those with both
  pairs in $\Omega$ and the set's 6D class IN at $\tau=6$; and up to 500 more drawn (seed 1209) among
  nodes that are also UNKNOWN in Stage 1's labels at $\tau=6$ and the 6D $\delta$ (the gap stratum:
  for $\{a\}$ and $\{a,b\}$ these are cooperation states).
- **Team:** the set's 6D law. **Bandit:** the set's 6D law, and Stage 1's nine bandit laws
  (`sim2v1.bandit_suite`, $T=6$).
- **A failure** is a run whose outcome is not in the set. Runs with a simultaneous pattern or that
  leave the grid ($R_i\ge12$) are counted and reported separately, as in Stage 1.
- **Pass:** 0 failures in every set. Reported: failures and separated runs by start stratum, bandit
  law and $|V|/\delta$ of the start; outcome counts.

## C8. Converse (v0.4 §8 item 5, as M5 check 13)

- **Starts, per set:** up to 1000 nodes with the set's 6D class OUT at $\tau=6$ (seed 1208), and up
  to 500 that are also UNKNOWN in Stage 1 (seed 1210, the informative stratum).
- **Bandit:** the set's 6D law. **Team:** the set's 6D law, and seven Stage 1 team laws: both
  attackers kill; both safe; kill and safe; safe and kill; both pursue (heuristic); both random;
  both straight (`sim2v1.attacker_sigma` codes, horizon 6).
- **A failure** is a run whose outcome is in the set; separated runs as for G8.
- **Pass:** 0 failures in every set; a set with fewer than 20 informative starts is reported as
  inconclusive, not passed.

## O8. Outcome classifier (v0.4 §8 item 8)

On every run of G8 and C8: outcome f exactly when both pairs' own first touches, up to the end of
the play, are losses (an $\mathcal{l}_B$ touch without an $\mathcal{l}_A$ touch within $10^{-6}$).
**Pass:** 0 runs that break it.

## U8. `sim6d.py` (cloud workspace, stand-in grid $9\times14$, float64 snapshots)

| # | Check | Pass if |
|---|---|---|
| U8.1 | `grad3` and `lookup_many` (numba, half layout) against `lookup6d.lookup` and its differences at $\pm\Delta\phi$, on $10^5$ random states including the pole rows and the angle wrap | $\le10^{-12}$ of $\max|V|$; NaN exactly where `lookup6d` gives NaN |
| U8.2 | `rollout6` with Stage 1's laws (team: both kill, horizon 6; bandit: avoid the greater threat, and pursue nearest) against `sim2v1.rollout` from the same 300 starts | outcomes, $t_e$, simultaneous and left-grid flags equal |
| U8.3 | `Stack6`: each stored horizon equals the snapshot cast to float32, $\tau=0$ equals `targets.set_arrays`, and `k` picks the nearest stored horizon | bitwise; exact |
| U8.4 | O8's check on U8.2's runs and on 6D runs of every set (200 starts, 6D team against 6D bandit) | 0 breaks |
| U8.5 | The path record's poses (added 2026-12-06 after U8.1–U8.4 passed, before it ran): each aircraft flown along its exact arc under the step's control, the bandit from the origin heading north; the pair states rebuilt from the poses (`inertial.to_reduced`, attacker first) against the simulated states, every recorded frame of U8.4's six 6D runs while both attackers live | $\le10^{-5}$ in $R_i$ and in each angle (wrapped) |

## The dashboard's engagements (not a test)

For every set, every live node of the mirror and stacked sections (Part 7) at $\tau=6$: the set's
6D team law against its 6D bandit law, with the continuation, $\Delta t=5\times10^{-3}$, the path
recorded every $0.05$ until the play ends (the 6D state and the three aircraft's poses, as U8.5).


---

# Part 9. K4: the custom kernel against hj_reachability in 6D (registered 2026-12-06, before any run)

Decisions doc §8's K4, with its grid, precision and bound settled here. **Grid G20, not G30.**
`hj_reachability` holds the state array and the left and right gradient stacks at $(N,6)$, plus
the dissipation coefficients, so in float64 it needs about 200 B per node: about 27 GB at G20
($1.35\times10^8$ stored nodes in the full layout) and about 190 GB at G30, beyond one H200 and
some 10–20 h per set on a CPU node. G20 keeps everything K4 is for: both pairs coupled through the
shared bandit control, both pairs' pole ghost rows, and the obstacle of a recipe that reads the M5
field. **Float64,** the production precision, so the bound can be tight. **CPU** for both solves
(the kernel's CPU build, which G1 and G2 tie to the GPU build; JAX on the CPU, so no GPU build of JAX
is needed).

**Reference** (`ref_hjr.py`): `hj_reachability` 0.7.0 on an `hj.Grid` built from `grid6d`'s float64
coordinates with the ghost rows as ordinary rows (extrapolated in $R$ at both ends, periodic in the
angles); the six-state dynamics of decisions doc §3 as a `ControlAndDisturbanceAffineDynamics`
(team role: $(\sigma_1,\sigma_2)$ the control, minimizing; $\sigma_B$ the disturbance, maximizing;
bandit role the reverse); `backwards_reachable_tube`, then the obstacle max and the pole fill of
pair 1 then pair 2 after every step; `hj.step` per 0.25 interval, CFL 0.75 (the library default).
**Kernel:** `rk3.CPUBackend`, full layout, float64, `march.March` in the same intervals. **Sets**
$\{a\}$ (team, recipe I) and $\{a,b,c,e\}$ (bandit, recipe IV). **Horizon** $\tau=2$, compared at
every interval end on the real nodes (both pairs' ghost rows excluded). $\delta=\Delta R=0.585$.

| # | Check | Pass if |
|---|---|---|
| K4.1 | $\max|V_{\text{kernel}}-V_{\text{hjr}}|$, every interval end, both sets | $\le10^{-6}$ absolute |
| K4.2 | Nodes whose certified classes at $\delta$ are opposite (IN against OUT) | 0 |
| K4.3 | Nodes whose certified classes at $\delta$ differ at all | 0 |
| K4.4 | NaN in either solve | 0 |

Reported: the difference per set and interval end, relative to $\max|V|$; `euler_step`'s $\Delta t$
against `grid6d.dt`; wall times. The bound sits far above float64 round-off (G2 measured
$10^{-12}$ between two float64 builds of the same scheme at $\tau=2$) and far below anything a
difference in the scheme would give; it is $10^{-3}$ of the doc's suggested $10^{-3}$.
