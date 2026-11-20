# Layer 2 Stage 4 — decisions and build spec for the coarse 6D solver

**AE 8900 · 2026-11-19 · Ethan Stroup**
**Purpose:** everything needed to build, test and run the coarse 6D solver, written to be read cold by a new session. Choices here are [DECIDED 2026-11-19] unless tagged. Items tagged **[CONFIRM]** must be checked against the repo code before they are relied on; items tagged **[RESOLVED 2026-11-19]** were checked against the code and, where they differed, corrected to it.
**Parents:** `Overview/Layer2/Layer2_Formulation_2026-11-17.md` (v0.4, the math), `Layer2_Stage4_ComputePlan_2026-11-17.md` (project note, not in the repo) (cost model), `Overview/Layer1/Layer1_M5_InnerFace_2026-10-13.md` (pole grid), `Overview/Layer1/Layer1_M5_Criteria_2026-10-11.md` §2 (how `hj_reachability` orders the reach-avoid update), `Overview/Layer2/Layer2_Stage1_2026-11-16.md` (tolerance, field lookups), `PACE_Setup_2026-11-13.md` (project note, not in the repo) (cluster).
**Revised 2026-11-19 (same day):** WENO5 + RK3 adopted in place of ENO2 + RK2; OptimizedDP dropped; `hj_reachability` at G30 made the 6D reference solver; the full build spec added (§5–§10).
**Revised 2026-11-19 (build session, first block):** every [CONFIRM] item of §3–§4 and §10 item 3 resolved against `layer1/M5/reach_avoid.py`, `layer1/M5/pole.py`, `layer1/common/hji.py` and the laptop's `hj_reachability` 0.7.0. Three corrections: the angle nodes (§2), the sign of the Lax–Friedrichs dissipation in $\tau$ (§3), and what the ghost rows do inside an RK step (§3). Substep counts and memory figures updated (§2, §5). First code block built and tested (§12, `layer2/stage4/tests/RESULTS.md`). The §9 GPU type names were confirmed on 2026-11-20 from `sinfo` on a Phoenix login node.

---

## 1. What is being built

A dense 6D solve of the six carried guarantee sets of Formulation v0.4, at coarse resolution, as a cross-check of the Stage 1 pairwise bounds. Accuracy is secondary; agreement in sign with the bounds and with Layer 1 is the point.

**Solver: our own code ("custom kernel").** A Python package that does the level-set update itself, compiled with Numba: `numba.cuda` on GPU (production) and `numba.njit(parallel=True)` on CPU (testing, backup), from one set of single-purpose functions. Why not a library:

| | `hj_reachability` | OptimizedDP | Custom kernel |
|---|---|---|---|
| Pole mirror through $R=0$ | yes (post-processor hook, as Layer 1) | no | yes |
| Symmetry-reduced domain | no | no | yes |
| Memory per node | about 80 B | about 27 B, full domain | about 4 float32 arrays on a reduced domain |
| Fits one GPU at G42 | no | CPU only (as far as known) | yes |

- **OptimizedDP is dropped.** No pole mirror, no reduced domain, an old HeteroCL/TVM toolchain, and no path that beats the fallback below.
- **`hj_reachability` is kept as the reference solver** at G30 on one GPU, where it fits (about 60 GB at full domain, H200). It runs the same scheme as Layer 1 and is the independent check on the custom kernel (§8, test K4). It is also the G30 fallback if the kernel slips.

## 2. Grids

Layer 1's pole mirror is index-exact only for even $n_\phi$ (the mirror shifts both angles by $n_\phi/2$ indices). Angle counts are even and not multiples of 8. Both pairs use identical grids (the attacker exchange $P$ needs it).

| Name | $n_R$ | $n_\phi=n_\psi$ | $\Delta R$ | Innermost $R$ | $\Delta\phi$ | Cells across $\beta$ | Nodes, real | Nodes stored, full | $\Delta t$ | Substeps to $\tau=6$ |
|---|---|---|---|---|---|---|---|---|---|---|
| G20 (tests only) | 21 | 22 | 0.585 | 0.293 | 0.286 | 2.75 | $1.0\times10^8$ | $1.35\times10^8$ | 0.006836 | 888 |
| G30 (reference, fallback) | 31 | 30 | 0.393 | 0.197 | 0.209 | 3.75 | $7.8\times10^8$ | $9.4\times10^8$ | 0.003517 | 1,728 |
| **G42 (committed)** | 41 | 42 | 0.296 | 0.148 | 0.150 | 5.25 | $5.2\times10^9$ | $6.0\times10^9$ | 0.001934 | 3,120 |
| G50 (stretch) | 51 | 50 | 0.238 | 0.119 | 0.126 | 6.25 | $1.6\times10^{10}$ | $1.8\times10^{10}$ | 0.001321 | 4,560 |

"Nodes stored" counts the 3 ghost rows per pair ($(n_R+3)^2n_\phi^4$). $\Delta t$ and the substep counts are computed by `grid6d.py` (test U5): 24 march intervals of 0.25, each ending on its output time. They replace the earlier estimates (1,787, 3,210, 4,676), which were about 3 % high. **[RESOLVED 2026-11-19]**

