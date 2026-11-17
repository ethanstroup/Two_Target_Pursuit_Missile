# Layer 2 — Problem formulation of the 2v1 game

**AE 8900 · 2026-11-16 (written 2026-11-14) · Ethan Stroup**
**Status:** formulation, v0.3.1. v0.3.1 (2026-11-16) revises §7 and the status of §4.2 after the
referee check of the pairwise bounds; the rest is v0.3, which folds the Layer 2 review sessions of 2026-11-12 to 2026-11-15 into v0.2
(`Layer2_Formulation_2026-11-10.md` (v0.2, project record, not in the repo), kept as the version those sessions reviewed). Team ordering
decided 2026-11-10 (§5.3); double kill and tie rule decided 2026-11-13 (§4.1). Nothing here is solved on a grid.
**Parents:** `Overview/ProblemStatement.md` §5 (state, dynamics, four target sets, §5.4 open items),
`Overview/Layer1/Layer1_CloseOut_2026-10-15.md` §3 (what Layer 1 delivers),
`Overview/Layer2/Layer2_StateReduction_2026-11-05.md` (symmetries, coordinates, pairwise bounds).
**Session notes folded in:** `Layer2_ColdReview_2026-11-12.md` (project note, not in the repo),
`Layer2_Proof_ForcedSwitch_2026-11-12.md` (project note, not in the repo), `Layer2_ProofCheck_ForcedSwitch_2026-11-13.md` (project note, not in the repo),
`Layer2_BoundaryConvention_2026-11-13.md` (project note, not in the repo), `Layer2_Determinacy_2026-11-13.md` (project note, not in the repo),
`Layer2_ContinuationDeterminacy_2026-11-14.md` (project note, not in the repo), `Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo),
`Layer2_ProofCheck_PairwiseBounds_2026-11-16.md` (project note, not in the repo) (v0.3.1).
**Checks:** `layer2/check_formulation.py` (v0.2's checks 1–6, 2026-11-10) and
`layer2_check_formulation_v03.py` (project script, not in the repo) (checks 7–9, run 2026-11-14, under a second). Results in §10.

Notation follows the project. The state is $x=(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$ in D&S's sign
convention, the value gradient is $\nabla V$ with components $V_{R_i},V_{\phi_i},V_{\psi_i}$, and
$\pi_i(x)=(R_i,\phi_i,\psi_i)$ is read as the 1v1 state $(R,\phi_1,\phi_2)$ with attacker $A_i$ as
player 1 and the bandit as player 2. Layer 1 objects enter through $\pi_i$: the target functions
$\mathcal{l}_1$, $\mathcal{l}_2=\mathcal{l}_1\circ S$, the values $V_1$, $V_2$, $V_{RA_1}$,
$V_{RA_2}=V_{RA_1}\circ S$, and the sets $W_1=\{V_{RA_1}\le0\}$, $W_2=W_1\circ S$.

**Status tags.** Every claim that v0.3 adds or changes carries one.

| Tag | Meaning |
|---|---|
| **[CHECKED]** | proved in a session note and confirmed line by line by an independent referee check (Prompt 1b for §6.2, Prompt 7 for §4.2 and §7) |
| **[SCRIPT]** | established by a run script whose output is on record. A script covers what it enumerates or samples: single trajectories, sign patterns or symbolic identities, never strategies or grid solves |
| **[DECIDED]** | a modeling decision by Ethan, with its date |
| **[HYP]** | a stated hypothesis, used and not proved |
| **[UNVERIFIED]** | argued in a session note that had no checking session, or only suspected. The reason is given where the tag appears and in §9 |

---

## Changelog, v0.2 → v0.3

| # | Change | Section | Source | Status |
|---|---|---|---|---|
| 1 | Layer 1 values written in the current project form: $V_1$, $V_2$, $V_{RA_1}$, $V_{RA_2}$ (v0.2 had superscripts). No other symbol of v0.2 is renamed | all | project convention of 2026-11-10; every session note | — |
| 2 | First touch stated: closed target sets, a touch counts, entering functions are exactly $0$ at $t_e$, the $10^{-6}$ window is a tolerance | §4.1 | BoundaryConvention §5.2; ColdReview F2.2–F2.4; decisions of 2026-11-13 | [DECIDED] rule; [CHECKED] that it can move a set only inside a zero level set |
| 3 | Continuation read from one field and its mirror, by strict sign. The complement step is removed | §4.2 | ContinuationDeterminacy §7.1; BoundaryConvention §3.5; ColdReview F3.2 | [CHECKED] in v0.3.1, each sign for its own one-sided value; one field for all four rows [UNVERIFIED] |
| 4 | $V_{K_1}$ and $K_1$ withdrawn: $V_{K_1}\equiv V_{RA_1}$ on every live state. No new Layer 1 solve for the recipes. Both free checks of v0.2 §4.3 replaced | §0, §4.3 | ColdReview F3.3, F3.4; ProofCheck remark after step 40; BoundaryConvention §3.4; ContinuationDeterminacy §5 | [SCRIPT], four scripts |
| 5 | The two set identities of v0.2 §6.2 demoted to bounds. Signed values $V_Q^\rho$, $\bar V_{\bar Q}^\rho$ with bandit-side functions $\psi_\rho$ replace the values built on $g_\rho$ | §6.2 | Proof note Lemma 1, Theorems B, C; ProofCheck; BoundaryConvention §5.3 | [CHECKED] |
| 6 | Composition with continuation sets: proved exact with the switch forced at $t_e$; Hirsch et al.'s monotonicity condition (3) is not needed. The v0.2 [UNVERIFIED] tag is discharged | §6.2 | Proof note Theorem A; ProofCheck steps 16–27 | [CHECKED], under the hypotheses listed there |
| 7 | State space is the Cartesian body-frame state; $(R_i,\phi_i,\psi_i)$ is a chart; no floor on $R_i$. The 6D pole identity holds for the dynamics and the Hamiltonian. The v0.2 [UNVERIFIED] tag is discharged. Target functions obey the identity by the flip, not by formula | §2 | Determinacy §1, §3, §7.3 | [SCRIPT], sympy, exact |
| 8 | Determinacy claim narrowed: holds off zero level sets, and only if upper and lower values are equal, which is not yet established | §1 | ColdReview F1.2–F1.5; ProofCheck C8; Determinacy §4, §7.2 | bracket [CHECKED]; value equality [UNVERIFIED] |
| 9 | Pairwise bounds rewritten by strict sign; rows for $\mathcal G(\{a,b,c\})$, $\mathcal G(\{a,b,c,e\})$, $\mathcal G(\{a,b,c,d,e\})$ and a full-dimensional row for $\mathcal G(\{a\})$ added; bandit-side bounds and the commitment gap added | §7 | ColdReview F7.1–F7.6; ContinuationDeterminacy §7.3; BanditBounds §2, §4.1 | superseded by change 15 |
| 10 | §0 item 3 corrected: the $L_2$ and $L_5$ partitions differ in label on two regions, as §5.3 already says | §0 | ColdReview F4.4 | [SCRIPT] check 9 |
| 11 | Information pattern stated for every value | §1, §6.2 | ColdReview F6.4; Proof note H3 | [HYP] |
| 12 | Checks 3 and 4 rescoped (they sample strict signs, which never occur at a first touch); check 4's claim withdrawn; checks 7–9 added and run; session scripts indexed | §10 | ColdReview F5.2, F6.1; BoundaryConvention §5.4 | [SCRIPT] |
| 13 | Decisions updated; unverified items listed with reasons; flagged lines in the sections v0.3 does not revise | §9 | all | — |
| 15 | **v0.3.1.** §7 rewritten after its referee check: every row now carries its field horizon, which value its sign reads, and whether it is a strategy or a response guarantee. Row T4 (at least one attacker survives) is corrected: it needs a field of horizon $\tau+T_c$, not $T_c$. T3's reason is no longer "nesting". The bandit table's last column is narrowed. §4.2's table is now checked as guarantees | §0, §4.2, §6.2 (h4), §7, §9, §10, App. A | `Layer2_ProofCheck_PairwiseBounds_2026-11-16.md` (project note, not in the repo) | [CHECKED], under the hypotheses in §7 |
| 14 | §3, §5, §6.1, §6.3 and §8 are **not revised**. Their text is v0.2's, with change 1 applied, one sentence about $V_{K_1}$ removed from §5.3, and a flag wherever a result contradicts a line | those sections | — | — |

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
   needs an exact tie, so sets that differ only by d can differ only where a tie can be forced.
   Whether those states fill a volume is not known: if they do not, the eight sets are five almost
   everywhere. [UNVERIFIED: suspected in ColdReview F4.6, nothing measured]
3. **Both $L_2$ and $L_5$ are carried** [DECIDED 2026-11-10]. Together they need **6 of the 8 sets**.
   Inside $\mathcal G(\{a,b,c\})\setminus\mathcal G(\{a\})$ the two partitions give different labels on
   two regions (§5.3, check 9). On the doctrine region, where the team can guarantee a
   trade-or-better and can separately guarantee no losses, the guarantee itself differs. Where the
   team can guarantee neither, the guarantee is the same set $\{a,b,c\}$ under both orderings and
   only its name differs.
4. **Each guarantee set is bracketed by one signed reach-avoid value on 6D.** For each horizon,
   $\{V_Q^\rho<0\}\subseteq\mathcal G_\tau(\mathcal U)\subseteq\{V_Q^\rho\le0\}$ for reach type and
   $\{\bar V_{\bar Q}^\rho>0\}\subseteq\mathcal G_\tau(\mathcal U)\subseteq\{\bar V_{\bar Q}^\rho\ge0\}$
   for avoid type. The strict set is the certified one. The zero level set holds the forced ties and
   forced grazes and is reported as its own class (§6.2). [CHECKED] **The values of v0.2 §6.2 do not
   compute the sets:** the reach value is $\ge0$ on every live state, and the avoid value returns
   the set where the team prevents every entry. [CHECKED]
5. **Composing with the continuation is exact, with no monotonicity condition,** because the switch
   is forced at the first touch (§6.2). [CHECKED]
6. **Layer 2's recipes need no new Layer 1 solve.** v0.2's forced-kill value $V_{K_1}$ is the same
   function as $V_{RA_1}$ on every live state [SCRIPT], so it is withdrawn (§4.3). The continuation
   is read from $V_{RA_1}$ and its mirror by strict sign (§4.2). Recipes II and III then differ only
   in their first branch, and so do IV and V: only on ties (check 8).
7. **The state space has no floor on $R_i$.** The game lives on the Cartesian body-frame state, the
   polar coordinates are a chart, and the pole identity is that chart's transition rule. It holds
   for the 6D dynamics and Hamiltonian [SCRIPT]. `ell.py`'s formula must never be evaluated at
   $R_i<0$ (§2).
8. **Determinacy holds off zero level sets, if upper and lower values are equal.** The bracket of
   item 4 holds in either information pattern [CHECKED]. Equality of the two values is argued in
   the determinacy note and has not been checked (§1). [UNVERIFIED]
9. **The $R_2\to\infty$ regression of §8 stands as an outcome map** (check 5), but its table must be
   read by strict sign with $K_1\to W_1$ and $(K_1\circ S)^c\to W_2^c$, as a horizon-$\tau$ identity.
   §8 is not revised in v0.3 (§9 item 9).
10. **Pairwise bounds exist for all six carried sets and for the bandit's side, and each is proved
    under stated hypotheses on horizons and on which value is read** (§7). [CHECKED, v0.3.1] The
    bound for "at least one attacker survives" needs a Layer 1 field of horizon $\tau+T_c$, or
    proof that the sign of the delivered field has stopped changing. Outcome f is a pairwise
    event on every play [SCRIPT]. A sound inner bound on "the bandit takes both" needs a tube
    condition and one cooperative 3D solve that is not planned. Nothing is computed.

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
  are read as $\hat{\mathcal{l}}$, which blends to a constant inside $R_i<0.025$ and saturates at
  $10$, has the same target sets and the same signs as `ell.py`'s $\mathcal{l}$, and equals it at
  every pole-grid node [SCRIPT]; (iii) the horizon $\tau$ is finite and the continuation values in
  recipes II–V are the horizon-$T_c$ Layer 1 values, $T_c=6$ as delivered. No condition on the
  outer edge in $R$ is needed. **Why unverified:** the determinacy note had no checking session;
  the referee check found that the same step, as the proof note first made it, lies outside the
  theorem's hypotheses (its C8), and the repair has not been re-checked; the paper takes uniqueness
  from a one-player comparison result; the transfer of signs from $\hat{\mathcal{l}}$ back to
  `ell.py`'s $\mathcal{l}$ (the clamp lemma) is an argument, supported by 6000 exact trajectories
  (check 15); and for recipes II–V the continuation values must be Lipschitz, which is argued for
  finite $T_c$ only.

The level sets of $o^*_L$ in §5 partition the state space regardless. Determinacy is what makes
$o^*_L$ a value, and it does so off those zero level sets.

## 2. State space and dynamics

$$z\in\mathcal Z=\big(\mathbb R^2\times S^1\big)^2,\qquad z=(x_1,y_1,\theta_1,x_2,y_2,\theta_2),$$

where $(x_i,y_i)$ is $A_i$'s position relative to the bandit in the bandit's body frame and
$\theta_i$ is $A_i$'s heading relative to the bandit's. In these coordinates

$$\dot x_i=\cos\theta_i-1+\sigma_B\,y_i,\qquad \dot y_i=\sin\theta_i-\sigma_B\,x_i,\qquad \dot\theta_i=\sigma_i-\sigma_B :$$

smooth, globally Lipschitz with constant $\sqrt2$, with $\lvert\dot R_i\rvert\le2$, and regular at
$x_i=y_i=0$ (check 14). [SCRIPT] So every pair of measurable control signals has a unique
continuous trajectory from every state, and trajectories through $R_i=0$ are part of the game.
The working coordinates are $x=(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$, a chart on $\mathcal Z$
through $x_i=R_i\cos\psi_i$, $y_i=-R_i\sin\psi_i$, $\theta_i=\phi_i-\psi_i-\pi$, valid where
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
`layer2_check_pole_identity.py` (project script, not in the repo), check 14). [SCRIPT] **The target functions respect it by
definition and not by formula:** `ell.py`'s expression is used on $R_i>0$ only, and values at
$R_i<0$ are the mirrored ones. Evaluated literally at $R_i<0$ the expression is wrong, with the
wrong sign at 3.5 % of sampled states. [SCRIPT]

**Rule for a 6D grid.** It runs through $R_i=0$ on staggered rows with mirror rows in each range,
as Layer 1's pole grid does. Build every target function, recipe and obstacle on the rows with
$R_1>0$ and $R_2>0$, fill mirror rows in $R_i$ by shifting $(\phi_i,\psi_i)$ by $\pi$, and apply
the fill last in every step. Never evaluate `ell.py` at $R_i<0$. $R\ge0.45$ in §3 is a mask on
starting states only.

**The target functions at the pole.** `ell.py`'s $\mathcal{l}$ is discontinuous at $R_i=0$: its
limit depends on the direction of approach, and $\lvert\nabla\mathcal{l}\rvert\approx1/R_i$
(check 15). [SCRIPT] It is at least $0.225$ on $R_i<0.025$, so no target set and no sign is
affected. The theorems of §6.2 use continuity along trajectories; the determinacy note's
$\hat{\mathcal{l}}$ supplies it without moving a target set or a stored value. Whether to adopt
$\hat{\mathcal{l}}$ as the stated definition is §9 item 5.

**Not modeled.** Attacker–attacker collision and fratricide. The inter-attacker range
$\big(R_1^2+R_2^2-2R_1R_2\cos\Delta\big)^{1/2}$, with $\Delta=\psi_1-\psi_2$, is unconstrained.

## 3. Target sets and target functions

> **v0.3 flag (section not revised).** $\mathcal E=\{e\le0\}$ is closed and a touch counts (§4.1).
> ProblemStatement §3.2 and §5.3 write the target sets with $R<\bar R$; closed sets differ from
> those only on the boundary. $R\ge0.45$ in $\Omega$ and $\Omega^{(2)}$ is a mask on starting
> states, not a constraint on trajectories.

Four target sets, written through the Layer 1 target functions:

$$T_{A_i\to B}=\{x:\ \mathcal{l}_1\circ\pi_i(x)\le0\},\qquad
T_{B\to A_i}=\{x:\ \mathcal{l}_2\circ\pi_i(x)\le0\}.$$

Shorthand for the four 6D target functions, and two combinations used throughout:

$$\mathcal{l}_{A_i}=\mathcal{l}_1\circ\pi_i,\qquad \mathcal{l}_{B_i}=\mathcal{l}_2\circ\pi_i,\qquad
k=\min\{\mathcal{l}_{A_1},\mathcal{l}_{A_2}\},\qquad
e=\min\{\mathcal{l}_{A_1},\mathcal{l}_{A_2},\mathcal{l}_{B_1},\mathcal{l}_{B_2}\}.$$

$k\le0$ means some attacker holds a shot, and $e\le0$ means somebody does. The event set is
$\mathcal E=\{e\le0\}$.

**Admissible initial states:**
$\Omega^{(2)}=\{x:\ \pi_1(x)\in\Omega,\ \pi_2(x)\in\Omega\}$, with Layer 1's
$\Omega=\{R\ge0.45,\ \mathcal{l}_1>0,\ \mathcal{l}_2>0\}$. So $e>0$ at the start. States with
$e>0$ are called **live**.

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

**Status of the table.** It is hypothesis H4 of §6.2's theorems.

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

> **v0.3 flag (section not revised).** (i) "By determinacy (§1)" in §5.2 holds off zero level sets
> and only under §1's unverified value equality. (ii) Outcome d always needs an exact tie (§4.1),
> so the pairs of sets that differ only by d ($\{a,b\}$ and $\{a,b,d\}$; $\{a,b,c\}$ and
> $\{a,b,c,d\}$; $\{a,b,c,e\}$ and $\{a,b,c,d,e\}$) can differ only on zero level sets.
> (iii) ColdReview F4.2 and F4.5 suggest wording changes to §5.2 and §5.3 that are not applied
> (§9 item 8). (iv) One sentence of v0.2 is removed from §5.3's decision paragraph: that $V_{K_1}$
> "is still needed, for recipe IV, the §7 bounds and the §8 regression". It is withdrawn (§4.3).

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

### 5.2 One dominance order, five orderings, eight sets

Every reasonable team ordering prefers more attackers alive and a dead bandit. That is the
dominance order $(n,b)\succeq(n',b')$ when $n\ge n'$ and $b\le b'$. Its covering relations are

$$a\succ b,\quad a\succ c,\quad b\succ d,\quad b\succ e,\quad c\succ e,\quad d\succ f,\quad e\succ f .$$

Three pairs are incomparable: b–c (trade vs draw), d–c, and d–e. **A team objective is a choice of
linear extension.** There are exactly five (check 1):

| | Ordering | Utility reading, $u(n)+k\,[B\ \text{dead}]$ |
|---|---|---|
| $L_1$ | a ≻ b ≻ c ≻ d ≻ e ≻ f | $\max\{u(2)-u(1),\,u(1)-u(0)\}<k<u(2)-u(0)$ |
| $L_2$ | a ≻ b ≻ c ≻ e ≻ d ≻ f | $u(2)-u(1)<k<u(1)-u(0)$ |
| $L_3$ | a ≻ b ≻ d ≻ c ≻ e ≻ f | $k>u(2)-u(0)$, bandit's death first |
| $L_4$ | a ≻ c ≻ b ≻ d ≻ e ≻ f | $u(1)-u(0)<k<u(2)-u(1)$ |
| $L_5$ | a ≻ c ≻ b ≻ e ≻ d ≻ f | $k<u(2)-u(1)$ and $k<u(1)-u(0)$, survival first |

Here $u$ is increasing in the number of surviving attackers and $k$ is the value of killing the
bandit. All five are realized by some $(u,k)$ (check 2).

**Guarantee sets.** For an up-set $\mathcal U$ of outcomes, let $\mathcal G(\mathcal U)$ be the set
of states from which the team can force the outcome into $\mathcal U$ against every bandit
behavior. Under an ordering $L$, the team can guarantee at least $o$ exactly on
$\mathcal G(\{o'\succeq_L o\})$, and every prefix of a linear extension is an up-set of the
dominance order. The five orderings have only **eight distinct proper prefixes** between them
(check 1):

| $\mathcal U$ | Event the team guarantees | Used by |
|---|---|---|
| {a} | clean kill | all |
| {a, b} | bandit dead, at least one attacker alive | $L_1,L_2,L_3$ |
| {a, c} | no losses | $L_4,L_5$ |
| {a, b, c} | no losses, or a one-for-one trade | $L_1,L_2,L_4,L_5$ |
| {a, b, d} | bandit dead | $L_3$ |
| {a, b, c, d} | bandit dead, or no losses | $L_1,L_3,L_4$ |
| {a, b, c, e} | at least one attacker alive | $L_2,L_5$ |
| {a, b, c, d, e} | the bandit does not take both and survive | all |

**The team-guaranteed outcome under $L$** is
$o^*_L(x)=\max_L\{o:\ x\in\mathcal G(\{o'\succeq_L o\})\}$. By determinacy (§1) the bandit can also
hold the outcome at or below $o^*_L$ in $L$'s order. So, for a fixed $L$, the 2v1 game of kind has
a value $o^*_L(x)$, and its level sets are the Layer 2 partition. The bandit's own preferences
(not zero-sum, as at Layer 1) affect which outcome actual play produces, not what either side can
guarantee.

### 5.3 What the 1v1 ordering already decides

After one attacker is lost, the team's remaining outcomes are b, e, d, f, and these are the 1v1
outcomes win alone, draw, mutual kill and die alone for the survivor. Layer 1 fixed their order as
b ≻ e ≻ d ≻ f. ProblemStatement §5.4 requires preferences that match across levels. **Only $L_2$
and $L_5$ satisfy this,** and in utility terms they are exactly the $(u,k)$ with

$$k<u(1)-u(0),$$

meaning the last attacker is worth more than the bandit (check 2). $L_1$, $L_3$ and $L_4$ would make
the surviving attacker prefer a mutual kill to a draw. That contradicts the doomed-player decision.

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
needed for either partition.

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

---

## 6. Each guarantee set as a reach-avoid problem

### 6.1 Terminal recipes

> **v0.3 flag (section not revised).** (i) Read every recipe with $V_{RA_1}$ in place of $V_{K_1}$
> and $V_{RA_2}$ in place of both $V_{K_1}\circ S$ and $V_{RA_1}\circ S$ (§4.3). Recipes II and III
> then share their second branch, and so do IV and V. (ii) "$\le0$ exactly on the favorable first
> entries" is false at a first touch, where every recipe is $\ge0$: the recipes accept every tie
> they see (table in §10, check 8). What holds is §6.2's statement: $r_\rho>0$ only at unfavorable
> entries, and the bandit-side function $\psi_\rho>0$ only at favorable ones. (iii) In the
> double-kill bullet the Layer 1 obstacles give only $\ge0$ and $\le0$ on $\partial T_{2\to1}$, not
> strict signs. (iv) ColdReview F5.5 suggests replacing the second branch of $r_{\mathrm{II}}$ and
> $r_{\mathrm{III}}$ by $V_{RA_1}\circ\pi_j$ alone. Not applied and not checked.

A guarantee set is decided by which first-entry states are **favorable**, meaning their outcome,
continuation included, lies in $\mathcal U$. For each set, write a function $r$ that is $\le0$
exactly on the favorable first entries. Five recipes cover all eight sets, with $j\ne i$
throughout:

$$\begin{aligned}
r_{\mathrm I}&=\max\{k,\ -\mathcal{l}_{B_1},\ -\mathcal{l}_{B_2}\}\\
r_{\mathrm{II}}&=\min\Big\{\max\big\{k,\ -\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2})\big\},\ \min_i\max\big\{\mathcal{l}_{B_i},\ V_{RA_1}\circ\pi_j\big\}\Big\}\\
r_{\mathrm{III}}&=\min\Big\{k,\ \min_i\max\big\{\mathcal{l}_{B_i},\ V_{K_1}\circ\pi_j\big\}\Big\}\\
r_{\mathrm{IV}}&=\min\Big\{\max\big\{k,\ -\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2})\big\},\ \min_i\max\big\{\mathcal{l}_{B_i},\ -V_{K_1}\circ S\circ\pi_j\big\}\Big\}\\
r_{\mathrm V}&=\min\Big\{k,\ \min_i\max\big\{\mathcal{l}_{B_i},\ -V_{RA_1}\circ S\circ\pi_j\big\}\Big\}
\end{aligned}$$

How to read them:

- The first branch is "the bandit dies now". $r_{\mathrm I}$ requires that no attacker is shot.
  $r_{\mathrm{II}}$ and $r_{\mathrm{IV}}$ require that not both are shot. $r_{\mathrm{III}}$ and
  $r_{\mathrm V}$ accept any losses.
- The second branch is "attacker $i$ is shot, and the survivor's 1v1 guarantee is good enough",
  using the §4.2 table.
- **Double kills need no extra term.** If both $\mathcal{l}_{B_i}\le0$ with $k>0$, then $\pi_j$ lies
  in $T_{2\to1}\setminus T_{1\to2}$. There the Layer 1 obstacles force $V_{RA_1}\circ\pi_j>0$,
  $V_{K_1}\circ\pi_j>0$, $V_{K_1}\circ S\circ\pi_j\le0$ and $V_{RA_1}\circ S\circ\pi_j\le0$. Every
  second branch then reads unfavorable, as it should (check 3).

| $\mathcal U$ | Recipe | Type |
|---|---|---|
| {a} | I | reach |
| {a, c} | I | avoid |
| {a, b} | II | reach |
| {a, b, c} | II | avoid |
| {a, b, d} | III | reach |
| {a, b, c, d} | III | avoid |
| {a, b, c, e} | IV | avoid |
| {a, b, c, d, e} | V | avoid |

**Type** follows from whether the draw c is in $\mathcal U$. If it is not, the team must make an
event happen, so the problem is a reach. If it is, never entering $\mathcal E$ is also a success, so
the team only has to avoid unfavorable entries. Pairs of sets that differ only by c share a recipe.

### 6.2 The values

**Bandit-side functions.** Each recipe $r_\rho$, read as flagged in §6.1, is paired with a
function $\psi_\rho$ built the same way from the bandit's side ($j\ne i$; this $\psi_\rho$ is not
an angle):

$$\begin{aligned}
\psi_{\mathrm I}&=\min\{\mathcal{l}_{B_1},\ \mathcal{l}_{B_2}\}\\
\psi_{\mathrm{II}}&=\min\Big\{\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2}),\ \min_i\max\big\{\mathcal{l}_{B_i},\ -V_{RA_1}\circ\pi_j\big\}\Big\}\\
\psi_{\mathrm{III}}&=\min_i\max\big\{\mathcal{l}_{B_i},\ -V_{RA_1}\circ\pi_j\big\}\\
\psi_{\mathrm{IV}}&=\min\Big\{\max(\mathcal{l}_{B_1},\mathcal{l}_{B_2}),\ \min_i\max\big\{\mathcal{l}_{B_i},\ V_{RA_2}\circ\pi_j\big\}\Big\}\\
\psi_{\mathrm V}&=\min_i\max\big\{\mathcal{l}_{B_i},\ V_{RA_2}\circ\pi_j\big\}
\end{aligned}$$

Each says "both attackers are shot, or one is shot and the survivor's 1v1 value has the losing
sign". Three properties carry everything below:

- **(C1)** On live states $r_\rho>0$ and $\psi_\rho>0$. Also $r_\rho\ge e$ everywhere.
- **(C2)** At a first touch, $\psi_\rho>0$ only if the entry is favorable, and $r_\rho>0$ only if
  it is unfavorable, with single losses read by §4.2's strict-sign table.
- **Unclassified entries.** An entry with $r_\rho\le0$ and $\psi_\rho\le0$ has two or more zeros in
  its pattern (a tie) or a survivor continuation value of exactly $0$. Neither function classifies
  it.

(C1) and (C2) are proved for recipe I in the proof note and by cases for II–V in the referee
check (its step 40), conditional on §4.2's table. [CHECKED] The referee's case proof was written
with $V_{K_1}$ in recipes III and IV; the two fields agree at every first-touch state (check 11),
which is where (C2) is evaluated. All three properties are enumerated
for the functions exactly as written here in checks 7 and 8: 9371 exact first touches,
0 violations, 1433 unclassified, every one a tie or a zero continuation value. [SCRIPT]

**Reach type, team reaches.** The bandit holds nonanticipative strategies $\delta\in\Delta_B$ and
the team plays signals $a=(\sigma_1,\sigma_2)$:

$$V_Q^{\rho}(x,\tau)=\sup_{\delta\in\Delta_B}\inf_{a}\ \min_{t\in[0,\tau]}\ \max\Big\{r_\rho\big(x(t)\big),\ \max_{s\in[0,t]}\big(-\psi_\rho\big(x(s)\big)\big)\Big\}.$$

**Avoid type, bandit reaches.** The team holds nonanticipative strategies $\alpha\in\Delta_A$ and
the bandit plays signals $b=\sigma_B$:

$$\bar V_{\bar Q}^{\rho}(x,\tau)=\sup_{\alpha\in\Delta_A}\inf_{b}\ \min_{t\in[0,\tau]}\ \max\Big\{\psi_\rho\big(x(t)\big),\ \max_{s\in[0,t]}\big(-r_\rho\big(x(s)\big)\big)\Big\}.$$

**What they give, for each horizon $\tau$** (proof note Theorem C, with the first-touch game of
§4.1) [CHECKED]:

$$\{V_Q^\rho(\cdot,\tau)<0\}\ \subseteq\ \mathcal G_\tau(\mathcal U)\ \subseteq\ \{V_Q^\rho(\cdot,\tau)\le0\},\qquad
\{\bar V_{\bar Q}^\rho(\cdot,\tau)>0\}\ \subseteq\ \mathcal G_\tau(\mathcal U)\ \subseteq\ \{\bar V_{\bar Q}^\rho(\cdot,\tau)\ge0\}.$$

Here $\mathcal G_\tau(\mathcal U)$ is the horizon-$\tau$ guarantee set in the pattern of the value:
for reach type the team answers each bandit strategy, for avoid type the team holds one strategy.
The same statements hold with the two roles exchanged and that pattern's value. No attainment
hypothesis is needed, and ties, grazing touches and zero continuation values can move a set only
inside the zero level set. For recipe I the reach value is M5's form with $k$ for $\mathcal{l}_1$
and $\psi_{\mathrm I}$ for $\mathcal{l}_2$.

**Reporting.** The strict set is the certified guarantee set. The zero level set $Z_\rho$ is
reported as its own class, "tie or graze", with its volume on each grid (§9 item 6). Whether
$Z_\rho$ is thin in 6D is not known. [UNVERIFIED: argued for Layer 1's geometry in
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
$V\leftarrow\max\big(V+\Delta\tau\,\min(0,\hat H),\ -\psi_\rho\big)$, $V(x,0)=\max\{r_\rho,-\psi_\rho\}$.
Bandit reaches: $V\leftarrow\max\big(V+\Delta\tau\,\min(0,\hat H),\ -r_\rho\big)$,
$V(x,0)=\max\{\psi_\rho,-r_\rho\}$. $\hat H$ uses the §2 Hamiltonian with the signs for whichever
side minimizes. This is the form only: no 6D code exists.

**Hypotheses of this subsection.**

| | Hypothesis | Status |
|---|---|---|
| h1 | Every pair of measurable signals has a unique, continuous, causal trajectory through $t_e$ and the continuation; the dynamics and the outcome rule are time-invariant | met on $\mathcal Z$ (§2): globally Lipschitz field [SCRIPT] |
| h2 | Information pattern as stated with each value | [HYP] |
| h3 | First touch, closed sets, every held shot taken, pattern read by §4.1's table | [DECIDED 2026-11-13] |
| h4 | The strict signs of $V_{RA_1}$, $V_{RA_2}$ at a continuation state mean what §4.2 says, under the same rule and pattern; the continuation state lies where those fields are defined | [CHECKED] for each one-sided value, per finite horizon; one stored field for both [UNVERIFIED] (§4.2); states beyond $R=12$ [HYP] |
| h5 | $r_\rho$ and $\psi_\rho$ are continuous along whole trajectories, inside $\mathcal E$ included. For II–V that is continuity of the continuation values | [HYP]. `ell.py`'s $\mathcal{l}$ fails it at $R_i=0$ only (§2); the repair by $\hat{\mathcal{l}}$ is [UNVERIFIED] |
| h6 | The obstacle and initial bounds of the 1v1 values at an entry state: $-\mathcal{l}_2\le V_{RA_1}\le\max\{\mathcal{l}_1,-\mathcal{l}_2\}$ and the mirror | follow from the payoff at $t=0$ (referee check U7) |
| h7 | A fixed horizon $\tau$ for the 2v1 phase, with the horizon-$T_c$ 1v1 fields as continuation. Passing to $\bigcup_\tau$ (reach) or $\bigcap_\tau$ (avoid) needs convergence in horizon | [HYP]. Not proved. Layer 1 converged by $\tau=6$; 6D is unknown |

### 6.3 Relation to D&S Appendix B

> **v0.3 flag (section not revised).** $\{r_{\mathrm I}\le0\}$ removes only the interiors
> $\{\mathcal{l}_{B_i}<0\}$ and keeps the shared boundary, which is the tie set. D&S's
> $T_1\setminus\bar T_2$ removes the closure (ColdReview F5.4). Under §6.2 the tie set is the
> unclassified part of $\partial\mathcal E$, so the four-set correction is exact off the zero level
> set of $V_Q^{\mathrm I}$.

D&S correct $T_1$ to $T_1'=T_1\setminus\bar T_2$. M5 made that rigorous as one reach-avoid
problem. The favorable-entry set $\{r_{\mathrm I}\le0\}=\{k\le0\}\setminus\bigcup_i T_{B\to A_i}$ is
the same correction with four sets. Recipes II–V extend it by adding continuations, which D&S's
two-target game does not have. So ProblemStatement §5.5's question, whether Appendix B extends to
four sets, has a precise form: does each $\mathcal G(\mathcal U)$ decompose into pairwise pieces,
and where does it not (§7)?

---

## 7. Pairwise bounds and the cooperation set

**Status of this section (v0.3.1).** The rows were checked line by line by an independent referee
(`Layer2_ProofCheck_PairwiseBounds_2026-11-16.md` (project note, not in the repo), Prompt 7). **No row is refuted when it is
read with the right value and the right horizon, and every row is proved under hypotheses that
v0.3 did not state.** One row, the fourth, fails as v0.3 wrote it. The tables below now carry those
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

No bound has been computed.

**Team side, inner bounds,** by strict sign. $V_{RA_k}(\cdot,T)$ is the horizon-$T$ field.

| | Inner bound | On | Field horizon needed | Guarantee | Why |
|---|---|---|---|---|---|
| T1 | $\pi_1^{-1}\{V_{RA_1}(\cdot,T)<0\}\cup\pi_2^{-1}\{V_{RA_1}(\cdot,T)<0\}$ | $\mathcal G(\{a,b\})$, and so $\mathcal G(\{a,b,d\})$ | $T\le\tau$ and $T\le T_c$ | strategy and response | $A_i$ kills and survives whatever the bandit does; $A_j$ may be lost first |
| T2 | $\pi_1^{-1}\{V_{RA_2}(\cdot,T)>0\}\cap\pi_2^{-1}\{V_{RA_2}(\cdot,T)>0\}$ | $\mathcal G(\{a,c\})$ | $T\ge\tau$ | strategy | each attacker runs its own survival law on its own control; nobody dies |
| T3 | the union of T1 and T2 | $\mathcal G(\{a,b,c\})$ | kill part: $T\le T_c$, any $\tau$. Survival part: $T\ge\tau$ | strategy | **not by nesting:** T1's strategy gives $\{a,b\}$ or no entry on every play; T2 by nesting |
| T4 | $\pi_1^{-1}\{V_{RA_2}(\cdot,T)>0\}\cup\pi_2^{-1}\{V_{RA_2}(\cdot,T)>0\}$ | $\mathcal G(\{a,b,c,e\})$, and so $\mathcal G(\{a,b,c,d,e\})$ | $T\ge\tau+T_c$ | strategy | $A_i$ runs its own survival law and is not killed, whatever happens to $A_j$ |
| T5 | $\pi_i^{-1}\{V_{RA_1}(\cdot,T_1)<0\}\cap\pi_j^{-1}\{V_{RA_2}(\cdot,T_2)>0\}$, $i\ne j$ | $\mathcal G(\{a\})$ | $T_1\le\tau$ and $T_2\ge T_1$ | **strategy only** | $A_i$ wins alone and $A_j$ is not killed, on separate controls |
| T6 | stacked states with $\pi_1=\pi_2\in\{V_{RA_1}(\cdot,T)<0\}$ | $\mathcal G(\{a\})$ | $T\le\tau$ | strategy and response | glued attackers reproduce the 1v1 win. A null set |

- **T4 is the row that changed.** v0.3 read it from the delivered horizon-$T_c$ field. That
  guarantee covers $[0,T_c]$, but after $A_j$ is lost at $t_e>0$ the continuation runs to
  $t_e+T_c$, and $A_i$ is unprotected on $(T_c,\,t_e+T_c]$. A toy with the same pairwise structure
  ends in f from a state the $T_c$ field calls safe. The row holds with a field of horizon
  $\tau+T_c$, or if the sign of $V_{RA_2}(\cdot,T)$ does not change for $T\ge T_c$. The second is
  the convergence hypothesis of §9 (item d of the unverified table). Layer 1's "converged by
  $\tau=6$" suggests it holds, and it can be tested in 3D by extending the M5 run to horizon
  $\tau+T_c$ and comparing the sign sets (§9 item 11).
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
  StateReduction §4.3(e). The other two are new and not planned.
- The condition must hold along the whole tube. $\pi_j(x)\in W_2$ at the start is not enough,
  because $W_2$ is a guarantee for a bandit flying its pair-$j$ strategy. The referee re-derived
  the toy counterexample. This failure exists only at the level of strategies, so no path script
  can test it.
- Outcome f is also bounded from outside by T4, and inherits T4's horizon condition: the bandit can
  take both only from $\pi_1^{-1}\{V_{RA_2}(\cdot,T)\le0\}\cap\pi_2^{-1}\{V_{RA_2}(\cdot,T)\le0\}$
  with $T\ge\tau+T_c$.
- The inner bounds charge the bandit for ignoring $A_j$ while it commits, so they are expected to
  be small. Nothing has been computed.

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

> **v0.3 flag (section not revised).** (i) Item 1's table is an outcome map derived from the recipe
> logic (check 5), not from the values. Read its limits by strict sign, with $K_1\to W_1$ and
> $(K_1\circ S)^c\to W_2^c$: the columns $\{a\}$, $\{a,b\}$, $\{a,b,d\}$ then share one limit, and
> "{a, b} limits to $K_1$, not $W_1$" becomes a statement about the zero level set. It is an
> identity between horizon-$\tau$ sets, and C2 is cited beyond the $R\le12$ it was run on
> (ColdReview F7.7, argument only). (ii) Item 2's chains omit three covering inclusions, including
> the cross-type $\{a,b\}\subset\{a,b,c\}$ that $L_2$'s third level uses (ColdReview F7.8).
> (iii) Three tests wait to be added (§9 item 9).

1. **$R_2\to\infty$ regression, set by set** (check 5). Pair 2 cannot produce an event within
   horizon $\tau$ once $R_2>2\tau+\bar R_0$, since the closing speed is at most 2. Taking
   $R_2>2\tau+8$ also keeps pair 2 at $R\ge8$ at any loss, where its 1v1 is a guaranteed draw (C2).
   On those states the 6D membership must equal the 3D membership at $\pi_1(x)$:

   | $\mathcal U$ | {a} | {a, b} | {a, c} | {a, b, c} | {a, b, d} | {a, b, c, d} | {a, b, c, e} | {a, b, c, d, e} |
   |---|---|---|---|---|---|---|---|---|
   | limit | $W_1$ | $K_1$ | $(K_1\circ S)^c$ | $W_2^c$ | $K_1$ | $W_2^c$ | $\Omega$ | $\Omega$ |

   {a, b} limits to $K_1$, not $W_1$, because a mutual kill leaves $A_2$ alive.
2. **Nesting.** $\mathcal U\subseteq\mathcal U'$ implies
   $\mathcal G(\mathcal U)\subseteq\mathcal G(\mathcal U')$. The chains are
   {a} ⊂ {a, b} ⊂ {a, b, d} ⊂ {a, b, c, d}, and
   {a} ⊂ {a, c} ⊂ {a, b, c} ⊂ {a, b, c, e} ⊂ {a, b, c, d, e}. Any violation is scheme error, and
   its size is a measure of it.
3. **Symmetry.** Every recipe is invariant under $Rf$, $P$ and $Q$, so every value is too. Carry a
   reflection check, because Layer 1's check 4 asymmetry grew with refinement.
4. **Pairwise bounds** (§7) hold as inclusions.
5. **Guarantee and converse simulations**, as M5 checks 11 and 13: from inside a set the team law
   never loses the event; from outside, the bandit's law always denies it.

---

## 9. Decisions for Ethan

1. ~~**Headline ordering.**~~ **Decided 2026-11-10: carry both $L_2$ and $L_5$** (§5.3).
2. ~~**Double kills.**~~ **Decided 2026-11-13: allowed.** The bandit can fire at and track two
   attackers at once (§4.1). The tie rule stays Layer 1's.
3. **Horizon.** Layer 1 converged by $\tau=6$. Accepted 2026-11-13 that the 2v1 may need longer.
   Still open: what $\tau$, and the passage to $\bigcup_\tau$, $\bigcap_\tau$ (h7). The $R_2$
   regression threshold $2\tau+8$ grows with $\tau$.
4. **Notation.** Added in v0.3: $\psi_\rho$ (shares a letter with the angles $\psi_i$), $V_Q^\rho$,
   $\bar V_{\bar Q}^\rho$, $Z_\rho$, $\mathcal Z$, $z$, $(x_i,y_i,\theta_i)$ (the Cartesian $x_i$
   shares a letter with the state $x$), $\hat{\mathcal{l}}$, $T_c$, $V_{co}[h]$. Withdrawn:
   $V_{K_1}$, $K_1$, $g_\rho$. Still open from v0.2: $\mathcal{l}_{A_i}$, $\mathcal{l}_{B_i}$, $k$,
   $e$, the labels a–f, $\mathcal G(\mathcal U)$, $r_{\mathrm I}$–$r_{\mathrm V}$. Rename any before
   they spread into code.
5. **New: adopt $\hat{\mathcal{l}}$?** The determinacy note proposes the regularized target function
   ($r_0=0.025$, $M=10$) as the stated definition. It changes wording only: no target set, sign or
   stored value moves [SCRIPT]. The alternative is to keep `ell.py`'s $\mathcal{l}$ and state the
   theorems for values clipped at $\pm0.225$.
6. ~~**Reporting.**~~ **Decided 2026-11-16:** a value is certified by strict sign beyond a
   tolerance; values within the tolerance of $0$ form their own class, "tie or graze / unknown",
   reported with its volume on two grids and M5's thin-or-fat rule. Simulated runs that end in a
   tie or graze within tolerance are reported separately. §4.1 and §6.2 are written that way.
7. **New: bandit-side bounds.** Two cooperative 3D solves beyond the planned one would give inner
   bounds on "e or f" and on f (§7). Each costs what $\mathcal R^{\text{co}}$ costs. Decide whether
   to compute them and measure the commitment gap before any 6D code.
8. **New: wording the cold review suggests and v0.3 does not apply.** F4.5: the restriction to
   $L_2$ and $L_5$ is a modeling choice, not something ProblemStatement §5.4 requires, and what
   $L_1$, $L_3$, $L_4$ contradict is "draw ≻ mutual kill". F4.2: $k>0$ is unstated, and no single
   $u$ realizes all five orderings. Both are §5 wording.
9. **Sections to revise next.** §3, §5, §6.1, §6.3 and §8 carry flags and v0.2's text. §8 also
   waits for three tests: (i) the volume of $\lvert V\rvert\le$ one cell around each $Z_\rho$ on
   two grids; (ii) on any simulated play with $t_e\le\tau$, f occurs exactly when both pairs' own
   first touches on $[0,t_e+T_c]$ are losses, a free check on a simulator's outcome classifier
   [SCRIPT: check 18]; (iii) no state lies
   both in the bandit's inner bound for f and in the certified set of
   $\mathcal G(\{a,b,c,d,e\})$.
10. **Repo.** This file, StateReduction and the roadmap are mirrored here. Still to do in the repo: remove the superseded v0.2 Formulation from
    `Overview/Layer2/`; restate checks 3 and 4 and add checks 7–9 in
    `layer2/check_formulation.py`. The session scripts of §10 live only in the project notes.

11. **New (v0.3.1): a longer Layer 1 field.** Row T4 of §7, and with it the outer bound on f, needs
    $V_{RA_2}$ at horizon $\tau+T_c$ (12 if $\tau=6$), or evidence that its sign set has stopped
    changing by $T_c=6$. Extending the M5 run and comparing sign sets at 6 and 12 settles both.
    It also gives the snapshots that T1, T2 and T5 need whenever $\tau\ne6$.

**Unverified items, and why.**

| | Item | Why it is unverified |
|---|---|---|
| a | Upper value $=$ lower value, 6D and 3D | Determinacy §4 is an argument with no checking session; the referee check found the earlier form of the step outside Fisac et al.'s hypotheses; uniqueness is by the paper's citation; II–V need Lipschitz continuation values |
| b | §4.2's table read from **one stored field** | each row is checked for its own one-sided value (v0.3.1); one field for all rows needs item a; stored signs unreliable near $\partial W_i$; continuation states beyond $R=12$ have no rule |
| c | Signs for `ell.py`'s $\mathcal{l}$ equal signs for $\hat{\mathcal{l}}$ at the value level (clamp lemma) | argument, plus 6000 trajectories |
| d | $\bigcup_\tau$, $\bigcap_\tau$; continuation fields "converged" at $T_c=6$ | hypotheses; a limit in horizon of continuous values need not be continuous |
| e | $Z_\rho$ thin in 6D; the d level collapses, eight sets to five | suspected; nothing measured; thinness argued for Layer 1's faces only |
| f | §7: T5 in the response pattern; the bandit table's exclusion of the team's strategy-pattern sets; T4 with the horizon-$T_c$ field | the first two need equal 6D values (item a); the third needs item d. The rows themselves are checked (v0.3.1). Nothing computed |
| g | Where cooperation starts; the seed criterion; that winning plays pass near the seed set | BanditBounds Theorem 2 and Proposition 5 are arguments, left out of the 2026-11-16 check on purpose; Theorem 3 rests on a cited principle not checked for this equation |
| h | A grid solve of v0.2's §6.2 would look right for the wrong reason | 1D illustration only |
| i | §8 item 1 as an acceptance test: horizon-$\tau$ reading, draw beyond $R=12$ | ColdReview F7.7, argument and sketch |
| j | Whether `sim_m5` sees a non-penetrating graze | code not read by any session |
| k | Attainment on a zero level set; strategy and response guarantees there; "does not die alone" on the mutual-kill surfaces | not attempted, or no example either way |
| l | Open-set and margin conventions for recipes II–V | only the two-function form was worked out |
| m | Compulsory fire loses nothing | ColdReview F2.5, argument only |

What this does not settle: the method (dense 6D is out, ProblemStatement §5.5) and the $2\beta$
question (§8 item 3). The $2\beta$ question fits the same framework as an avoid problem with
constraint $|\Delta|>2\beta$. Its constraint carries no control of any player directly, because
$\dot\Delta=L_1-L_2$: it is relative degree two for all three players.

---

## 10. Checks

**`layer2/check_formulation.py`, 2026-11-10** (numpy, a few seconds; not re-run for v0.3).

| # | Claim | Result |
|---|---|---|
| 1 | Dominance order has 5 linear extensions; 8 distinct proper prefixes | 5 and 8, as tabulated in §5.2. Reproduced by ColdReview script A: the 8 prefixes are all the nonempty proper up-sets |
| 2 | Every extension realized by $u(n)+k[B\ \text{dead}]$; only $L_2$, $L_5$ restrict to the 1v1 ordering, and exactly when $k<u(1)-u(0)$ | all 5 realized over $2\times10^5$ random $(u,k)$; restriction holds for $L_2$, $L_5$ only, and coincides with $k<u(1)-u(0)$ in every draw |
| 3 | Recipe sign equals outcome semantics, **for strictly signed inputs** | 0 mismatches over 9600 sampled states × 8 sets, with negative controls. **Scope corrected in v0.3:** strict signs occur strictly inside $\mathcal E$ and never at a first touch, so no sample is a first entry. At exact first touches see check 8 |
| 4 | ~~$g_\rho=\min\{-e,r_\rho\}>0$ exactly on unfavorable entries~~ | **Withdrawn.** True only strictly inside $\mathcal E$, which is what was sampled. At every first touch $g_\rho=0$ (check 8) |
| 5 | $R_2\to\infty$ limits | the §8 table, derived by the script from the recipe logic. To be read by strict sign (§8 flag) |
| 6 | Isaacs' condition | min–max = max–min = closed form to 0.0 over $2\times10^4$ costates |

**`layer2_check_formulation_v03.py` (project script, not in the repo), run 2026-11-14** (exact rationals, standard library,
under a second). Tests $r_\rho$ and $\psi_\rho$ exactly as §6.1's flag and §6.2 write them.

| # | Claim | Result |
|---|---|---|
| 7 | $r_\rho\ge e$ everywhere; $r_\rho>0$ and $\psi_\rho>0$ on live states | 12,725 cases, 0 violations of either |
| 8 | At exact first touches (entering functions exactly $0$, all 15 patterns, ties included, continuation values at the ends of their allowed intervals, at $0$ and inside): $g_\rho=0$; $\psi_\rho>0$ only at favorable entries; $r_\rho>0$ only at unfavorable entries; every favorable entry has $r_\rho=0$; every entry with $r_\rho\le0$ and $\psi_\rho\le0$ has two or more zeros in its pattern or a survivor continuation value of exactly $0$; at one-zero entries recipes II and III classify alike, and so do IV and V | 9371 entries (6737 favorable, 1986 unfavorable, 648 undetermined by §4.2), 0 violations of any clause, 1433 unclassified |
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
| 17 | Recipe I: $P^{\mathrm I}=\max\{Q^{\mathrm I},0\}$ and the avoid-side truncation; Theorem C (a)–(d) with $(k,\psi_{\mathrm I})$ | 0 mismatches at seven levels on $6\times10^4$ paths; again on 20,000 by an independent script | Proof note App. A, check 2; ProofCheck App. A |

| 18 | Referee script for §7, exact payoff values, two clocks: the bookkeeping with the window $[0,t_e+T_c]$; every team and bandit row with its horizon hypothesis; negative controls | 0 violations in 459,904 plays for the windowed bookkeeping and for every row as §7 now states it. Controls fail as they should: T4 with the horizon-$T_c$ field, 79,245 of 570,074 cases, 39,228 ending in f; the one-clock bookkeeping, 52,956 and 12,087 plays; every non-strict variant | ProofCheck_PairwiseBounds App. A |

Every script above tests single trajectories, sign patterns or symbolic identities. None tests a
strategy, a value or a grid solve.

---

## Appendix A — What each session note establishes, and what it only suggests

"Established" means by the referee check or by a run script on record. "Suggested" means argued or
suspected, with no check; those items appear in v0.3 only with an [UNVERIFIED] tag or as a
hypothesis.

| Note | Had a check? | Establishes | Only suggests |
|---|---|---|---|
| **ColdReview** (11-12) | throwaway script (A–D); several findings re-derived and checked later | F2.2: entering functions are exactly $0$ at $t_e$, and every tie, so all of outcome d, is an exact coincidence. F3.3: $V_{K_1}\equiv V_{RA_1}$ on live states (check 11). F3.4: v0.2's free check returns the tie band, not the sliver. F4.1: the combinatorics. F4.4: two label regions (check 9). F5.2, F6.1, F6.2: recipes over-accept ties; reach value forgives touches; avoid value is the no-entry set (confirmed by the proof note and referee check). §10: pole identity for the dynamics (confirmed by Determinacy) | F1.4 horizon; F2.5 compulsory fire; F2.6 continuation states off the Layer 1 grid; F2.7 single-shot alternative (moot after 11-13); F4.2, F4.5 wording of §5; F4.6 collapse of the d level; F5.3–F5.5; F7.1–F7.8 on §7 and §8; the analytic long-range draw. Its F1.2 repair was wrong as stated: the target functions are discontinuous at the pole (Determinacy §2.2) |
| **Proof_ForcedSwitch** (11-12) | yes: the referee check | Lemma 1; the refutation of v0.2 §6.2's identities; Theorem A (exact forced-switch splice, no monotonicity); Theorem B (what v0.2's values bound); Theorem C (the signed bracket); recipe I truncation | That a 6D grid solve of v0.2's formulas misleads (1D only); attainment on the plateau (open); a forgiven touch in the real 6D geometry (no example); the horizon limits |
| **ProofCheck** (11-13) | it is the check; own script | The verdict "proved under extra hypotheses" and the hypotheses U1–U8; (C1), (C2) for $\psi_{\mathrm{II}}$–$\psi_{\mathrm V}$ by cases, given §4.2's table; the missing step for $\bar Q^{\mathrm I}$; that $V_Q^+=V_Q^-$ does not follow from Fisac et al. under the proof note's H1–H2; that Fisac's Proposition 2 is stated without proof. Corrections R1–R7 to the proof note | Its disc example (fixed-horizon strictness without a pinch) is an argument; "the same argument should give H4" is an expectation |
| **BoundaryConvention** (11-13) | script only | Path by path, in the two-function form, every convention agrees off the zero level (check 13); $V_{K_1}\equiv V_{RA_1}$ with a sharp condition; from the M5 record, the solve's $W_1$ counts a touch of its own target and requires penetration of the obstacle. The wording of §4.1 and §6.2 | Thinness of the zero level sets, in Layer 1's geometry (argued, not computed face by face) and in 6D (not addressed); conventions other than first touch for recipes II–V; whether `sim_m5` sees a graze; the last clause of its check 4 (now enumerated in check 8) |
| **Determinacy** (11-13) | two scripts | The Cartesian dynamics and chart; global Lipschitz constant; 6D pole identity for dynamics and Hamiltonian; target functions fail the identity by formula and hold it by the flip; $\mathcal{l}$ discontinuous at the pole; $\hat{\mathcal{l}}$ keeps every sign and every stored value; clipped payoffs equal on sampled trajectories; Cartesian grid cost | That Fisac et al.'s Theorem 1 then applies and gives equal upper and lower values; the clamp lemma at the value level; Lipschitz continuation values; anything about the outer row $R=12$ |
| **ContinuationDeterminacy** (11-14) | script; Theorem 1 checked on 11-16 | Lemma 1, both roles (check 12); Lemma 3, $V_{K_1}$ payoff $=$ $V_{RA_1}$ payoff; the path counts showing which first-touch outcomes each sublevel set misclassifies; Theorem 1, strict signs as guarantees, each for its own one-sided value | The reading of M5 checks 11 and 13; that forced mutual kills sit on D&S's diagonal; all horizons |
| **BanditBounds** (11-15) | script; §2 checked on 11-16, §3 not | Lemma 1: bandit-death and f are pairwise events on every play (one clock); the case analysis behind the sequential bound; the Hamiltonian identity and the algebra of the seed criterion; two toy games; the toy counterexample; Theorem 1, Corollary 1 and Proposition 2, under the horizon hypotheses now in §7 | Theorem 2 (equal-margin crossing); Proposition 5 (viscosity statements); Theorem 3 (conditional on a cited principle); that the inner bounds are small |
| **ProofCheck_PairwiseBounds** (11-16) | it is the check; own script | Every row of §7 proved under stated hypotheses; §4.2's table as guarantees; the two-clock bookkeeping; that the f condition implies the other two with no value equality; that v0.3's T4 fails with the horizon-$T_c$ field (toy and path counts) | Whether the 6D game has states safe for $T_c$ and not for $\tau+T_c$; T5 in the response pattern; it did not examine value equality or BanditBounds §3 |
