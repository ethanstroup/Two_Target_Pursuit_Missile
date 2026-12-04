# Layer 2 — Roadmap: stages, timeline, expected results

**AE 8900 · 2026-11-13, revised 2026-11-16, 2026-11-19, 2026-11-27 and 2026-11-30 · Ethan Stroup**
**Purpose:** a plain-language map of how Layer 2 (the 2v1 game) gets solved, in what order, and what each stage should produce.
**Parents:** `Overview/Layer2/Layer2_Formulation_2026-11-17.md` (v0.4), `Overview/Layer2/Layer2_StateReduction_2026-11-05.md`, `Layer2_ProofCheck_PairwiseBounds_2026-11-16.md` (project note, not in the repo), `Layer2_FablePromptPack_2026-11-11.md` (project note, not in the repo).
**Dates are proposed.** Adjust them to the report deadline.
**Revised 2026-11-16:** Stage 0 closed; reporting convention decided; Stage 1's rule table and prerequisites updated after the referee check of the pairwise bounds. Later the same day: Stage 1 team rows built and checked (`Overview/Layer2/Layer2_Stage1_2026-11-16.md`); prerequisites and the Stage 2 doctrine-region item updated to match. **2026-11-19:** horizon-12 field and $\mathcal{l}_1$ tube run on PACE; T4 proved at $\tau=6$; bandit row B1 built and checked; Stage 1 statuses updated (`Overview/Layer2/Layer2_Stage1_2026-11-16.md`). Later the same day: B2 and B3 decided, coded and computed; Stage 1's gate met on the coarse grid; every solve except the 6D ones moves off PACE to Ethan's machines. **2026-11-27:** fine-grid pass done (team rows on $201\times204$); Stage 1 closed. **2026-11-30:** Stage 2 closed (`Overview/Layer2/Layer2_Stage2_2026-11-30.md`); §5 records what replaced the static clustering test. Later the same day: Stage 3 decisions taken and criteria pre-registered (`Overview/Layer2/Layer2_Stage3_Criteria_2026-11-30.md`); §6, §9 and §10 updated. Then: Stage 3 made self-contained (it builds only on Stages 1 and 2); its tests on the 6D solve moved to `Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md`, listed in §7. Last: Stage 3 closed on its own checks (`Overview/Layer2/Layer2_Stage3_2026-11-30.md`); §2, §6, §9 and §10 updated.

---

## 0. The idea in one paragraph

Two attackers $A_1$, $A_2$ fight one bandit $B$. The 6D state is two copies of the Layer 1 state, $\pi_1(x)$ and $\pi_2(x)$, coupled only because the bandit has one nose (one turn control $\sigma_B$). The 2v1 phase runs until the first shot. If the bandit dies, the game is over. If one attacker dies, the survivor's Layer 1 result decides the rest. A dense 6D grid at Layer 1 resolution is too large, so the plan is: fix the formulation, bound the 6D answer from 3D Layer 1 results, measure what is left undecided (the gap), and spend compute only there. The gap is where cooperation lives, and finding it is the headline result.

## 1. Decisions already made

| Date | Decision |
|---|---|
| Nov 10 | Carry two team orderings: $L_2$ (a one-for-one trade counts as a win, the attritable-CCA reading) and $L_5$ (survival first). Together they need six guarantee sets. |
| Nov 13 | Double kill allowed: the bandit can fire at and track two attackers at once. |
| Nov 13 | Tie and stopping rules stay Layer 1's: play stops at the first entry into a target set, and entries within $10^{-6}$ are a mutual kill. A physically sized tie window is a possible later add-on. |
| Nov 13 | $R=0.45$ is only a mask on starting states. The domain floor is Layer 1's pole grid ($R=0.2$ or $0.1$, through $R=0$ by the pole identity). |
| Nov 13 | A longer horizon $\tau$ than Layer 1's $\tau=6$ may be needed. |
| Nov 13 | No $K_1$ solve. $K_1$ equals $W_1$ on live states (cold review F3.3). |
| Nov 16 | **Reporting convention:** a value is certified by strict sign beyond a tolerance. Values within the tolerance of $0$ form their own class, "tie or graze / unknown", and are never counted for or against a guarantee. Reported with the band's volume on each grid (Formulation v0.3.1 §9 item 6). |

## 2. Timeline at a glance

