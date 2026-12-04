# Layer 2 — Stage 3 criteria: long-range escape, the $2\beta$ question, and the two slices

**AE 8900 · 2026-11-30 · Ethan Stroup**
**Status:** pre-registered. Written after the decisions of 2026-11-30 and before any Stage 3 code ran. Bars may be tightened later, never loosened. The scratch checks of Appendix B ran before this doc; they tested the analysis and set no bar.
**Amended 2026-11-30, before any Stage 3 code ran (Ethan):** Stage 3 is self-contained and builds only on Stages 1 and 2 (D4). The first version's tests on the 6D solve (its §7: M1, M2, S1, E4a, E4b) moved unchanged to `Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md`. No Stage 3 bar changed.
**Corrected 2026-11-30, after the first smoke run:** the report-only size estimate of B4 (§2.2, Appendix B) was off by an arithmetic slip: about 9.6 % of the sample, not 8 %. No bar is affected.
**Scored 2026-11-30:** every check of §6 passed. Results: `Overview/Layer2/Layer2_Stage3_2026-11-30.md`.
**Parents:** `Overview/Layer2/Layer2_Roadmap_2026-11-13.md` §6, `Overview/Layer2/Layer2_Stage2_2026-11-30.md`, `Overview/Layer2/Layer2_Stage2_Criteria_2026-11-28.md`, `Overview/Layer2/Layer2_StateReduction_2026-11-05.md` §2–§3, `Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo) §3, `Overview/Layer2/Layer2_Formulation_2026-11-17.md` (v0.4) §2, §4.2, §7, §8.
**Code:** `layer2/stage3/`, reusing `layer2/stage1/` (`fields`, `flags`, `certify`, `sim2v1`, `spot`) and `layer2/stage2/` (`features`, `seed`, `derivs`, the sample file).

---

## 0. What Stage 3 does

Roadmap §6 lists two slices and two analytic questions. Stage 3 answers them from the 3D fields and the sample of Stages 1 and 2, and by analysis. It reads no 6D solve, and it closes on its own checks (§6). Where a question is about the 6D value itself (the shape of $V$ across a slice), Stage 3 states its prediction (§4.2, §4.3) and leaves the test to the stage that has a 6D value.

| Part | Content |
|---|---|
| A | Long-range escape from one opponent (LR1) and from both attackers (LR2): proofs, a new bandit row B4 on the Stage 2 sample, checks |
| B | The $2\beta$ question: Thales identity, formation flight, simple motion, the pincer angle; a precise statement of what is open |
| C | Mirror formation: 3D maps of labels, seeds and B4; the bandit's decision there |
| D | Stacked attackers: 3D maps; no seeds there |

## 1. Decisions (Ethan, 2026-11-30)

| # | Decision | Choice |
|---|---|---|
| D1 | Scope | all four parts, A–D |
| D2 | Gap record | Stage 2's $G_{ab}$ stays the population of record, and E1–E3 are unchanged. The gap trimmed by B4, $G_{ab}^{LR}$, is reported alongside it |
| D3 | $2\beta$ compute | the $2\beta$ result is analytic; the 6D set from which the team holds $\lvert\Delta\rvert>2\beta$ is not solved |
| D4 | Self-contained (amended the same day) | Stage 3 builds only on Stages 1 and 2 and closes on §6. Its tests on the 6D solve live in `Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md` |
| D5 | Grids, horizons, tolerances | Stage 2's conventions. 3D field of record: the $101\times102$ pole field with its tubes. $\tau=6$ of record, $\tau=4$ report-only, $T_c=6$, $\delta=0.1194$. Sample: Stage 2's $10^6$ states from `stage2_101x102_sample.npz`. The slices are not run on $201\times204$: their labels are the 1v1 labels (§4) |

**What is not proved.**
- LR1 and LR2 (§2) are proved in a few lines each (Appendix A). By the project's tags they are [UNVERIFIED] until a checking session reviews them. Run a referee prompt before the Stage 3 record calls them [CHECKED].
- The scratch simulations of Appendix B are [SCRIPT].
- The ridge analysis of §4.2 rests on BanditBounds §3, itself [UNVERIFIED], and on a drain model that is a heuristic. It only sets the direction of §4.2's prediction.

## 2. Long-range escape (part A)

**Notation.** $\bar R_0=3+\pi$ is the largest range of any target set. With the `sdist` weights each target function satisfies $\mathcal{l}\ge(R-\bar R_0)/\sqrt5$ outside it (`fields.py`, far-field rule). The **escape radius**
$$\kappa(\delta)=\bar R_0+\sqrt5\,\delta$$
is the range beyond which the opponent's target function exceeds $\delta$: $\kappa=6.409$ at $\delta=0.1194$.

### 2.1 LR1: one player escapes one opponent

For a pair state $y=(R,\phi_1,\phi_2)$, the escaping player has angle $\chi$: $\chi=\phi_1$ for player 1 and $\phi_2$ for player 2, and $\chi=0$ means pointing at the opponent. Let $\alpha_0=\pi-|\chi|$ and
$$M_1(y;\chi)=R-(\alpha_0-\sin\alpha_0).$$

**Lemma LR1.** If $M_1>\kappa(\delta)$, the escaping player has an open-loop control under which $R(t)>\kappa(\delta)$ for all $t\ge0$, against every measurable control of the opponent. So it never touches the opponent's target set, with margin $\delta$, at any horizon. [UNVERIFIED: Appendix A.1, no checking session]

- **The control:** $\sigma=s_0$ on $[0,\alpha_0)$ and $\sigma=0$ after, with $s_0=\operatorname{sign}\chi$ ($+1$ at $\chi=0$). The player turns to the away-direction fixed at $t=0$, then flies straight.
- **The threshold** runs from $\kappa$ (already flying away) to $\kappa+\pi=9.55$ (pointing at the opponent).
  - ColdReview F7.7 sketched a draw beyond "about $\bar R_0+2\pi\approx12.4$, plus a small correction", allowing a closing speed of 2 over a half turn. It listed the sketch as suspected, to be settled by "a short worst-case calculation".
  - LR1 is that calculation. Its loss is at most $\pi$, because during the turn the escaper's own velocity already opens along the away-direction.
- **What it gives.** Apply LR1 to each role of a pair. Every pair state with $R>\kappa+\pi$ is then a certified 1v1 draw at every horizon: $V_{RA_1}(y,T)>\delta$ and $V_{RA_2}(y,T)>\delta$, in either information pattern, because each guarantee is open loop. In the 2v1:
  - $A_i$ escapes ⇒ $A_i$ is never killed ⇒ $\{a,b,c,e\}$ and $\{a,b,c,d,e\}$, at every horizon (T4 with no horizon condition);
  - both escape ⇒ $\{a,c\}$ and $\{a,b,c\}$ (T2);
  - continuation states beyond $R=12$, which Formulation v0.4 §4.2 and h4 leave as [HYP], are certified draws, since every one has $R>9.55$.
- **On the Stage 2 sample** LR1 enters as three rows: T2L, T4L and T5L. Each is T2, T4 or T5 with "$A_i$ escapes" in place of a grid safe flag, and they close upward as Stage 1's rows do.
  - They should add few or no IN labels. At horizon 6 the grid's $\text{safe}_i$ already holds at every $R>R_*(\delta)=6.388$, and from horizon 6 to 12 only 52 nodes of $\Omega$ leave the certified-safe set. Any IN labels they do add are reported.
  - Their main use is as checks of the field (C-L1) and of the labels (C-L2).

### 2.2 LR2: the bandit escapes both attackers

For a 6D state $x$, take a direction $\theta\in(-\pi,\pi]$ in the bandit's body frame. It is measured counterclockwise in the $(\xi,\eta)$ chart of Formulation §2, so $\sigma_B=+1$ turns toward $\theta>0$. Let
$$h_i(\theta)=-R_i\cos(\psi_i+\theta),\qquad M_B(x,\theta)=\min_i h_i(\theta)-\big(|\theta|-\sin|\theta|\big),\qquad M_B(x)=\max_\theta M_B(x,\theta).$$
$h_i(\theta)$ is how far $A_i$ is behind the bandit along $\theta$, and $|\theta|-\sin|\theta|$ is the most the turn to $\theta$ can cost.

**Lemma LR2.** Suppose $M_B(x,\theta^*)>\kappa(\delta)$ for some $\theta^*$. Then the bandit's open-loop control, $\sigma_B=\operatorname{sign}\theta^*$ on $[0,|\theta^*|)$ and $0$ after, keeps $R_i(t)>\kappa(\delta)$ for both attackers and all $t\ge0$, against all team controls. The bandit is never killed. [UNVERIFIED: Appendix A.2, no checking session]

- **Row B4.** $\text{B4}(x)=\text{TRUE}$ when $M_B(x,\theta^*)>\kappa(\delta)$ for the best $\theta^*$ on a grid of 3601 directions, and FALSE otherwise. The certificate is stated for the $\theta^*$ actually used, so the row is sound however coarse the grid is. B4 has no TIE value, because the margin $\delta$ is already inside $\kappa$.
- **What B4 excludes.** Outcomes a, b and d need the bandit dead, so B4 certifies OUT for $\{a\}$ and $\{a,b\}$, and for the not-carried $\{a,b,d\}$, at every horizon. The bandit's guarantee is an open-loop signal, which is a nonanticipative strategy. So it excludes the response-pattern set too, with no value equality. B4 is the first bandit-side row with no horizon condition; Stage 1's far-field rule needs $R>18.4$ at $T=6$.
- **Labels.** B4 enters `certify.combine` as one more bandit row for $\{a,b\}$, closed downward. From stored labels: IN with B4 is CONFLICT; otherwise B4 gives OUT; otherwise the label is unchanged.
- **Expected size** (box estimate, Appendix B; not a bar). About $9.6\,\%$ of $\Omega$ pairs, so the $\{a,b\}$ gap should fall from $81.8\,\%$ to about $72\,\%$. Among pairs with both $R_i>\kappa$, B4 covers about $71\,\%$ at $|\Delta|<60°$, $43\,\%$ at $60$–$90°$, $7\,\%$ at $90$–$120°$ and none beyond.

**Trimmed gap.** $G_{ab}^{LR}=G_{ab}\cap\{\text{B4 FALSE}\}$ at $\tau=6$, reported alongside $G_{ab}$ (D2).

## 3. The $2\beta$ question (part B)

The question (Roadmap §6): can the team keep $|\Delta|>2\beta$, so that the bandit cannot cover both attackers? $\Delta=\psi_1-\psi_2$ is the angle at the bandit between the two lines of sight. Four results:

1. **Thales.** With $p_i=A_i-B$ and $M$ the midpoint of $A_1A_2$,
   $$\lvert B-M\rvert^2-\tfrac14\lvert A_1-A_2\rvert^2=p_1\cdot p_2=R_1R_2\cos\Delta .$$
   Because $2\beta=\pi/2$ exactly, $|\Delta|>2\beta$ holds exactly when the bandit is strictly inside the circle with diameter $A_1A_2$. [SCRIPT: sympy, residual 0; $2\times10^5$ random triangles, 0 mismatches]
2. **Formation flight holds $\Delta$, and holding it protects nothing.** Suppose every heading is equal ($\theta_1=\theta_2=0$ in the Cartesian chart) and $\sigma_1=\sigma_2=\sigma_B$. Then the body-frame positions rotate rigidly about the bandit, so $R_1$, $R_2$ and $\Delta$ stay constant for all $t$, whatever the bandit does. [SCRIPT: sympy exact; RK4 drift $4\times10^{-14}$ to $t=10$]
   - So "can the team keep $|\Delta|>2\beta$?" has a trivial yes from those states.
   - It guarantees nothing carried. Meanwhile the bandit turns its nose freely, and can bring either attacker into its cone at constant range: a shot from behind, if that range is inside its maximum range for that aspect.
3. **Simple motion.** With headings free (no turn limit), on the Thales circle,
   $$\max_{v_1,v_2}\ \min_{v_B}\ \frac{d}{dt}\Big(\tfrac12\lvert A_1-A_2\rvert-\lvert B-M\rvert\Big)=\Big\lvert\cos\tfrac\vartheta2\Big\rvert+\Big\lvert\sin\tfrac\vartheta2\Big\rvert-1\ \ge0,$$
   where $\vartheta$ is the angle between $A_1-A_2$ and $B-M$. Equality needs $\vartheta\in\{0,\pi\}$, which puts the bandit at an attacker. So in simple motion the team can keep the bandit inside the circle from every state with $R_i>0$. [SCRIPT: brute force on a $0.5°$ grid, $1.3\times10^{-5}$; derivation in Appendix A.3]
4. **The pincer angle (from LR2).** Take equal ranges $R$, with the bandit already flying along the bisector away from both attackers ($\theta^*=0$). Then B4 holds exactly when $|\Delta|<2\arccos(\kappa/R)$, and that angle equals $2\beta$ at $R=\kappa/\cos\beta=9.06$.
   - Beyond that range, the bandit can open the range from two attackers less than $2\beta$ apart.
   - With $|\Delta|$ large it cannot open from both, and must turn toward one.

**What this answers.**
- $|\Delta|>2\beta$ forbids only the double shot: the bandit cannot hold both attackers in its cone at once.
- That decides little. Outcome f is certified on 58 states in $10^6$ (B3), and Stage 2 found $|\Delta|$ uniform in the gap.
- With turn limits the separation itself is easy to hold (item 2). In simple motion it can always be held (item 3).
- What $\Delta$ does decide, at long range, is whether the bandit can run from both attackers (item 4 and §2.2).

**What stays open.**
1. The 6D set from which the team can hold $|\Delta|>2\beta$ with turn limits. It is not solved (D3).
2. Whether two equal-speed, turn-limited attackers can close a pincer on the bandit under bidirectional lethality. That question is the reach sets themselves, which the pairwise bounds leave in the gap.

## 4. The slices (parts C and D)

Both slices are 3D, and their nodes are grid nodes exactly: $Rf$ maps angle index $k$ to $(n-k)\bmod n$ on Layer 1's grids.

### 4.1 Mirror formation $\mathcal S_Q$

$\mathcal S_Q=\{x:\ \pi_2(x)=Rf\,\pi_1(x)\}$ is the fixed set of $Q$, parametrized by $y=\pi_1(x)\in\Omega$ as $x_Q(y)=(y,Rf\,y)$. Write $U=V_{RA_1}(\cdot,\tau)$ and assume the field is reflection-symmetric up to $e_T$.

- **Labels are the 1v1 labels at $y$.** $\text{win}_1=\text{win}_2$ and $\text{safe}_1=\text{safe}_2$, because $V_{RA_1}\circ Rf=V_{RA_1}$. Every bandit row reads the same values at $y$ and at $Rf\,y$.
- **Equal margin holds identically**, $U_1=U_2$. **Opposite demand holds wherever $U_\psi\ne0$**, because $U_{2,\psi}(x_Q)=-U_{1,\psi}(x_Q)$.
- **So the seed set on $\mathcal S_Q$ is a slack condition only.** With $a=b=|U_\psi(y)|$ and $s_1=s_2=s(y)$, $\rho^*=\max\{0,\ |U_\psi|-s\}$. In $G_{ab}$, Stage 2 found a median $s/|U_\psi|$ of $1.09$ on pairs frozen at target and $0.002$ on the rest. So on this slice the seeds are, roughly, the pairs that are not frozen at target.

### 4.2 The bandit's decision on $\mathcal S_Q$

StateReduction §2.1 gives two cases. If $V$ is differentiable on $\mathcal S_Q$, the bandit is singular and flies straight between the attackers. If $V$ is not differentiable there, the bandit turns toward either attacker with equal value, a dispersal. That is incomplete.

$Q$ maps $x_Q+n\,e_{\bar\psi}$ to $x_Q-n\,e_{\bar\psi}$, where $e_{\bar\psi}$ moves $\psi_1$ and $\psi_2$ together, the bandit's direction. So $V$ is even across $\mathcal S_Q$ in that direction, and near the slice $V\approx V(x_Q)+c\,|n|$. The sign of $c$ decides:

| Shape across $\mathcal S_Q$ in $\bar\psi$ | $c$ | The bandit (maximizer) |
|---|---|---|
| ridge | $<0$ | stays on the slice: $\sigma_B=0$, straight between the attackers |
| smooth | $0$ | singular: $\sigma_B=0$ on the slice |
| valley | $>0$ | leaves: turns toward either attacker, a dispersal |

- **The pairwise value has a ridge.** For $\tilde V=\min\{U_1,U_2\}$, $\tilde V(x_Q\pm n\,e_{\bar\psi})-\tilde V(x_Q)=-|n|\,|U_\psi|+O(n^2)$. On a ridge the bandit flies straight, and Proposition 5's intermediate turn rate on $\mathcal S_Q$ is $\sigma_B=0$ by symmetry.
- **A drain model of the true value** [UNVERIFIED: heuristic, built on BanditBounds Proposition 5].
  - Off the seeds ($s\ge|U_\psi|$), one nose holds both margins, so $V=\tilde V$ locally: a full ridge, $c=-|U_\psi|$.
  - At a seed ($s<|U_\psi|$), from $x_Q$ the bandit loses margin at $\rho^*=|U_\psi|-s$ at once. From $x_Q+n\,e_{\bar\psi}$ it first holds the binding pair while the two margins close, then drains. Over a horizon long enough for both,
  $$V(x_Q+n\,e_{\bar\psi})-V(x_Q)\approx-|n|\,|U_\psi|\,\frac{s}{2|U_\psi|-s}.$$
  - So the ridge flattens at seeds, to nothing when $s=0$, and never becomes a valley. [SCRIPT: the algebra, sympy; Appendix A.4]
- **Prediction.** On the mirror formation the bandit flies straight between the attackers. Off the seeds the value has a ridge there; at seeds the ridge flattens. Neither case is a dispersal for the bandit.
  - A valley across the slice would contradict the pairwise theory.
  - A ridge as deep at seeds as off them would contradict the drain model.
  - Both need the 6D value to test; Stage 3 does not test them.

### 4.3 Stacked attackers $\mathcal S_P$

$\mathcal S_P=\{x:\ \pi_1(x)=\pi_2(x)\}$, parametrized as $x_P(y)=(y,y)$ with $y\in\Omega$.

- **Labels are the 1v1 partition.** T6 makes $\{a\}$ IN wherever T1 makes $\{a,b\}$ IN.
- **No seeds.** $U_{1,\psi}=U_{2,\psi}$, so $U_{1,\psi}U_{2,\psi}\ge0$ and $\rho^*=0$ wherever both are differentiable. Equal margin holds identically, but demand is never opposite.
- **Prediction.** Cooperation from a stacked start needs the attackers to split first and build opposite demand. At the same $y$, the team should win a mirror start that is a seed more often than the stacked start. Like §4.2's, this needs the 6D value to test.

## 5. Report-only outputs (3D, Stage 3 itself)

1. **Trimmed gap table** on the Stage 2 sample, at $\tau=4$ and $6$: IN, OUT, TIE and UNKNOWN for every carried set, with B4 and the LR1 rows added. Report the B4 share and the number of labels each new row changes.
2. **Where B4 fires and what is left:**
   - shares by $\min(R_1,R_2)$, in bins of $0.5$, and by $|\Delta|$, in bins of $5°$;
   - the location of $G_{ab}^{LR}$, as in Stage 2 §4;
   - the share of $G_{ab}\cap\{\min R>R_*(\delta)\}$ that B4 removes;
   - a figure of the B4 region in $(R,|\Delta|)$ for equal ranges.
3. **Beyond the grid:** the LR1 statement for $R>9.55$, illustrated on pair states sampled on $R\in[12,24]$.
4. **Mirror slice**, on every $\Omega$ node of the $101\times102$ grid at $\tau=6$ ($\tau=4$ in the log):
   - label shares per set;
   - inside the $\{a,b\}$ gap on the slice, the shares of seeds ($\rho^*>0$, and $\rho^*\tau>\delta$), frozen pairs, B4 and the kink proxy;
   - the $\rho^*$ distribution;
   - figures: $(\phi_1,\phi_2)$ maps at $R\in\{1,2,3,4,5,6,8,10\}$, classed IN / OUT / TIE / gap-seed / gap-non-seed / B4.
5. **Stacked slice**, same grid: label shares (the 1v1 partition) and the kink-proxy share.

Figures are PDF, black and white, Latin Modern, written to the folder the script is launched from (`plot_stage3.py`).

## 6. Checks with bars (Stage 3 itself)

| # | Check | Pass if |
|---|---|---|
| C-L1 | **LR1 against the M5 field.** At every real node of the $101\times102$ and $201\times204$ T12 stacks, and at every stored horizon $T\in(0,12]$: read $V_{RA_2}(y,T)$ where $M_1(y;\phi_1)>\kappa$, and $V_{RA_1}(y,T)$ where $M_1(y;\phi_2)>\kappa$ | 0 nodes with the value below $-\delta$, which would be a certified sign against a proved bound. Report the count in $[-\delta,\delta]$ and the minimum. A fine stack not on the laptop is reported as not run |
| C-L2 | **The new rows against the old ones** on the Stage 2 sample, both $\tau$: B4 against T1, T5 and T6; T2L, T4L and T5L against B1–B3 | 0 CONFLICT labels |
| C-L3 | **B4 in simulation.** 500 B4 starts from the sample (seed 1130), each against Stage 1's seven team laws (`spot.B1_TEAM_LAWS`, horizon 12). The bandit flies the open-loop law of §2.2; $\tau=20$, $T_c=6$, $\Delta t=2\times10^{-3}$. Along each run, track $h_i(t)=-R_i(t)\cos(\psi_i(t)+\Theta(t))$ with $\Theta(t)=\theta^*-\int_0^t\sigma_B$ | 0 runs ending in a, b or d. And $\min_t\min_i h_i(t)\ge M_B(x,\theta^*)-10^{-3}$ on every run, which also checks the sign convention of $\theta$ |
| C-L4 | **LR1 in simulation.** (a) 500 starts with both attackers LR1-certified, both on the escape law, each against the nine laws of `sim2v1.bandit_suite` (horizon 12). (b) 500 starts with exactly one attacker certified, on the escape law, and the other on the pursuit heuristic, against the same nine laws; the run records which attacker dies | (a) every outcome is c. (b) the certified attacker is alive at the end of every run |
| C-Q1 | **Mirror slice at nodes** (index-exact $Rf$), both $\tau$ | $\max\lvert U_1-U_2\rvert\le e_T+10^{-6}$ and $\max\lvert U_{1,\psi}+U_{2,\psi}\rvert\le e_T/\Delta\phi+10^{-5}$, with $e_T$ as in Stage 2's C4 |
| C-Q2 | **Swap invariance on $\mathcal S_Q$:** labels at $(y,Rf\,y)$ and $(Rf\,y,y)$, every set, both $\tau$ | 0 differences |
| C-P1 | **Stacked slice:** $\rho^*=0$ at every node, and IN for $\{a\}$ equals IN for $\{a,b\}$ | 0 violations of each |
| C-T | **§3's script** (`thales_check.py`) | the two identities exact (sympy); item 3's closed form against brute force on a $0.25°$ grid within $10^{-4}$; formation drift at most $10^{-10}$ to $t=10$ |

- **Runs past $R=12$ count in C-L3 and C-L4.** The lemmas hold against every control, including value laws that read the clamped edge row. Report how many runs left the grid.
- **Controls, report-only,** to show the harness can see a failure:
  - C-L3's starts, with the bandit on `bandit_nearest` instead of the escape law;
  - C-L4(a)'s starts, with both attackers flying straight (`ATT_ZERO`).

## 7. (Moved)

The first version's §7, tests of §4's predictions on the 6D solve, is now `Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md` (D4). Section numbers after it are unchanged.

## 8. What would be a real problem

- Any of C-L1 to C-L4 failing. That means a flaw in LR1 or LR2 as argued here, or a sign error in code. Find out which before any B4 label is used.
- Any of C-Q1, C-Q2, C-P1 or C-T failing.

## 9. How to run

`layer2/stage3/`, built from single-purpose functions, reusing Stage 1 and 2 modules without changing them:

| File | Contents |
|---|---|
| `longrange.py` | $\kappa$, $M_1$, $M_B$ with its $\theta^*$, the LR1 flag, rows T2L, T4L, T5L and B4, trimmed labels |
| `slices.py` | node sets of $\mathcal S_Q$ and $\mathcal S_P$ on a 3D grid; their labels and features through `certify` and `features` |
| `thales_check.py` | C-T [SCRIPT] |
| `run_stage3.py` | §5, and C-L1, C-L2, C-Q1, C-Q2, C-P1; jax-free |
| `lr_sim.py` | C-L3, C-L4 and their controls, with the open-loop laws. It imports jax through `sim2v1`; set `LAYER1_POLE=1` |
| `plot_stage3.py` | §5's figures as PDF, written to the folder it is launched from |

Outputs go to `layer2/stage3/stage3_out/` and are not committed. Stage 3 runs on Ethan's computer, from `layer2/stage3/`:
- `python run_stage3.py` (jax-free). It needs Stage 2's `stage2_101x102_sample.npz`; `--quick` uses $2\times10^4$ sample states and every 4th $R$ row of the slices; `--no-fine` skips C-L1 on the fine stack.
- `python thales_check.py` (jax-free, needs sympy).
- `python lr_sim.py`, which imports jax through `sim2v1`; set `LAYER1_POLE=1`. `--quick` uses 50 starts per check.
- `python plot_stage3.py stage3_out/stage3_101x102.json`, which writes the PDFs to the folder it is launched from.

## 10. What Stage 3 does not test, and what it changes once checked

- It does not test BanditBounds §3, or §4's predictions about the 6D value.
- It does not solve the $2\beta$ avoid set (D3).
- **To fold in after LR1 and LR2 pass a checking session:**
  - Formulation v0.4 §4.2 and h4: continuation states beyond $R=12$ are certified draws;
  - Formulation §7: row B4;
  - Formulation §8 item 1: the regression guard can cite LR1 beyond $R=9.55$;
  - StateReduction §2.1: the three cases of §4.2 here, in place of its two;
  - Layer 1's long-range draw (C2): LR1 gives an analytic draw beyond $9.55$, next to the numerical draw beyond 8. It also settles ColdReview F7.7's suspected item, the guaranteed draw beyond "about $\bar R_0+2\pi$".

---

## Appendix A — arguments

**A.1 LR1.**
- Work in the inertial frame, with the escaper $E$ and the opponent $P$ both at unit speed. Let $d$ be the unit vector from $P$ to $E$ at $t=0$, and $h(t)=(p_E-p_P)\cdot d$, so $h(0)=R$ and $R(t)\ge h(t)$.
- $E$'s heading starts $\alpha_0=\pi-|\chi|$ from $d$, and its inertial heading rate is its control. So under the law of §2.1 the offset is $\alpha(t)=\alpha_0-t$ on $[0,\alpha_0]$, and $0$ after.
- Then $\dot h=v_E\cdot d-v_P\cdot d\ge\cos\alpha(t)-1$, which is $0$ after the turn, and
$$h(t)\ge R+\int_0^{\alpha_0}\big(\cos(\alpha_0-s)-1\big)\,ds=R+\sin\alpha_0-\alpha_0=M_1 .$$
- So $R(t)\ge M_1>\kappa$ for all $t$. There the opponent's target function is at least $(R-\bar R_0)/\sqrt5$, which exceeds $\delta$.
- Nothing about $P$ is used beyond its speed. So the bound holds against any control of $P$, in any information pattern.
- The bound is tight in $h$ (Appendix B), but not in $R$, because the turn also opens a lateral offset.
- $\sigma=\operatorname{sign}\chi$ turns the shorter way: at a fixed line of sight $\dot\chi=\sigma$, and $|\chi|=\pi$ is the away-direction.

**A.2 LR2.**
- The same argument, with the bandit as $E$, $d$ the direction $\theta^*$ fixed at $t=0$, and one $h_i(t)=(p_B-p_{A_i})\cdot d$ per attacker.
- In the body frame, $p_{A_i}-p_B=R_i(\cos\psi_i,-\sin\psi_i)$ and $d=(\cos\theta^*,\sin\theta^*)$, so $h_i(0)=-R_i\cos(\psi_i+\theta^*)$.
- With $\sigma_B=+1$ the frame turns counterclockwise in $(\xi,\eta)$; that is the $\dot\psi_i=L_i+\sigma_B$ of Formulation §2. So $\operatorname{sign}\theta^*$ turns the bandit toward $d$, which it reaches at $t=|\theta^*|$.
- Each $h_i$ then obeys A.1's inequality, so $R_i(t)\ge h_i(t)\ge M_B(x,\theta^*)>\kappa$ for both $i$ and all $t$.

**A.3 Simple motion on the Thales circle.** Let $r=\tfrac12|A_1-A_2|$, $u=(A_1-A_2)/(2r)$ and $e=(B-M)/|B-M|$. Then $\dot r=\tfrac12u\cdot(v_1-v_2)$ and $\frac{d}{dt}|B-M|=e\cdot\big(v_B-\tfrac12(v_1+v_2)\big)$, so
$$\frac{d}{dt}\big(r-|B-M|\big)=\tfrac12(u+e)\cdot v_1+\tfrac12(e-u)\cdot v_2-e\cdot v_B .$$
The team's best unit vectors give $\tfrac12|u+e|+\tfrac12|e-u|=|\cos\tfrac\vartheta2|+|\sin\tfrac\vartheta2|$, and the bandit's best gives $-1$.

**A.4 Drain model.**
- Pair $i$'s margin falls at rate $|U_{i,\psi}|-U_{i,\psi}\sigma_B-s$ (Stage 2 criteria §2.4). On $\mathcal S_Q$ take $U_{1,\psi}=u>0$ and $U_{2,\psi}=-u$, with $s<u$.
- **From $x_Q$:** $\sigma_B=0$ is best, and both margins fall at $u-s$.
- **From $x_Q+n\,e_{\bar\psi}$, $n>0$:** the margins start at $U_1=U+nu$ and $U_2=U-nu$.
  - Flying straight, both fall at $u-s$.
  - Holding pair 2 with $\sigma_B=-1$, pair 2 falls at $-s\le0$ and pair 1 at $2u-s$. The margins meet after $t_1=2nu/(2u-s)$, then both drain at $u-s$ from $U-nu$.
  - Holding first is better: it ends $2nu(u-s)/(2u-s)>0$ higher.
- **Result:** over a horizon $T>t_1$, the terminal margin is $U-nu-(u-s)(T-t_1)$, against $U-(u-s)T$ from $x_Q$. The difference is $-nu\,s/(2u-s)$. The case $n<0$ follows by symmetry.
- The model treats the value as the terminal margin of a linear drain, and ignores everything else either side can do. It is used only to set the direction of §4.2's prediction.

## Appendix B — scratch checks, 2026-11-30

These are not project code. They ran in the cloud workspace before this doc was written, to decide what to propose.

| What | Result |
|---|---|
| LR1: open-loop escape against pure pursuit, lead pursuit, straight flight and random bang-bang, $R_0\in[6,12]$, 600 runs | 0 runs below the bound |
| LR1: tight cases, pursuer flying along $d$ | escaper head-on: $\min h=5.85840$ against the bound $5.85841$ ($R_0=9$); $\chi=90°$: $8.42920$ against $8.42920$ |
| LR2 against two pursuers on the same four laws, 120 certified starts with $R_i\in[8,12]$ | 0 runs below $\bar R_0$; closest $\bar R_0+0.47$ |
| Thales identity | sympy residual 0; $2\times10^5$ random triangles, 0 mismatches |
| Simple motion | 400 geometries, brute force at $0.5°$ against the closed form: $1.3\times10^{-5}$ |
| Formation flight | sympy exact; RK4, 50 runs to $t=10$ with a varying $\sigma_B$: drift in $R_1$, $R_2$, $\Delta$ of $3.7\times10^{-14}$ |
| Drain model | sympy: the hold-first advantage $2nu(u-s)/(2u-s)$ and the difference $-nus/(2u-s)$ |
| B4 share, uniform box $R_i\in[0.45,12]$, $2\times10^5$ pairs, 1441 directions, $\kappa=6.409$ | 7.44 %; 96 % of them with $\lvert\Delta\rvert\le2\beta$; largest $\lvert\Delta\rvert$ 112.6°. Both $R_i>\kappa$: 23.3 % of the box, of which B4 covers 31.9 %. Both states of a pair must lie in $\Omega$, whose share of the masked box is 88 % (Stage 1's node count), so dividing by $0.88^2=0.78$ gives about 9.6 % of $\Omega$ pairs. (The first version divided by 0.88 once and wrote 8.4 %) |
