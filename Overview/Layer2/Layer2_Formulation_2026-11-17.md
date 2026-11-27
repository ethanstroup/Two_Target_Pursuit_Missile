# Layer 2 — Problem formulation of the 2v1 game

**AE 8900 · 2026-11-17 · Ethan Stroup**
**Status:** formulation, v0.4. v0.4 (2026-11-17) revises the five sections v0.3 left with v0.2's text (§3, §5, §6.1, §6.3, §8), applies the decisions of 2026-11-17 (notation, recipe III, F5.5, $\hat{\mathcal{l}}$, the Stage 4 horizon), and fixes two problems found in the clean-up: the $R_2\to\infty$ regression could not run on an $R\le12$ grid, and the cross-type nesting checks compare sets in different information patterns (changelog v0.3.1 → v0.4). §1, §2, §4, §6.2 and §7 are v0.3.1's text with the renames applied. Nothing here is solved on a grid.
**Previous version:** `Layer2_Formulation_2026-11-16.md` (project note, not in the repo) (v0.3.1), kept as the version the 2026-11-16 referee check reviewed. v0.2 is `Layer2_Formulation_2026-11-10.md` (project note, not in the repo).
**Parents:** `Overview/ProblemStatement.md` §5 (state, dynamics, four target sets, §5.4 open items),
`Overview/Layer1/Layer1_CloseOut_2026-10-15.md` §3 (what Layer 1 delivers),
`Overview/Layer2/Layer2_StateReduction_2026-11-05.md` (symmetries, coordinates, pairwise bounds).
**Session notes folded in:** `Layer2_ColdReview_2026-11-12.md` (project note, not in the repo),
`Layer2_Proof_ForcedSwitch_2026-11-12.md` (project note, not in the repo), `Layer2_ProofCheck_ForcedSwitch_2026-11-13.md` (project note, not in the repo),
`Layer2_BoundaryConvention_2026-11-13.md` (project note, not in the repo), `Layer2_Determinacy_2026-11-13.md` (project note, not in the repo),
`Layer2_ContinuationDeterminacy_2026-11-14.md` (project note, not in the repo), `Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo),
`Layer2_ProofCheck_PairwiseBounds_2026-11-16.md` (project note, not in the repo).
**Checks:** `layer2/check_formulation.py` (v0.2's checks 1–6, 2026-11-10) and
`layer2_check_formulation_v03.py` (project script, not in the repo) (checks 7–9, run 2026-11-14; checks 7 and 8 re-run 2026-11-17 with identical output). Results in §10.
**Repo:** mirrored 2026-11-19 to `Two_Target_Pursuit_Missile/Overview/Layer2/`; the superseded v0.3.1 copy there has been removed (§9 item 10).
**Status updated 2026-11-19** (no change to any statement or proof): §0 item 10, §7, §9 items 7, 10, 11 and f now say what Stage 1 has computed (`Overview/Layer2/Layer2_Stage1_2026-11-16.md`); §9 item 7 decided and computed.

Notation follows the project. The state is $x=(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$ in D&S's sign
convention, the value gradient is $\nabla V$ with components $V_{R_i},V_{\phi_i},V_{\psi_i}$, and
$\pi_i(x)=(R_i,\phi_i,\psi_i)$ is read as the 1v1 state $(R,\phi_1,\phi_2)$ with attacker $A_i$ as
player 1 and the bandit as player 2. Layer 1 objects enter through $\pi_i$: the target functions
$\mathcal{l}_1$, $\mathcal{l}_2=\mathcal{l}_1\circ S$ (read as $\hat{\mathcal{l}}$, §3), the values $V_1$, $V_2$, $V_{RA_1}$,
$V_{RA_2}=V_{RA_1}\circ S$, and the sets $W_1=\{V_{RA_1}\le0\}$, $W_2=W_1\circ S$.

**Status tags.**

| Tag | Meaning |
|---|---|
| **[CHECKED]** | proved in a session note and confirmed line by line by an independent referee check (Prompt 1b for §6.2, Prompt 7 for §4.2 and §7) |
| **[SCRIPT]** | established by a run script whose output is on record. A script covers what it enumerates or samples: single trajectories, sign patterns or symbolic identities, never strategies or grid solves |
| **[DECIDED]** | a modeling decision by Ethan, with its date |
| **[HYP]** | a stated hypothesis, used and not proved |
| **[UNVERIFIED]** | argued in a session note that had no checking session, or only suspected. The reason is given where the tag appears and in §9 |

---

## Changelog, v0.3.1 → v0.4

| # | Change | Section | Source | Status |
|---|---|---|---|---|
| 16 | **Renames.** The bandit-side function $\psi_\rho$ becomes $\tilde r_\rho$, the partner of $r_\rho$; it no longer shares a letter with the angles $\psi_i$. The Cartesian body-frame coordinates $(x_i,y_i)$ become $(\xi_i,\eta_i)$; they no longer share a letter with the state $x$. No other symbol changes | all | [DECIDED 2026-11-17] | — |
| 17 | **$\hat{\mathcal{l}}$ adopted** as the stated definition of the Layer 1 target functions. No target set, sign or stored value moves. On every coarse 6D grid the innermost ring is at $R=\Delta R/2\ge0.12>0.025$, so $\hat{\mathcal{l}}=\mathcal{l}$ at every node below the saturation level | §1, §3, §6.2 h5 | [DECIDED 2026-11-17]; Determinacy note; check 15 | sets and signs [SCRIPT] |
| 18 | §3 revised: closed target sets stated, the pole rule moved here from §2's prose, $R\ge0.45$ stated as a mask | §3 | v0.3 flag; BoundaryConvention §5.2 | — |
| 19 | §5 revised: determinacy wording conditional; a tie-or-graze label added to the partition; the d-pairs differ only on zero level sets; ColdReview F4.2 ($k>0$; no single $u$) and F4.5 (the $L_2$/$L_5$ restriction is a modeling choice; what $L_1$, $L_3$, $L_4$ contradict is draw ≻ mutual kill) applied; the withdrawn $V_{K_1}$ sentence gone | §5 | v0.3 flags (i)–(iv); ColdReview F4.2, F4.5, F4.6 | wording |
| 20 | §6.1 revised: recipes written with $V_{RA_1}$ and $V_{RA_2}$ (the forms checks 7–8 test); the false "$\le0$ exactly on favorable entries" replaced by (C2); the double-kill bullet corrected to non-strict signs; recipe III kept and marked not carried; F5.5 not applied, with the reason | §6.1 | v0.3 flags (i)–(iv); check 8; [DECIDED 2026-11-17] for III and F5.5 | (C1), (C2) [CHECKED] and [SCRIPT] |
| 21 | §6.3 revised: the tie-set boundary stated | §6.3 | v0.3 flag; ColdReview F5.4 | — |
| 22 | **Stage 4 horizon** $\tau=6$ for all six sets, snapshots at $\tau=2,4,5,6$, convergence check from 6 to 9 or 12 on one or two sets at $41^6$ | §6.2 h7, §8, §9 item 3 | [DECIDED 2026-11-17] | — |
| 23 | §8 revised. **Regression:** limits read by strict sign; the $R_2$ threshold changed from $2\tau+8$ (C2) to $2\tau+R_*$ with $R_*$ the outer edge of the winning zones, so the test runs on an $R\le12$ grid at the $\tau=2$ snapshot, with $R_*=6.14$ from Layer 1 (threshold $R_2>10.14$). **Nesting:** carried sets only, all covering inclusions, cross-type inclusions reported separately because they compare a response-pattern set with a strategy-pattern set. Three tests added (zero band, two-clock classifier, f bound against the certified set) | §8 | v0.3 flags (i)–(iii); ColdReview F7.7, F7.8; §9 item 9 of v0.3.1; clean-up of 2026-11-17 | [DECIDED 2026-11-17] |

The v0.2 → v0.3.1 changelog (items 1–15) is in v0.3.1 and is not repeated.
**What each session note establishes, and what it only suggests,** is in Appendix A.

---

## 0. Bottom line

1. **The game is a stopped game with a 1v1 continuation.** The first touch of any of the four closed
   target sets ends the 2v1 phase. If the bandit dies the game is over. If one attacker dies and the
   bandit lives, play continues as the Layer 1 game from the surviving pair's state, under the same
   first-touch rule (§4). [DECIDED 2026-11-13]
2. **Six outcomes, and the team ordering does not have to be chosen before computing.** Every
   admissible team ordering is a linear extension of one dominance order. There are 5 such
   orderings, and between them they need only **8 guarantee sets** (§5, check 1). Outcome d always
   needs an exact tie, so sets that differ only by d can differ only on zero level sets. Whether
   those fill a volume is not known: if they do not, the eight sets are five almost everywhere.
   [UNVERIFIED: ColdReview F4.6, nothing measured]
3. **Both $L_2$ and $L_5$ are carried** [DECIDED 2026-11-10]. Together they need **6 of the 8 sets**.
   Inside $\mathcal G(\{a,b,c\})\setminus\mathcal G(\{a\})$ the two partitions give different labels on
   two regions (§5.3, check 9). On the doctrine region, where the team can guarantee a
   trade-or-better and can separately guarantee no losses, the guarantee itself differs. Where the
   team can guarantee neither, the guarantee is the same set $\{a,b,c\}$ under both orderings and
   only its name differs.
4. **Each guarantee set is bracketed by one signed reach-avoid value on 6D.** For each horizon,
   $\{V_Q^\rho<0\}\subseteq\mathcal G_\tau(\mathcal U)\subseteq\{V_Q^\rho\le0\}$ for reach type and
   $\{\bar V_{\bar Q}^\rho>0\}\subseteq\mathcal G_\tau(\mathcal U)\subseteq\{\bar V_{\bar Q}^\rho\ge0\}$
   for avoid type, built from the recipe $r_\rho$ and its bandit-side partner $\tilde r_\rho$. The
   strict set is the certified one. The zero level set holds the forced ties and forced grazes and is
   reported as its own class (§6.2). [CHECKED] The values of v0.2 §6.2 do not compute the sets.
   [CHECKED]
5. **Composing with the continuation is exact, with no monotonicity condition,** because the switch
   is forced at the first touch (§6.2). [CHECKED]
6. **Layer 2's recipes need no new Layer 1 solve.** They read only $V_{RA_1}$ and its mirror
   $V_{RA_2}$, by strict sign (§4.2, §6.1). Recipes II and III differ only in their first branch,
   and so do IV and V: only on ties (check 8). Recipe III is kept in the text and not carried (§6.1).
7. **The state space has no floor on $R_i$.** The game lives on the Cartesian body-frame state, the
   polar coordinates are a chart, and the pole identity is that chart's transition rule. It holds
   for the 6D dynamics and Hamiltonian [SCRIPT]. `ell.py`'s formula is never evaluated at
   $R_i<0$ (§2, §3).
8. **Determinacy holds off zero level sets, if upper and lower values are equal.** The bracket of
   item 4 holds in either information pattern [CHECKED]. Equality of the two values is argued in
   the determinacy note and has not been checked (§1). [UNVERIFIED]
9. **Stage 4 runs at $\tau=6$** with snapshots at $\tau=2,4,5,6$ [DECIDED 2026-11-17]. The
   $R_2\to\infty$ regression of §8 is a horizon-$\tau$ identity read by strict sign, and with the
   threshold $R_2>2\tau+6.14$ it runs inside $R\le12$ at the $\tau=2$ snapshot ($R_2>10.14$; §8 item 1).
10. **Pairwise bounds exist for all six carried sets and for the bandit's side, and each is proved
    under stated hypotheses on horizons and on which value is read** (§7). [CHECKED, v0.3.1] The
    bound for "at least one attacker survives" needs a Layer 1 field of horizon $\tau+T_c$, or
    proof that the sign of the delivered field has stopped changing. Outcome f is a pairwise
    event on every play [SCRIPT]. A sound inner bound on "the bandit takes both" needs a tube
    condition and one more cooperative 3D solve. Rows T1–T6 and the bandit rows B1–B3 are all computed
    on the $101\times102$ field (`Overview/Layer2/Layer2_Stage1_2026-11-16.md`; §9 item 7).

---

## 1. Players, information, controls

| | |
|---|---|
| Team | $A_1$, $A_2$, cooperating fully, one joint decision maker |
| Opponent | bandit $B$ |
| Controls | $\sigma_1,\sigma_2,\sigma_B\in[-1,1]$, normalized turn rates |
| Information | perfect state information on both sides; the bandit knows the team cooperates |
| Strategies | nonanticipative, as in the Fisac et al. reach-avoid framework M5 used. For each value, one side holds nonanticipative strategies and the other plays measurable signals. §6.2 says which. [HYP] |

**Isaacs' condition holds.** The controls enter the Hamiltonian in separate terms, so min–max and
max–min agree pointwise (check 6; the same in the Cartesian body chart, check 14).

**What that gives, and under what.**

- **A bracket in each information pattern.** For each guarantee set and each horizon, the set lies
  between the strict and the non-strict sublevel set of that pattern's signed value (§6.2). The
  proof does not use value equality. [CHECKED]
- **Determinacy off the zero level set, if the two values are equal.** If the upper and lower
  signed values coincide, the team's strategy-guarantee set and its response-guarantee set both lie
  in the same bracket. Where the value is negative the team forces the event, where it is positive
  the bandit denies it, and on the zero level set neither is implied. So a team guarantee set's
  complement is the bandit's guarantee set for the complementary event **only off the zero level
  set**. [CHECKED, given equality]
- **Equality of upper and lower values. [UNVERIFIED]** The determinacy note (§4) argues it from
  Fisac et al.'s Theorem 1 and uniqueness, under three conditions: (i) the state is the Cartesian
  state of §2, used in a 7D fixed-axes chart where the field is bounded; (ii) the target functions
  are $\hat{\mathcal{l}}$, adopted in §3; (iii) the horizon $\tau$ is finite and the continuation
  values in recipes II–V are the horizon-$T_c$ Layer 1 values, $T_c=6$ as delivered. No condition
  on the outer edge in $R$ is needed. **Why unverified:** the determinacy note had no checking
  session; the referee check found that the same step, as the proof note first made it, lies
  outside the theorem's hypotheses (its C8), and the repair has not been re-checked; the paper
  takes uniqueness from a one-player comparison result; and for recipes II–V the continuation
  values must be Lipschitz, which is argued for finite $T_c$ only. Adopting $\hat{\mathcal{l}}$
  removes the clamp lemma from this list for the stated game; it remains only for anyone who reads
  the theorems with `ell.py`'s $\mathcal{l}$.

The level sets of $o^*_L$ in §5 partition the state space regardless. Determinacy is what makes
$o^*_L$ a value, and it does so off those zero level sets.

## 2. State space and dynamics

$$z\in\mathcal Z=\big(\mathbb R^2\times S^1\big)^2,\qquad z=(\xi_1,\eta_1,\theta_1,\xi_2,\eta_2,\theta_2),$$

where $(\xi_i,\eta_i)$ is $A_i$'s position relative to the bandit in the bandit's body frame and
$\theta_i$ is $A_i$'s heading relative to the bandit's. In these coordinates

$$\dot \xi_i=\cos\theta_i-1+\sigma_B\,\eta_i,\qquad \dot \eta_i=\sin\theta_i-\sigma_B\,\xi_i,\qquad \dot\theta_i=\sigma_i-\sigma_B :$$

smooth, globally Lipschitz with constant $\sqrt2$, with $\lvert\dot R_i\rvert\le2$, and regular at
$\xi_i=\eta_i=0$ (check 14). [SCRIPT] So every pair of measurable control signals has a unique
continuous trajectory from every state, and trajectories through $R_i=0$ are part of the game.
The working coordinates are $x=(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$, a chart on $\mathcal Z$
through $\xi_i=R_i\cos\psi_i$, $\eta_i=-R_i\sin\psi_i$, $\theta_i=\phi_i-\psi_i-\pi$, valid where
$R_i\ne0$. [SCRIPT]

Per pair, from ProblemStatement §5.2, with $L_i=(\sin\phi_i+\sin\psi_i)/R_i$:

$$\dot R_i=-(\cos\phi_i+\cos\psi_i),\qquad \dot\phi_i=L_i+\sigma_i,\qquad \dot\psi_i=L_i+\sigma_B .$$

The team minimizes. With $\nabla V$ as above, the Hamiltonian is

$$H(x,\nabla V)=\sum_{i=1}^{2}\Big[-V_{R_i}(\cos\phi_i+\cos\psi_i)+(V_{\phi_i}+V_{\psi_i})L_i\Big]
-|V_{\phi_1}|-|V_{\phi_2}|+|V_{\psi_1}+V_{\psi_2}| ,$$

with feedback $\sigma_i^*=-\operatorname{sign}V_{\phi_i}$ and
$\sigma_B^*=+\operatorname{sign}(V_{\psi_1}+V_{\psi_2})$. For a value in which the bandit is the
reaching (minimizing) player, the three absolute-value terms change sign.

**Inner face.** The chart covers each state twice,
$(R_i,\phi_i,\psi_i)\equiv(-R_i,\phi_i+\pi,\psi_i+\pi)$, independently for each pair. This is
Layer 1's pole identity. The 6D dynamics, with the shared $\sigma_B$ term, and the Hamiltonian
above respect it exactly, for either pair and for both at once (sympy,
`layer2_check_pole_identity.py` (project script, not in the repo), check 14). [SCRIPT] The target functions respect it by
definition and not by formula; the rule for building them on a grid is in §3.

**Rule for a 6D grid.** It runs through $R_i=0$ on staggered rows with mirror rows in each range,
as Layer 1's pole grid does. The target functions, recipes and obstacles are built as §3 says, and
the mirror fill is applied last in every step. $R\ge0.45$ in §3 is a mask on starting states only.

**Not modeled.** Attacker–attacker collision and fratricide. The inter-attacker range
$\big(R_1^2+R_2^2-2R_1R_2\cos\Delta\big)^{1/2}$, with $\Delta=\psi_1-\psi_2$, is unconstrained.

## 3. Target sets and target functions

**Layer 1's target functions.** The stated definition is the regularized target function
$\hat{\mathcal{l}}_1$ of the determinacy note ($r_0=0.025$, $M=10$; formula in
`Layer2_Determinacy_2026-11-13.md` (project note, not in the repo)), with $\hat{\mathcal{l}}_2=\hat{\mathcal{l}}_1\circ S$.
[DECIDED 2026-11-17] It has the same target sets and the same signs as `ell.py`'s $\mathcal{l}$, it
equals $\mathcal{l}$ at every node of the four Layer 1 pole grids, and it is continuous through
the pole with a sampled gradient bound of $94.2$ (check 15). [SCRIPT] `ell.py`'s $\mathcal{l}$ is
discontinuous at $R_i=0$, with $\lvert\nabla\mathcal{l}\rvert\approx1/R_i$, and is at least $0.225$ on
$R_i<0.025$; $\hat{\mathcal{l}}$ supplies the continuity along trajectories that §6.2's theorems
use, without moving any set. Below, $\mathcal{l}_1$ and $\mathcal{l}_2$ mean $\hat{\mathcal{l}}_1$ and
$\hat{\mathcal{l}}_2$.

**On a grid.** Every node of a coarse 6D grid has $R_i\ge\Delta R/2\ge0.12>r_0$, so
$\hat{\mathcal{l}}=\mathcal{l}$ there wherever $\lvert\mathcal{l}\rvert<M$. Evaluate `ell.py` on rows
with $R_i>0$ only, and fill the mirror rows by $(R_i,\phi_i,\psi_i)\mapsto(-R_i,\phi_i+\pi,\psi_i+\pi)$.
Evaluated literally at $R_i<0$ the expression is wrong, with the wrong sign at 3.5 % of sampled
states (check 14). [SCRIPT] *Code check:* confirm $\max\lvert\mathcal{l}\rvert<10$ on the grid's
$R$ range; where it is not, store the saturated value, which keeps every sign.

**Four closed target sets.** A touch counts (§4.1):

$$T_{A_i\to B}=\{x:\ \mathcal{l}_1\circ\pi_i(x)\le0\},\qquad
T_{B\to A_i}=\{x:\ \mathcal{l}_2\circ\pi_i(x)\le0\}.$$

ProblemStatement §3.2 and §5.3 write them with $R<\bar R$. Closed sets differ from those only on
the boundary, and Layer 2 uses the closed sets.

**Shorthand,** used throughout:

$$\mathcal{l}_{A_i}=\mathcal{l}_1\circ\pi_i,\qquad \mathcal{l}_{B_i}=\mathcal{l}_2\circ\pi_i,\qquad
k=\min\{\mathcal{l}_{A_1},\mathcal{l}_{A_2}\},\qquad
e=\min\{\mathcal{l}_{A_1},\mathcal{l}_{A_2},\mathcal{l}_{B_1},\mathcal{l}_{B_2}\}.$$

$k\le0$ means some attacker holds a shot, and $e\le0$ means somebody does. The event set is
$\mathcal E=\{e\le0\}$, closed.

**Admissible initial states:**
$\Omega^{(2)}=\{x:\ \pi_1(x)\in\Omega,\ \pi_2(x)\in\Omega\}$, with Layer 1's
$\Omega=\{R\ge0.45,\ \mathcal{l}_1>0,\ \mathcal{l}_2>0\}$. So $e>0$ at the start. States with
$e>0$ are called **live**. $R\ge0.45$ is a mask on starting states, not a constraint on
trajectories: play passes through $R_i<0.45$, and through $R_i=0$, freely (§2).

## 4. Stopping rule and continuation

### 4.1 First touch

**Convention** (`Layer2_BoundaryConvention_2026-11-13.md` (project note, not in the repo)). The four target sets are closed
and a touch counts. The 2v1 phase ends at the first touch of $\mathcal E$,

$$t_e=\min\{t\ge0:\ e(x(t))\le0\}.$$

The minimum is attained because $\mathcal E$ is closed and trajectories are continuous, and whether
$t_e\le t$ is decided by the trajectory up to $t$. A touch that does not go on to enter $\{e<0\}$
still ends the phase. The 1v1 continuation uses the same rule with $\mathcal{l}_1$ and
$\mathcal{l}_2$. This is Layer 1's rule, first entry stops play, kept for Layer 2.
[DECIDED 2026-11-13]

At $x(t_e)$ every target function is $\ge0$ and at least one is $0$. The **shot pattern** is the
set of target functions that are $0$ there, and every shot in the pattern is taken. In the table,
"$\le0$" at $t_e$ therefore means "$=0$".

| Pattern at $t_e$ | What happens |
|---|---|
| $k\le0$ (some attacker has a shot) | $B$ dies. Every $A_i$ with $\mathcal{l}_{B_i}\le0$ dies with it. Game over |
| $k>0$, $\mathcal{l}_{B_1}\le0$ and $\mathcal{l}_{B_2}\le0$ | both attackers die. Game over, $B$ alive |
| $k>0$, exactly one $\mathcal{l}_{B_i}\le0$ | $A_i$ dies. Play continues as the 1v1 game from $y=\pi_j(x(t_e))$, $j\ne i$ |
| $t_e=\infty$ | nobody dies |

Each of the 15 nonempty patterns falls in exactly one row. [SCRIPT: ColdReview script B]

A simultaneous entry is an exact coincidence of zeros at $t_e$. It is classified by the table,
never by tie-break. The table includes **cross kills** ($A_1$ kills $B$ in the instant $B$ kills
$A_2$) and **double kills** ($B$ holds shots on both, which needs $|\Delta|\le2\beta$). Every
outcome d is a tie: either a triple pattern at $t_e$ or a mutual kill in the continuation.
Layer 1's simulator (`sim_m5.classify`) locates each entry by bisection and calls two entries
within $10^{-6}$ simultaneous. That window is a numerical tolerance for this rule, not a second
model. [DECIDED 2026-11-13: the $10^{-6}$ rule stays; a physically sized tie window is a possible
later add-on]

**Double kills are allowed.** The bandit kills every attacker it holds a shot on at $t_e$: it can
fire at and track two attackers at once. [DECIDED 2026-11-13] Every held shot is taken, by both
sides. ColdReview F2.5 argues that compulsory fire loses nothing for any up-set objective; that
argument has not been checked. [UNVERIFIED]

**What the convention can change.** Every guarantee set of §5 lies between the strict and the
non-strict sublevel set of a signed value (§6.2). [CHECKED] Scoring only $\{e<0\}$ as entry, or
using a margin $\epsilon\to0$, could move a set only inside that value's zero level set, which
holds the forced ties and forced grazes. That is shown path by path for the two-function form
(recipe I and the 1v1 game; check 13) [SCRIPT] and has not been worked out for recipes II–V.
[UNVERIFIED] Sets are reported by strict sign and the zero level set is reported as its own class
(§6.2).

### 4.2 The continuation is a 1v1 guarantee, read by strict sign

After a single loss the post-state $y=\pi_j(x(t_e))$ is a live Layer 1 state,
$\mathcal{l}_1(y)>0$ and $\mathcal{l}_2(y)>0$, and play continues under the same first-touch rule.
What the 2v1 needs from $y$ is which 1v1 outcomes the surviving attacker can **guarantee**. One
Layer 1 field and its mirror supply it: $V_{RA_1}$ (M5, delivered, horizon $T_c=6$) and
$V_{RA_2}=V_{RA_1}\circ S$.

| Sign at $y$ | Guarantee: one strategy, against every opponent control, within the horizon |
|---|---|
| $V_{RA_1}(y)<0$ | the survivor kills the bandit and survives |
| $V_{RA_1}(y)>0$ | the bandit is not killed, alone or in a mutual kill |
| $V_{RA_2}(y)<0$ | the bandit kills the survivor and survives |
| $V_{RA_2}(y)>0$ | the survivor is not killed, alone or in a mutual kill |
| either value $=0$ | forced tie or graze. Not classified |

The four continuation events of the recipes are read from this table:

| Event for the survivor | Certified on | Excluded on |
|---|---|---|
| kills the bandit and survives | $\{V_{RA_1}<0\}$ | $\{V_{RA_1}>0\}$ |
| forces the bandit's death, mutual kill allowed | $\{V_{RA_1}<0\}$ | $\{V_{RA_1}>0\}$ |
| is not killed | $\{V_{RA_2}>0\}$ | $\{V_{RA_2}<0\}$ |
| does not die alone | $\{V_{RA_2}>0\}$ | $\{V_{RA_2}<0\}$ |

**Status of the table.** It is hypothesis h4 of §6.2's theorems.

- *Path by path.* On any trajectory from a live state, a negative reach-avoid payoff means the
  reacher wins alone and a positive one means the reacher does not kill at all (check 12:
  0 violations in 200,000 exact paths, both roles). [SCRIPT]
- *As guarantees.* Each strict sign gives one player a strategy (ContinuationDeterminacy
  Theorem 1). The referee check of 2026-11-16 confirmed every line, and that it is §6.2's
  Theorem C applied to the 1v1 game with $(\mathcal{l}_1,\mathcal{l}_2)$. [CHECKED] Each row holds
  for its own one-sided value: the two "$<0$" rows read the value in which the reacher holds the
  strategy, the two "$>0$" rows the value in which the avoider holds it. No row needs the two to be
  equal. Reading all four rows from one stored field does. [UNVERIFIED: §1's value equality] Every
  statement is per finite horizon $T$: "is not killed" means not killed on $[0,T]$, which is what
  costs §7's row T4.
- *On the grid.* Stored signs are not reliable within a cell of $\partial W_1$ or $\partial W_2$.
  A continuation state can also lie outside what Layer 1 delivers ($R>12$; ColdReview F2.6), and
  no rule for those states is fixed yet. [HYP]

No complement of a set is taken. v0.2 justified its last two rows by "the complement of what the
bandit can force is what the attacker can prevent". That sentence is exact only for a response
guarantee, and $\{V_{RA_2}\le0\}$ is not what the bandit can force under first touch: it counts a
tie as the bandit killing alone and contains states where the attacker touches its own target
first and wins (ContinuationDeterminacy §3.2, §4.1; path counts in check 12).

**What is not resolved.** The first two events differ only by the mutual kill, and so do the last
two. A forced mutual kill has both values equal to $0$, so each pair of events has the same
certified set and the same excluded set, and can differ only inside $\{V_{RA_1}=0\}$ or
$\{V_{RA_2}=0\}$. On the grid those level sets appear as the sign-noisy overlap $W_1\cap W_2$,
0.05 % of $\Omega$ on the fine pole grid, all on the diagonal $\lvert\phi_1\rvert=\lvert\phi_2\rvert$.
It is reported as a tie and assigned to neither side.

**Evidence on the grid.** M5 check 11 supports the first row at sampled states of $W_1$. Check 13,
mirrored, supports "does not die alone" at sampled states with $V_{RA_2}\ge\delta$ in the
contested set. "Is not killed" rests on the argument above, with the retreat runs and C2 as
report-only support. No check tests the zero level set.

**Closeout decision 2 goes away.** Whether the 1v1 contested set $C$ "counts as a draw" is not
needed. $C$ lies outside $W_1\cup W_2$, so $V_{RA_1}>0$ and $V_{RA_2}>0$ on all of it: from a
contested post-state the survivor has a strategy under which it is not killed, and so has the
bandit. This inherits the status of the table.

### 4.3 No new Layer 1 solve

v0.2 proposed a value $V_{K_1}$ with obstacle $\min(-\mathcal{l}_2,\mathcal{l}_1)$ for "player 1
forces the kill, mutual kill allowed". It is withdrawn.

- **It is $V_{RA_1}$.** On every trajectory that starts with $\mathcal{l}_1+\mathcal{l}_2\ge0$ the
  two payoffs are equal, so $V_{K_1}\equiv V_{RA_1}$ at every live state and every first-touch
  state, at every horizon and in either information pattern (check 11: four independent scripts,
  0 mismatches; the condition is sharp). [SCRIPT]
- **Its obstacle does not encode the event.** $\{\min(-\mathcal{l}_2,\mathcal{l}_1)>0\}$ is the open
  set $\{\mathcal{l}_2<0\}\cap\{\mathcal{l}_1>0\}$, not $T_{2\to1}\setminus T_{1\to2}$. Its
  non-strict sublevel set counts a simultaneous entry and also forgives a graze of
  $\partial T_{2\to1}$. Its strict sublevel set excludes the simultaneous entry (path counts in
  check 12). [SCRIPT]
- **M5's sets, stated exactly.** $\{V_{RA_1}\le0\}$ has target $T_{1\to2}$, closed, and avoid set
  $\{\mathcal{l}_2<0\}$, open. $\{V_{RA_1}<0\}$ has target $\{\mathcal{l}_1<0\}$, open, and avoid set
  $T_{2\to1}$, closed. v0.2 described M5 as target $T_{1\to2}\setminus T_{2\to1}$, avoid set all of
  $T_{2\to1}$; that is the first-touch event, not the solve. The first-touch event "wins alone"
  lies between M5's two sets, and so does "forces the kill, mutual kill allowed".
- **Where the mutual kill lives.** A state from which a mutual kill is the forced outcome has
  $V_{RA_1}=V_{RA_2}=0$. On a grid the candidates are the overlap $W_1\cap W_2$. That these are
  D&S's surfaces $\lvert\phi_1\rvert=\lvert\phi_2\rvert>\beta$, and that the attacker can guarantee
  "does not die alone" on them, is not shown. [UNVERIFIED: no sublevel set can show it]

**Checks that replace v0.2's free checks.**

1. *Optional code regression.* M5's update with the obstacle
   $\max\big(\cdot,\min(-\mathcal{l}_2,\mathcal{l}_1)\big)$ must return $V_{RA_1}$ on $\Omega$ to scheme
   tolerance. This tests the obstacle code only.
2. *Tie band.* Report $W_1\cap W_2$ on each grid: its share of $\Omega$, and that every node lies on
   $\lvert\phi_1\rvert=\lvert\phi_2\rvert$. It is not the 0.2 % sliver of M5 §4.8. That sliver is
   defined by the single-target values $V_1$ and $V_2$, and it is disjoint from $W_1\cup W_2$.

**3D solves that Layer 2 may still ask of Layer 1.** Only the cooperative tubes behind the
bandit-side bounds of §7: one planned (StateReduction §4.3(e)) and two new. The recipes do not
need them.

---

## 5. Outcomes, orderings, guarantee sets

### 5.1 Six outcomes

Write an outcome as $(n,b)$: $n$ attackers alive at the end, $b=1$ if the bandit is alive.

| Label | $(n,b)$ | In words |
|---|---|---|
| a | $(2,0)$ | clean kill |
| b | $(1,0)$ | trade one attacker for the bandit |
| c | $(2,1)$ | draw |
| d | $(0,0)$ | total trade |
| e | $(1,1)$ | bandit takes one and survives |
| f | $(0,1)$ | bandit takes both |

This uses the attacker-exchange symmetry $P$: which attacker survives does not matter. That holds
unless a designated primary is adopted (ProblemStatement §8 item 4).

Outcome d always needs an exact tie: a triple pattern at $t_e$, or a mutual kill in the
continuation (§4.1). So it is decided only on zero level sets.

### 5.2 One dominance order, five orderings, eight sets

Every reasonable team ordering prefers more attackers alive and a dead bandit. That is the
dominance order $(n,b)\succeq(n',b')$ when $n\ge n'$ and $b\le b'$. Its covering relations are

$$a\succ b,\quad a\succ c,\quad b\succ d,\quad b\succ e,\quad c\succ e,\quad d\succ f,\quad e\succ f .$$

Three pairs are incomparable: b–c (trade vs draw), d–c, and d–e. **A team objective is a choice of
linear extension.** There are exactly five (check 1). Each is realized by a utility
$u(n)+k\,[B\ \text{dead}]$ with $u$ increasing in the number of surviving attackers and $k>0$ the
value of killing the bandit; different orderings need different $(u,k)$, and no single $u$
realizes all five (check 2):

| | Ordering | Condition on $(u,k)$ |
|---|---|---|
| $L_1$ | a ≻ b ≻ c ≻ d ≻ e ≻ f | $\max\{u(2)-u(1),\,u(1)-u(0)\}<k<u(2)-u(0)$ |
| $L_2$ | a ≻ b ≻ c ≻ e ≻ d ≻ f | $u(2)-u(1)<k<u(1)-u(0)$ |
| $L_3$ | a ≻ b ≻ d ≻ c ≻ e ≻ f | $k>u(2)-u(0)$, bandit's death first |
| $L_4$ | a ≻ c ≻ b ≻ d ≻ e ≻ f | $u(1)-u(0)<k<u(2)-u(1)$ |
| $L_5$ | a ≻ c ≻ b ≻ e ≻ d ≻ f | $k<u(2)-u(1)$ and $k<u(1)-u(0)$, survival first |

**Guarantee sets.** For an up-set $\mathcal U$ of outcomes, let $\mathcal G(\mathcal U)$ be the set
of states from which the team can force the outcome into $\mathcal U$ against every bandit
behavior, in the information pattern of its value (§6.2). Under an ordering $L$, the team can
guarantee at least $o$ exactly on $\mathcal G(\{o'\succeq_L o\})$, and every prefix of a linear
extension is an up-set of the dominance order. The five orderings have only **eight distinct
proper prefixes** between them (check 1):

| $\mathcal U$ | Event the team guarantees | Used by | Carried |
|---|---|---|---|
| {a} | clean kill | all | yes |
| {a, b} | bandit dead, at least one attacker alive | $L_1,L_2,L_3$ | yes |
| {a, c} | no losses | $L_4,L_5$ | yes |
| {a, b, c} | no losses, or a one-for-one trade | $L_1,L_2,L_4,L_5$ | yes |
| {a, b, d} | bandit dead | $L_3$ | no |
| {a, b, c, d} | bandit dead, or no losses | $L_1,L_3,L_4$ | no |
| {a, b, c, e} | at least one attacker alive | $L_2,L_5$ | yes |
| {a, b, c, d, e} | the bandit does not take both and survive | all | yes |

The three pairs that differ only by d — $\{a,b\}$ and $\{a,b,d\}$; $\{a,b,c\}$ and $\{a,b,c,d\}$;
$\{a,b,c,e\}$ and $\{a,b,c,d,e\}$ — can differ only on zero level sets, because d needs a tie.
Whether those fill a volume is not known. [UNVERIFIED: ColdReview F4.6]

**The team-guaranteed outcome under $L$,** on the certified sets. Write $\mathcal G^\circ(\mathcal U)$
for the strict (certified) set of §6.2 and $Z(\mathcal U)$ for its zero level set. Then

$$o^*_L(x)=\max_L\big\{o:\ x\in\mathcal G^\circ(\{o'\succeq_L o\})\big\}.$$

If $x$ also lies in $Z(\{o'\succeq_L o''\})$ for some $o''\succ_L o^*_L(x)$, the label is
"$o^*_L(x)$, or better by a tie or graze", reported in the tie-or-graze class (decision of
2026-11-16). The level sets of $o^*_L$ are the Layer 2 partition.

**What the bandit can hold.** If upper and lower values are equal (§1, [UNVERIFIED]), then off the
zero level sets the bandit can also hold the outcome at or below $o^*_L$ in $L$'s order, so for a
fixed $L$ the 2v1 game of kind has the value $o^*_L(x)$ there. On the zero level sets neither side's
guarantee is implied. The bandit's own preferences (not zero-sum, as at Layer 1) affect which
outcome actual play produces, not what either side can guarantee.

### 5.3 Matching the 1v1 ordering

After one attacker is lost, the team's remaining outcomes are b, e, d, f, and these are the 1v1
outcomes win alone, draw, mutual kill and die alone for the survivor. Layer 1 fixed their order as
b ≻ e ≻ d ≻ f.

**Modeling choice.** Layer 2 requires the 2v1 ordering, restricted to b, e, d, f, to agree with
Layer 1's order. This is a choice made here, in the spirit of ProblemStatement §5.4's matching
preferences across levels; §5.4 does not force it. **Only $L_2$ and $L_5$ satisfy it,** and in
utility terms they are exactly the $(u,k)$ with

$$k<u(1)-u(0),$$

meaning the last attacker is worth more than the bandit (check 2). $L_1$, $L_3$ and $L_4$ rank
d above e, so a surviving attacker would prefer a mutual kill to a draw. What they contradict is
Layer 1's draw ≻ mutual kill.

What remains open is one comparison, $k$ against $u(2)-u(1)$:

- **$L_5$, survival first.** A draw beats a one-for-one trade. This is the 1v1 principle, that
  survival outranks the kill, applied to every attacker.
- **$L_2$, trade accepted.** A one-for-one trade beats a draw, but the last attacker still will not
  trade itself. This is the tactical reading of "losing one attacker to kill the bandit is a win".

$L_2$ and $L_5$ differ in exactly one guarantee set: {a, b} for $L_2$ and {a, c} for $L_5$.
Reporting both costs one extra set.

**Decision (Ethan, 2026-11-10): carry both, co-equal.** $L_2$ is the attritable-CCA reading: a
one-for-one trade is not optimal (the clean kill is) but it constitutes a win. $L_5$ is the
survival-first reading. Together they need six sets: {a}, {a, b}, {a, c}, {a, b, c},
{a, b, c, e}, {a, b, c, d, e}. The sets {a, b, d} and {a, b, c, d}, and so recipe III, are not
carried (§6.1).

**Where the two partitions differ.** Level by level:

| Level | $L_2$ | $L_5$ |
|---|---|---|
| a | $\mathcal G(\{a\})$ | $\mathcal G(\{a\})$ |
| second | b on $\mathcal G(\{a,b\})\setminus\mathcal G(\{a\})$ | c on $\mathcal G(\{a,c\})\setminus\mathcal G(\{a\})$ |
| third | c on $\mathcal G(\{a,b,c\})\setminus\mathcal G(\{a,b\})$ | b on $\mathcal G(\{a,b,c\})\setminus\mathcal G(\{a,c\})$ |
| e, d, f | identical | identical |

So the partitions agree everywhere outside $\mathcal G(\{a,b,c\})\setminus\mathcal G(\{a\})$, and
inside it they differ only on the label b against c. The sharpest part is the **doctrine region**
$$\big(\mathcal G(\{a,b\})\cap\mathcal G(\{a,c\})\big)\setminus\mathcal G(\{a\}),$$
where the team can guarantee a trade-or-better and can separately guarantee no losses, but cannot
guarantee a clean kill. There the ordering changes what the team does, not only how the result is
labeled. Its size is a direct measure of how much the attritable-versus-crewed choice matters.
The pairwise bounds certify none of it (`Overview/Layer2/Layer2_Stage1_2026-11-16.md` §1), so it is first
measured by a 6D solve.

---

## 6. Each guarantee set as a reach-avoid problem

### 6.1 Terminal recipes

A guarantee set is decided by which first-entry states are **favorable**, meaning their outcome,
continuation included, lies in $\mathcal U$. Each set gets a recipe $r_\rho$, built from the
target functions and the §4.2 continuation table. Five recipes cover all eight sets, with $j\ne i$
throughout:

$$\begin{aligned}
r_{\mathrm I}&=\max\{k,\ -\mathcal{l}_{B_1},\ -\mathcal{l}_{B_2}\}\\
r_{\mathrm{II}}&=\min\Big\{\max\big\{k,\ -\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2})\big\},\ \min_i\max\big\{\mathcal{l}_{B_i},\ V_{RA_1}\circ\pi_j\big\}\Big\}\\
r_{\mathrm{III}}&=\min\Big\{k,\ \min_i\max\big\{\mathcal{l}_{B_i},\ V_{RA_1}\circ\pi_j\big\}\Big\}\\
r_{\mathrm{IV}}&=\min\Big\{\max\big\{k,\ -\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2})\big\},\ \min_i\max\big\{\mathcal{l}_{B_i},\ -V_{RA_2}\circ\pi_j\big\}\Big\}\\
r_{\mathrm V}&=\min\Big\{k,\ \min_i\max\big\{\mathcal{l}_{B_i},\ -V_{RA_2}\circ\pi_j\big\}\Big\}
\end{aligned}$$

These are the functions checks 7 and 8 test, symbol for symbol. [SCRIPT] v0.3 wrote III and IV
with the withdrawn $V_{K_1}$; the two fields agree at every live and every first-touch state
(check 11).

How to read them:

- **First branch: the bandit dies now.** $r_{\mathrm I}$ requires that no attacker is shot.
  $r_{\mathrm{II}}$ and $r_{\mathrm{IV}}$ require that not both are shot. $r_{\mathrm{III}}$ and
  $r_{\mathrm V}$ accept any losses.
- **Second branch: attacker $i$ is shot, and the survivor's 1v1 guarantee is good enough,** read
  from the §4.2 table. II and III need the survivor to kill ($V_{RA_1}\circ\pi_j<0$); IV and V need
  it not to be killed ($V_{RA_2}\circ\pi_j>0$). II and III share their second branch, and so do IV
  and V. At entries with one zero in the pattern each pair classifies alike (check 8).
- **What a recipe does and does not separate.** Every recipe is $\ge0$ at a first touch, and it is
  $=0$ at every favorable entry and at every tie it sees: the recipes over-accept ties (§10, the
  over-acceptance table). What holds is property (C2) of §6.2: $r_\rho>0$ only at unfavorable
  entries. Separating the favorable ones is the job of the bandit-side partner $\tilde r_\rho$,
  which is $>0$ only at favorable entries. [CHECKED; SCRIPT check 8]
- **Double kills need no extra term.** If both $\mathcal{l}_{B_i}=0$ at $t_e$ with $k>0$, then
  $\pi_j\in\partial T_{2\to1}$ and $\mathcal{l}_1\circ\pi_j>0$. The obstacle and initial bounds of
  the 1v1 values (h6) give $V_{RA_1}\circ\pi_j\ge0$ and $V_{RA_2}\circ\pi_j\le0$, non-strictly. So
  every second branch is $\ge0$: the entry reads unfavorable, or unclassified when the continuation
  value there is exactly $0$ (the double-kill row of the over-acceptance table). The truth is f.
  It is never read favorable.

| $\mathcal U$ | Recipe | Type | Carried |
|---|---|---|---|
| {a} | I | reach | yes |
| {a, c} | I | avoid | yes |
| {a, b} | II | reach | yes |
| {a, b, c} | II | avoid | yes |
| {a, b, d} | III | reach | **no** |
| {a, b, c, d} | III | avoid | **no** |
| {a, b, c, e} | IV | avoid | yes |
| {a, b, c, d, e} | V | avoid | yes |

**Type** follows from whether the draw c is in $\mathcal U$. If it is not, the team must make an
event happen, so the problem is a reach. If it is, never entering $\mathcal E$ is also a success, so
the team only has to avoid unfavorable entries. Pairs of sets that differ only by c share a recipe.

**Recipe III is not carried.** It serves only $\{a,b,d\}$ and $\{a,b,c,d\}$, which neither $L_2$ nor
$L_5$ needs. It is not built or solved. It stays in the text as the cross-check that II and III
share a second branch. [DECIDED 2026-11-17]

**ColdReview F5.5 is not applied.** F5.5 suggests replacing the second branch of II and III by
$V_{RA_1}\circ\pi_j$ alone. That would make $r_\rho<0$ on live states where $\pi_j$ is already
winning, which breaks (C1) ($r_\rho>0$ on live states) and $r_\rho\ge e$; the proofs of §6.2 and
checks 7–8 depend on both. It can be revisited as a simplification only after re-proving and
re-running them. [DECIDED 2026-11-17]

### 6.2 The values

**Bandit-side partners.** Each recipe $r_\rho$ is paired with a function $\tilde r_\rho$ built the
same way from the bandit's side ($j\ne i$):

$$\begin{aligned}
\tilde r_{\mathrm I}&=\min\{\mathcal{l}_{B_1},\ \mathcal{l}_{B_2}\}\\
\tilde r_{\mathrm{II}}&=\min\Big\{\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2}),\ \min_i\max\big\{\mathcal{l}_{B_i},\ -V_{RA_1}\circ\pi_j\big\}\Big\}\\
\tilde r_{\mathrm{III}}&=\min_i\max\big\{\mathcal{l}_{B_i},\ -V_{RA_1}\circ\pi_j\big\}\\
\tilde r_{\mathrm{IV}}&=\min\Big\{\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2}),\ \min_i\max\big\{\mathcal{l}_{B_i},\ V_{RA_2}\circ\pi_j\big\}\Big\}\\
\tilde r_{\mathrm V}&=\min_i\max\big\{\mathcal{l}_{B_i},\ V_{RA_2}\circ\pi_j\big\}
\end{aligned}$$

Each says "both attackers are shot, or one is shot and the survivor's 1v1 value has the losing
sign". Three properties carry everything below:

- **(C1)** On live states $r_\rho>0$ and $\tilde r_\rho>0$. Also $r_\rho\ge e$ everywhere.
- **(C2)** At a first touch, $\tilde r_\rho>0$ only if the entry is favorable, and $r_\rho>0$ only if
  it is unfavorable, with single losses read by §4.2's strict-sign table.
- **Unclassified entries.** An entry with $r_\rho\le0$ and $\tilde r_\rho\le0$ has two or more zeros
  in its pattern (a tie) or a survivor continuation value of exactly $0$. Neither function
  classifies it.

(C1) and (C2) are proved for recipe I in the proof note and by cases for II–V in the referee
check (its step 40), conditional on §4.2's table. [CHECKED] The referee's case proof was written
with $V_{K_1}$ in recipes III and IV; the two fields agree at every first-touch state (check 11),
which is where (C2) is evaluated. All three properties are enumerated for the functions exactly
as written here in checks 7 and 8: 9371 exact first touches, 0 violations, 1433 unclassified,
every one a tie or a zero continuation value. [SCRIPT; re-run 2026-11-17, identical]

**Reach type, team reaches.** The bandit holds nonanticipative strategies $\delta\in\Delta_B$ and
the team plays signals $a=(\sigma_1,\sigma_2)$:

$$V_Q^{\rho}(x,\tau)=\sup_{\delta\in\Delta_B}\inf_{a}\ \min_{t\in[0,\tau]}\ \max\Big\{r_\rho\big(x(t)\big),\ \max_{s\in[0,t]}\big(-\tilde r_\rho\big(x(s)\big)\big)\Big\}.$$

**Avoid type, bandit reaches.** The team holds nonanticipative strategies $\alpha\in\Delta_A$ and
the bandit plays signals $b=\sigma_B$:

$$\bar V_{\bar Q}^{\rho}(x,\tau)=\sup_{\alpha\in\Delta_A}\inf_{b}\ \min_{t\in[0,\tau]}\ \max\Big\{\tilde r_\rho\big(x(t)\big),\ \max_{s\in[0,t]}\big(-r_\rho\big(x(s)\big)\big)\Big\}.$$

**What they give, for each horizon $\tau$** (proof note Theorem C, with the first-touch game of
§4.1) [CHECKED]:

$$\{V_Q^\rho(\cdot,\tau)<0\}\ \subseteq\ \mathcal G_\tau(\mathcal U)\ \subseteq\ \{V_Q^\rho(\cdot,\tau)\le0\},\qquad
\{\bar V_{\bar Q}^\rho(\cdot,\tau)>0\}\ \subseteq\ \mathcal G_\tau(\mathcal U)\ \subseteq\ \{\bar V_{\bar Q}^\rho(\cdot,\tau)\ge0\}.$$

Here $\mathcal G_\tau(\mathcal U)$ is the horizon-$\tau$ guarantee set in the pattern of the value:
for reach type the team answers each bandit strategy (response pattern), for avoid type the team
holds one strategy (strategy pattern). The same statements hold with the two roles exchanged and
that pattern's value. No attainment hypothesis is needed, and ties, grazing touches and zero
continuation values can move a set only inside the zero level set. For recipe I the reach value is
M5's form with $k$ for $\mathcal{l}_1$ and $\tilde r_{\mathrm I}$ for $\mathcal{l}_2$.

**Reporting.** The strict set is the certified guarantee set. The zero level set $Z_\rho$ is
reported as its own class, "tie or graze", with its volume on each grid (decision of 2026-11-16).
Whether $Z_\rho$ is thin in 6D is not known. [UNVERIFIED: argued for Layer 1's geometry in
BoundaryConvention §4, not computed face by face, and not addressed in 6D]

**Why composing with continuation sets is sound.** Take §4.1's rule, one side holding
nonanticipative strategies and the other playing signals, and the 1v1 sets as exact guarantee sets
in that same pattern and under that same rule. Then the two-stage game and the stopped game have
the same guarantee set (proof note Theorem A). [CHECKED] A team guarantee is the 6D strategy until
$t_e$ followed by the survivor's 1v1 guarantee, and the bandit's side splices the same way. The
proof is the pair of splicing arguments of Hirsch, Sharpless & Herbert (arXiv:2608.27654, proof of
Theorem 1) with the switch fixed at $t_e$. Their monotonicity condition (3) is not needed: it
bounds switch times later than the first admissible one, and a forced switch offers none. Their
Counter-Example 1 depends on the reacher choosing a later switch. The splice needs the stopping
time to be decided by the past, which first touch provides and a penetration rule does not.
Theorem C needs less than exact 1v1 sets: only the strict signs of §4.2's table.

**What v0.2's values compute.** v0.2 used the discriminator $g_\rho=\min\{-e,r_\rho\}$. It is $0$
at every first touch (check 8) and cannot separate favorable from unfavorable entries. For each
horizon [CHECKED: proof note Lemma 1, Theorem B]:

- $V^\rho\ge0$ on every live state, so $\{V^\rho\le0\}$ is the plateau $\{V^\rho=0\}$. It contains
  $\mathcal G_\tau(\mathcal U)$ and can be larger: it forgives a touch of $\partial\mathcal E$ at an
  unfavorable point that does not penetrate, and it scores every tie as favorable.
- $\bar V^\rho\le0$ wherever the bandit can force any entry, favorable or not. So
  $\{\bar V^\rho>0\}$ lies inside the set where the team prevents every entry.
- For recipe I, $V^{\mathrm I}=\max\{V_Q^{\mathrm I},0\}$: v0.2's value is the signed value with
  everything below zero flattened.

In a 1D example a grid solve of the v0.2 formulas decides membership by the sign of an
$O(\Delta x)$ error, and the avoid-type answer flips with grid alignment (proof note §3.6). That
is an illustration of the mechanism, not a test of a 6D solver. [UNVERIFIED for 6D]

**Update.** M5's step with these functions. Team reaches:
$V\leftarrow\max\big(V+\Delta\tau\,\min(0,\hat H),\ -\tilde r_\rho\big)$, $V(x,0)=\max\{r_\rho,-\tilde r_\rho\}$.
Bandit reaches: $V\leftarrow\max\big(V+\Delta\tau\,\min(0,\hat H),\ -r_\rho\big)$,
$V(x,0)=\max\{\tilde r_\rho,-r_\rho\}$. $\hat H$ uses the §2 Hamiltonian with the signs for whichever
side minimizes. This is the form only: no 6D code exists.

**Hypotheses of this subsection.**

| | Hypothesis | Status |
|---|---|---|
| h1 | Every pair of measurable signals has a unique, continuous, causal trajectory through $t_e$ and the continuation; the dynamics and the outcome rule are time-invariant | met on $\mathcal Z$ (§2): globally Lipschitz field [SCRIPT] |
| h2 | Information pattern as stated with each value | [HYP] |
| h3 | First touch, closed sets, every held shot taken, pattern read by §4.1's table | [DECIDED 2026-11-13] |
| h4 | The strict signs of $V_{RA_1}$, $V_{RA_2}$ at a continuation state mean what §4.2 says, under the same rule and pattern; the continuation state lies where those fields are defined | [CHECKED] for each one-sided value, per finite horizon; one stored field for both [UNVERIFIED] (§4.2); states beyond $R=12$ [HYP] |
| h5 | $r_\rho$ and $\tilde r_\rho$ are continuous along whole trajectories, inside $\mathcal E$ included. For II–V that is continuity of the continuation values | target functions: met by $\hat{\mathcal{l}}$, adopted in §3 [SCRIPT: sampled gradient bound]; continuation values [HYP] |
| h6 | The obstacle and initial bounds of the 1v1 values at an entry state: $-\mathcal{l}_2\le V_{RA_1}\le\max\{\mathcal{l}_1,-\mathcal{l}_2\}$ and the mirror | follow from the payoff at $t=0$ (referee check U7) |
| h7 | A fixed horizon $\tau$ for the 2v1 phase, with the horizon-$T_c$ 1v1 fields as continuation. Passing to $\bigcup_\tau$ (reach) or $\bigcap_\tau$ (avoid) needs convergence in horizon | **Stage 4: $\tau=6$, $T_c=6$, snapshots at $\tau=2,4,5,6$** [DECIDED 2026-11-17]. Convergence [HYP]: checked from 6 to 9 or 12 on one or two sets at $41^6$ (§8 item 7). Layer 1 converged by $\tau=6$; 6D is unknown |

### 6.3 Relation to D&S Appendix B

D&S correct $T_1$ to $T_1'=T_1\setminus\bar T_2$. M5 made that rigorous as one reach-avoid
problem. The favorable-entry set of recipe I is the same correction with four sets:

$$\{r_{\mathrm I}\le0\}=\{k\le0\}\cap\{\mathcal{l}_{B_1}\ge0\}\cap\{\mathcal{l}_{B_2}\ge0\}.$$

It removes only the interiors $\{\mathcal{l}_{B_i}<0\}$ and keeps the shared boundary
$\{k\le0\}\cap\{\mathcal{l}_{B_i}=0\}$, which is the tie set; D&S's $T_1\setminus\bar T_2$ removes the
closure (ColdReview F5.4). Under §6.2 the tie set is the unclassified part of $\partial\mathcal E$:
$\tilde r_{\mathrm I}=0$ there, so it is never certified favorable. So the four-set correction is
exact off the zero level set of $V_Q^{\mathrm I}$, and on it the state is reported as tie or graze.

Recipes II–V extend the correction by adding continuations, which D&S's two-target game does not
have. So ProblemStatement §5.5's question, whether Appendix B extends to four sets, has a precise
form: does each $\mathcal G(\mathcal U)$ decompose into pairwise pieces, and where does it not (§7)?

---

## 7. Pairwise bounds and the cooperation set

**Status of this section (v0.3.1).** The rows were checked line by line by an independent referee
(`Layer2_ProofCheck_PairwiseBounds_2026-11-16.md` (project note, not in the repo), Prompt 7). **No row is refuted when it is
read with the right value and the right horizon, and every row is proved under hypotheses that
v0.3 did not state.** One row, the fourth, fails as v0.3 wrote it. The tables below carry those
hypotheses. [CHECKED], with these conventions:

- **Three horizons.** $T$ is the horizon of a pair field, $\tau$ the horizon of the 2v1 phase, and
  $T_c$ the length of a continuation, counted from $t_e$ (h7). Each row needs a relation between
  them.
- **Each sign reads one of two values.** A "$<0$" reads the value in which the reacher holds the
  strategy, and a "$>0$" reads the value in which the avoider holds it. No single row of the team
  table except the third and fifth, and no bandit row except the second, needs the two to be
  equal. Reading every row from **one stored field** does need §1's value equality, which is still
  [UNVERIFIED].
- **Two patterns.** A strategy guarantee (one team strategy against every bandit signal) is not a
  response guarantee (an answer to each bandit strategy). The tables say which each row gives.
- **Also assumed:** h1 and h5 for each pair game, time invariance for restarts at $t_e$, and that
  $\pi_i(x)$, every continuation state and every tube state lie where the fields are defined (the
  $R\le12$ question of §4.2).
- **Bookkeeping, with two clocks.** If $t_e\le\tau$, classify each pair's own first touch on
  $[0,\,t_e+T_c]$. Then the bandit dies exactly when some pair's is a kill, and outcome f occurs
  exactly when both are losses (check 18). Read on the single interval $[0,\tau+T_c]$ the two
  statements fail.

Rows T1–T6 and B1–B3 are computed on the $101\times102$ field (`Overview/Layer2/Layer2_Stage1_2026-11-16.md`).

**Team side, inner bounds,** by strict sign. $V_{RA_k}(\cdot,T)$ is the horizon-$T$ field.

| | Inner bound | On | Field horizon needed | Guarantee | Why |
|---|---|---|---|---|---|
| T1 | $\pi_1^{-1}\{V_{RA_1}(\cdot,T)<0\}\cup\pi_2^{-1}\{V_{RA_1}(\cdot,T)<0\}$ | $\mathcal G(\{a,b\})$, and so $\mathcal G(\{a,b,d\})$ | $T\le\tau$ and $T\le T_c$ | strategy and response | $A_i$ kills and survives whatever the bandit does; $A_j$ may be lost first |
| T2 | $\pi_1^{-1}\{V_{RA_2}(\cdot,T)>0\}\cap\pi_2^{-1}\{V_{RA_2}(\cdot,T)>0\}$ | $\mathcal G(\{a,c\})$ | $T\ge\tau$ | strategy | each attacker runs its own survival law on its own control; nobody dies |
| T3 | the union of T1 and T2 | $\mathcal G(\{a,b,c\})$ | kill part: $T\le T_c$, any $\tau$. Survival part: $T\ge\tau$ | strategy | **not by nesting:** T1's strategy gives $\{a,b\}$ or no entry on every play; T2 by nesting |
| T4 | $\pi_1^{-1}\{V_{RA_2}(\cdot,T)>0\}\cup\pi_2^{-1}\{V_{RA_2}(\cdot,T)>0\}$ | $\mathcal G(\{a,b,c,e\})$, and so $\mathcal G(\{a,b,c,d,e\})$ | $T\ge\tau+T_c$ | strategy | $A_i$ runs its own survival law and is not killed, whatever happens to $A_j$ |
| T5 | $\pi_i^{-1}\{V_{RA_1}(\cdot,T_1)<0\}\cap\pi_j^{-1}\{V_{RA_2}(\cdot,T_2)>0\}$, $i\ne j$ | $\mathcal G(\{a\})$ | $T_1\le\tau$ and $T_2\ge T_1$ | **strategy only** | $A_i$ wins alone and $A_j$ is not killed, on separate controls |
| T6 | stacked states with $\pi_1=\pi_2\in\{V_{RA_1}(\cdot,T)<0\}$ | $\mathcal G(\{a\})$ | $T\le\tau$ | strategy and response | glued attackers reproduce the 1v1 win. A null set |

- **T4 is the row that changed in v0.3.1.** v0.3 read it from the delivered horizon-$T_c$ field.
  That guarantee covers $[0,T_c]$, but after $A_j$ is lost at $t_e>0$ the continuation runs to
  $t_e+T_c$, and $A_i$ is unprotected on $(T_c,\,t_e+T_c]$. A toy with the same pairwise structure
  ends in f from a state the $T_c$ field calls safe. The row holds with a field of horizon
  $\tau+T_c$, or if the sign of $V_{RA_2}(\cdot,T)$ does not change for $T\ge T_c$. The second is
  the convergence hypothesis of §9 (item d of the unverified table). It can be tested in 3D by
  extending the M5 run to horizon $\tau+T_c$ and comparing the sign sets (§9 item 11).
- **With the delivered field, $T=T_c=6$:** T1, T5 and T6 are bounds for $\tau\ge6$ and T2 is a bound
  for $\tau\le6$. For another $\tau$ use the snapshot at the horizon the row needs.
- **T5 and the pattern of $\mathcal G(\{a\})$.** $\{a\}$ is reach type, which §6.2 reads in the
  response pattern. T5 is proved as a team strategy guarantee. In the response pattern it follows
  only if the upper and lower 6D values for recipe I are equal. [UNVERIFIED]
- v0.2 stated T1 with $W_1=\{V_{RA_1}\le0\}$. That fails on the tie set $W_1\cap W_2$: there the
  bandit can force a tie with $A_i$, and if $A_j$ is lost first the outcome is d.
- T2 should not be expected to be tight: a bandit that commits to one attacker is exposed to the
  other. It tightens StateReduction §4.2(c), which used $\{V_2\circ\pi_i>0\}$: $V_{RA_2}\ge V_2$, so
  the set is larger, and it needs no new solve. The time-indexed team bound of StateReduction
  §4.3(d) carries over unchanged and was not part of the check.

**Bandit side** (`Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo)). The bandit commits to one attacker.
With $V_{co}[h](y,\tau)=\inf_{\sigma_1,\sigma_2}\min_{t\le\tau}h(y(t))$ the cooperative tube value
(both controls chosen by one minimizer, over all measurable control pairs, unstopped), and $i\ne j$:

