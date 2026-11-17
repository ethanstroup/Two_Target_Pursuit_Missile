# Layer 2 — Reducing the 2v1 state space

**AE 8900 · 2026-11-05, revised 2026-11-16 (written 2026-11-14) · Ethan Stroup**
**Status:** formulation note, first Layer 2 record. Nothing here is solved on a grid yet. Revised
to fold in the bandit-side bounds session and the literature re-checks, and again on 2026-11-16
after the referee check of the pairwise bounds (changelog below).
**Parent:** `Overview/ProblemStatement.md` §5 (six-state dynamics, four target sets, §5.5 scope note).
**Companion:** `Overview/Layer2/Layer2_Formulation_2026-11-16.md` (v0.3.1), called "the Formulation" below.
**Checks:** `layer2/check_reduction.py` (sympy + numpy, about 1 min). Results in §8.

Notation follows the project: $x=(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$, D&S sign convention,
$\nabla V$ with components $V_{R_i}, V_{\phi_i}, V_{\psi_i}$. The projection onto pair $i$ is
$\pi_i(x)=(R_i,\phi_i,\psi_i)$, read as the 1v1 state $(R,\phi_1,\phi_2)$ with the attacker as
player 1 and the bandit as player 2. Layer 1 objects enter through it: $W_1$, $W_2$, $D$ (M5),
$V_1$, $V_2$ (single-target), $V_{RA_1}$, $V_{RA_2}$ (reach-avoid).

**Status tags** are the Formulation's. **[SCRIPT]**: established by a run script on record.
**[CHECKED]**: confirmed line by line by an independent referee check.
**[UNVERIFIED]**: argued in a session note that had no checking session, or only conjectured; the
reason is given with the tag.

## Changelog, 2026-11-05 → 2026-11-16

| # | Change | Section | Source |
|---|---|---|---|
| 1 | Layer 1 values written in the current project form ($V_1$, $V_2$, $V_{RA_1}$, $V_{RA_2}$) | all | project convention of 2026-11-10 |
| 2 | "One new 3D solve" becomes three cooperative 3D solves with one solver | §0 item 4, §7 item 1 | `Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo) §2.4, §4.2 |
| 3 | $K_1$ is not a separate set; (a) read by strict sign | §4.2(a), §4.4, §9 | `Layer2_ContinuationDeterminacy_2026-11-14.md` (project note, not in the repo) §5.2; ColdReview F7.1 |
| 4 | New bound (c′): at least one attacker survives | §4.2 | BanditBounds Proposition 2 |
| 5 | (e) restated by strict sign with the cooperative tube value; new bounds (f) and (g) for "the bandit takes one and survives" and "the bandit takes both" | §4.3 | BanditBounds Theorem 1, Corollary 1 |
| 6 | The conjecture of §4.5 replaced by what the session showed, with each part's status | §4.5 | BanditBounds §3 |
| 7 | Hu and Hirsch bullets corrected | §6 | Layer 2 lit review changelog v1.2 and v1.5 (wording from the 2026-11-11 re-check) |
| 8 | Open items updated | §9 | the above |

| 9 | Bounds (a), (c′), (e), (f), (g) checked by an independent referee and given the horizon conditions the check found; (c′) corrected to need a longer field | §4.2, §4.3, §9 | `Layer2_ProofCheck_PairwiseBounds_2026-11-16.md` (project note, not in the repo) |

Changes 3 to 5 were arguments with no checking session when written; change 9 records their check.
Change 6 (§4.5) is still unchecked. Each item is tagged where it appears.

---

## 0. Bottom line

1. **Six is the minimum for an exact reduction.** No continuous symmetry is left, and no function
   of the state is conserved under all controls (§1). Every further reduction is either discrete
   (a factor of 4 in volume, not in dimension) or a bound.
2. **The discrete symmetries are worth more than their factor of 4.** Their fixed sets are 3D, and
   on the mirror-formation set the bandit's switching function is identically zero. That set is
   where the bandit decides which attacker to engage (§2).
3. **The one-nose coupling can be isolated.** In coordinates $(R_1,\phi_1,R_2,\phi_2,\Delta,\bar\psi)$
   the bandit's control enters one equation, and the angular separation $\Delta$ has no $\sigma_B$
   in it (§3).
4. **Relaxing the bandit to two independent noses decouples the game exactly into two Layer 1
   games.** That gives inner and outer bounds on the 2v1 outcome sets from 3D objects already
   computed, plus three cooperative 3D solves with one solver (target functions $\mathcal{l}_1$,
   $V_{RA_1}$, $-V_{RA_2}$) (§4). The 6D problem only has to be solved in the gap between the
   bounds, and that gap is where cooperation lives. The bounds are proved under conditions on the
   field horizons [CHECKED]; one of them needs a Layer 1 field longer than the delivered one.
   None has been computed.

---

## 1. Why six is the floor

Configuration space is three planar poses, $9$ dimensions, and $SE(2)$ removes 3. Constant speed
fixes the time scale and the common turn radius fixes the length scale, so nothing else acts.

A conserved quantity would also do it, so check for one. A function $I(x)$ with $\dot I=0$ for every
control must satisfy $\partial I/\partial\phi_1=\partial I/\partial\phi_2=0$ (from $\sigma_1,\sigma_2$)
and $\partial I/\partial\psi_1+\partial I/\partial\psi_2=0$ (from $\sigma_B$), and then be constant
along the drift and all its brackets. With drift $f_0$ and control fields
$g_1=\partial_{\phi_1}$, $g_2=\partial_{\phi_2}$, $g_B=\partial_{\psi_1}+\partial_{\psi_2}$, the six
fields $\{g_1,g_2,g_B,[f_0,g_1],[f_0,g_2],[f_0,g_B]\}$ span $\mathbb{R}^6$ at every one of 2000
random states (check 3). So $\nabla I=0$ on an open dense set and $I$ is constant.

The costate first integrals $I_i$ of ProblemStatement §5.2 do not contradict this. They live in
costate space and say nothing about the state.

**Consequence:** "reduce the space" has to mean symmetry quotients, restriction to invariant or
fixed sets, or bounds that are exact for a nearby game. The rest of this note works through each.

---

## 2. Discrete symmetries and their fixed sets

| Map | Action on $x$ | Controls | Fixed set |
|---|---|---|---|
| $Rf$ (reflection) | $(R_i,\phi_i,\psi_i)\mapsto(R_i,-\phi_i,-\psi_i)$ | all $\sigma\mapsto-\sigma$ | $\phi_i,\psi_i\in\{0,\pi\}$, 2D |
| $P$ (attacker exchange) | pair 1 $\leftrightarrow$ pair 2 | $\sigma_1\leftrightarrow\sigma_2$ | $\pi_1(x)=\pi_2(x)$, 3D (stacked attackers) |
| $Q=Rf\circ P$ | $(R_1,\phi_1,\psi_1)\mapsto(R_2,-\phi_2,-\psi_2)$ and back | $\sigma_1\mapsto-\sigma_2$, $\sigma_B\mapsto-\sigma_B$ | $R_1=R_2$, $\phi_2=-\phi_1$, $\psi_2=-\psi_1$, 3D (mirror formation) |

All three are symmetries of the dynamics (check 1). The target sets are preserved because
$\underline R$ and $\bar R$ are even in the aspect angle: $Rf$ maps each of the four sets to itself
and $P$ swaps the attacker indices. **$P$ is a symmetry of the game only if the team objective treats
the two attackers alike.** Any §5.4 ordering does, unless §8 item 4 (a designated primary) is adopted.

So the value is invariant under the group $\{1,Rf,P,Q\}\cong\mathbb{Z}_2\times\mathbb{Z}_2$, and a
grid solve needs only a quarter of the domain. That is a constant factor, not a dimension.

### 2.1 The mirror-formation set is the bandit's decision locus

Differentiating $V\circ Q=V$ at a fixed point of $Q$ gives
$$V_{\psi_1}=-V_{\psi_2},\qquad V_{\phi_1}=-V_{\phi_2},\qquad V_{R_1}=V_{R_2}.$$
The bandit's switching function is $\partial H/\partial\sigma_B=V_{\psi_1}+V_{\psi_2}$, so **it
vanishes identically on the mirror-formation set wherever $V$ is differentiable** (check 4). The team
laws there are mirror images, $\sigma_2^*=-\sigma_1^*$.

The set is invariant under mirror team play with $\sigma_B=0$, and $\sigma_B\neq0$ leaves it at
$\frac{d}{dt}(\psi_1+\psi_2)=2\sigma_B$ (check 4). Two cases follow:

- **$V$ differentiable there:** the bandit is singular, flying straight between the two attackers.
  This is a universal surface for the bandit.
- **$V$ not differentiable there:** the bandit turns toward either attacker with equal value. This is
  a dispersal surface, which is role determination in Isaacs's sense.

Either way the mirror-formation set lies in the bandit's switching or dispersal locus. **Prediction,
testable on any 2v1 solution:** the bandit's which-attacker dispersal surface (5D) contains the
mirror-formation set wherever $V$ has a kink there. Merz's times-to-go test (LitReview index, Method)
tells the two cases apart: on a barrier dispersal point the competing paths have different
times-to-go, and on a game-of-degree dispersal surface they are equal.

### 2.2 The stacked set is the team's split decision

On $\pi_1(x)=\pi_2(x)$ the same argument gives $V_{\phi_1}=V_{\phi_2}$, so the attackers either turn
together or split with equal value. With the attackers glued, the game is exactly the Layer 1 1v1.
So the stacked set carries the 1v1 answer, and any team gain there comes from splitting. That is a
clean 3D place to look for the first cooperation effect.

---

## 3. Coordinates where the one nose is one equation

Replace $(\psi_1,\psi_2)$ by the LOS separation and the bisector aim,
$$\Delta=\psi_1-\psi_2,\qquad \bar\psi=\tfrac12(\psi_1+\psi_2).$$
With $L_i=(\sin\phi_i+\sin\psi_i)/R_i$:
$$\dot\Delta=L_1-L_2,\qquad \dot{\bar\psi}=\tfrac12(L_1+L_2)+\sigma_B,\qquad
\dot\phi_i=L_i+\sigma_i,\qquad \dot R_i=-(\cos\phi_i+\cos\psi_i).$$

- **$\Delta$ contains no $\sigma_B$** (check 2). It is the inertial angle between the two LOS lines,
  so the bandit's heading cannot change it directly. The bandit moves it only through $\bar\psi$,
  which changes its own velocity and so the LOS rates. That is a relative-degree-two path.
- **The bandit term in the Hamiltonian is $|V_{\bar\psi}|$**, with $V_{\bar\psi}=V_{\psi_1}+V_{\psi_2}$.
  All of "one nose" is that single absolute value.
- **The $2\beta$ condition of §5.3 is $|\Delta|\le2\beta$**, a condition on a coordinate the bandit
  does not control. That is why "can the team hold $|\Delta|>2\beta$?" is a natural barrier question:
  the bandit's only lever on it is indirect.

The dimension is unchanged. What changes is that the coupling is now visible in one place.

---

## 4. The two-nose relaxation: exact decomposition, sound bounds

Give the bandit two independent controls, $\sigma_{B1}$ driving $\psi_1$ and $\sigma_{B2}$ driving
$\psi_2$. Call this game $\mathcal G^{2B}$ and the true game $\mathcal G$.

- **$\mathcal G^{2B}$ decouples exactly.** Each pair is a Layer 1 1v1 game with its own controls. The
  stopping rule couples them only through "the game ends when the bandit dies", and an attacker's
  death does not change the other pair's dynamics.
- **The bandit is stronger in $\mathcal G^{2B}$**, because any $\mathcal G$ strategy is a
  $\mathcal G^{2B}$ strategy with $\sigma_{B1}=\sigma_{B2}$. So team guarantees in $\mathcal G^{2B}$
  hold in $\mathcal G$, and bandit guarantees in $\mathcal G$ hold in $\mathcal G^{2B}$.

### 4.1 Where the one-nose constraint binds

The bandit terms of the two Hamiltonians are
$$\underbrace{|V_{\psi_1}+V_{\psi_2}|}_{\mathcal G}\ \le\ \underbrace{|V_{\psi_1}|+|V_{\psi_2}|}_{\mathcal G^{2B}},$$
with equality exactly when $V_{\psi_1}V_{\psi_2}\ge0$ (check 5). **The single nose costs the bandit
something only where the two pairs ask it to turn in opposite directions.** Where they agree, the
relaxed and true Hamiltonians are identical. The mirror-formation set of §2.1 is the extreme case,
$V_{\psi_1}=-V_{\psi_2}$.

### 4.2 Bounds available now (no new solve)

These hold for any team objective, because they are guarantees of events, not of a ranked outcome
(ProblemStatement §5.4 semantics). Under the Formulation's first-touch convention the Layer 1 sets
are read by strict sign. That reading, and bounds (a) and (c′) below, were confirmed by the referee
check of 2026-11-16 under conditions on three horizons: $T$ of the pair field, $\tau$ of the 2v1
phase, and $T_c$ of a continuation counted from the first touch (Formulation §7 has the full
table). [CHECKED] Reading every bound from one stored field still needs equal upper and lower
values. [UNVERIFIED: Formulation §1]

**(a) Team kills the bandit, inner bound.** If $V_{RA_1}(\pi_i(x))<0$ for either $i$, attacker $i$
kills the bandit and survives, against any $\sigma_B$ signal, so whatever the bandit does about the
other pair. The field horizon must satisfy $T\le\tau$ and $T\le T_c$ (Formulation §7, row T1). So
$$\{x:\ V_{RA_1}(\pi_1(x))<0\}\ \cup\ \{x:\ V_{RA_1}(\pi_2(x))<0\}\ \subseteq\ \mathcal K_{\text{team}},$$
where $\mathcal K_{\text{team}}$ is the true set from which the team can force the bandit's death.
The 11-05 version stated this with $W_1=\{V_{RA_1}\le0\}$ and offered a forced-kill set
$K_1\supseteq W_1$ in its place. $K_1$ is not a separate set: the value that defines it equals
$V_{RA_1}$ on every live state [SCRIPT: Formulation §10, check 11]. And the non-strict set fails on
the tie set $W_1\cap W_2$, where the bandit can force a tie with $A_i$ (ColdReview F7.1).
"Kills alone" and "forces the kill, mutual allowed" can differ only inside $\{V_{RA_1}=0\}$.

**(b) Bandit survives, outer bound.** The bandit can guarantee its own survival in $\mathcal G$ only
from states outside the set in (a).

**(c) Attacker safety, exact sufficient condition.** If $V_2(\pi_i(x))>0$, attacker $i$ can keep
itself out of $T_{B\to A_i}$ forever against any $\sigma_B$. If this holds for both pairs, the team
can guarantee no losses. By test C2 every live 1v1 state at $R\ge8$ is a guaranteed draw, so
**at long range both attackers are individually safe, and the long-range 2v1 is one-sided.** The only
open question there is whether the team can force a kill. Formulation §7 uses the larger set
$\{V_{RA_2}\circ\pi_i>0\}$ in place of $\{V_2\circ\pi_i>0\}$.

**(c′) At least one attacker survives, inner bound.** If $V_{RA_2}(\pi_i(x))>0$ for either $i$,
attacker $i$ is not killed, against any $\sigma_B$ signal and whatever happens to the other pair.
So the bandit can take both only where $V_{RA_2}\circ\pi_i\le0$ for both pairs. [CHECKED:
BanditBounds Proposition 2, an argument after Chen, Zhou & Tomlin] **This needs the field at
horizon $T\ge\tau+T_c$, not the delivered $T_c$:** after $A_j$ is lost at $t_e$ the continuation
runs to $t_e+T_c$, and a horizon-$T_c$ guarantee stops at $T_c$. The delivered field is enough only
if its sign set has stopped changing by $T_c=6$, which is not verified (Formulation §7, row T4).

### 4.3 Time-indexed bounds (needs stored $\tau$-snapshots)

**(d) Team kills with no losses, inner bound.** If for some $\tau$ we have $\pi_i(x)\in W_1(\tau)$
(the reach-avoid tube at horizon $\tau$) and $V_2(\pi_j(x),\tau)>0$ (attacker $j$ survives $\tau$),
then attacker $i$ kills by $\tau$ and attacker $j$ is alive at the kill. This needs a union over
$\tau$: $W_1(\tau)$ grows with $\tau$ and the survival set shrinks. Read $W_1(\tau)$ by strict sign,
as in (a).

**(e) Bandit takes an attacker first, inner bound.** Needs the cooperative tube value
$V_{co}[h](y,\tau)=\inf_{\sigma_1,\sigma_2}\min_{t\le\tau}h(y(t))$, a one-player reach problem,
with $h=\mathcal{l}_1$. If for some $\tau$
$$V_{RA_2}\big(\pi_i(x),\tau\big)<0\quad\text{and}\quad V_{co}[\mathcal{l}_1]\big(\pi_j(x),\tau\big)>0,$$
the bandit commits to its 1v1 strategy against $A_i$. No attacker holds a shot before the first
touch, and that touch is the bandit's. An attacker is lost. Its complement is an outer bound on
the team's no-loss set. The 11-05 version's $\mathcal R^{\text{co}}(\tau)$ is
$\{V_{co}[\mathcal{l}_1](\cdot,\tau)\le0\}$.

**(f) Bandit takes one and survives, inner bound.** The same with $h=V_{RA_1}(\cdot,T_c)$: every
pair-$j$ state reachable within $\tau$ is one from which the bandit cannot be killed. The outcome
is e or f.

**(g) Bandit takes both, inner bound.** The same with $h=-V_{RA_2}(\cdot,T_c)$: every pair-$j$ state
reachable within $\tau$ is one from which the bandit wins the 1v1. The outcome is f, within
$\tau+T_c$. Condition (g) implies (f) and (e).

(f) and (g) each need one more 3D solve, with the same solver as (e) and $T_c=6$ the horizon of the
delivered field. The condition has to hold along the whole tube, not at the initial state:
$\pi_j(x)\in W_2$ at the start is not enough, because $W_2$ is a guarantee for a bandit flying its
pair-$j$ strategy (BanditBounds §2.2 has a counterexample in a toy game).

**Status of (e), (f), (g).** Confirmed line by line by the referee check of 2026-11-16 [CHECKED],
with these conditions: $\tau\le\tau_{2v1}$ for (e), and $\tau\le\min\{\tau_{2v1},T_c\}$ for (f) and
(g), where $\tau_{2v1}$ is the horizon of the 2v1 phase. (g) needs no value equality; (f) reads
$V_{RA_2}$ and $V_{RA_1}$ from opposite sides, so one stored field needs it. (g) implies (f) and
(e) with no value equality. What each bound excludes is the team's set in the response sense;
excluding a team strategy guarantee needs equal 6D values (Formulation §7). Nothing has been
computed. The bounds charge the bandit for ignoring
$A_j$ while it commits, so they are expected to be small.

### 4.4 The gap set, and a definition of cooperation

Let $\mathcal G_{\text{gap}}$ be the states left undecided by (a) to (g) and (c′). **The 6D problem
only has to be solved there**, with (a) to (g) and (c′) as boundary data. Within the gap, the
cooperation region
$$\mathcal C=\mathcal K_{\text{team}}\setminus\big(\{V_{RA_1}(\pi_1(x))<0\}\cup\{V_{RA_1}(\pi_2(x))<0\}\big)$$
is a precise version of the LitReview synthesis line "cooperation pays exactly where no single
teammate is individually sufficient". It is also the set that has to beat Hayoun & Shima's null
hypothesis (two attackers each flying the unchanged 1v1 law).

The gap volume can be measured before any 6D code exists. Sample pairs of 3D grid nodes, classify
each product state by (a) to (g) and (c′), and count. That turns "is 6D needed, and where" into a
number.

### 4.5 Where cooperation enters

For the bandit-death event the relaxed value is $\tilde V=\min\{U_1,U_2\}$ with
$U_i=V_{RA_1}\circ\pi_i$. The team forces the kill wherever $\tilde V<0$. Cooperation is the team
forcing it where $\tilde V>0$. Results from `Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo) §3, which
replace the 11-05 conjecture. That note had no checking session, so each item says what is on
record by script and what is argument.