**Per pair:**
- $R$: staggered real rows $R_i=(i+\tfrac12)\Delta R$, $i=0,\dots,n_R-1$, $\Delta R=12/(n_R-\tfrac12)$, last real row at $R=12$. $R=0$ is never a node. Same as Layer 1's pole grid. Array row $a$ holds $R=(a-\tfrac52)\Delta R$: rows 0–2 are the ghost rows, row $3+m$ is real row $m$, and row $2-m$ is exactly $-$(row $3+m$) in float32.
- Angles: $\phi_k=-\pi+2\pi k/n_\phi$, $k=0,\dots,n_\phi-1$, periodic, on $[-\pi,\pi)$. Same for $\psi$. **[RESOLVED 2026-11-19, corrected]** This doc first said $\phi_k=2\pi k/n_\phi$. Layer 1's grids use `hj_reachability`'s periodic linspace on $[-\pi,\pi)$ (`hji.make_grid`, `pole.make_grid`), so the kernel does too: K1 and K4 then compare index for index, and the $V_{RA}$ lookups read the same convention. For even $n_\phi$ it is the same node set shifted by $n_\phi/2$ indices. The $Rf$ index map $k\mapsto(n_\phi-k)\bmod n_\phi$ and the pole shift by $n_\phi/2$ are unchanged, since $-\pi$ and $\pi$ are the same angle; the $Rf$ fixed indices $0$ and $n_\phi/2$ are $\phi=-\pi$ and $\phi=0$.
- Array axis order: $(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$, C order. Pair $i$'s angles are $(\phi_i,\psi_i)$, read by Layer 1 as $(\phi_1,\phi_2)$ with $A_i$ as player 1.

## 3. Numerical scheme — match `hj_reachability` 0.7.0 as Layer 1 used it

The kernel reproduces what Layer 1's `reach_avoid.py` does, operation for operation, so that test K1 can demand round-off agreement. Every item below was checked against `reach_avoid.py`, `pole.py`, `hji.py` and the installed `hj_reachability` source (the laptop's `.venv` copy, byte-identical to the PyPI 0.7.0 release). **[RESOLVED 2026-11-19]** Where they differed, the code won and this section was corrected.

**Space.** WENO5 upwind first derivatives, left and right, $p_k^-$ and $p_k^+$, along each of the 6 axes, ported from `hj_reachability/finite_differences/upwind_first.py` (`WENO5` is `weighted_essentially_non_oscillatory` with ENO order 3). Stencil half-width 3: pad by 3 with the axis's boundary condition; first divided differences; four ENO3 substencil values; Jiang–Shu smoothness indicators, written in the library as a Cholesky form of the quadratic form in second differences; weights $d_s/(S_s+\epsilon)^2$ with $\epsilon=10^{-6}$ added before squaring; ideal weights $(0.1,0.6,0.3)$ for the left derivative and $(0.3,0.6,0.1)$ for the right. `weno5.py` derives the constants with the library's own formulas and keeps its summation order. Test U2: constants exact; worst array-relative difference from the library $4.3\times10^{-7}$ over 4,740 float32 arrays.

**Hamiltonian.** Pair coordinates, $L_i=(\sin\phi_i+\sin\psi_i)/R_i$:
$$\dot R_i=-(\cos\phi_i+\cos\psi_i),\qquad \dot\phi_i=L_i+\sigma_i,\qquad \dot\psi_i=L_i+\sigma_B,\qquad \sigma_1,\sigma_2,\sigma_B\in[-1,1].$$
- **Team reaches** (reach-type values; team minimizes, bandit maximizes):
$$H(x,p)=\sum_{i=1}^{2}\Big[-p_{R_i}(\cos\phi_i+\cos\psi_i)+(p_{\phi_i}+p_{\psi_i})L_i\Big]-|p_{\phi_1}|-|p_{\phi_2}|+|p_{\psi_1}+p_{\psi_2}| .$$
- **Bandit reaches** (avoid-type values; bandit minimizes): the same with the three absolute-value terms' signs reversed, $+|p_{\phi_1}|+|p_{\phi_2}|-|p_{\psi_1}+p_{\psi_2}|$.

`hj_reachability` (`ControlAndDisturbanceAffineDynamics`) evaluates this as $p\cdot f(x,u^*,d^*)$ with the extreme controls chosen from the sign of $p\cdot G$, ties to $+1$; `hamiltonian.py` does the same. In `ref_hjr.py` team reaches is control mode `min` and disturbance mode `max`; bandit reaches is `max` and `min`. Test U3.