| | Bandit forces, by one strategy | Inner bound, a union over $i$ and $\tau_1$ | Horizons needed | Team set excluded |
|---|---|---|---|---|
| B1 | an attacker is lost | $V_{RA_2}(\pi_i,\tau_1)<0$ and $V_{co}[\mathcal{l}_1](\pi_j,\tau_1)>0$ | $\tau_1\le\tau$ | $\mathcal G(\{a,c\})$ |
| B2 | the bandit takes one and survives (e or f) | $V_{RA_2}(\pi_i,\tau_1)<0$ and $V_{co}[V_{RA_1}(\cdot,T_c)](\pi_j,\tau_1)>0$ | $\tau_1\le\min\{\tau,T_c\}$ | $\mathcal G(\{a,b,c\})$ |
| B3 | the bandit takes both (f) | $V_{RA_2}(\pi_i,\tau_1)<0$ and $V_{co}[-V_{RA_2}(\cdot,T_c)](\pi_j,\tau_1)>0$ | $\tau_1\le\min\{\tau,T_c\}$ | $\mathcal G(\{a,b,c,d,e\})$ |

- **What "excluded" means.** A state in a bandit inner bound is outside the team's
  **response-pattern** set. §6.2 reads these three avoid-type sets in the strategy pattern, and a
  bandit winning strategy does not by logic exclude a team winning strategy. With equal upper and
  lower 6D values the state is outside the certified strict set, and the two can coexist only on
  the zero level set. [UNVERIFIED: value equality]