| Stage | What | Dates (proposed) | Where it runs | Gate to the next stage |
|---|---|---|---|---|
| 0 | Fix the formulation (Fable prompts 1b–7) | Nov 13–16 | Fable sessions | **done:** Formulation v0.3.1 |
| 1 | Bounds from 3D Layer 1 results | Nov 16–27 | laptop and lab computer (PACE is for 6D only, decided Nov 19) | **done Nov 27:** bound rules coded and spot-checked by simulation, met on the coarse grid Nov 19 (team rows T1–T6, bandit rows B1–B3, 0 failures in 23,656 certified runs); team rows repeated on $201\times204$ Nov 27 (0 failures in 18,000 more; shares agree with the coarse grid to 0.08 points at equal $\delta$) |
| 2 | Measure the gap | Nov 27–30 | laptop | **done Nov 30:** criteria pre-registered Nov 28; gap table on $10^6$ states ($\{a,b\}$ $81.8\,\%$ unknown at $\tau=6$), gap location, every check passed, hold test passed |
| 3 | 3D slices and analytic results | Nov 24–Dec 1 | laptop | **done Nov 30:** criteria pre-registered the same day; every check passed; slice figures; $2\beta$ answered analytically; row B4 trims the $\{a,b\}$ gap to $72.1\,\%$. LR1 and LR2 await a checking session |
| 4 | 6D solves on PACE | Nov 30–Dec 7 | PACE | coarse solve agrees with the bounds |
| 5 | Write-up | Dec 7 onward | — | Layer 2 report section |

Stages 2 and 3 overlap on purpose: slices can start as soon as Stage 1's lookups work.

---

## 3. Stage 0 — Fix the formulation (Nov 13–16) — done

**Why.** The cold review and the proof note found that the overall plan is sound, but some formulas in Formulation v0.2 §6.2 would compute the wrong sets, and would look right on a grid. This stage fixed the math before any compute is spent.

| Prompt | Question | Date | Status |
|---|---|---|---|
| 0 | Cold review of v0.2 | Nov 12 | done |
| 1 | Is "6D fight, then hand off to the 1v1 result" valid? | Nov 12 | done |
| 1b | Independent check of Prompt 1 | Nov 13 | done |
| 2 | When does a touch of a kill-zone boundary count as a shot? | Nov 13 | done |
| 3 | Is the game well defined near $R=0$? | Nov 13 | done |
| 4 | Do the 1v1 continuation sets mean what Layer 2 assumes? | Nov 14 | done |
| 5 | Bandit-side bounds, including outcome f | Nov 14 | done |
| 6 | Fold everything into Formulation v0.3 | Nov 14 | done (repo mirror pending) |
| 7 | Independent check of the pairwise bounds | Nov 16 | done; v0.3.1 |

**Results.**
- The hand-off from the 6D phase to the survivor's 1v1 game is exact (proved and independently checked).
- The v0.2 value formulas are bounds, not the sets. The signed form, with a bandit-side function $\psi_\rho$, brackets every guarantee set.
- The game is well defined through $R_i=0$ in Cartesian coordinates; the 6D pole identity holds for the dynamics and the Hamiltonian.
- Every pairwise bound is proved under conditions on the field horizon (Formulation v0.3.1 §7). One needs a longer Layer 1 field (Stage 1 prerequisites).
- No new Layer 1 solve for $K_1$.
- Still unverified: equal upper and lower values; where cooperation starts (BanditBounds §3); thinness of the zero band in 6D.

## 4. Stage 1 — Bounds from 3D Layer 1 results (Nov 17–27) — done

**Idea.** Test the simplest team: each attacker flies its own Layer 1 autopilot and ignores its teammate. Whatever that team can guarantee, the real team can too. Each autopilot's Layer 1 guarantee still holds with a second attacker present, because pair $i$'s trajectory depends only on $\sigma_i$ and $\sigma_B$. No 6D grid is needed: a 6D state is two 3D states, so each test is two lookups.