**Lax–Friedrichs.** **[RESOLVED 2026-11-19, corrected sign]** In time remaining $\tau$, the update uses
$$\hat H=H\big(x,\bar p\big)+\tfrac12\sum_k\alpha_k(x)\,\big(p_k^+-p_k^-\big),\qquad \bar p=\tfrac12\big(p^++p^-\big),$$
with a **plus** sign. This doc first had a minus sign. `time_integration.euler_step` for a backward march has time direction $-1$. It applies `lax_friedrichs_numerical_hamiltonian` ($H(\bar p)-\tfrac12\alpha\cdot(p^+-p^-)$) to the *signed* Hamiltonian $-H$, multiplies the result by the time direction again, clips with `backwards_reachable_tube`, and steps with a negative time step. Per unit $\tau$ that is
$$V\leftarrow V+\Delta\tau\,\min\!\Big(0,\ H(\bar p)+\tfrac12\textstyle\sum_k\alpha_k\big(p_k^+-p_k^-\big)\Big),$$
which is diffusive forward in $\tau$. It agrees with `hji.py`'s docstring, which records the same reading of the library. Test U3.7 matches the library's composition to $6.9\times10^{-7}$ of scale, and the reversed sign (U3.8) misses it by $1.0$.

The bounds are the ones `hj_reachability`'s control-and-disturbance-affine dynamics compute (`partial_max_magnitudes`, drift magnitude plus control gain):
$$\alpha_{R_i}=|\cos\phi_i+\cos\psi_i|,\qquad \alpha_{\phi_i}=|L_i|+1,\qquad \alpha_{\psi_i}=|L_i|+1 .$$
The solver settings' dissipation scheme is `global_lax_friedrichs`, but for these dynamics the bound ignores the gradient box, so it is per node and does not depend on $V$. **[RESOLVED 2026-11-19, confirmed]**

**Time step.** $\Delta t=\mathrm{CFL}\cdot\big(1/\max_x\sum_k\alpha_k(x)/\Delta x_k\big)$ with CFL $0.75$, maximized over every node, ghost rows included, as `euler_step` does. The ghost rows carry the same $|R|$ and angle sets as real rows 0–2, so the maximum is the same as over real nodes. It does not depend on $V$, so it is computed once per grid. The sum separates across the two pairs, so the 6D step is half the 3D step on the same pair grid. That is why K1's 3D solve at CFL $0.375$ takes the same substeps (U5.2: $6.8\times10^{-8}$ relative). **Output intervals [RESOLVED 2026-11-19]:** Layer 1 marches in `hj.step` calls of 0.25 (`reach_avoid.DTAU`), each shortening its last substep to land on the interval's end. The kernel marches the same 0.25 intervals (`config.MARCH_INTERVAL`), so snapshots at $\tau=2,4,5,6$ fall on interval ends. In float32 mode `hj_reachability` accumulates time in float32; K1's march reproduces that loop.

**Time integration: TVD RK3 (Shu–Osher) in time remaining $\tau$, Hamiltonian clipped at every stage**, obstacle once per full step (M5 Criteria §2). Confirmed against `third_order_total_variation_diminishing_runge_kutta`: the value post-processor (obstacle, then pole fill) runs once, after the last stage. **[RESOLVED 2026-11-19, confirmed]**
$$\begin{aligned}
U_1&=V+\Delta t\,\min\big(0,\hat H(V)\big)\\
U_2&=\tfrac34V+\tfrac14\Big(U_1+\Delta t\,\min\big(0,\hat H(U_1)\big)\Big)\\
V&\leftarrow\tfrac13V+\tfrac23\Big(U_2+\Delta t\,\min\big(0,\hat H(U_2)\big)\Big)\\
V&\leftarrow\max(V,\ \text{obstacle})
\end{aligned}$$
then refresh the pole ghost rows. The last line can be written in place into $V$ (pointwise in $V$; the stencil reads $U_2$). **Arrays held: $V$, $U_1$, $U_2$, obstacle: 4 float32 arrays.** `reach_avoid.py`'s library form applies no per-step min with the target; that min appears only in its `form='fisac'` settings, which exist for smoke check 1b. **[RESOLVED 2026-11-19]** In a float32 kernel every constant ($\tfrac34$, $\tfrac13$, $\tfrac23$, $\tfrac12$) must be a float32 value, or Numba promotes the stage to float64.

**Boundaries.**
- *Angles:* periodic.
- *Inner face, pole mirror:* 3 stored ghost rows below $R_i=0$, at $-\tfrac12\Delta R,-\tfrac32\Delta R,-\tfrac52\Delta R$. Ghost row at $-(m+\tfrac12)\Delta R$ copies real row $m$ ($m=0,1,2$) with that pair's $\phi_i$ and $\psi_i$ both shifted by $n_\phi/2$ indices; the other pair's indices are unchanged. Apply to each pair independently; for a node with both $R_1$ and $R_2$ in ghost rows, apply both shifts (pair 1 first, then pair 2). **What happens inside a step [RESOLVED 2026-11-19, corrected]:** Layer 1's pole grid declares the ghost rows as ordinary grid rows, with linear extrapolation below the lowest ghost row (`pole.make_grid`). `hj_reachability` therefore updates them with the PDE at every RK stage. Only `fill(max(v, obstacle))`, after the full step, overwrites them with the mirror; that is what `pole.py`'s "one step stale" means. The kernel does the same: it evaluates the PDE on the ghost rows at every stage and refreshes them after the obstacle. Freezing them during the stages would be a different scheme and would break K1's round-off match. Cost: the per-stage work covers $(n_R+3)^2/n_R^2$ of the real nodes, $+15\,\%$ at G42; the ghost rows were already stored.
- *Outer face $R_i=12$:* linear extrapolation in $R_i$, computed inside the derivative routine: $x_{\text{end}}+(x_{\text{end}}-x_{\text{in}})\,j$ for $j=1,2,3$ nodes beyond the end, as `boundary_conditions.extrapolate`. **[RESOLVED 2026-11-19, confirmed]** `pole.make_grid` sets `extrapolate` at both ends of the $R$ axis for the M5 pole solves.