- B3 needs no value equality. B2 reads $V_{RA_2}$ on pair $i$ and $V_{RA_1}$ on the tube from
  opposite sides, so one stored field needs it.
- The f condition implies the other two, for the same $i$ and $\tau_1$, with no value equality.
- Each needs one cooperative 3D solve and the $\tau$-snapshots of $V_{RA_2}$. The first is
  StateReduction §4.3(e), solved on the coarse grid to horizon 12 (2026-11-16). The other two need
  horizon 6 only, since $\tau_1\le\min\{\tau,T_c\}$; solved on the coarse grid 2026-11-19 (§9 item 7).
- The condition must hold along the whole tube. $\pi_j(x)\in W_2$ at the start is not enough,
  because $W_2$ is a guarantee for a bandit flying its pair-$j$ strategy. The referee re-derived
  the toy counterexample. This failure exists only at the level of strategies, so no path script
  can test it.
- Outcome f is also bounded from outside by T4, and inherits T4's horizon condition: the bandit can
  take both only from $\pi_1^{-1}\{V_{RA_2}(\cdot,T)\le0\}\cap\pi_2^{-1}\{V_{RA_2}(\cdot,T)\le0\}$
  with $T\ge\tau+T_c$.
- The inner bounds charge the bandit for ignoring $A_j$ while it commits, so they were expected to
  be small. On the $101\times102$ field B1 certifies about 3.5 % of sampled 6D states and B2 about
  3.2 %, almost all with commitments $\tau_1\le2$; B3 certifies 4 states in $10^5$
  (`Overview/Layer2/Layer2_Stage1_2026-11-16.md`).