**Coordinates.** Polar, two copies of the Layer 1 state, $x=(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$; $\pi_i(x)=(R_i,\phi_i,\psi_i)$ is read as the Layer 1 state $(R,\phi_1,\phi_2)$ with $A_i$ as player 1. Never evaluate `ell.py` at $R_i<0$.

**Prerequisites.** Every field below is a $V_{RA_1}$ field; $V_{RA_2}=V_{RA_1}\circ S$ comes free at every horizon.

| Item | Needed for | Status | Where |
|---|---|---|---|
| $V_{RA_1}$ at horizon 6, and its mirror | team rules T1, T2, T3, T5, T6 at $\tau=6$ | have it (M5 pole run) | — |
| **$V_{RA_1}$ at horizon 12**, with its sign sets compared to horizon 6 | team rule T4 ($\{a,b,c,e\}$, $\{a,b,c,d,e\}$) and the outer bound on f | **done:** coarse run 2026-11-16 (48 min on PACE); T4 read at horizon 12; from 6 to 12 no node of $\Omega$ changes certified sign. **Fine:** the $201\times204$ pole run from the lab computer, read by Stage 1 2026-11-27; there too no node of $\Omega$ changes certified sign from 6 to 12 | PACE (coarse), lab computer (fine) |
| $V_{RA_1}$ snapshots at intermediate horizons | bandit rules, and any team rule at $\tau\ne6$ | **have them:** every $0.25$ from $0$ to $10$ (`VRAsnap_101x102_T10_pole.npz`); the horizon-12 run saves them too | — |
| Cooperative tube $V_{co}[\mathcal{l}_1](\cdot,\tau_1)$ | bandit rule B1 | **done:** coarse grid to horizon 12 (2026-11-16, 48 min on PACE); B1 coded in `layer2/stage1/certify.py`. Not run on the fine grid | PACE |
| Cooperative tubes $V_{co}[V_{RA_1}(\cdot,6)]$ and $V_{co}[-V_{RA_2}(\cdot,6)]$ | bandit rules B2, B3 | **done 2026-11-19** on the coarse grid to horizon 6, about 93 min each on the laptop (Formulation §9 item 7). B2 certifies OUT on 3.20 % of sampled states, B3 on 4 in $10^5$ | laptop |
| Grid extended past $R=12$ | states with either range beyond 12 | not started; label those states unknown meanwhile | laptop |

**Steps.**
1. Wrap the 3D fields as interpolators, periodic in angle, with the pole mirror rows.
2. Split a 6D state into $y_1=\pi_1(x)$ and $y_2=\pi_2(x)$.
3. Sign lookups with a tolerance $\delta$, by the Nov 16 convention: $\text{win}_i(T)=\{V_{RA_1}(y_i,T)<-\delta\}$, $\text{safe}_i(T)=\{V_{RA_2}(y_i,T)>\delta\}$. A value within $\delta$ of zero makes that flag unknown.
4. Team rules (certified in). Rows T1–T6 of Formulation v0.4 §7, with the field horizon each needs (Stage 1 record §3). The table below is written for $\tau=T_c=6$.

| Set | Certified if | Field horizon | Status at $\tau=6$ |
|---|---|---|---|
| $\{a\}$ | ($\text{win}_1(6)$ and $\text{safe}_2(6)$) or ($\text{win}_2(6)$ and $\text{safe}_1(6)$) | win: $T\le\tau$; safe: at least the win horizon | ready |
| $\{a,b\}$ | $\text{win}_1(6)$ or $\text{win}_2(6)$ | $T\le\tau$ and $T\le T_c$ | ready |
| $\{a,c\}$ | $\text{safe}_1(6)$ and $\text{safe}_2(6)$ | $T\ge\tau$ | ready |
| $\{a,b,c\}$ | the $\{a,b\}$ rule or the $\{a,c\}$ rule | as those two | ready |
| $\{a,b,c,e\}$, $\{a,b,c,d,e\}$ | $\text{safe}_1(12)$ or $\text{safe}_2(12)$ | $T\ge\tau+T_c=12$ | **ready** (2026-11-19): read at horizon 12 |

5. Bandit rules (certified out), rows B1–B3 of Formulation v0.4 §7, once the tubes and snapshots exist. Each excludes the team's set in the response sense; excluding the strategy-pattern set also needs equal 6D values. **All three done 2026-11-19:** B1 OUT for $\{a\}$ and $\{a,c\}$ on 3.48 %; B2 OUT for $\{a,b,c\}$ and its subsets on 3.20 %; B3 essentially empty.
6. Optional time-indexed team bound (StateReduction §4.3(d)): $A_j$ only has to survive until $A_i$ shoots. Not yet checked.

**Expected results.**
- A small module of single-purpose functions: `split_state`, `pair_flags`, `certify`, `certify_out`.
- Each 6D state labeled in, out, unknown, or tie-or-graze for each of the six sets.
- Spot simulations: from certified-in states, both autopilots against varied bandit laws never fail. Score outcomes with the two-clock classifier: with $t_e\le\tau$, read each pair's own first touch on $[0,t_e+T_c]$.
- Free checks: nesting of the certified sets, symmetry under the attacker swap and reflection, and the large-$R_2$ limit.

**Limit.** The bounds miss wins that exist only because the bandit has one nose. Those states are labeled unknown, never lost. They are the target of Stages 2–4.

## 5. Stage 2 — Measure the gap (Nov 27–30) — done

**Done 2026-11-30** (`Overview/Layer2/Layer2_Stage2_2026-11-30.md`, criteria `Overview/Layer2/Layer2_Stage2_Criteria_2026-11-28.md`). On $10^6$ states at $\tau=6$ the reach sets are $82\,\%$ unknown, the avoid sets under $0.6\,\%$. The gap is everything outside close range, with no further static structure. The seed band is $1.3\,\%$ of it. Against a bandit that holds the binding margin, $\tilde V$ fell only in the seed band (hold test, passed), which is evidence for BanditBounds' Proposition 5 on this grid. The plan below is kept as written; the bullets marked *Outcome* say what happened.

**Idea.** Run Stage 1 on a large random sample and find how much is undecided and where.

**Steps.**
1. Sample $10^6$ 6D states as pairs of independent 3D states from $\Omega$. Every pair is a valid 2v1 geometry. The statistical error is under $0.05\%$.
2. Label each state in, out, gap, or tie-or-graze per set.
3. Record features for each gap state: $R_1$, $R_2$, $\Delta=\psi_1-\psi_2$, distance to the mirror formation, the sign of $V_{\psi_1}V_{\psi_2}$ (opposite demand), and $|V_{RA_1}(y_1)-V_{RA_1}(y_2)|$ (equal margin).
4. Sanity checks: the $R_2$-large limit matches Layer 1, results are unchanged under the attacker swap and reflection, a tolerance sweep in $\delta$, and spot simulations.

**Expected results.**
- **Table:** % in, % out, % gap and % tie-or-graze for each of the six sets. The gap column is an upper bound: it holds every state no pairwise bound decides, including states a non-pairwise bound could.
- **Location of the gap:** histograms by range, by $\Delta$, and by opposite demand.
- **A test of where cooperation starts** (StateReduction §4.5): gap states should cluster near the seed set, where the two pairs pull the bandit in opposite directions with little slack. Gap states elsewhere mean weak outer bounds or a bug. The seed criterion itself is not yet checked.
  *Outcome:* replaced before any run (criteria D4). The $\{a,b\}$ gap is almost all of $\{\tilde V>\delta\}$ by construction, and BanditBounds' theorems are about plays, not starting states, so static clustering is neither testable nor predicted; gap states away from the seeds do not indicate a bug. The pre-registered tests are the hold test (passed) and a Stage 4 enrichment test (scored on G42).
- ~~**Inner bound on the doctrine region**~~: not available from the pairwise bounds. A T1 certificate for $\{a,b\}$ and a T2 certificate for $\{a,c\}$ always make T5 fire, so the state is certified in $\{a\}$, and "certified in $\{a,b\}$ and $\{a,c\}$ but not $\{a\}$" is empty by construction (`Overview/Layer2/Layer2_Stage1_2026-11-16.md` §1). The doctrine region lies entirely in the gap and is first measured in Stage 4.
- **Decision:** a small, localized gap leads to a targeted Stage 4 solve. A large gap is itself a result, showing that the bandit's single nose matters broadly.
  *Outcome:* the gap is large and not localized, so no targeted fine solve is justified by location; the dense G42 plan stands. The gap is an upper bound, so its size does not show by itself that the single nose matters broadly. The hold test suggests that cooperation is a small part of it: against the holding bandit the fixed team laws killed from gap starts on $1.2\,\%$ of runs, against $17\,\%$ for bandits that don't hold.

## 6. Stage 3 — 3D slices and analytic results (Nov 24–Dec 1) — done

**Done 2026-11-30** (`Overview/Layer2/Layer2_Stage3_2026-11-30.md`, criteria `Overview/Layer2/Layer2_Stage3_Criteria_2026-11-30.md`). Every pre-registered check passed. The two escape lemmas, LR1 and LR2, still need a checking session; until then row B4 and the trimmed gap are provisional.

*Decisions (Ethan, 2026-11-30):*
- all four items below are in scope;
- Stage 2's $G_{ab}$ stays the gap of record, and the gap trimmed by a new bandit row is reported alongside it;
- no seventh 6D set for $2\beta$;
- Stage 3 is self-contained: it builds only on Stages 1 and 2 and closes on its own checks. Its predictions about the 6D value are tested in Stage 4 (`Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md`).

*New since the plan below.* LR1 and LR2 are argued and pass every Stage 3 check; no checking session has reviewed them.
- **Escape from one opponent (LR1).** A player escapes one opponent, open loop and at every horizon, beyond $R=\bar R_0+(\pi-|\chi|)-\sin|\chi|$, where $\chi$ is its own angle. With the tolerance this is at most $9.55$. It replaces F7.7's $12.4$. With the escape direction optimized, the worst case is $9.34$.
- **The bandit escapes both attackers** (LR2, row B4). This is the first bandit row with no horizon condition. It cuts the $\{a,b\}$ gap from $81.8\,\%$ to $72.1\,\%$ at $\tau=6$, only at $\min R>6.41$ and $|\Delta|<115°$, and removes $32\,\%$ of the far gap.
- **$2\beta$ is a Thales condition.** $|\Delta|>2\beta$ means the bandit is inside the circle with diameter $A_1A_2$. Formation flight holds that trivially.
- **The mirror formation.** There the pairwise value has a ridge, so the bandit flies straight between the attackers. StateReduction §2.1's two cases become three. On the slice, $63\,\%$ of the gap left by B4 is seed; the stacked set has no seeds and the same labels.

The plan below is kept as written.

**Idea.** Two 3D slices of the 6D space carry the key decisions, and they can be studied at Layer 1 resolution.

| Slice | Definition | What it shows |
|---|---|---|
| Mirror formation | $R_1=R_2$, $\phi_2=-\phi_1$, $\psi_2=-\psi_1$ | where the bandit decides which attacker to engage |
| Stacked attackers | $\pi_1(x)=\pi_2(x)$ | where the team decides whether to split up; the 1v1 answer holds there with the attackers together |

**Analytic candidates.**
- **The $2\beta$ question:** can the team keep $|\Delta|>2\beta$, so the bandit cannot cover both attackers? No player controls $\Delta$ directly, which makes this a natural barrier question. It is the leading analytic result.
- **Long-range draw:** an analytic guaranteed draw beyond about $R\approx12.4$ (cold review F7.7). This replaces the extrapolated C2 at long range.
  *Outcome:* beyond $R=9.55$ (LR1), and the M5 fields agree at every node where it certifies. It replaces C2 at long range once LR1 is checked.

**Expected results.**
- Slice figures.
  *Outcome:* the mirror slice at eight ranges, and the B4 region by range and separation.
- On the mirror formation: does the bandit fly straight between the attackers (singular) or pick one with equal payoff (dispersal)? This is the prediction of StateReduction §2.1.
  *Outcome:* by the symmetry there are three cases (ridge, smooth, valley), and the pairwise value predicts straight flight. The test needs the 6D value: Stage 4's M1 and M2.
- A first look at the cooperation effect on the stacked set.
  *Outcome:* no seeds there, so cooperation from a stacked start needs the attackers to split first. Stage 4's S1 compares it with the mirror formation.
- A $2\beta$ result, or a precise statement of why it is open.
  *Outcome:* answered analytically. $|\Delta|>2\beta$ is a Thales condition, formation flight holds it trivially, and at long range $\Delta$ decides whether the bandit can run from both attackers. The 6D set from which the team holds it is not solved (decision above).

## 7. Stage 4 — 6D solves on PACE (Nov 30–Dec 7)

**Idea.** A dense 6D solve at coarse resolution fits on one PACE node if it uses float32 and the quarter domain from the 4-fold symmetry.

| Grid | One array, float32, quarter domain | Working memory (about 5–10 arrays) |
|---|---|---|
| $41^6$ | 4.8 GB | 25–50 GB |
| $51^6$ | 18 GB | 90–180 GB, which fits a 768 GB CPU node |
| $101^6$ | 1.1 TB | out of reach |

**Steps.**
1. Benchmark a few steps at $31^6$ before requesting large allocations.
2. **Coarse cross-check:** solve the six sets with the signed values of Formulation §6.2 at $41^6$ and $51^6$. This is a check on the bounds, not the final answer: $51$ points over $2\pi$ gives about 6 cells across the $45^\circ$ boresight.
3. **Targeted fine solve, if Stage 2 justifies it:** solve only inside the gap, at near-Layer 1 resolution, with the Stage 1 bounds as boundary data. *Stage 2 (Nov 30): not justified by location; the gap covers all medium and long range.*
4. Convergence in $\tau$: confirm that the sets stop changing as the horizon grows.

**Acceptance tests (Formulation §8).**
- $R_2\to\infty$: each 6D set reduces to its Layer 1 counterpart, read by strict sign, at the same horizon.
- Nesting: $\{a\}\subset\{a,b\}\subset\{a,b,c\}\subset\{a,b,c,e\}\subset\{a,b,c,d,e\}$ and $\{a\}\subset\{a,c\}\subset\{a,b,c\}$.
- Symmetry under the attacker swap and reflection.
- The Stage 1 bounds hold as inclusions.
- Pre-registered predictions from earlier stages: Stage 2's E1–E3 (`Overview/Layer2/Layer2_Stage2_Criteria_2026-11-28.md` §6) and Stage 3's M1, M2, S1, E4a, E4b (`Overview/Layer2/Layer2_Stage4_Predictions_2026-11-30.md`).
- Guarantee and converse simulations, as in M5 checks 11 and 13.
- Volume of the zero band on two grids.

**Expected results.**
- The first full test of the formulation.
- The cooperation region and the doctrine region measured on a grid.
- The $L_2$ and $L_5$ partitions of the state space.

**Before running.** Choose a solver: hj_reachability is single-GPU, so a NumPy or Numba stencil on a CPU node is the simpler first path. Formulation §3, §5, §6.1, §6.3 and §8 were cleaned up in v0.4 (2026-11-17).

## 8. Stage 5 — Write-up (Dec 7 onward)

**Expected content of the Layer 2 report section.**
1. The 2v1 setup: the stopped game, six outcomes, and two team orderings.
2. The hand-off result: the 2v1 phase composes exactly with the 1v1 continuation. This answers ProblemStatement §5.5's question of when separately solved subgames compose.
3. The bounds and the measured gap.
4. The cooperation region: where the team beats two attackers each flying their own 1v1 law, which is Hayoun & Shima's null hypothesis.
5. The doctrine region: how much the attritable-versus-crewed choice matters.
6. The slices, the $2\beta$ result, and the coarse 6D cross-check.

Leave internal sanity checks out of the paper, as with Layer 1.

---

## 9. Headline results, by stage

| Result | First seen | Firm by |
|---|---|---|
| Hand-off from 6D to 1v1 is exact | Stage 0 | done (Prompt 1b) |
| Corrected value formulas | Stage 0 | done (Formulation v0.3) |
| Pairwise bounds, with their horizon conditions | Stage 0 | done (Prompt 7) |
| Gap fraction per set | Stage 2 | Stage 4 |
| Cooperation region | Stage 2 (upper bound) | Stage 4 |
| Doctrine region | Stage 4 (pairwise bounds certify none of it) | Stage 4 |
| Bandit's decision structure | Stage 3 | Stage 4 |
| $2\beta$ separation | Stage 3 (analytic) | — |
| Long-range escape (one opponent; the bandit from both, row B4) | Stage 3 | after a checking session |

## 10. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Large gap | Stage 1 alone says little | the gap size is itself a result; Stage 4 targeted solve. Stage 2 (Nov 30): $82\,\%$ for the reach sets and not localized, so Stage 4 stays dense at G42. Stage 3 (Nov 30): row B4 trims it to $72\,\%$, pending a check of LR2 |
| Weak bandit-side bounds | the gap is overestimated | all three tubes computed (Nov 19): the avoid sets are decided to 0.6 %; the reach sets' 82 % gap is structural (Stage 1 record §5) |
| Zero-band noise (ties, grazing) | wrong signs on grids | tie-or-graze class; tolerance sweep in $\delta$; two grids (Nov 27): the band halves with the cell, and at equal $\delta$ the shares agree to 0.08 points |
| Sign sets still moving between horizon 6 and 12 | T4 needs the longer field, not the delivered one | settled on the coarse grid 2026-11-17: no certified sign change; T4 reads the horizon-12 field |
| Longer horizon needed | bigger grids and more time | convergence check in $\tau$ |
| Continuation states off the Layer 1 grid | no field to look up | label unknown; extend the grid past $R=12$; analytic long-range draw. Stage 3 (Nov 30): every pair state beyond $R=9.55$ is a certified draw (argued; passes every Stage 3 check; awaiting a checking session) |
| Coarse 6D resolution | features lost near the boresight | treat as a cross-check only; two resolutions |