1. **The event is pairwise.** The bandit dies exactly when some pair's own first touch is a kill, so
   the stopping rule and the continuation add nothing beyond the two pair trajectories
   [SCRIPT: 0 violations in 60,000 exact paths]. Where $\tilde V>0$ on live states no obstacle is
   active, because each $U_i$ is at least its obstacle $-\mathcal{l}_{B_i}$, which is negative there.
   The 11-05 sketch left both the obstacle terms and the continuation unhandled.
2. **Equal margin.** If $\tilde V>0$ and a team strategy forces the kill, the bandit can make the play
   cross $\{U_1=U_2\}$ at positive margin, and can choose which attacker makes the kill.
   [UNVERIFIED: BanditBounds Theorem 2, an argument in game form with no smoothness assumed; no
   checking session]
3. **Opposite demands, with a correction.** $\tilde V$ is a viscosity supersolution of the one-nose
   equation on $\{\tilde V>0\}$, and a solution except on a seed set inside the equal-margin set.
   Where both $U_i$ are differentiable, a point is a seed exactly when
   $$U_{1,\psi}U_{2,\psi}<0\qquad\text{and}\qquad\frac{H_1^+}{\lvert U_{1,\psi}\rvert}+\frac{H_2^+}{\lvert U_{2,\psi}\rvert}<2,$$
   with $U_{i,\psi}=\partial U_i/\partial\psi_i$ and $H_i^+$ the slack of pair $i$'s own Hamiltonian,
   which is zero unless $U_i=\mathcal{l}_{A_i}$ for converged fields. Off the seeds one turn rate
   holds both margins. The 11-05 conjecture had opposite signs alone; that is not enough where a
   pair's value is frozen with slack. Equal-margin points where a $U_i$ has a kink are counted as
   seeds. [SCRIPT for the algebra: the Hamiltonian identity to $5\times10^{-15}$ and the criterion
   against a scan, 0 mismatches in 60,000 random cases. UNVERIFIED for the viscosity statements:
   BanditBounds Proposition 5, argument only]