**Cooperation, per set.** Fix the pairwise inner bound first (the table above, or a larger one
such as StateReduction's time-indexed bounds), then
$\mathcal C(\mathcal U)=\mathcal G(\mathcal U)\setminus(\text{that bound})$. These are the states
where the team guarantee needs coordination that the chosen independent laws do not supply. They
are also the states that must beat Hayoun & Shima's null hypothesis. The **commitment gap** is the
bandit-side analogue: the states between the inner and outer bounds on f.

**Where cooperation starts.** For the bandit-death event, a forced kill from a state where neither
attacker alone suffices can be driven by the bandit across the equal-margin set
$\{V_{RA_1}\circ\pi_1=V_{RA_1}\circ\pi_2\}$ at positive margin, and the bandit chooses which
attacker makes the kill (BanditBounds Theorem 2). [UNVERIFIED: BanditBounds §3 was left out of
the 2026-11-16 referee check on purpose] The seed criterion on that set is in
StateReduction §4.5. The bandit-death event is $\{a,b,d\}$, which is not one of the six carried
sets, and the argument was not attempted for the carried reach sets $\{a\}$ and $\{a,b\}$.

---

## 8. Acceptance tests for any Layer 2 solve

Every test is per horizon and reads sets by strict sign beyond the reporting tolerance $\delta$,
with the zero level set as its own class (§6.2). "Certified" below means the strict set.

1. **$R_2\to\infty$ regression, set by set, as a horizon-$\tau$ identity.** Pair 2 is inert on
   $[0,\tau]$ and its continuation is decided when two conditions hold:
   - *No pair-2 event within $\tau$:* $R_2>2\tau+\bar R_0$, with $\bar R_0=3+\pi$ the largest range
     of any target set and closing speed at most 2.
   - *Pair 2 certified safe for both sides at any loss within $\tau$:* at every state with
     $R\ge R_2-2\tau$, $V_{RA_1}>\delta$ and $V_{RA_2}>\delta$ in the delivered horizon-$T_c$ field.
     Let $R_*(\delta)$ be the outer radius of $\{V_{RA_1}\le\delta\}\cup\{V_{RA_2}\le\delta\}$ in that
     field; the condition is $R_2>2\tau+R_*(\delta)$.

   So the test runs on states with $R_2>2\tau+\max\{\bar R_0,R_*(\delta)\}$. v0.3 used C2's
   $R\ge8$ in place of $R_*$, which needs $R_2>2\tau+8\ge12$ at $\tau\ge2$, outside an $R\le12$
   grid, and cites C2 beyond the $R\le12$ it was run on (ColdReview F7.7). **From Layer 1,
   $R_*\le\bar R_0=3+\pi$:** $\bar R_0$ is the theoretical outer limit of the winning zones, and
   on the grid the edge sits slightly inside it ($R=6.100$ for the single-target set at M3, which
   contains $W_1$). So the regression uses $R_*=6.14$, and the threshold at the $\tau=2$ snapshot
   is
   $$R_2>2\tau+6.14=10.14,$$
   which leaves rows on every planned grid. The test does not run at $\tau=4$ or above inside
   $R\le12$. [DECIDED 2026-11-17: $\tau=2$ snapshot, $R_*=6.14$] The tolerance band
   $\{0<V\le\delta\}$ can sit just outside the zero edge, and post-states can be as close as
   $R=6.14$. Guard in code: confirm the 3D field has $V_{RA_1}>\delta$ and $V_{RA_2}>\delta$ on
   all of $R\ge6.14$ for the $\delta$ in use.

   On those states the certified 6D set must equal the certified 3D set at $\pi_1(x)$, read from
   the Layer 1 field at the same horizon $\tau$:

   | $\mathcal U$ | {a} | {a, b} | {a, c} | {a, b, c} | {a, b, c, e} | {a, b, c, d, e} |
   |---|---|---|---|---|---|---|
   | certified limit | $\{V_{RA_1}(\cdot,\tau)<0\}$ | $\{V_{RA_1}(\cdot,\tau)<0\}$ | $\{V_{RA_2}(\cdot,\tau)>0\}$ | $\{V_{RA_2}(\cdot,\tau)>0\}$ | $\Omega$ | $\Omega$ |

   - {a} and {a, b} share a certified limit. They differ by the mutual kill of $A_1$ (outcome b,
     since $A_2$ lives), which only happens on $\{V_{RA_1}=0\}$: there {a, b} holds and {a} does
     not, and both are reported as tie or graze. v0.2's "{a, b} limits to $K_1$, not $W_1$" is
     this statement about the zero level set.
   - {a, c} and {a, b, c} share a certified limit for the same reason, on $\{V_{RA_2}=0\}$.
   - {a, b, c, e} and {a, b, c, d, e} are all of $\Omega$: $A_2$ survives every play.
   - The not-carried sets limit as {a, b, d} to $\{V_{RA_1}<0\}$ and {a, b, c, d} to
     $\{V_{RA_2}>0\}$, certified.
   - Report the mismatch volume, and how much of it lies within one coarse 6D cell of the 3D
     boundaries; that part is resolution, not error.
2. **Nesting, carried sets only.** The covering inclusions are
   $$\{a\}\subset\{a,b\},\quad \{a\}\subset\{a,c\},\quad \{a,b\}\subset\{a,b,c\},\quad \{a,c\}\subset\{a,b,c\},\quad \{a,b,c\}\subset\{a,b,c,e\}\subset\{a,b,c,d,e\}.$$
   - **Same type, same pattern:** $\{a\}\subset\{a,b\}$ (both reach) and
     $\{a,c\}\subset\{a,b,c\}\subset\{a,b,c,e\}\subset\{a,b,c,d,e\}$ (all avoid). A violation of a
     certified inclusion outside the zero band is scheme error, and its size measures it.
   - **Cross type:** $\{a\}\subset\{a,c\}$ and $\{a,b\}\subset\{a,b,c\}$ compare a reach set, read in
     the response pattern, with an avoid set, read in the strategy pattern. A strategy-guarantee
     set is contained in the response-guarantee set for the same event, not the reverse, so the
     up-set inclusion does not imply these. They follow off the zero level sets only if upper and
     lower values are equal (§1). [UNVERIFIED] Report them separately: a violation is scheme error
     or evidence against value equality, and the test cannot tell which. $L_2$'s third level uses
     $\{a,b\}\subset\{a,b,c\}$.
3. **Symmetry.** Every recipe is invariant under $Rf$, $P$ and $Q$, so every value is too. A
   quarter-domain solve imposes $Rf$ and $P$ by construction, so this test needs a full-domain
   solve at a small grid. Carry a reflection check, because Layer 1's check 4 asymmetry grew with
   refinement.
4. **Pairwise bounds** (§7) hold as inclusions, each at the horizon its row needs, using the
   $\tau$-snapshots: T2 for $\tau\le6$, T1, T5 and T6 for $\tau\ge6$ with the delivered field.
5. **Guarantee and converse simulations,** as M5 checks 11 and 13: from inside a certified set the
   team law never loses the event; from outside, the bandit's law always denies it. Runs that end
   in a tie or graze within tolerance are reported separately.
6. **Zero band.** The volume of $\{\lvert V\rvert\le\text{one cell's change}\}$ around each $Z_\rho$
   on two grids, with M5's thin-or-fat rule.
7. **Convergence in horizon.** On one or two sets at $41^6$, the certified sets at $\tau=6$ and at
   $\tau=9$ or $12$ agree (h7). [DECIDED 2026-11-17]
8. **Outcome classifier.** On any simulated play with $t_e\le\tau$, f occurs exactly when both
   pairs' own first touches on $[0,t_e+T_c]$ are losses (the two-clock bookkeeping of §7). A free
   check on a simulator's classifier. [SCRIPT: check 18]
9. **f bound against the certified set.** No state lies both in the bandit's inner bound for f
   (§7, B3) and in the certified set of $\mathcal G(\{a,b,c,d,e\})$. Off the zero level set this
   needs value equality, as §7 says, so report any violation with that caveat.

---

## 9. Decisions for Ethan

1. ~~**Headline ordering.**~~ **Decided 2026-11-10: carry both $L_2$ and $L_5$** (§5.3).
2. ~~**Double kills.**~~ **Decided 2026-11-13: allowed** (§4.1). The tie rule stays Layer 1's.
3. ~~**Horizon.**~~ **Decided 2026-11-17 for Stage 4:** $\tau=6$ for all six sets, snapshots at
   $\tau=2,4,5,6$, convergence from 6 to 9 or 12 on one or two sets at $41^6$ (h7, §8 items 1, 7).
   Still open: the passage to $\bigcup_\tau$, $\bigcap_\tau$, which the convergence check informs.
4. ~~**Notation.**~~ **Decided 2026-11-17:** $\psi_\rho\to\tilde r_\rho$; Cartesian $(x_i,y_i)\to(\xi_i,\eta_i)$.
   Withdrawn earlier: $V_{K_1}$, $K_1$, $g_\rho$. Still open, from v0.2, if any is to be renamed
   before code: $\mathcal{l}_{A_i}$, $\mathcal{l}_{B_i}$, $k$, $e$, the labels a–f,
   $\mathcal G(\mathcal U)$, $r_{\mathrm I}$–$r_{\mathrm V}$, $V_Q^\rho$, $\bar V_{\bar Q}^\rho$, $Z_\rho$.
5. ~~**Adopt $\hat{\mathcal{l}}$?**~~ **Decided 2026-11-17: yes,** as the stated definition (§3).
6. ~~**Reporting.**~~ **Decided 2026-11-16:** strict sign beyond a tolerance; a "tie or graze /
   unknown" class with its volume on two grids (§6.2, §8).
7. ~~**Bandit-side bounds.**~~ **Decided 2026-11-19: compute both** B2 ("e or f") and B3 (f), each
   from one cooperative 3D solve to horizon 6 (§7). Computed 2026-11-19 on the coarse grid: B2 OUT on 3.2 % of sampled
   states, B3 on 4 in $10^5$ (`Overview/Layer2/Layer2_Stage1_2026-11-16.md` §4b).
8. ~~**Wording from the cold review.**~~ **Applied in v0.4:** F4.2 and F4.5 (§5.2, §5.3). F5.5
   deliberately not applied (§6.1).
9. ~~**Sections to revise.**~~ **Done in v0.4:** §3, §5, §6.1, §6.3, §8, with the three new tests in
   §8 items 6, 8 and 9.
10. **Repo.** v0.4 mirrored 2026-11-19 to `Two_Target_Pursuit_Missile/Overview/Layer2/`, with every
    cross-reference pointing at the Overview copies. The superseded v0.3.1 copy there has been removed.
    Still to do: restate checks 3 and 4 and add checks 7–9 in `layer2/check_formulation.py`.
11. **A longer Layer 1 field.** Row T4 of §7, and with it the outer bound on f, needs $V_{RA_2}$ at
    horizon $\tau+T_c$ (12 if $\tau=6$), or evidence that its sign set has stopped changing by
    $T_c=6$. **Done 2026-11-17** on the coarse grid: T4 is read at horizon 12, and from 6 to 12 no node
    of $\Omega$ changes certified sign (`Overview/Layer2/Layer2_Stage1_2026-11-16.md` §3). The fine-grid field is being rerun on the pole grid; its Stage 1 pass follows.
12. ~~**$R_*$ for the regression.**~~ **Decided 2026-11-17: $R_*=6.14$** ($\bar R_0=3+\pi$ is the
    theoretical outer limit of Layer 1's winning zones; the discretized edge is slightly inside
    it). Threshold at $\tau=2$: $R_2>10.14$ (§8 item 1).
13. **Continuation states beyond $R=12$.** With a 6D grid on $R\le12$, trajectories leaving the
    grid before $t_e$ meet the outer boundary condition, not the game. Still [HYP] (§4.2, h4).
    **Decided 2026-11-19 for Stage 4:** linear extrapolation in $R_i$ at $R=12$, as Layer 1; every
    share reported on the full grid and on $R_1,R_2\le10$ (`Layer2_Stage4_Decisions_2026-11-19.md` (project note, not in the repo) §2).

**Unverified items, and why.**

| | Item | Why it is unverified |
|---|---|---|
| a | Upper value $=$ lower value, 6D and 3D | Determinacy §4 is an argument with no checking session; the referee check found the earlier form of the step outside Fisac et al.'s hypotheses; uniqueness is by the paper's citation; II–V need Lipschitz continuation values |
| b | §4.2's table read from **one stored field** | each row is checked for its own one-sided value (v0.3.1); one field for all rows needs item a; stored signs unreliable near $\partial W_i$; continuation states beyond $R=12$ have no rule |
| c | Signs for `ell.py`'s $\mathcal{l}$ equal signs for $\hat{\mathcal{l}}$ at the value level (clamp lemma) | argument, plus 6000 trajectories. Needed only by a reader who keeps `ell.py`'s $\mathcal{l}$; the stated game uses $\hat{\mathcal{l}}$ |
| d | $\bigcup_\tau$, $\bigcap_\tau$; continuation fields "converged" at $T_c=6$ | hypotheses; a limit in horizon of continuous values need not be continuous |
| e | $Z_\rho$ thin in 6D; the d level collapses, eight sets to five | suspected; nothing measured; thinness argued for Layer 1's faces only |
| f | §7: T5 in the response pattern; the bandit table's exclusion of the team's strategy-pattern sets; T4 with the horizon-$T_c$ field | the first two need equal 6D values (item a); the third needs item d. The rows themselves are checked (v0.3.1). T1–T6 and B1–B3 computed on one grid (Stage 1); T4 there reads the horizon-12 field, so it does not use the third |
| g | Where cooperation starts; the seed criterion; that winning plays pass near the seed set | BanditBounds Theorem 2 and Proposition 5 are arguments, left out of the 2026-11-16 check on purpose; Theorem 3 rests on a cited principle not checked for this equation |
| h | A grid solve of v0.2's §6.2 would look right for the wrong reason | 1D illustration only |
| j | Whether `sim_m5` sees a non-penetrating graze | code not read by any session |
| k | Attainment on a zero level set; strategy and response guarantees there; "does not die alone" on the mutual-kill surfaces | not attempted, or no example either way |
| l | Open-set and margin conventions for recipes II–V | only the two-function form was worked out |
| m | Compulsory fire loses nothing | ColdReview F2.5, argument only |
| n | §8 item 2: cross-type nesting | needs item a |

What this does not settle: the method (dense 6D at Layer 1 resolution is out, ProblemStatement
§5.5; a coarse dense cross-check is Stage 4) and the $2\beta$ question. The $2\beta$ question fits
the same framework as an avoid problem with constraint $|\Delta|>2\beta$. Its constraint carries no
control of any player directly, because $\dot\Delta=L_1-L_2$: it is relative degree two for all
three players.

---

## 10. Checks

**`layer2/check_formulation.py`, 2026-11-10** (numpy, a few seconds; not re-run for v0.3 or v0.4).

| # | Claim | Result |
|---|---|---|
| 1 | Dominance order has 5 linear extensions; 8 distinct proper prefixes | 5 and 8, as tabulated in §5.2. Reproduced by ColdReview script A: the 8 prefixes are all the nonempty proper up-sets |
| 2 | Every extension realized by $u(n)+k[B\ \text{dead}]$; only $L_2$, $L_5$ restrict to the 1v1 ordering, and exactly when $k<u(1)-u(0)$ | all 5 realized over $2\times10^5$ random $(u,k)$; restriction holds for $L_2$, $L_5$ only, and coincides with $k<u(1)-u(0)$ in every draw |
| 3 | Recipe sign equals outcome semantics, **for strictly signed inputs** | 0 mismatches over 9600 sampled states × 8 sets, with negative controls. Strict signs occur strictly inside $\mathcal E$ and never at a first touch, so no sample is a first entry. At exact first touches see check 8 |
| 4 | ~~$g_\rho=\min\{-e,r_\rho\}>0$ exactly on unfavorable entries~~ | **Withdrawn.** True only strictly inside $\mathcal E$, which is what was sampled. At every first touch $g_\rho=0$ (check 8) |
| 5 | $R_2\to\infty$ limits | the outcome map behind §8 item 1, derived from the recipe logic; read by strict sign as §8 now states |
| 6 | Isaacs' condition | min–max = max–min = closed form to 0.0 over $2\times10^4$ costates |

**`layer2_check_formulation_v03.py` (project script, not in the repo), run 2026-11-14; checks 7 and 8 re-run 2026-11-17 with
identical output** (exact rationals, standard library, under a second). Tests $r_\rho$ and
$\tilde r_\rho$ exactly as §6.1 and §6.2 write them (the script's variable names are `r` and `p`;
its docstring still says `psi_rho`).

| # | Claim | Result |
|---|---|---|
| 7 | $r_\rho\ge e$ everywhere; $r_\rho>0$ and $\tilde r_\rho>0$ on live states | 12,725 cases, 0 violations of either |
| 8 | At exact first touches (entering functions exactly $0$, all 15 patterns, ties included, continuation values at the ends of their allowed intervals, at $0$ and inside): $g_\rho=0$; $\tilde r_\rho>0$ only at favorable entries; $r_\rho>0$ only at unfavorable entries; every favorable entry has $r_\rho=0$; every entry with $r_\rho\le0$ and $\tilde r_\rho\le0$ has two or more zeros in its pattern or a survivor continuation value of exactly $0$; at one-zero entries recipes II and III classify alike, and so do IV and V | 9371 entries (6737 favorable, 1986 unfavorable, 648 undetermined by §4.2), 0 violations of any clause, 1433 unclassified |
| 9 | $L_2$ and $L_5$ label $\mathcal G(\{a,b,c\})\setminus\mathcal G(\{a\})$ differently on exactly two of its four parts | in both $\mathcal G(\{a,b\})$ and $\mathcal G(\{a,c\})$: b against c. In neither: c against b. Same label on the other two |

Where the recipes over-accept at a first touch (truth unfavorable, $r_\rho=0$), from the proof
note's enumeration of 10,355 entries, reproduced by hand in the referee check:

| Recipe | Over-accepted entries | True outcome |
|---|---|---|
| I | every pattern with $k=0$ and some $\mathcal{l}_{B_i}=0$ | b or d |
| II, IV | total trade, $k=0$ and both $\mathcal{l}_{B_i}=0$ | d |
| II, III, IV, V | double kill, when the continuation value there is exactly $0$ | f |

No truly favorable entry is rejected by any recipe.

**Session scripts on record.** Output is in each note's appendix. Except where a file is named,
the source is in the note's appendix only.

| # | Claim | Result | Where |
|---|---|---|---|
| 10 | Trajectory-level meaning of v0.2's two payoffs (Lemma 1): reach payoff $\ge0$; $=0$ iff a recipe-accepted point of $\partial\mathcal E$ is reached before penetration; avoid payoff $\le0$ iff any touch | 0 mismatches on $2\times10^5$ exact paths; again on 40,000 by an independent script | Proof note App. A, check 1; ProofCheck App. A |
| 11 | $V_{K_1}$ payoff $=$ $V_{RA_1}$ payoff on every path starting with $\mathcal{l}_1+\mathcal{l}_2\ge0$ | 0 mismatches in four scripts (15 levels on 40,000 paths; level $0$ on 200,000); all 8,113 starts without the condition differ | ColdReview script C; ProofCheck; BoundaryConvention; ContinuationDeterminacy |
| 12 | 1v1, path by path: payoff $<0$ ⇒ reacher wins alone; reacher kills ⇒ payoff $\le0$; payoff $>0$ ⇒ reacher does not kill; both roles | 0 violations in 200,000 exact paths. Of the 56,891 paths with both payoffs $\le0$: 24,154 ties, 16,183 attacker's grazes, 16,554 bandit's grazes | ContinuationDeterminacy App. A |
| 13 | Two-function form: payoff $<0$ ⇒ favorable under first touch, first touch with ties allowed, and penetration-only ⇒ payoff $\le0$; margin identity $Q^\epsilon=Q+\epsilon$ | 0 violations in 60,000 paths; 0 mismatches in 20,000 | BoundaryConvention App. A |
| 14 | Cartesian field from fixed-frame kinematics; chart map; $\Phi(-R,\phi+\pi,\psi+\pi)=\Phi(R,\phi,\psi)$; Lipschitz constant $\sqrt2$; Isaacs separability in the body chart; 6D pole identity for dynamics and Hamiltonian; target functions fail it literally (12 of 12 residuals) and hold it by the flip (to $6\times10^{-15}$) | all exact (sympy) except the sampled suprema | `layer2_check_pole_identity.py` (project script, not in the repo), `layer2_check_inertial.py` (project script, not in the repo) |
| 15 | $\mathcal{l}$ at the pole: limits from $0.25$ to $2.36$, $\lvert\nabla\mathcal{l}\rvert R\to1$. $\hat{\mathcal{l}}$: same signs, equal to $\mathcal{l}$ at every node of the four pole grids, sampled gradient bound $94.2$. Clipped payoffs equal on 6000 exact trajectories through or near the pole | as stated; 0 sign changes | `layer2_check_inertial.py` (project script, not in the repo) |
| 16 | On any play read on one clock: bandit dies iff some pair's own first touch is W or M; f iff both are L. Case analysis of the sequential f bound. Toy counterexample to the pointwise f bound | 0 violations in 60,000 paths (12,416 ending in f); 0 in 25,163 cases; arithmetic as stated. **With the two clocks of h7 the statement needs the window of check 18** | BanditBounds App. A |
| 17 | Recipe I: $P^{\mathrm I}=\max\{Q^{\mathrm I},0\}$ and the avoid-side truncation; Theorem C (a)–(d) with $(k,\tilde r_{\mathrm I})$ | 0 mismatches at seven levels on $6\times10^4$ paths; again on 20,000 by an independent script | Proof note App. A, check 2; ProofCheck App. A |
| 18 | Referee script for §7, exact payoff values, two clocks: the bookkeeping with the window $[0,t_e+T_c]$; every team and bandit row with its horizon hypothesis; negative controls | 0 violations in 459,904 plays for the windowed bookkeeping and for every row as §7 states it. Controls fail as they should: T4 with the horizon-$T_c$ field, 79,245 of 570,074 cases, 39,228 ending in f; the one-clock bookkeeping, 52,956 and 12,087 plays; every non-strict variant | ProofCheck_PairwiseBounds App. A |

Every script above tests single trajectories, sign patterns or symbolic identities. None tests a
strategy, a value or a grid solve.

---

## Appendix A — What each session note establishes, and what it only suggests

"Established" means by the referee check or by a run script on record. "Suggested" means argued or
suspected, with no check; those items appear only with an [UNVERIFIED] tag or as a hypothesis.
The session notes use v0.3's symbols: their $\psi_\rho$ is $\tilde r_\rho$ here, and their Cartesian
$(x_i,y_i)$ is $(\xi_i,\eta_i)$.

| Note | Had a check? | Establishes | Only suggests |
|---|---|---|---|
| **ColdReview** (11-12) | throwaway script (A–D); several findings re-derived and checked later | F2.2: entering functions are exactly $0$ at $t_e$, and every tie, so all of outcome d, is an exact coincidence. F3.3: $V_{K_1}\equiv V_{RA_1}$ on live states (check 11). F3.4: v0.2's free check returns the tie band, not the sliver. F4.1: the combinatorics. F4.4: two label regions (check 9). F5.2, F6.1, F6.2: recipes over-accept ties; reach value forgives touches; avoid value is the no-entry set (confirmed by the proof note and referee check). §10: pole identity for the dynamics (confirmed by Determinacy) | F1.4 horizon; F2.5 compulsory fire; F2.6 continuation states off the Layer 1 grid; F2.7 single-shot alternative (moot after 11-13); F4.2, F4.5 wording of §5 (applied in v0.4 as wording); F4.6 collapse of the d level; F5.3–F5.5 (F5.5 declined in v0.4); F7.1–F7.8 on §7 and §8; the analytic long-range draw. Its F1.2 repair was wrong as stated: the target functions are discontinuous at the pole (Determinacy §2.2) |
| **Proof_ForcedSwitch** (11-12) | yes: the referee check | Lemma 1; the refutation of v0.2 §6.2's identities; Theorem A (exact forced-switch splice, no monotonicity); Theorem B (what v0.2's values bound); Theorem C (the signed bracket); recipe I truncation | That a 6D grid solve of v0.2's formulas misleads (1D only); attainment on the plateau (open); a forgiven touch in the real 6D geometry (no example); the horizon limits |
| **ProofCheck** (11-13) | it is the check; own script | The verdict "proved under extra hypotheses" and the hypotheses U1–U8; (C1), (C2) for $\tilde r_{\mathrm{II}}$–$\tilde r_{\mathrm V}$ by cases, given §4.2's table; the missing step for $\bar Q^{\mathrm I}$; that $V_Q^+=V_Q^-$ does not follow from Fisac et al. under the proof note's H1–H2; that Fisac's Proposition 2 is stated without proof. Corrections R1–R7 to the proof note | Its disc example (fixed-horizon strictness without a pinch) is an argument; "the same argument should give H4" is an expectation |
| **BoundaryConvention** (11-13) | script only | Path by path, in the two-function form, every convention agrees off the zero level (check 13); $V_{K_1}\equiv V_{RA_1}$ with a sharp condition; from the M5 record, the solve's $W_1$ counts a touch of its own target and requires penetration of the obstacle. The wording of §4.1 and §6.2 | Thinness of the zero level sets, in Layer 1's geometry (argued, not computed face by face) and in 6D (not addressed); conventions other than first touch for recipes II–V; whether `sim_m5` sees a graze; the last clause of its check 4 (now enumerated in check 8) |
| **Determinacy** (11-13) | two scripts | The Cartesian dynamics and chart; global Lipschitz constant; 6D pole identity for dynamics and Hamiltonian; target functions fail the identity by formula and hold it by the flip; $\mathcal{l}$ discontinuous at the pole; $\hat{\mathcal{l}}$ keeps every sign and every stored value; clipped payoffs equal on sampled trajectories; Cartesian grid cost | That Fisac et al.'s Theorem 1 then applies and gives equal upper and lower values; the clamp lemma at the value level; Lipschitz continuation values; anything about the outer row $R=12$ |
| **ContinuationDeterminacy** (11-14) | script; Theorem 1 checked on 11-16 | Lemma 1, both roles (check 12); Lemma 3, $V_{K_1}$ payoff $=$ $V_{RA_1}$ payoff; the path counts showing which first-touch outcomes each sublevel set misclassifies; Theorem 1, strict signs as guarantees, each for its own one-sided value | The reading of M5 checks 11 and 13; that forced mutual kills sit on D&S's diagonal; all horizons |
| **BanditBounds** (11-15) | script; §2 checked on 11-16, §3 not | Lemma 1: bandit-death and f are pairwise events on every play (one clock); the case analysis behind the sequential bound; the Hamiltonian identity and the algebra of the seed criterion; two toy games; the toy counterexample; Theorem 1, Corollary 1 and Proposition 2, under the horizon hypotheses now in §7 | Theorem 2 (equal-margin crossing); Proposition 5 (viscosity statements); Theorem 3 (conditional on a cited principle); that the inner bounds are small |
| **ProofCheck_PairwiseBounds** (11-16) | it is the check; own script | Every row of §7 proved under stated hypotheses; §4.2's table as guarantees; the two-clock bookkeeping; that the f condition implies the other two with no value equality; that v0.3's T4 fails with the horizon-$T_c$ field (toy and path counts) | Whether the 6D game has states safe for $T_c$ and not for $\tau+T_c$; T5 in the response pattern; it did not examine value equality or BanditBounds §3 |