**Precision.** float32 throughout the march. The 3D reference solves for the tests run in float32 too, so comparisons are like with like. Layer 1's own solves ran in float64: `hji.py` turns `jax_enable_x64` on when imported. A float32 reference that imports `hji.py` or `pole.py` must turn it off again before creating any array (test U5.2 does this and checks the grid dtype).

## 4. What is solved: six values

From Formulation v0.4 §6. Notation: $\mathcal{l}_{A_i}=\mathcal{l}_1\circ\pi_i$, $\mathcal{l}_{B_i}=\mathcal{l}_2\circ\pi_i$, $k=\min_i\mathcal{l}_{A_i}$, $j\ne i$ the survivor, $V_{RA_1}$ the M5 pole field at horizon $T_c=6$, $V_{RA_2}=V_{RA_1}\circ S$.

| Set | Recipe | Type | Value | Initial $V(x,0)$ | Obstacle | Certified |
|---|---|---|---|---|---|---|
| $\{a\}$ | I | reach | $V_Q^{\mathrm I}$ | $\max\{r_{\mathrm I},-\tilde r_{\mathrm I}\}$ | $-\tilde r_{\mathrm I}$ | $V<-\delta$ |
| $\{a,c\}$ | I | avoid | $\bar V_{\bar Q}^{\mathrm I}$ | $\max\{\tilde r_{\mathrm I},-r_{\mathrm I}\}$ | $-r_{\mathrm I}$ | $V>\delta$ |
| $\{a,b\}$ | II | reach | $V_Q^{\mathrm{II}}$ | $\max\{r_{\mathrm{II}},-\tilde r_{\mathrm{II}}\}$ | $-\tilde r_{\mathrm{II}}$ | $V<-\delta$ |
| $\{a,b,c\}$ | II | avoid | $\bar V_{\bar Q}^{\mathrm{II}}$ | $\max\{\tilde r_{\mathrm{II}},-r_{\mathrm{II}}\}$ | $-r_{\mathrm{II}}$ | $V>\delta$ |
| $\{a,b,c,e\}$ | IV | avoid | $\bar V_{\bar Q}^{\mathrm{IV}}$ | $\max\{\tilde r_{\mathrm{IV}},-r_{\mathrm{IV}}\}$ | $-r_{\mathrm{IV}}$ | $V>\delta$ |
| $\{a,b,c,d,e\}$ | V | avoid | $\bar V_{\bar Q}^{\mathrm V}$ | $\max\{\tilde r_{\mathrm V},-r_{\mathrm V}\}$ | $-r_{\mathrm V}$ | $V>\delta$ |

Reach type uses the team-reaches Hamiltonian; avoid type uses the bandit-reaches one. $|V|\le\delta$ is the tie-or-graze class.

**Recipe functions** (v0.4 §6.1–6.2, exactly the forms checks 7–8 test):
$$\begin{aligned}
r_{\mathrm I}&=\max\{k,-\mathcal{l}_{B_1},-\mathcal{l}_{B_2}\}, &\tilde r_{\mathrm I}&=\min\{\mathcal{l}_{B_1},\mathcal{l}_{B_2}\},\\
r_{\mathrm{II}}&=\min\Big\{\max\{k,-\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2})\},\ \min_i\max\{\mathcal{l}_{B_i},V_{RA_1}\circ\pi_j\}\Big\}, &\tilde r_{\mathrm{II}}&=\min\Big\{\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2}),\ \min_i\max\{\mathcal{l}_{B_i},-V_{RA_1}\circ\pi_j\}\Big\},\\
r_{\mathrm{IV}}&=\min\Big\{\max\{k,-\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2})\},\ \min_i\max\{\mathcal{l}_{B_i},-V_{RA_2}\circ\pi_j\}\Big\}, &\tilde r_{\mathrm{IV}}&=\min\Big\{\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2}),\ \min_i\max\{\mathcal{l}_{B_i},V_{RA_2}\circ\pi_j\}\Big\},\\
r_{\mathrm V}&=\min\Big\{k,\ \min_i\max\{\mathcal{l}_{B_i},-V_{RA_2}\circ\pi_j\}\Big\}, &\tilde r_{\mathrm V}&=\min_i\max\{\mathcal{l}_{B_i},V_{RA_2}\circ\pi_j\}.
\end{aligned}$$
`layer2_check_formulation_v03.py` (project script, not in the repo) has them in plain Python (`functions(lA, lB, V1, V2)`); reuse that logic and unit-test the vectorized version against it.

