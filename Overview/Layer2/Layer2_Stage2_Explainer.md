# Layer 2 — Stage 2 Explainer

**AE 8900 · reference doc · 2026-11-30. Stage 2 is closed.**

This walks through Stage 2 in the order it runs: what it measures, the ideas behind each feature, every check, and what the results add up to. It follows the style of the Stage 1 explainer.

**How to read it.**
- **§0** is the whole stage on one page, with the scorecard.
- **§1–8** are the background. Skip to §9 if you know it.
- **§9–14** are the runs and checks, in order. Each check is laid out the same way: *question*, *how*, *pass if*, *result*, *what it means*.
- **§15–19** put it together.

**Where the numbers come from.** The run of record is `run_stage2.py` of 2026-11-30 11:17 on the $101\times102$ pole field to horizon 12, with Stage 1's three tubes: $10^6$ states, seed 1127, $\delta=0.1194$. The hold test is `hold_test.py`, run at 11:37. Every bar was pre-registered in `Overview/Layer2/Layer2_Stage2_Criteria_2026-11-28.md` before any code ran on this field.

**Companion docs:** the Stage 2 record `Overview/Layer2/Layer2_Stage2_2026-11-30.md`; the criteria; the Stage 1 record and explainer; `Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo) §3; `Overview/Layer2/Layer2_StateReduction_2026-11-05.md` §4.5; the roadmap `Overview/Layer2/Layer2_Roadmap_2026-11-13.md` §5.

---

## 0. Stage 2 on one page

**The question.** Stage 1 left most 6D states unknown for the reach sets. How much is unknown, where is it, and is the theory of where cooperation starts (BanditBounds §3) right on this grid?

**What Stage 2 computes.**
- Stage 1's labels on a sample ten times larger.
- Per state: the two pair values $U_i=V_{RA_1}(\pi_i(x),\tau)$, their bandit-angle derivatives, each pair's Hamiltonian slack, and from these the **seed rate** $\rho^*$. $\rho^*$ is the rate at which one nose must give up margin.
- Histograms of where the gap sits.
- A simulation test of whether a bandit that holds the binding margin loses margin only at seeds.

**The headline.**
- **The gap is $82\,\%$ for $\{a\}$ and $\{a,b\}$,** under $0.6\,\%$ for the avoid sets, and $0.03\,\%$ for the T4 sets. It is everything outside close range. No static feature localizes it further: range separation, equal margin, opposite demand and the seed band all match the whole sample.
- **The seed band is a thin set,** $1.3\,\%$ of the gap at one cell of band. About a third of the equal-margin band is seeds; the slack term removes a third of the opposite-demand states.
- **The hold test passes.** Against the holding bandit, the fixed team laws killed from gap starts on $1.2\,\%$ of runs. In $85$ of those $86$ runs the drop of $\tilde V$ happened in the seed band. Under bandits that don't hold, it happened off the band.
- **The features don't depend on the grid,** and every check passes.

**Scorecard.**

| # | Stage | The question | Pass if | Result |
|---|---|---|---|---|
| C1 | labels | does Stage 2 reproduce Stage 1's 48 shares? | within 3 combined SE (one between 3 and 4 a warning) | **PASS**, largest $\lvert z\rvert=1.46$ |
| C2 | labels | swap, reflection, far-$R_2$, conflicts on the new sample | 0 each | **PASS**, all 0 |
| C3a | derivatives | do lookups at nodes return the stored partial? | $\le10^{-6}$ relative | **PASS**, $6.8\times10^{-15}$ |
| C3b | derivatives | are the partials' ghost rows right? | exactly 0 | **PASS**, 0 |
| C3c | derivatives | is a partial's lookup the central difference of the value lookup? | $\le10^{-5}$ | **PASS**, $3.8\times10^{-8}$ |
| C3d | seed rate | does the closed form of $\rho^*$ match a brute-force scan? | within the scan's resolution | **PASS**, $0.25$ of it |
| C4 | features | on the mirror formation, $U_1=U_2$ and opposite demand? | to the field's asymmetry | **PASS**, $\le2\times10^{-14}$ |
| C5 | features | invariant under swap and reflection? | 0 flag changes | **PASS**, 0 |
| H1 | hold test | enough killing runs under the holding bandit? | $\ge50$ | **PASS**, 86 |
| H2 | hold test | does the holding bandit lose $\tilde V$ in the seed band? | $f_\Sigma\ge0.5$ in $\ge80\,\%$ of killing runs | **PASS**, $98.8\,\%$ |
| H3 | hold test | can the statistic fail? zero and random bandits | median $f_\Sigma\le\frac12$ the hold law's | **PASS**, both $0.000$ |
| E1–E3 | Stage 4 | are cooperation states enriched in the seed band? | §16 | **pending** (G42) |
| — | fine grid | do the features hold on $201\times204$? | report-only | $\Sigma_1$ agrees $98\,\%$ / $96\,\%$ |

---

# Part A — Background

## 1. Why Stage 2 exists

**Stage 1's labels.** Each 6D state gets IN (a team row certifies it), OUT (a bandit row excludes it), TIE (a deciding value is within $\delta$ of zero) or UNKNOWN, separately for each of the six carried sets. UNKNOWN is the **gap**.

**The gap is an upper bound on cooperation.** It holds every state where the team needs coordination the pairwise laws don't supply. It also holds every state the bandit wins but no pairwise row can show. The roadmap's plan: measure the gap, find where it is, and spend 6D compute there.

**Stage 2 does three things:**
1. measures the gap on $10^6$ states, with standard errors;
2. records the location of every gap state, by the features of §7;
3. tests where cooperation can start (§3) and pre-registers a second test for Stage 4.

## 2. Why the reach sets' gap is huge

- **IN for $\{a\}$ or $\{a,b\}$ needs one attacker already winning,** $\text{win}_i$: $V_{RA_1}(\pi_i(x),\tau)<-\delta$. Two independent draws from $\Omega$ give that about $5\,\%$ of the time.
- **OUT needs the bandit to kill an attacker first** (B1–B3), which takes a short commitment and a harmless partner. That is about $3\,\%$.
- **Everything else is unknown unless a value is within $\delta$ of zero.** Neither attacker can win alone, and no pairwise rule can say whether the bandit can evade both with one nose.

So the $\{a,b\}$ gap is, by construction, almost all of $\{\tilde V>\delta\}$, where
$$\tilde V(x)=\min\{U_1,U_2\},\qquad U_i=V_{RA_1}(\pi_i(x),\tau).$$
On $G_{ab}$, $\tilde V>\delta$ holds exactly (the run checks $\min\tilde V/\delta=1.00004$).

## 3. Where cooperation can start

BanditBounds §3 studies the bandit-death event $\{a,b,d\}$. That event equals $\{a,b\}$ off the zero level sets, because d needs a tie (Formulation §5.2). For that event, the **relaxed value** $\tilde V$ is what the team gets with a two-nosed bandit: each pair plays its own 1v1 game. Cooperation means the team forces the kill where $\tilde V>0$.

Three results, none independently checked:

1. **Equal margin (Theorem 2).** If the team forces a kill from $\tilde V>0$, the bandit can make the play cross the equal-margin set $\{U_1=U_2\}$ at positive margin. Off that set one pair binds, and the bandit flies that pair's avoid law and holds it.
2. **Opposite demands, with slack (Proposition 5).** On the equal-margin set, one turn rate holds both margins unless the point is a **seed**: the two pairs ask the bandit to turn opposite ways, and neither has enough slack to give. At seeds $\tilde V$ must fall.
3. **Plays pass near seeds (Theorem 3).** Conditional on a cited principle that has not been checked for this equation.

**In words:** cooperation is born where the bandit is equally threatened by both attackers, they pull its nose in opposite directions, and neither is opening so fast that the bandit can split the difference.

**Why $V_{RA_1}$ and not the single-target $V_1$.** Once an attacker is shot it can't kill later, so each pair's part of the bandit-death event is reach-avoid. Lemma 3 and hypothesis E4 are both about $V_{RA_1}$. $V_1$ would be the relaxed value of a game in which the bandit can't shoot.

## 4. The seed rate $\rho^*$

**A pair's margin under one nose.** At a point where $U_i$ is differentiable and no obstacle is active, against the team's best control (BanditBounds §3.5):
$$\frac{d}{dt}U_i\big(x(t),\tau-t\big)=s_i-\big(\lvert U_{i,\psi}\rvert-U_{i,\psi}\,\sigma_B\big).$$
- $U_{i,\psi}$ is pair $i$'s derivative in the bandit's angle $\psi_i$, so its sign is the turn pair $i$ "demands".
- $s_i=H_i^+\ge0$ is the slack: how far pair $i$'s value is from moving with the horizon.
- Turning the way pair $i$ demands, $\sigma_B=\operatorname{sign}U_{i,\psi}$, makes the bracket zero, and the margin can't fall.

**One nose, two pairs.** The bandit picks one $\sigma_B$. The worst pair's loss rate is minimized at
$$\rho^*=\max\Big\{0,\ \min_{\lvert\sigma_B\rvert\le1}\ \max_i\big(\lvert U_{i,\psi}\rvert-U_{i,\psi}\sigma_B-s_i\big)\Big\}.$$
- **Same signs:** one turn zeroes both brackets, so $\rho^*=0$.
- **Opposite signs:** with $a=\lvert U_{1,\psi}\rvert$ and $b=\lvert U_{2,\psi}\rvert$, the two loss rates are linear in $\sigma_B$ with slopes of opposite sign. They are equal at an interior turn rate, which gives
$$\rho^*=\max\Big\{0,\ \frac{2ab-b\,s_1-a\,s_2}{a+b}\Big\}.$$
- $\rho^*>0$ exactly when $s_1/a+s_2/b<2$: BanditBounds' seed criterion. When the balancing turn rate would leave $[-1,1]$, the criterion already fails, so no clipping is needed.
- **Example.** Equal demands with no slack ($a=b$, $s_i=0$) give $\rho^*=a$: the bandit flies straight between the attackers and loses margin on both at rate $a$.

**Why a rate and not a flag.** $\rho^*$ is in value per unit time. A seed whose $\rho^*$ is tiny drains less than a cell over the horizon and doesn't matter at grid resolution; the strong band (§7) drops those.

## 5. Slack, and "frozen at target"

The pair Hamiltonian, with the attacker minimizing and $L=(\sin\phi+\sin\psi)/R$:
$$H_i=-U_{i,R}(\cos\phi_i+\cos\psi_i)+(U_{i,\phi}+U_{i,\psi})L_i-\lvert U_{i,\phi}\rvert+\lvert U_{i,\psi}\rvert.$$

**For a converged field, $H_i\ge0$ everywhere,** since $\partial_\tau U=\min\{0,H\}=0$.
- Where $U_i<\mathcal{l}_1(\pi_i)$, the value comes from the future and $H_i=0$.
- Where $U_i=\mathcal{l}_1(\pi_i)$, the best margin the attacker will ever have is the one it has now. The value is **frozen at target**, and $H_i$ can be positive.

So slack lives on frozen pairs. Stage 2 found that $77\,\%$ of the gap's pairs are frozen: at medium and long range the bandit can keep each attacker from improving its own margin. There $s_i/\lvert U_{i,\psi}\rvert$ has median $1.09$, so two frozen pairs sum past the criterion's 2 and are not seeds. Opposite signs alone would overstate the seed band by half.

## 6. Derivatives on the grid

- **Angles:** M5's `angular_partials`, central and periodic.
- **Range:** central differences on every interior row, ghost rows included, and one-sided at the first and last rows.
- **Lookup:** the same multilinear rule as the values (`fields.lookup`), ghost rows included, so small $R$ interpolates through the pole.

**The ghost rows.** Ghost row $k$ holds real row $5-k$ with both angles shifted by $n_\phi/2$ (the pole identity).
- Angular derivatives carry the identity over unchanged.
- The chart's radial derivative changes sign through the pole, so $V_R$'s ghost rows are the **negated** mirror.
- Ghost row 0 is one-sided, and no lookup at $R\ge0$ reads it.

**The lattice identity.** On a uniform lattice, multilinear interpolation commutes with a shift of one cell. So the lookup of a central-difference array equals the central difference of the value lookups at steps of one cell, exactly up to rounding. Check C3c uses this.

## 7. The features and the bands

| Feature | Definition | Why |
|---|---|---|
| $R_1$, $R_2$ | ranges | where the gap sits |
| $\Delta$ | $\psi_1-\psi_2$ wrapped; compared with $2\beta=\pi/2$ | the bandit can cover both only within $2\beta$; no player controls $\Delta$ directly |
| $d_Q$ | $\lVert\pi_1(x)-Rf\,\pi_2(x)\rVert/\sqrt2$ in coarse cells | distance to the mirror formation, where the bandit's switching function vanishes (StateReduction §2.1) |
| $m$ | $\lvert U_1-U_2\rvert/\delta$ | equal margin |
| opposite demand | $U_{1,\psi}U_{2,\psi}<0$ | first half of the seed criterion |
| $\rho^*$ | §4 | the seed rate |
| kink proxy | at the nearest node, the forward and backward differences of $V$ in $\psi$ have opposite signs | BanditBounds counts kinks on the equal-margin set as seeds; a grid can't see them |
| frozen | $\lvert U_i-\mathcal{l}_1(\pi_i)\rvert\le\delta$ | where slack can live |

**Bands.**
- $E_c=\{m\le c\}$, the equal-margin band.
- $\Sigma_c=E_c\cap\{\rho^*>0\}$, the seed band.
- $\Sigma'_c=E_c\cap\{\rho^*\tau>\delta\}$, the strong seed band.
- $c=1$ is of record, swept over $0.25$–$4$. One cell is about the noise of a difference of two lookups.

**The mirror formation as a test bed.** If $\pi_2=Rf\,\pi_1$, reflection symmetry gives $U_1=U_2$, $U_{2,\psi}=-U_{1,\psi}$ and $H_1=H_2$. Every such state is equal-margin with opposite demand. That makes a free test of the derivative code and the seed formula (C4).

## 8. Which tests can fail

**The roadmap's test as written.** "Gap states should cluster near the seed set" has two problems.
- **Nothing to compare against.** The gap is almost all of $\{\tilde V>\delta\}$ (§2), so there is no decided population there to compare with. A static enrichment bar would be close to vacuous.
- **The theory doesn't predict it.** Theorems 2 and 3 are about **plays**, not about where gap states sit. A cooperation state can start far from equal margin, as long as its plays reach the seeds in time.

**The hold test checks Proposition 5's mechanism.**
- Stage 1's "avoid the greater threat" bandit flies the binding pair's avoid law, re-chosen every step. Off the equal-margin set it holds the binding margin. On the set it chatters between the two laws, which averages to the intermediate turn rate Proposition 5 uses.
- So along any play $\tilde V$ should fall only inside the seed band.
- The test credits each step's change of $\tilde V$ to the class of the state at the step's start: $\Sigma_1$, $E_1\setminus\Sigma_1$, or off $E_1$. It then asks where the drop went in runs that ended with the bandit dead.
- **What is not trivial about it.** Off the band, the hold law cannot lose margin by construction. Inside the band, Proposition 5 says the drop should fall at seeds and not at the non-seeds, which are twice the volume.
- Bandits that don't hold, zero and random, are the controls.

**The Stage 4 enrichment test** is the cooperation set itself, once the 6D solve labels the stored sample (§16).

---

# Part B — The runs and checks, in order

## 9. Labels and the gap table (and C1)

**The shares,** $\tau=6$, $10^6$ states:

| Set | in | out | tie | unknown |
|---|---|---|---|---|
| $\{a\}$ | 4.61 % | 3.49 % | 10.15 % | 81.75 % |
| $\{a,b\}$ | 4.89 % | 3.21 % | 10.11 % | 81.78 % |
| $\{a,c\}$ | 89.19 % | 3.49 % | 6.75 % | 0.57 % |
| $\{a,b,c\}$ | 89.47 % | 3.21 % | 6.76 % | 0.56 % |
| T4 sets | 99.68 % | 0.006 % | 0.28 % | 0.03 % |

$\tau=4$ is within 0.08 points. The standard error of the gap share is $0.04$ points.

**Populations.** $G_{ab}$ has 817,848 states. The $\{a\}$ gap splits into the $\tilde V>\delta$ part $G_a^V$ (816,376) and the partner-protection part $G_a^P$ (1,130): $A_i$ wins alone but $A_j$ isn't certified safe. So the $\{a\}$ gap is the $\{a,b\}$ gap plus a sliver.

### C1 — Stage 1 reproduced
- **Question.** Does the same labeling code, on an independent sample ten times larger, give Stage 1's shares?
- **How.** The 48 shares (6 sets × 4 labels × 2 values of $\tau$) against Stage 1's $10^5$-state run, in units of the combined standard error with the pooled share.
- **Pass if.** All within 3. One between 3 and 4 would be a warning; the expected count beyond 3 is $0.13$.
- **Result. PASS.** None beyond 2. The largest is $\lvert z\rvert=1.46$, the T4 sets' tie share at $\tau=4$.
- **What it means.** The sample, the labels and the code path are the ones Stage 1 checked.

## 10. Features and location

**Range.** The gap is everything outside close range.

| | $\min R$ median | $\max R$ median | $\min R<3$ |
|---|---|---|---|
| $G_{ab}$ | 5.45 | 9.29 | 15.5 % |
| decided states | 1.92 | 7.34 | 79.2 % |

Every sampled state with both ranges beyond $R_*(\delta)=6.388$ is in the gap; that is $37\,\%$ of it. There both values exceed $\delta$, so no row for $\{a,b\}$ can fire.

**Everything else matches the whole sample:**

| | $G_{ab}$ | all |
|---|---|---|
| $\lvert\Delta\rvert\le2\beta$ | 50.3 % | 50.2 % |
| opposite demand | 49.8 % | 49.7 % |
| $E_1$ | 3.99 % | 3.77 % |
| $\Sigma_1$ | 1.29 % | 1.28 % |
| $d_Q<4$ cells | 0.09 % | 0.08 % |

- **$\lvert\Delta\rvert$ is uniform** to 0.06 points per $5°$ bin.
- **Opposite demand is one half,** as two independent pairs give.
- **The mirror formation is a negligible volume.**

**The seed band** is closer in than the gap: the median $\max R$ is $6.56$ in $\Sigma_1$. Its rates are large: the median $\rho^*$ is $0.30$, which drains $15\,\delta$ over the horizon. That is why $\Sigma'_1$ is nearly all of $\Sigma_1$ ($1.21$ against $1.29\,\%$).

**The avoid-set gaps** ($0.57\,\%$, report-only) are close engagements: some attacker is in the bandit's kill reach, and the other threatens within the kill time. They are enriched in equal margin, $E_1$ at $10$–$13\,\%$, but the seed theory doesn't cover them.

### Slack (report-only)
- **Question.** Is slack positive only on frozen pairs, as §5 says?
- **Result.** Frozen pairs (76.6 %): median $s/\lvert U_\psi\rvert=1.085$. The rest: $0.0024$, at scheme-noise size. **Yes.**
- **What it means.** The slack term is not a detail. Within $E_1$, $49.5\,\%$ of states have opposite demand and $32.3\,\%$ are seeds.

## 11. Tolerance and band sweeps

| | $c$ or $\delta$ = 0.25 | 0.5 | 1 | 2 | 4 |
|---|---|---|---|---|---|
| $\Sigma_c$ in $G_{ab}$ (band width) | 0.32 % | 0.64 % | 1.29 % | 2.56 % | 5.00 % |
| $\Sigma_1$ in $G_{ab}$ ($\delta$ in cells) | — | 0.65 % | 1.29 % | 2.50 % | — |
| $\{a,b\}$ unknown ($\delta$ in cells) | — | 84.85 % | 81.78 % | 75.77 % | — |

- **Linear in width:** the seed band behaves as a thin set around a hypersurface.
- **The gap shrinks as $\delta$ grows,** because the tie class grows, about 3 points per half cell, as in Stage 1. The tie class is grid resolution, not structure.

## 12. Checks C2–C5

### C2 — Stage 1's set checks on the new sample
- **Question.** Do the attacker swap, reflection, far-$R_2$ limit and no-conflict properties still hold on $10^6$ states?
- **How.** `run_stage1.set_checks`, unchanged.
- **Pass if.** 0 each. **Result. PASS:** 0 each at both $\tau$. Raw nesting has 0 violations, and the v0.4 §8.1 regression has 0 mismatches at both thresholds.
- **What it means.** The guard fails at $6.14$ and holds above $R_*(\delta)=6.388$, as in Stage 1.

### C3 — the derivative lookups
- **Question.** Do the partials mean what §6 says?
- **How and results:**

| Part | Test | Bar | Result |
|---|---|---|---|
| a | lookup at every real node against the stored array | $10^{-6}$ relative | $6.8\times10^{-15}$ |
| b | ghost rows: angular partials mirror, $V_R$ negated mirror | exactly 0 | 0, 0, 0 |
| c | lattice identity at $10^5$ states, $1\le R\le12-2\Delta R$ | $10^{-5}(1+\lvert\cdot\rvert)$ | $3.8\times10^{-8}$ (float32 storage) |
| d | $\rho^*$'s closed form against a 2001-point scan of $\sigma_B$ | $10^{-3}(a+b)$, same sign | $0.25$ of the bar, 0 mismatches |

- **What it means.** The partials are M5's rule, the pole is handled, and the seed formula is right.

### C4 — the mirror formation
- **Question.** On $\pi_2=Rf\,\pi_1$, do the features show equal margin and opposite demand to the field's own asymmetry $e_T$?
- **Pass if.** Each identity within its propagated bar, and opposite demand on at least $99.9\,\%$.
- **Result. PASS.** Every identity holds to $2\times10^{-14}$ or better. The field's asymmetry is $e_T=0$ at $\tau=4$ and $6.0\times10^{-8}$ at $\tau=6$. Opposite demand holds on $100\,\%$.
- **What it means.** The bandit-angle derivatives have the right signs on both pairs. The residuals sit far below $e_T$: multilinear lookup on a reflection-symmetric lattice is symmetric, and random states miss the few nodes where the asymmetry sits.

### C5 — feature invariance
- **Question.** Are the features symmetric in the two attackers and under reflection?
- **Result. PASS.** The swap is exact. IEEE addition and multiplication commute, so $\rho^*$'s formula is symmetric to the bit. Reflection changes $m$ by $5\times10^{-14}$ and $\rho^*$ by $1\times10^{-14}$. No flag changes at any $c$.

## 13. The fine grid (report-only)

**Features of the same states** read from the $201\times204$ field, with the coarse labels:

| | $P(\text{fine}\mid\text{coarse})$ | $P(\text{coarse}\mid\text{fine})$ |
|---|---|---|
| sign of $U_{i,\psi}$ | 0.997 (agreement) | |
| opposite demand | 0.994 | 0.995 |
| $E_1$ | 0.992 | 0.992 |
| $\Sigma_1$ | 0.983 | 0.964 |

- **$m$ moves very little:** the median of $m^{\text{fine}}-m^{\text{coarse}}$ is $0.002$ cells, and $98\,\%$ of states lie within $0.1$ cell.
- **The team side agrees at equal absolute $\delta$** within $0.07$ points, as Stage 1 §5b found.
- **What it means.** The seed band is a property of the field, not of the coarse grid. The few disagreements sit at the band's edges.

## 14. The hold test

**How.**
- **Starts and runs.** 1000 starts from $G_{ab}$, each against Stage 1's seven team laws: 7000 runs per bandit law. The hold law is "avoid the greater threat"; the controls are zero and random.
- **Tracking.** At each step $U_i$ is read at the remaining horizon $\tau-t$, linear between snapshots, and the class comes from the nearest snapshot's partials.
- **Killing runs.** Outcome a, b or d at the 2v1 first touch.
- **The statistic.** $f_\Sigma=D_\Sigma/D$, the seed band's share of the net drop.

**Bars and results:**

| # | Pass if | Result |
|---|---|---|
| H1 | $\ge50$ killing runs under hold | **86** — PASS |
| H2 | $f_\Sigma\ge0.5$ in $\ge80\,\%$ of them | **$98.8\,\%$** (85 of 86) — PASS |
| H3 | zero, random: median $f_\Sigma\le0.549$ | **$0.000$, $0.000$** — PASS |

**Per law:**

| Bandit | Kill rate | $\Sigma_1$ / $E_1\setminus\Sigma_1$ / off $E_1$ (median shares) |
|---|---|---|
| hold | 1.2 % | 1.10 / 0.00 / $-0.09$ |
| zero | 16.7 % | 0.00 / 0.00 / 1.00 |
| random | 17.2 % | 0.00 / 0.00 / 1.00 |

**What it means.**
- **Under the holding bandit, the drop happens where Proposition 5 says.** $\tilde V$ falls in the seed band and nowhere else. It falls at no non-seed in the equal-margin band, which has twice the seed band's volume. Off the band it rises a little, which is why $f_\Sigma>1$.
- **Under bandits that don't hold, the team pushes $\tilde V$ down anywhere.** The statistic can fail, and does for them.
- **The result doesn't depend on the band.** It is the same at $c=0.5$ and $2$ and with $\Sigma'_1$.
- **Kills against the holding bandit are rare.** Most came from "both pursue" (55) and "both kill" (24). That suggests most of the gap may be states the bandit can deny by holding. It is a suggestion only: the team laws are fixed, not cooperative, and the bandit is greedy, not optimal.
- **Bookkeeping.** $63\,\%$ of the hold runs pass $R=12$, because the holding bandit runs away; none of the killing runs do. Lookups clamp $R$ at 12, as the simulator's laws do.

---

# Part C — Putting it together

## 15. What Stage 2 establishes

**Established, on the coarse grid:**
- **The gap's size,** $81.8\,\%$ for $\{a,b\}$, to $0.04$ points. It is an upper bound on the cooperation set.
- **The gap's location:** all of medium and long range, and part of close range, with no further static structure.
- **The seed band,** $1.3\,\%$ of the gap, robust to the grid. Its slack term matters.
- **Proposition 5's mechanism in simulation:** a holding bandit loses $\tilde V$ only at seeds.

**Not established:**
- **The cooperation set.** That needs the 6D value (Stage 4).
- **BanditBounds §3's proofs.** The hold test is evidence, with a greedy stand-in for the holding bandit.
- **Theorem 3, that every forced kill passes near the seed set.** The killing runs here do pass through it, but they are kills by fixed laws against one bandit law.
- **Kinks,** beyond the proxy (4.2 % of $\Sigma_1$).
- **The avoid-set gaps' structure,** which the theory doesn't cover.

## 16. What comes next

| Item | Where | Status |
|---|---|---|
| Score E1–E3 | Stage 4, on G42 | pre-registered; the sample file must be kept |
| A targeted fine solve | Stage 4 | not justified by location: the gap is spread out |
| The cooperation set and the doctrine region | Stage 4 | first measured there |

**The E tests.** On the stored gap sample, cooperation states (gap states the G42 solve certifies IN for $\{a,b\}$ at $\tau=6$) must number at least 100 (E1). They must sit in $\Sigma_1$ at least twice as often as gap states overall, which is $2\times1.29\,\%$ (E2). And their share must fall across the bins $m\in[0,1),[1,2),[2,4),[4,\infty)$ (E3).

**A caution for reading E2.** Theorem 3 is about plays, so cooperation states need not start near seeds. If E2 fails while the hold test passed, cooperation states start away from equal margin. That would be a fact about where they lie, not a failure of the mechanism.

## 17. How to read a run

| Where in the log | Look at | Run of record |
|---|---|---|
| header | field, three tubes, $\delta$, $n$, seed | `101x102_T12_pole`, B1–B3, 0.1194, $10^6$, 1127 |
| `== 1-2` | shares; populations | §9 |
| `== 3-4` | $\min\tilde V/\delta$ on $G_{ab}$ | must exceed 1: $1.00004$ |
| `== 3-4` | per population: $\lvert\Delta\rvert\le2\beta$, opposite demand, $E_1$, $\Sigma_1$, $\Sigma'_1$, kink | $G_{ab}$ 50.3 / 49.8 / 4.0 / 1.29 / 1.21 / 4.2 % |
| `== 3-4` | slack line | frozen 1.09, other 0.002 |
| `== 5` | sweep | §11 |
| `== 6` | C1 to C5 lines | all PASS |
| `== 7` | fine agreement; team side | §13 |
| hold log | per law: killing runs, $f_\Sigma$ median and share; bars | §14 |

**What would be a real problem:**
- any FAIL in C1–C5;
- $\min\tilde V/\delta\le1$ on $G_{ab}$;
- a hold-law $E_1\setminus\Sigma_1$ share well above 0;
- a control whose $f_\Sigma$ approaches the hold law's;
- any anomalous run ($D\le0$);
- $D_\Sigma+D_E+D_O\ne D$ beyond round-off.

## 18. Concepts worth having straight

- **The gap is an upper bound.** It holds cooperation states, and also states the bandit wins that no pairwise row can show.
- **Opposite demand alone is a coin flip.** Two independent pairs give about $50\,\%$. The seed criterion's content is in the slack term and the equal-margin band.
- **Slack lives where the value is frozen at target.** There the attacker's best margin is the current one, so the bandit can afford to turn away from it.
- **$\rho^*$ is a rate.** Seeds that can't drain a cell over the horizon don't matter at grid resolution; here almost all of them can.
- **A theorem about plays doesn't predict where starting states sit.** That is why the static clustering test was replaced by the hold test.
- **Off the band, the hold law holds by construction.** The test's content is the split inside the band.
- **A greedy holding bandit is a stand-in, not the optimal bandit.** Kills against it are not cooperation certificates, and survivals are not denials.

## 19. File map

```
layer2/stage2/_stage1.py        puts layer2/stage1 on the import path (Stage 1 modules reused, not copied)
layer2/stage2/derivs.py         grid partials V_R, V_phi1, V_phi2 (cached), their lookup, the kink proxy
layer2/stage2/seed.py           pair Hamiltonian, slack, opposite demand, rho* (closed form and scan)
layer2/stage2/features.py       per-state features, the bands, packing for the sample file
layer2/stage2/gap.py            share table, populations, fixed histograms, band shares, slack check
layer2/stage2/checks2.py        C1, C3, C4, C5
layer2/stage2/fine.py           fine-grid agreement and the team-side replicate
layer2/stage2/run_stage2.py     the whole jax-free sequence; writes stage2_out/stage2_<grid>.{log,json} and _sample.npz
layer2/stage2/hold_test.py      the hold test (jax through sim2v1); writes stage2_out/hold_<grid>.{log,json}
layer2/stage2/plot_stage2.py    the location histograms as PDF, to the folder it is launched from
```

**Cost.** `run_stage2.py`: 828 s for $10^6$ states with all three tubes and the fine pass. `hold_test.py`: about 3.5 minutes for 21,000 runs.
