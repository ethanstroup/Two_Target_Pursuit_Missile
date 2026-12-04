# Layer 2 — Stage 2 criteria: measuring the gap

**AE 8900 · 2026-11-28 · Ethan Stroup**
**Status:** pre-registered. Written after the decisions of 2026-11-27 and before any Stage 2 code ran. Bars may be tightened later, never loosened.
**Parents:** `Overview/Layer2/Layer2_Roadmap_2026-11-13.md` §5, `Overview/Layer2/Layer2_Stage1_2026-11-16.md`, `Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo) §3, `Overview/Layer2/Layer2_StateReduction_2026-11-05.md` §4.5, `Overview/Layer2/Layer2_Formulation_2026-11-17.md` (v0.4) §5.2, §7, §8, `Overview/Layer2/Layer2_Stage4_Decisions_2026-11-19.md` §10.
**Code:** `layer2/stage2/`, which reuses `layer2/stage1/` (`fields`, `flags`, `certify`, `sample`, `checks`, `run_stage1`; `sim2v1` and `spot` for the hold test).
**Amended 2026-11-28, after smoke runs on the $51\times52$ field and before any run on $101\times102$ or $201\times204$:** C3(b) stated exactly for $V_R$, which changes sign through the pole; §5 states that the tracker clamps $R$ as the simulator does and that $\Sigma'_1$ uses the remaining horizon. No bar changed.

---

## 0. What Stage 2 does

Stage 1 labels each 6D state IN, OUT, TIE or UNKNOWN for each carried set. Stage 2 measures the UNKNOWN class (the gap) on a large sample, records where it lies, and tests where cooperation can start. Nothing is solved. Every number comes from stored 3D fields.

## 1. Decisions (Ethan, 2026-11-27)

| # | Decision | Choice |
|---|---|---|
| D1 | Field that plays $U_i$ | $U_i=V_{RA_1}(\pi_i(x),\tau)$. The seed criterion is derived for this field, for the bandit-death event $\{a,b,d\}$ (BanditBounds §3: Lemma 3, hypothesis E4). The single-target $V_1$ is not used |
| D2 | Population of record | the $\{a,b\}$ gap at $\tau=6$. $\{a,b\}$ and $\{a,b,d\}$ differ only by d, which needs a tie, so they differ only on zero level sets (Formulation §5.2). Stage 1 gives them the same labels: T1 certifies both, B2 excludes both. The $\{a\}$ gap is a heuristic, reported in two parts (§2.2) |
| D3 | Equal-margin band | $\lvert U_1-U_2\rvert\le c\,\delta$; $c=1$ of record; sweep $c\in\{0.25,0.5,1,2,4\}$ |
| D4 | Pass bars | the hold test (§5) and the Stage 4 enrichment test (§6). Location results are report-only |
| D5 | Grids | the $101\times102$ pole field is the grid of record, the only one with tubes. $201\times204$ is report-only (§7) |
| D6 | Sample, horizons, tolerance | $10^6$ states, seed 1127; $\tau=6$ of record, $\tau=4$ report-only; $T_c=6$; $\delta$ one cell, $0.1194$ |
| D7 | Checks | Stage 1's S1–S3 and S5 rerun; Stage 1's shares reproduced; new derivative, mirror-formation and invariance checks. No spot runs, since Stage 2 issues no certificate |

**Why $\tau=6$.** T1 reads $\text{win}$ at $\min(\tau,T_c)=6=\tau$, so $U_i$ is read at the horizon of the row that defines the gap.

**What is not proved.** BanditBounds §3 has had no checking session. Theorem 2 (equal margin) and Proposition 5 (the seed criterion) are arguments; the criterion's algebra is checked by script. Theorem 3, that plays pass near the seed set, is conditional on a cited principle (Formulation §9 item g). A pass here is evidence for §3 on this grid, not a proof.

## 2. Definitions

### 2.1 Sample and labels

- $10^6$ 6D states, each two independent uniform states of $\Omega$ in the chart (`sample.sample_pairs`), seed 1127.
- Labels from `certify.certify` on `VRAsnap_101x102_T12_pole.npz` with the three tubes of Stage 1 (B1–B3), $T_c=6$, $\delta=0.1194$, at $\tau=4$ and $\tau=6$. The labeling is Stage 1's, unchanged.

### 2.2 Populations, at each $\tau$

| Name | Definition | Status |
|---|---|---|
| $G_{ab}$ | label UNKNOWN for $\{a,b\}$ | of record at $\tau=6$ |
| $G_a^{V}$ | UNKNOWN for $\{a\}$, with $\text{win}_1(\tau)$ and $\text{win}_2(\tau)$ both FALSE | the part §3 speaks to |
| $G_a^{P}$ | UNKNOWN for $\{a\}$, the rest: some $\text{win}_i(\tau)$ TRUE or TIE | partner protection ($A_i$ can win alone, $A_j$ is not certified safe). §3 does not cover it |
| $G_{ac}$, $G_{abc}$ | UNKNOWN for the avoid sets | report-only |

On $G_{ab}$ both $\text{win}_i(\tau)$ are FALSE, so $U_i>\delta$ for both pairs and $\tilde V>\delta$. That holds at $\tau=4$ too, since T1 reads $\min(4,6)=4$.

### 2.3 Pair values, derivatives, Hamiltonian

For $V=V_{RA_1}(\cdot,\tau)$, the stored snapshot with its ghost rows:

- $U_i=V(\pi_i(x))$ and $\tilde V=\min\{U_1,U_2\}$, by Stage 1's lookup (`fields.v_ra1`).
- **Partials on the grid.** $V_{\phi_1}$ and $V_{\phi_2}$ by M5's `angular_partials` (central, periodic). $V_R$ by central differences on every interior row, ghost rows included, and one-sided on the first and last rows. Each is then looked up by the same multilinear rule. For pair $i$: $U_{i,R}=V_R(\pi_i(x))$, $U_{i,\phi}=V_{\phi_1}(\pi_i(x))$, and the bandit-angle derivative $U_{i,\psi}=V_{\phi_2}(\pi_i(x))$.
- **Pair Hamiltonian** (Formulation §2, one pair, the attacker minimizing), with $L_i=(\sin\phi_i+\sin\psi_i)/R_i$:
$$H_i=-U_{i,R}\,(\cos\phi_i+\cos\psi_i)+(U_{i,\phi}+U_{i,\psi})\,L_i-\lvert U_{i,\phi}\rvert+\lvert U_{i,\psi}\rvert,\qquad s_i=H_i^+=\max\{0,H_i\}.$$
For a converged field, $s_i>0$ only where $U_i=\mathcal{l}_1(\pi_i(x))$ (BanditBounds §3.5).

### 2.4 Features, per state and per $\tau$

| Feature | Definition |
|---|---|
| $R_1$, $R_2$ | the ranges |
| $\Delta$ | $\psi_1-\psi_2$, wrapped to $[-\pi,\pi)$; compared with $2\beta=\pi/2$ |
| $d_Q$ | distance to the mirror formation $\{R_1=R_2,\ \phi_2=-\phi_1,\ \psi_2=-\psi_1\}$, the fixed set of $Q$: $d_Q=\lVert\pi_1(x)-Rf\,\pi_2(x)\rVert/\sqrt2$, with $R$ in units of $\Delta R$, angles in units of $\Delta\phi$, and angle sums wrapped. (The 2026-11-27 proposal wrote $\tfrac12$; $1/\sqrt2$ is the distance to the fixed set) |
| equal margin | $m=\lvert U_1-U_2\rvert/\delta$ |
| opposite demand | $U_{1,\psi}\,U_{2,\psi}<0$ |
| seed rate | $\rho^*$, below |
| demand ambiguity (kink proxy) | at the node nearest $\pi_i(x)$, the forward and backward differences of $V$ in $\phi_2$ have opposite signs, for either pair. Report-only |
| frozen at target | $\lvert U_i-\mathcal{l}_1(\pi_i(x))\rvert\le\delta$, per pair. Report-only |

**Seed rate.** With $a=\lvert U_{1,\psi}\rvert$ and $b=\lvert U_{2,\psi}\rvert$,
$$\rho^*=\begin{cases}\max\Big\{0,\ \dfrac{2ab-b\,s_1-a\,s_2}{a+b}\Big\}, & U_{1,\psi}U_{2,\psi}<0,\\[1.2ex] 0, & \text{otherwise.}\end{cases}$$
This is $\max\big\{0,\ \min_{\sigma_B\in[-1,1]}\max_i\big(\lvert U_{i,\psi}\rvert-U_{i,\psi}\,\sigma_B-s_i\big)\big\}$: against the team's best control, the slowest rate at which one turn rate must give up margin on some pair (BanditBounds §3.5's rate formula). $\rho^*>0$ exactly when the signs are opposite and $s_1/a+s_2/b<2$, which is BanditBounds' seed criterion at differentiable points.

**Bands.** $E_c=\{m\le c\}$. The seed band is $\Sigma_c=E_c\cap\{\rho^*>0\}$. The strong seed band $\Sigma'_c=E_c\cap\{\rho^*\tau>\delta\}$ keeps only seeds that can drain one cell within the horizon. $\Sigma'_c$ is report-only.

## 3. Report-only outputs

1. **Gap table.** Shares of IN, OUT, TIE and UNKNOWN for each carried set, at $\tau=4$ and $6$, with binomial standard errors.
2. **Population sizes** of §2.2.
3. **Location.** For $G_{ab}$ at $\tau=6$, with the same tables for $G_a^V$, $G_a^P$, $G_{ac}$, $G_{abc}$ and the whole sample for reference. Bins fixed here:
   - $R_1$, $R_2$: 24 bins of $0.5$ on $[0,12]$, joint and marginal; also $\min$ and $\max$ of the two;
   - $\lvert\Delta\rvert$: 36 bins of $5°$, and the share with $\lvert\Delta\rvert\le2\beta$;
   - $d_Q$ in cells: edges $0,1,2,4,8,16,32,64,\infty$;
   - $m$: edges $0,0.25,0.5,1,2,4,8,16,\infty$;
   - opposite demand: yes or no;
   - $\rho^*$: exactly $0$, then edges $0,0.03,0.1,0.3,1,3,\infty$;
   - the shares of $\Sigma_c$ and $\Sigma'_c$ for every $c$ of the sweep, and the kink-proxy share inside $\Sigma_1$.
4. **Tolerance sweep** at $\tau=6$, $\delta\in\{0.5,1,2\}$ cells, the band scaled with $\delta$: the gap shares, the size of $G_{ab}$, and the share of $\Sigma_1$.
5. **Slack.** In $G_{ab}$ at $\tau=6$, the median of $s_i/\lvert U_{i,\psi}\rvert$ on frozen-at-target pairs and on the rest. Expected: near $0$ off the frozen pairs.

## 4. Checks with bars

| # | Check | Pass if |
|---|---|---|
| C1 | **Stage 1 reproduced.** The 48 shares (6 sets × in, out, tie, unknown × 2 values of $\tau$) against `layer2/stage1/stage1_out/stage1_101x102.json` ($n_1=10^5$) | every share within 3 combined standard errors $\sqrt{\bar p(1-\bar p)(1/n_1+1/n_2)}$, $\bar p$ pooled. One share between 3 and 4 is a warning, not a failure (with 48 shares, the expected count beyond 3 is $0.13$) |
| C2 | **Stage 1's set checks** on the Stage 2 sample, both $\tau$: S1 swap, S2 reflection and S5 IN-and-OUT conflicts on all $10^6$ states; S3 far-$R_2$ limit on 50,000 states | 0 each |
| C3 | **Derivative lookups.** (a) At real nodes the lookup returns the central difference itself. (b) The ghost rows of each angular partial are the mirrored real rows; $V_R$ changes sign through the pole, so its ghost rows 1 and 2 are the negated mirror of real rows 4 and 3 (ghost row 0 is one-sided, and no lookup at $R\ge0$ reads it). (c) At $10^5$ random states with $1\le R\le12-2\Delta R$, each partial's lookup equals the central difference of the value lookup at steps $\pm\Delta\phi$ (angles) or $\pm\Delta R$ ($R$); for multilinear interpolation on a uniform lattice this is an identity. (d) $\rho^*$'s closed form against a scan of 2001 values of $\sigma_B$, on $10^5$ random inputs | (a) relative difference $\le10^{-6}$; (b) exactly 0; (c) $\le10^{-5}(1+\lvert\text{partial}\rvert)$; (d) $\le10^{-3}(a+b)$, and the same sign class wherever the scan is beyond $10^{-3}(a+b)$ of 0 |
| C4 | **Mirror formation.** $10^5$ states with $\pi_1$ uniform in $\Omega$ and $\pi_2=Rf\,\pi_1$, both $\tau$. There $U_1=U_2$, $U_{1,\psi}=-U_{2,\psi}$, $U_{1,\phi}=-U_{2,\phi}$, $U_{1,R}=U_{2,R}$ and $H_1=H_2$ hold exactly for a reflection-symmetric field. Let $e_T=\max\lvert V-V\circ Rf\rvert$ on real rows (`checks.reflection_field_error`) | $\max\lvert U_1-U_2\rvert\le e_T+10^{-6}$; each angular identity $\le e_T/\Delta\phi+10^{-5}$ and the $R$ identity $\le e_T/\Delta R+10^{-5}$; $\max\lvert H_1-H_2\rvert\le e_T\big(2/\Delta R+(2L_{\max}+2)/\Delta\phi\big)+10^{-5}$ with $L_{\max}=2/0.45$; opposite demand on at least $99.9\,\%$ of the states with $\lvert U_{1,\psi}\rvert>10^{-6}$ |
| C5 | **Feature invariance**, on $10^5$ states of the sample, both $\tau$: under the swap $P$ and under reflection of both pairs, $m$, $\rho^*$, opposite demand and the band flags | swap: $m$ and $\rho^*$ equal to relative $10^{-12}$, flags identical except within $10^{-12}$ of a threshold. Reflection: flags identical except where $m$ is within $2e_T/\delta$ of $c$ or $\rho^*$ within $10^{-4}$ of 0 |

## 5. Hold test (pre-registered bar)

**Question.** Off the seed set, can one nose hold $\tilde V$? Proposition 5 says yes: wherever a point is not a seed, one turn rate holds both margins, and at a seed the bandit must give up margin at rate $\rho^*$. So a bandit that holds the binding margin should lose $\tilde V$ only in the seed band.

**Bandit.** Stage 1's "avoid the greater threat", `sim2v1.bandit_greedy('avoid', tau)`. Every step it flies the 1v1 avoid law on the pair with the smaller $V_{RA_1}$, read at the snapshot nearest the remaining horizon $\tau-t$. Off the equal-margin set it holds the binding margin. At equal margin it chatters between the two laws, which approximates Proposition 5's intermediate turn rate. **Controls:** Stage 1's zero and random bandit laws, which hold nothing.

**Starts and team laws.** 1000 states drawn without replacement from $G_{ab}$ at $\tau=6$ (rng seed 1128). Each start is run against Stage 1's seven team laws (`spot.B1_TEAM_LAWS`, with $A_1$ as "$i$") at horizon $\tau=6$. That is 7000 runs per bandit law and 21,000 in all, with `sim2v1.rollout`, $\Delta t=2\times10^{-3}$ and $T_c=6$.

**Tracking.** While both attackers are alive, at every step:
- $U_i(t)=V_{RA_1}(\pi_i(x(t)),\tau-t)$, linear in horizon between stored snapshots, and $\tilde V(t)=\min_iU_i(t)$;
- the class of the state: $\Sigma_1$, $E_1\setminus\Sigma_1$, or off $E_1$. Partials and $H_i$ come from the snapshot nearest $\tau-t$, and $s_i$ and $\rho^*$ are as in §2. The strong band $\Sigma'_1$ uses the remaining horizon, $\rho^*(\tau-t)>\delta$.

Lookups clamp $R$ to the grid, as the simulator's value laws do, so a run past $R=12$ reads the edge row; such runs are counted separately.

Each step's net change $\tilde V(t_n)-\tilde V(t_{n+1})$ is credited to the class at $t_n$. Per run this gives $D_\Sigma$, $D_E$ and $D_O$, which sum to $D=\tilde V(0)-\tilde V(t_{\text{last}})$.

**Killing run.** A run whose outcome is a, b or d at the 2v1 first touch: the bandit dies at $t_e$, and no single loss was seen before. Its seed-band share is $f_\Sigma=D_\Sigma/D$.

| # | Bar | Pass if |
|---|---|---|
| H1 | enough killing runs under the hold law | at least 50. Otherwise the test is **inconclusive**: neither a pass nor a fail |
| H2 | the hold law loses $\tilde V$ in the seed band | $f_\Sigma\ge0.5$ in at least $80\,\%$ of its killing runs |
| H3 | the statistic can fail: the zero and random bandits | for each control with at least 50 killing runs, its median $f_\Sigma$ is at most half the hold law's median $f_\Sigma$. A control with fewer is reported and not scored |

**Report-only.** The distributions of $D_E/D$ and $D_O/D$; the prediction is that both are small, and $D_E$ tests the opposite-demand half of the criterion. Kill rates per bandit law and per team law. $f_\Sigma$ with $\Sigma'_1$ and with $c=0.5$ and $2$. Runs with $D\le0$. Runs past $R=12$, counted separately as in Stage 1.

**Reading.** H2 failing with H1 met is evidence against Proposition 5 on this grid, or against the greedy law as a stand-in for the holding bandit. H3 failing means the seed band is too large to localize anything.

## 6. Stage 4 enrichment (pre-registered here, scored in Stage 4)

**Sample.** The $G_{ab}$ states at $\tau=6$ from the Stage 2 sample, with their coarse features, saved in `layer2/stage2/stage2_out/stage2_101x102_sample.npz` (the whole sample with labels and features; not committed).

**Labels.** Stage 4's label for $\{a,b\}$ at $\tau=6$ on its grid of record (G42, $\delta_{6D}=\Delta R=0.296$): strict sign of $V_Q^{\mathrm{II}}$ beyond $\delta_{6D}$, read at each saved state by Stage 4's lookup. A **cooperation state** is a $G_{ab}$ state that Stage 4 labels IN.

| # | Bar | Pass if |
|---|---|---|
| E1 | enough cooperation states | at least 100. Otherwise inconclusive |
| E2 | enrichment in the seed band | $P(\Sigma_1\mid\text{cooperation})\ge2\,P(\Sigma_1\mid G_{ab})$ |
| E3 | the cooperation share falls with $m$ | over the bins $[0,1)$, $[1,2)$, $[2,4)$, $[4,\infty)$, the share in $[0,1)$ is at least twice the share in $[4,\infty)$, and no bin's share exceeds the previous bin's by more than 2 binomial standard errors |

**Report-only.** The same on Stage 4's second grid; with $\Sigma'_1$ and with $c\in\{0.5,2\}$; the $\rho^*$ distribution of cooperation states; $G_a^V$.

**Caveat.** The features come from the coarse 3D field at $\delta=0.1194$. The labels come from a 6D grid with 5.25 cells across $\beta$ and an expected tie band of 15–20 % (Stage 4 decisions §10). A weak result may be resolution.

## 7. Fine grid (report-only)

1. **Features on the same states.** The $10^6$ states are read again from `VRAsnap_201x204_T12_pole.npz` at $\tau=4$ and $6$. On $G_{ab}$ (coarse labels), report $P(\text{fine}\mid\text{coarse})$ and $P(\text{coarse}\mid\text{fine})$ for the sign of $U_{i,\psi}$, opposite demand and $\Sigma_1$. The band uses the coarse $\delta$, so its absolute width is the same on both grids. Also report the distribution of $m^{\text{fine}}-m^{\text{coarse}}$.
2. **Team-side replicate.** Stage 1's team rows on the fine field at $\tau=6$ with one fine cell, $\delta=0.0599$, against the coarse team side at $\delta=0.0597$ (half a coarse cell): the shares of states not IN and not TIE on the team side, as in Stage 1 §5b.

## 8. What would be a real problem

- Any of C1–C5 failing.
- A $G_{ab}$ state with $\tilde V\le\delta$, which is impossible by construction.
- H2 failing with H1 met, or the hold law losing more of $\tilde V$ off the band than in it.

## 9. How to run

- `python run_stage2.py` from `layer2/stage2/`, jax-free: labels, features, the gap table, §3, C1–C5 and §7. `--quick` uses $2\times10^4$ states; `--grid 51x52` is the smoke grid (horizon 6 only, no tubes); `--no-fine` skips §7.
- `python hold_test.py`: §5. It imports jax through `sim2v1`; set `$env:LAYER1_POLE = "1"` as for Stage 1's spot runs. On Windows an Application Control policy can block jaxlib's DLLs.
- `python plot_stage2.py <json>`: the §3 histograms as PDF, written to the folder it is launched from.
- Outputs go to `layer2/stage2/stage2_out/` and are not committed: `stage2_<grid>.{log,json}`, `stage2_<grid>_sample.npz`, `hold_<grid>.{log,json}`.

## 10. What Stage 2 does not test

- BanditBounds §3's proofs. Stage 2 gives evidence on one grid.
- Kinks, beyond a proxy.
- Cooperation itself. The gap is an upper bound on it, and cooperation is first measured in Stage 4.
- The partner-protection part of the $\{a\}$ gap, and the avoid-set gaps (report-only).
- States with either range beyond $R=12$.