**Building them on the grid** (v0.4 §2–§3):
- $\mathcal{l}_1$ is `ell.py`'s function (`sdist` weighting) at $(R,\phi_1,\phi_2)=\pi_i(x)$; $\mathcal{l}_2=\mathcal{l}_1\circ S$, where $S$ swaps the two angles, so $\mathcal{l}_{B_i}=\mathcal{l}_1(R_i,\psi_i,\phi_i)$. Evaluate on real rows ($R_i>0$) only; never at $R_i<0$. $\hat{\mathcal{l}}=\mathcal{l}$ at every node (innermost $R\ge0.119>0.025$), because $\max|\mathcal{l}|<10$ on $R\le12$. **[RESOLVED 2026-11-19]** On the real rows of G20, G30, G42 and G50, $\max|\mathcal{l}_1|=9.000$, reached at $R=12$, $\phi_2=-\pi$ (the far-side range term); $\min\mathcal{l}_1=-0.785$. No value needs saturating. $\mathcal{l}_2$ has the same range on these product grids.
- $V_{RA_1}\circ\pi_j$ and $V_{RA_2}\circ\pi_j$: look up the M5 pole field at horizon 6 with Stage 1's `fields.py` (multilinear, periodic in angle, pole ghost rows; NaN beyond $R=12$, which cannot occur on this grid). Source: the horizon-6 entry of `VRAsnap_101x102_T10_pole.npz` in `layer1/M5/m5_out/m5_out_V1_pole/`, the file `fields.load()` reads (`config.M5_FIELD`).
- Compute $r_\rho$ and $\tilde r_\rho$ on the host in chunks along $R_1$, then copy to the device. Only the obstacle stays resident; the $V_{RA}$ lookups are not kept.
- Fill the ghost rows of every precomputed array by the mirror rule, last. (Layer 1 evaluates its obstacle literally on the ghost rows; there it is harmless, because the fill after each step overwrites them.)

## 5. Symmetry-reduced domains, staged

Build in three stages. Each stage must pass test K2 against the one before.

1. **Full domain.** Rectangular, simplest. Used for G20, G30 and all correctness tests.
2. **Half domain by reflection $Rf$** (production at G42). $Rf$ negates all four angles: index $k\mapsto(n_\phi-k)\bmod n_\phi$ on each angle axis. Store $\phi_1$ indices $0,\dots,n_\phi/2$ only (both ends are fixed by $Rf$). A stencil reaching $\phi_1$ index $-m$ or $n_\phi/2+m$ reads the stored node with $\phi_1$ index $m$ or $n_\phi/2-m$ and the other three angle indices negated mod $n_\phi$ (valid for $m<n_\phi/2$, which holds for every planned grid; `indexmaps.to_half` covers every case). Rectangular arrays. G42 half: $3.2\times10^9$ stored nodes with the ghost rows, about 12.6 GB per array, about 50 GB for the 4 arrays of §3: fits an 80 GB H100 or 141 GB H200.
3. **Quarter domain, adding attacker exchange $P$** (only needed for G50 on one GPU). Keep pairs with $R_1$-row $\le R_2$-row, packed into one axis of length $N(N+1)/2$ with $N=n_R+3$ rows per pair, ghost rows included (`indexmaps.pack_rr`). A stencil reaching $R_1$-row $>R_2$-row reads the swapped node: exchange the two pairs' $(R,\phi,\psi)$ indices. Compose with the $Rf$ and pole maps. G50 quarter: about $4.8\times10^9$ stored nodes, about 19 GB per array, 77 GB for 4 arrays: H200.

If G50 is not attempted, stage 3 is not built.

## 6. Code layout

Repo folder `layer2/stage4/`. One job per function; Numba device functions for anything called per node. Each per-node routine is written once in plain Python and compiled by its module's `build(dtype, target)`, with target `cpu` (`numba.njit`, fastmath off) or `cuda` (`numba.cuda.jit(device=True)`; `numba-cuda` on PACE). Constants are cast to the build's dtype, so a float32 build does float32 arithmetic only.