4. **Not proved:** that every forced kill from $\tilde V>0$ must pass near the seed set, and not only
   through the equal-margin set. It follows from item 3 and a sub-dynamic-programming principle
   that has not been checked for this equation. No counterexample was found. **[UNVERIFIED]**

In words: cooperation is born where the bandit is equally threatened by both attackers, they pull
its nose in opposite directions, and neither is opening so fast that the bandit can split the
difference.

**Scope.** The bandit-death event is the up-set $\{a,b,d\}$, which is not one of the six sets the
Formulation carries. The argument was not attempted for the carried reach sets $\{a\}$ and
$\{a,b\}$, which also require an attacker to survive.

**Cheap check, unchanged in spirit:** on sampled product states compute the seed set from the
Layer 1 fields and plot it against the gap set of §4.4.

---

## 5. Reductions by assumption (not exact)

| Restriction | Dimension | What it is |
|---|---|---|
| $R_2\to\infty$ | 3 | Layer 1 exactly. ProblemStatement §9's regression test |
| Stacked attackers, $\pi_1=\pi_2$, glued controls | 3 | The 1v1. Team restricted, so its sets are inner bounds there |
| Mirror formation with $\sigma_B=0$ forced | 3 | Invariant (§2.1) but not a game: bandit restricted, so it gives outer bounds on team sets, and loose ones |
| Both $R_i\ge8$ | 6 | Attackers safe by C2. One-sided reach question for the team (§4.2c) |
| Large $R_i$ | 6 | $L_i=O(1/R_i)$, so $\Delta$ is slow and nearly a parameter. A family of 5D problems indexed by $\Delta$, approximate only |

