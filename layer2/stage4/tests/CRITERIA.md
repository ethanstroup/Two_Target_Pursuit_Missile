# Layer 2 Stage 4: pre-registered pass criteria, tests U1, U2, U3, U5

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