| File | Contents |
|---|---|
| `config.py` | Grid presets G20–G50, CFL $=0.75$ (and $0.375$ for K1's 3D solve), march interval 0.25, snapshot times $\tau=2,4,5,6$, $\delta=\Delta R$, the six sets and roles, paths |
| `_jit.py` | The `cpu` and `cuda` decorators the `build` functions use |
| `grid6d.py` | Node coordinates, spacings, per-pair tables $C$, $L/R$, $\alpha_R$, $\alpha_\phi$, $\Delta t$ for a grid, substep counts |
| `indexmaps.py` | Pole ghost source index, $Rf$ map, $P$ map, their composition, half-domain representative, quarter packing; host versions for tests, device versions for kernels |
| `ghosts.py` | Refresh pole ghost rows (full and half layouts; quarter if built); numpy reference and Numba CPU versions |
| `weno5.py` | Left and right WENO5 derivatives along one axis at one node, outer-face extrapolation included |
| `hamiltonian.py` | $H$ for both roles and the clipped Lax–Friedrichs rate $\min(0,\hat H)$ at one node |
| `rhs_kernel.py` | Per-node kernel: six-axis WENO5, $\hat H$, clipped increment $\Delta t\min(0,\hat H)$ (CUDA and CPU variants); CUDA ghost refresh |
| `rk3.py` | One TVD-RK3 step (§3), obstacle, ghost refresh |
| `targets.py` | $\mathcal{l}_{A_i}$, $\mathcal{l}_{B_i}$, the $V_{RA}$ lookups, $r_\rho$, $\tilde r_\rho$, initial value and obstacle for each of the six sets |
| `march.py` | March to $\tau$ in 0.25 intervals, write snapshots, checkpoint and restart, log $\Delta t$, wall time per substep, and $\min$/$\max$ of $V$ |
| `io6d.py` | Atomic writes (temporary file, then rename) of `.npy` arrays plus a JSON sidecar: grid, set, $\tau$, step count, code version, $\Delta t$ |
| `run_set.py` | CLI: `--set {a,ac,ab,abc,abce,abcde} --grid G42 --domain half --device gpu --tau 6 [--restart file]` |
| `ref_hjr.py` | `hj_reachability` 6D dynamics class plus a two-axis pole post-processor, for the G30 reference (test K4) |
| `certify6d.py` | Strict-sign classification with $\delta$, tie class, shares on the full grid and on $R_1,R_2\le10$ |
| `prechecks.py` | The §10 checks on the 3D field: $\max|\mathcal{l}|$, the regression guard and slab per grid (built 2026-11-20) |
| `tests/` | §8: `CRITERIA.md`, one script per test, `run_tests.py` (each test in its own process), `RESULTS.md` |
| `pace/` | `common.sh`, `install_env.sbatch`, `check_gpu.sbatch` + `check_gpu.py`, `submit_setup.sh` (built 2026-11-20); later one job per set and the benchmark jobs |

## 7. Checkpoints, snapshots, outputs

- Snapshots of $V$ at $\tau=2,4,5,6$, in the stored (reduced) layout plus the JSON sidecar. G42 half: about 12.6 GB each.
- Checkpoint every 45 min of wall time: $V$, $\tau$, step count, at a full-step boundary (RK stages are not needed). Keep the last two. Restart resumes exactly.
- Output to `~/scratch/ae8900_layer2_stage4/<grid>/<set>/`. Scratch deletes files untouched for 45 days; copy the four snapshots of record to project space or the laptop.
- The march log records $\Delta t$ (constant), substeps per output interval, wall seconds per substep, and $\min V$, $\max V$, and NaN count every 100 substeps. Stop on NaN.

## 8. Tests, in order

**Pre-register each test's pass criterion in `tests/CRITERIA.md` before running it**, as M5 did. Suggested criteria are given; the build session may tighten them, not loosen them after seeing results. Criteria for U1–U3 and U5 were written and committed to the repo on 2026-11-19 before any run; results are in `tests/RESULTS.md`.

| # | Test | Grid | Suggested pass | Status |
|---|---|---|---|---|
| U1 | Index maps: pole map is an involution and matches `pole.py`'s rule; $Rf$ and $P$ are involutions; composed maps commute as the group $\{1,Rf,P,Q\}$ | any | exact | **pass** 2026-11-19 (with ghost refresh, full and half layouts) |
| U2 | WENO5 along one axis against `hj_reachability`'s WENO5 on random 1D data, periodic and extrapolated ends | 1D | max difference $\le10^{-6}$ relative, float32 | **pass** 2026-11-19 ($4.3\times10^{-7}$) |
| U3 | $H$ and $\hat H$ against a direct min–max over a control grid ($\sigma\in\{-1,1\}$ suffices: bang-bang) | random | $\le10^{-5}$ | **fail on U3.3 only** 2026-11-19; accepted 2026-11-20 (below) |
| U4 | Vectorized $r_\rho$, $\tilde r_\rho$ against `functions()` of `layer2_check_formulation_v03.py` | random | exact sign agreement, values to $10^{-6}$ | |
| U5 | $\Delta t$ matches the formula; WENO5 kernel on a smooth function converges at the expected order | G20, G30 | — | **pass** 2026-11-19 |
| K1 | **Pair 1 only.** Target and obstacle depending on pair 1 only (M5's $\mathcal{l}_1$, $-\mathcal{l}_2$). The 6D result must be independent of pair 2 and equal a 3D `hj_reachability` solve on the same $R$ and angle grid, in float32, with CFL $0.375$ in 3D so the substeps match the 6D ones | G20 | max difference $\le10^{-4}$; 0 certified-sign differences at $\delta$ | |
| K2 | Half domain against full domain, then quarter against half (if built) | G20 | max difference $\le10^{-5}$ | |
| K3 | Symmetry on full-domain solves: $P$ and $Rf$ invariance of each of the six values | G20 | max asymmetry $\le10^{-4}$ | |
| K4 | **Reference.** Custom kernel against `ref_hjr.py` on the same 6D grid, set $\{a\}$ and set $\{a,b,c,e\}$, $\tau=2$ | G30 | max difference $\le10^{-3}$; certified-sign disagreements only within one cell of zero | |
| K5 | Stability: no NaN, $V$ nonincreasing in $\tau$ for every set ($\min(0,\cdot)$ clip) | G30, $\tau=6$ | exact | |

**U3.3, open for Ethan.** The float32 Hamiltonian against the float64 brute force is $3.0\times10^{-5}$ of the pre-registered scale on 1 sample of $10^5$, against a $10^{-5}$ bound. On that sample only $p_{R_2}\neq0$, and $C_2=\cos\phi_2+\cos\psi_2=-1.0\times10^{-3}$ cancels. Its float32 value is off by $3\times10^{-8}$, and the scale weights that row by $|C_2|$ rather than by the size of the summands. Separated from that input rounding, the kernel's own arithmetic is within $2.4\times10^{-7}$ of scale. U3.4 (against `hj_reachability` in float32, $7.4\times10^{-6}$), U3.6 and U3.7 pass. The choice: accept the fail as a property of float32 tables (no code change), or adopt the input-rounding scale ($|\cos\phi_i|+|\cos\psi_i|$ per $R$ row), under which it is $2.3\times10^{-7}$. That is a looser criterion chosen after the result, so the build session did not apply it.

**Disposition, 2026-11-20 (Ethan left it to the build session): accepted as a float32 property; no code change and no change to the criterion.** U3 stays recorded as a FAIL on U3.3. The rest of U3 passes, the kernel's own arithmetic is at round-off, and the same rounding is in any float32 solver, `hj_reachability` included. Changing the scale after the result would have loosened a pre-registered bound.

When K1 is built, its 3D reference builds the `hj_reachability` grid from `grid6d`'s float32 coordinates (or turns x64 off after importing Layer 1's modules), and marches in the same 0.25 intervals.

Formulation v0.4 §8's acceptance tests (regression at $\tau=2$, nesting, bounds as inclusions, simulations, zero band, convergence) run on the production output, in `certify6d.py` and a separate acceptance script. Not part of this build.

## 9. PACE

- **Environment. [Changed 2026-11-20]** A separate environment `s4`, not `hji`: `hji` already has pip-installed JAX and `hj_reachability`, and a later conda install could replace their NumPy. `pace/install_env.sbatch` creates `s4` on a compute node with conda-forge `numba`, `numba-cuda`, `cuda-version=12`, `cuda-nvcc`, `cuda-nvrtc`, then pip `hj_reachability==0.7.0` (pulls JAX, CPU), then runs the unit tests in it; `pace/check_gpu.sbatch` follows. `bash pace/submit_setup.sh` submits both. Numba's built-in CUDA target is deprecated in favor of the separate `numba-cuda` package; install that. Record the versions in PACE_Setup §3. Check `numba.cuda.is_available()` and one trivial kernel in a test job. `hj_reachability` on GPU for K4 still needs JAX's CUDA build; add it to `s4` by pip if it fits, otherwise an `hjr-gpu` environment, and note it.
- **GPU requests. [RESOLVED 2026-11-20]** The gres types, from `sinfo -o "%P %G"` on `login-phoenix-gnr-2`, are lowercase: `--gres=gpu:a100:1`, `--gres=gpu:h100:1`, `--gres=gpu:h200:1` (partitions `gpu-a100`, `gpu-h100`, `gpu-h200`). Others on Phoenix: `v100`, `rtx_6000`, `l40s`, `rtx_pro_6000_blackwell`. PACE's guide writes `A100`; use the `sinfo` spelling. From PACE's H200 announcement: L40S jobs need the `embers` QOS, and the H200 and L40S nodes run RHEL 9. Rates: H100 and H200 \$0.673 per GPU-hour, A100 \$0.2891.
- **Benchmark (before Nov 28).** On `embers`: each device (A100, H100, H200, and a 24-core CPU node), G30 and G42 half domain, one set, 3 warm-up substeps (excluded, along with JIT), then 50 timed substeps. Report seconds per substep, ns per node per substep, peak memory. Extrapolate with the compute plan's formula; $n_{\text{sub}}$ is in §2.
- **Go/no-go for G50 on Nov 28.** Upgrade only if the upper-end estimate is $\le12$ GPU-hours per set and the quarter domain (§5 stage 3) passes K2.
- **Production.** Six `inferno` jobs, one per set, G42 half domain, $\tau=6$. Then the second grid (G50 if it passed, otherwise G30). Then the $\tau$-convergence run, 6 to 9 or 12, on one or two sets at G42, restarted from the $\tau=6$ checkpoint.
- **Fallback, in order:** G42 + G30; then an anisotropic second grid ($n_R=31$, $n_\phi=50$); then sets $\{a,b\}$ and $\{a,c\}$ first. If the kernel itself slips past Nov 30: `ref_hjr.py` at G30 for all six sets.

## 10. Tolerance, outer face, and checks before production

- **$\delta=\Delta R$**, Layer 1's and Stage 1's rule: 0.393, 0.296, 0.238 on G30, G42, G50. Sweep $\delta\in\{0,0.5,1,2\}$ cells. Expect a tie band of order 15–20% of states at one cell; it is resolution, and two grids show whether it shrinks. Comparisons with 3D fields use the 6D $\delta$ on both sides.
- **Outer face.** Shares are reported on the full grid and on $R_1,R_2\le10$ (v0.4 §9 item 13). In the regression slab ($R_2>10.14$ at $\tau=2$) $V$ should not depend on $R_2$: report $\max|\partial V/\partial R_2|$ there.
- **Three one-line checks on the 3D field before production:**
  1. $\max|\mathcal{l}|<10$ on $R\le12$ (v0.4 §3). **Done 2026-11-19:** 9.000 on all four grids (§4).
  2. Regression guard at the 6D $\delta$: $V_{RA_1}>\delta$ and $V_{RA_2}>\delta$ on all of $R\ge6.14$. Not guaranteed at $\delta=0.296$; if it fails, move the slab to $R_2>4+R_*(\delta)$ and check rows remain below 12. **Run 2026-11-20 (`prechecks.py`, horizon-6 snapshot of `VRAsnap_101x102_T10_pole.npz`): fails on every grid, so the fallback slab applies.** The zero edge of $\{V_{RA_1}\le0\}\cup\{V_{RA_2}\le0\}$ is at $R=6.03$, inside 6.14, and beyond it the field rises at about $0.45$ per unit $R$ (close to the `sdist` slope $1/\sqrt5$). So $\min V$ on $R\ge6.14$ is $0.0034$, and the guard could hold only for $\delta\lesssim0.003$. Outer radius $R_*(\delta)$ and the $\tau=2$ slab $R_2>4+R_*(\delta)$: G20 7.343 / 11.343 (2 rows); G30 6.985 / 10.985 (3 rows); **G42 6.746 / 10.746 (5 rows)**; G50 6.627 / 10.627 (6 rows). Every grid keeps rows below 12, so §8 item 1 of Formulation v0.4 runs on these slabs, with each grid's own $\delta$. Item 1's own threshold (10.14) is not used for 6D.
  3. The outer-face condition of the M5 pole solve (§3). **Done 2026-11-19:** linear extrapolation at both $R$ ends.

## 11. Files the build session needs from the repo

All paths are relative to the repo root, `Two_Target_Pursuit_Missile/` (located 2026-11-19).

| File | Why |
|---|---|
| `layer1/common/ell.py` | $\mathcal{l}_1$ with `sdist` weighting |
| `layer1/common/hji.py` | Layer 1's shared grid and solver helpers, which `reach_avoid.py` builds on |
| `layer0/common/barrier.py` | `BETA`, `A1`, `B1`, `RBAR0`, which `ell.py` imports |
| `layer1/M5/pole.py` | Pole ghost-row rule and post-processor |
| `layer1/M5/reach_avoid.py` | Exact update order, boundary conditions, solver settings, sign conventions |
| `layer1/M5/run_m5_pole.py` | How the pole solves of record were invoked (grids, horizons, flags) |
| `layer1/M5/sim_m5.py` | Imported by `pole.py` and `fields.py` |
| `layer2/stage1/fields.py` | $V_{RA}$ lookups |
| `.venv/Lib/site-packages/hj_reachability/` (version 0.7.0, the laptop's venv): `finite_differences/upwind_first.py`, `artificial_dissipation.py`, `time_integration.py`, `solver.py`, `boundary_conditions.py`, `dynamics.py`, `grid.py` | WENO5 constants, Lax–Friedrichs, RK3, step control, extrapolation, affine-dynamics bounds. On PACE the same package is in the `hji` environment. Byte-identical to PyPI's 0.7.0 (checked 2026-11-19) |
| `layer1/M5/m5_out/m5_out_V1_pole/VRAsnap_101x102_T10_pole.npz` (177 MB) | The continuation field: horizon-6 snapshot. `VRA_101x102_T6_pole.npy` in the same folder is the horizon-6 field alone. Use whichever Stage 1's `fields.py` loads. `VRAsnap_101x102_T12_pole.npz` (horizon 12) is also there now |

## 12. Schedule

| Dates | Step |
|---|---|
| Nov 19–22 | `config`, `grid6d`, `indexmaps`, `ghosts`, `weno5`, `hamiltonian`; tests U1–U3, U5. **Built and run 2026-11-19:** U1, U2, U5 pass; U3 fails on U3.3 only (§8) |
| Nov 22–25 | `rhs_kernel` (CPU, then CUDA), `rk3`, `march`, `io6d`, `targets`; tests U4, K1–K3 |
| Nov 25–27 | `ref_hjr.py`; test K4, K5; half domain |
| Nov 26–28 | Benchmarks; go/no-go for G50 (and quarter domain only if go) |
| Nov 28–29 | Pre-production checks (§10); smoke run of all six sets at G30 |
| Nov 30–Dec 4 | G42 production, six sets in parallel |
| Dec 4–6 | Second grid; $\tau$-convergence |
| Dec 6–7 | Acceptance tests (v0.4 §8) |