---

## 6. Precedent in the literature (found 2026-11-05; reviewed since in `Layer2_LitReview_Index.md` (project note, not in the repo))

**None of these fills the project's gap** (LitReview thread 1). The gap is *bidirectional lethality
combined with team structure*. 2v1 games as such are common, and the review already holds three
(Pachter et al. 2019, Hayoun & Shima 2017, Makkapati et al. 2018). Every 2v1 paper below is one-sided
and uses simple motion. They are precedent for **methods** (6D HJ solves, pairwise bounds,
decomposition), not for the problem.

- **Hu, Bui & Chen (2023), arXiv:2309.13155.** A 2-attacker vs 1-defender reach-avoid HJ solve in
  6D (simple motion) on a $30^6$ grid: 1.5 h, about 20 GB, 16 threads. Their 2v1 avoid set uses the
  1v1 reach-avoid tube as the continuation after the first capture. Captures where the survivor has
  already lost its 1v1 are an obstacle, which is precedent for the unfavorable-entry term of
  Formulation §6.2. Favorable captures are played out in 6D rather than stopped, not folded into
  the target, which is sound only because their game is one-sided with a binary outcome. So it is
  not precedent for the stopping rule itself. For scale on this project: 30 nodes per $2\pi$ puts
  about 3.75 cells across $\beta=45°$. That is too coarse for the boresight structure Layer 1
  resolved (the off-boresight zones are 28° wide in $|\phi_1|$).
- **Chen, Zhou & Tomlin (2017), "Multiplayer reach-avoid games via pairwise outcomes", IEEE TAC 62,
  arXiv:1611.00450.** Combining 1v1 HJ solutions into sound multiplayer guarantees. This is the
  pattern of §4.2. Their setting has one-sided capture, so the one-nose coupling has no analogue
  there.
- **Hirsch, Sharpless & Herbert (2026), arXiv:2608.27654.** In two-player HJ reachability, a
  composite "reach-avoid, then a downstream task" value decomposes as
  $V^{RA}[\min\{r,V[J_0]\},q]$ **only under a monotonicity condition** on the downstream task, with a
  counterexample when it fails. Their result is for a switch time the reacher chooses. Layer 2's
  switch is forced at first entry, with unfavorable entries as an obstacle (Formulation §6.2), so
  their Theorem 1 does not apply directly and their condition (3) is not needed. The forced-switch
  composition is proved in `Layer2_Proof_ForcedSwitch_2026-11-12.md` (project note, not in the repo) (Theorem A) and
  confirmed by the referee check of 2026-11-13. The single-stage framework behind Formulation §1
  and §6.2 is Fisac et al. (2015) and Margellos & Lygeros (2011), which support them with two
  caveats: bounded dynamics near $R_i=0$, and the closed-constraint boundary convention.
- **Turret-attacker games** (Shishika, Von Moll, Maity & Dorothy 2024, arXiv:2405.07465; Von Moll,
  Shishika, Fuchs & Dorothy 2022, IEEE TAES 58, "The turret-runner-penetrator differential game with
  role selection"). A turret with one pointing angle, $\dot\theta_T=\omega_T$ with
  $|\omega_T|\le1$, against two attackers: the closest structural analogue of the one-nose bandit
  found so far. The first paper derives where the turret faces a dilemma over which attacker to
  align with first. That is §2.1's decision locus in a simple-motion, one-sided setting. The second
  is cited by the first and has been read since (Layer 2 index, TRP row).

Queue candidates: the turret pair and Hu et al. score highest against LitReview thread 3(a).

---

## 7. What this suggests for the Layer 2 plan

1. **Compute the bounds first.** (a) to (c′) come straight from the M5 and single-target fields.
   (d) needs $\tau$-snapshots. (e), (f) and (g) need the cooperative tubes: three 3D solves with one
   solver (target functions $\mathcal{l}_1$, $V_{RA_1}$, $-V_{RA_2}$), each about 5 min at $101^3$
   and about 2 h at $201^3$ on the working machine. Only the first was planned on 11-05.
2. **Measure the gap volume (§4.4) before writing any 6D code.** If it is small, Layer 2 is a
   targeted computation. If it is large, that is itself a result: one nose matters broadly.
3. **First 3D slices to look at:** the mirror-formation set (§2.1, bandit's decision) and the
   stacked set (§2.2, team's split decision).
4. **If a 6D solve is attempted,** use the quarter domain (§2), restrict to the gap, and keep the
   Layer 1 grid rule (no $n_\phi$ that is a multiple of 8). §5.5's memory figures still stand for any
   dense grid at Layer 1 resolution.

---

## 8. Checks (`layer2/check_reduction.py`, 2026-11-05)

| # | Claim | Result |
|---|---|---|
| 1 | $Rf$, $P$, $Q$ are symmetries of the dynamics; $\underline R$, $\bar R$ even in aspect | residuals exactly zero (sympy) |
| 2 | $\dot\Delta$ has no $\sigma_B$ | $\dot\Delta=\big(R_2(\sin\phi_1+\sin\psi_1)-R_1(\sin\phi_2+\sin\psi_2)\big)/(R_1R_2)$ |
| 3 | No control-independent invariant | rank 6 at 2000 of 2000 random states, using first-order brackets only |
| 4 | Mirror-formation set invariant under $\sigma_2=-\sigma_1$, $\sigma_B=0$; $V_{\psi_1}+V_{\psi_2}=0$ on it for $Q$-invariant $V$ | invariant exactly; gradient identity $0$ over 200 points of a random $Q$-invariant test function (median $\vert V_{\psi_1}\vert=3.1$, so not vacuous) |
| 5 | One-nose term equals two-nose term iff $V_{\psi_1}V_{\psi_2}\ge0$ | holds on $10^5$ random pairs (it is the triangle inequality) |

Check 3 is generic-rank only. Isolated low-rank states would not change the conclusion, because an
invariant would still have zero gradient on an open dense set.

The scripts behind §4.2 to §4.5's [SCRIPT] tags are in the appendices of
`Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo) and `Layer2_ContinuationDeterminacy_2026-11-14.md` (project note, not in the repo),
indexed in Formulation §10 (checks 11, 12 and 16). They are not in `layer2/check_reduction.py`.

---

## 9. Open and unverified

- §4.5: the equal-margin half and the seed criterion are argued, with the algebra checked by script;
  the trajectory statement is conditional (BanditBounds §3.6). None of it has had a checking
  session. [UNVERIFIED]
- §4.2(a): settled that $K_1$ is not a separate set. The bound is stated by strict sign.
- §4.2 and §4.3: (a), (c′), (e), (f), (g) are checked, under horizon conditions. Open: (c′) needs
  $V_{RA_2}$ at horizon $\tau+T_c$, or evidence that its sign set is stationary from $T_c$ on;
  extending the M5 run settles it. (c) and (d) were not part of the check. None has been computed.
- §6: see Formulation §6.2 for the composition argument (Hirsch et al. re-checked 2026-11-11).
  Settled since: their monotonicity condition does not apply, because the switch is forced, and the
  forced-switch composition is proved and independently checked. Of the two caveats on the
  single-stage framework, the boundary convention is decided (first touch, values read by strict
  sign; Formulation §4.1), and the dynamics near $R_i=0$ are handled by the Cartesian state
  (Formulation §2), with equality of upper and lower values still [UNVERIFIED] (Formulation §1).
- §2.1's prediction (dispersal vs universal on the mirror-formation set) is decidable only from a 2v1
  solution or a local analysis near the set. Not attempted.
- The sizes of the bounds (f), (g) and of the gap between them and (c′). Nothing computed.
