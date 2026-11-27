# Layer 2 — Stage 1 Explainer

**AE 8900 · reference doc · 2026-11-16, revised 2026-11-19 for the horizon-12 field, bandit rows B1–B3
and the v0.4 regression, and 2026-11-27 for the fine grid. Stage 1 is closed.**

This walks through Layer 2 Stage 1 in the order it runs. It covers what Stage 1 computes, then every
check, then what the checks add up to. It is written in the style of the Layer 1 milestone explainers.

**How to read it.**
- **§0** is the whole stage on one page, with the scorecard.
- **§1–12** are the background the checks need. Skip to §13 if you already know it.
- **§13–15** are the checks, in the order `run_stage1.py` runs them. Every check is laid out the same
  way: *question*, *how*, *pass if*, *result*, *what it means*.
- **§16–21** put it together: what Stage 1 shows, the second grid (§16b), what it can't show, what
  comes next, how to read a run, concepts, and the file map.

**Where the numbers come from.** The run of record is `run_stage1.py` of 2026-11-19 on the
$101\times102$ pole field to horizon 12 (`VRAsnap_101x102_T12_pole.npz`) and the cooperative tube
`VCOsnap_ell1_101x102_T12_pole.npz`, with B2's and B3's tubes `VCOsnap_vra1_101x102_T6_pole.npz` and
`VCOsnap_negvra2_101x102_T6_pole.npz` (run 20:22 on the laptop), seed 1117, $10^5$ sampled states, 200 starts per row. The
tolerance sweep in §14 and the 6D horizon comparison in §8 are separate runs of 2026-11-16. The
second grid (§16b) is the run of 2026-11-27 on `VRAsnap_201x204_T12_pole.npz`, team rows only.

**Bars were not pre-registered.** Unlike M5, Stage 1 has no criteria file. Every bar here is either
exact by construction (0 mismatches, 0 failures) or a negative control that must fail. The team-row
bars were fixed before the run of 2026-11-16 but after two smoke runs, B1's before the first run of
2026-11-19 but after one, and B2's and B3's before the evening run but after the $51\times52$ code check. A pre-registered criteria file should come before Stage 2.

**Companion docs:**
- the Stage 1 record `Overview/Layer2/Layer2_Stage1_2026-11-16.md`;
- the roadmap `Overview/Layer2/Layer2_Roadmap_2026-11-13.md` §4;
- the formulation `Overview/Layer2/Layer2_Formulation_2026-11-17.md` (v0.4), §4.1, §4.2, §7 and §8;
- the referee check of the bounds `Layer2_ProofCheck_PairwiseBounds_2026-11-16.md` (project note, not in the repo);
- the bandit-side bounds `Layer2_BanditBounds_2026-11-15.md` (project note, not in the repo);
- the M5 explainer `Overview/Layer1/Layer1_M5_Explainer.md` and the close-out `Overview/Layer1/Layer1_CloseOut_2026-10-15.md`.

---

## 0. Stage 1 on one page

**The question.** Using only 3D results (the Layer 1 field and three cooperative tubes), from which 6D
states can the team already guarantee each of the six carried outcome sets, and from which can the
bandit already deny one?

**What Stage 1 computes.** No 6D solve. A 6D state is two Layer 1 states, $\pi_1(x)$ and $\pi_2(x)$.
Each pairwise row of Formulation §7 is a logical rule on a few lookups of 3D fields, read at the
horizon that row's proof needs. A team row (T1–T6) certifies a state **in** a guarantee set. The
bandit rows B1–B3 certify it **out**. The test team is the simplest one possible: each attacker flies
its own Layer 1 autopilot and ignores its teammate. The test bandit commits to one attacker.

**The headline.**
- **Every row works in simulation.** From certified states, the row's laws never failed, in 23,656
  runs: 18,000 for the team rows against nine bandit laws, and 5,656 for B1–B3 against seven team
  laws. The negative controls fail as they should.
- **T4 ("at least one attacker survives") is proved at $\tau=6$.** It reads the horizon-12 field.
- **B1 certifies OUT on 3.48 % of states, and B2 on 3.20 %**, almost all with short commitments.
  B3 certifies 4 states in $10^5$.
- **The avoid sets are decided up to the tie band; the reach sets are not.** At $\tau=6$, $\{a,c\}$
  and $\{a,b,c\}$ are under 0.6 % unknown, but $\{a\}$ and $\{a,b\}$ are 81.8 %.
- **The tie band is about 6 % of states per cell of tolerance on $101\times102$, and 3.1 % on
  $201\times204$.** It measures grid resolution. At the same absolute tolerance the two grids'
  shares agree to 0.08 points.
- **The fine grid changes no conclusion.** The team rows pass every check there, with 0 failures in
  18,000 more certified runs.
- **Pairwise bounds certify no doctrine-region state, by construction.** That region lies entirely
  in the gap.

**Scorecard.**

| # | stage | the question | pass if | result |
|---|---|---|---|---|
| F1 | field | is $V_{RA_1}(\cdot,T)$ nonincreasing in $T$? | largest increase $\le0$ | **PASS**, exactly 0 |
| F2 | field | does $V_{RA_1}+V_{RA_1}\circ S\ge0$ hold? | $\ge0$ up to a fraction of $\delta$ | **PASS**, min $-0.10\,\delta$ (scheme error); $-0.18\,\delta$ on the fine grid |
| F3 | field | is $V_{RA_1}$ mirror-symmetric? | residual $<0.01\,\delta$ | **PASS** at $T=6$; **FAIL** at $T=12$, $0.012\,\delta$ (harmless, §13); fine grid **FAIL** at both (§16b) |
| F4 | field | does the sign set still move after horizon 6? | report only | 52 of 840,007 safe nodes enter the tie band by 12; no certified sign change |
| U1 | tube | is $V_{co}\le h$, for all three tubes? | largest excess $\le0$ | **PASS**, exactly 0 |
| U2 | tube | is $V_{co}$ nonincreasing in $\tau_1$, for all three? | largest increase $\le0$ | **PASS**, exactly 0 |
| U3 | tube | is $V_{co}\le V_1$ (one minimizer beats a game)? | largest excess $\le$ a fraction of $\delta$ | **PASS**, below by $0.23\,\delta$ everywhere |
| U4 | tube | where is $A_j$ harmless? | report only | 82 % of $\Omega$ at $\tau_1=1$, 50 % at 2, 0 at 6 |
| U5 | tube | do B2's and B3's tubes start at the field Stage 1 reads? | difference 0 | **PASS**, exactly 0 |
| U6 | tube | is B3's tube below B2's and B1's? | excess $\le$ a fraction of $\delta$ | **PASS**, at most $0.13\,\delta$ |
| S1 | sets | invariant under the attacker swap $P$? | 0 mismatches | **PASS**, 0 |
| S2 | sets | invariant under reflection of both pairs? | 0 mismatches | **PASS**, 0 |
| S3 | sets | with pair 2 out of play, do the sets reduce to Layer 1's? | 0 mismatches | **PASS**, 0, OUT included |
| S4 | sets | do the raw certified sets nest? | report only | 0 violations; 43 on the fine grid, from F2 (§16b) |
| S5 | sets | is any state certified both in and out? | 0 | **PASS**, 0 |
| S6 | sets | v0.4 §8 item 1 regression at $\tau=2$, and its guard | 0 mismatches; guard $>\delta$ | **PASS**, 0 mismatches; guard **FAILS** at $R_*=6.14$ and holds at $R_*(\delta)=6.39$ (§14) |
| S7 | sets | does B3 imply B2 and B1, with witnesses in order? | 0 violations | **PASS**, 0 |
| P1–P8 | sims | from certified states, do the row's laws always deliver? | 0 failures | **PASS**, 0 of 23,656; fine grid P1–P5, 0 of 18,000 |
| C1–C6 | sims | would P1–P8 catch a bad law or a bad start? | failures in every control | **PASS**, except the heuristic control of the kill rows, which has no failures (§15) |
| G1 | grid | on $201\times204$, do the team rows pass again, and do the shares match at equal $\delta$? | same bars as above | **PASS**; shares agree to 0.08 points, tie band about half at one cell each (§16b) |

---

# Part A — Background the checks need

## 1. Why Stage 1 exists

**A dense 6D solve at Layer 1 resolution is out of reach.** A $101^6$ grid needs about a terabyte
per array (Roadmap §7). So the plan is to bound the 6D answer from 3D results first, find what the
bounds leave undecided (the gap), and spend 6D compute only there.

**Stage 1 is those bounds.** The team rows find where the team can certainly guarantee each
outcome. The bandit rows find where the bandit can certainly deny it. Stage 1 has the team rows and
all three bandit rows of Formulation §7, B1–B3.

**The test team is Hayoun & Shima's null hypothesis.** Two attackers, each flying its own 1v1 law
and ignoring the other. Whatever that team can guarantee, the real cooperating team can too. Where
the real team can do better is the **cooperation region**, the headline target of Layer 2.

---

## 2. A 6D state is two Layer 1 states

The state is $x=(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$. Each pair state

$$\pi_i(x)=(R_i,\phi_i,\psi_i)$$

is read as a Layer 1 state $(R,\phi_1,\phi_2)$, with attacker $A_i$ as player 1 and the bandit as
player 2.

**The pairs are coupled only through the bandit's nose.** Pair $i$ evolves under $\sigma_i$ and
$\sigma_B$ alone:

$$\dot R_i=-(\cos\phi_i+\cos\psi_i),\qquad \dot\phi_i=L_i+\sigma_i,\qquad \dot\psi_i=L_i+\sigma_B .$$

**That is why a Layer 1 guarantee survives in the 2v1.** A 1v1 guarantee holds against *every*
bandit control. In the 2v1 the bandit's turn is still just some control from pair $i$'s point of
view, so the guarantee still holds, whatever the bandit is doing about $A_j$.

**Two lookups per state.** Every rule below reads 3D fields at $\pi_1(x)$ and at $\pi_2(x)$. No 6D
grid exists anywhere in Stage 1.

---

## 3. The six sets

Outcomes are written by how many attackers survive and whether the bandit does:

| label | outcome | label | outcome |
|---|---|---|---|
| a | clean kill | d | total trade |
| b | trade one attacker for the bandit | e | bandit takes one and survives |
| c | draw | f | bandit takes both |

Layer 2 carries both team orderings $L_2$ (trade accepted) and $L_5$ (survival first). Together they
need six **guarantee sets** $\mathcal G(\mathcal U)$, each the set of states from which the team can
force the outcome into $\mathcal U$:

| $\mathcal U$ | the team guarantees | type |
|---|---|---|
| $\{a\}$ | clean kill | reach |
| $\{a,b\}$ | bandit dead, at least one attacker alive | reach |
| $\{a,c\}$ | no losses | avoid |
| $\{a,b,c\}$ | no losses, or a one-for-one trade | avoid |
| $\{a,b,c,e\}$ | at least one attacker alive | avoid |
| $\{a,b,c,d,e\}$ | the bandit does not take both | avoid |

The sets nest. A guarantee for a smaller set is a guarantee for every larger one, and an exclusion
from a larger set is an exclusion from every smaller one.

---

## 4. The two clocks

The 2v1 game is a **stopped game** (Formulation §4.1).
- **The 2v1 phase** runs on $[0,\tau]$. The first touch $t_e$ of any of the four target sets ends it.
  If nobody touches by $\tau$, the outcome is c.
- **If exactly one attacker is shot,** play hands to the survivor's 1v1 game on
  $[t_e,\,t_e+T_c]$, with $T_c=6$ as delivered.
- **Otherwise** the game is over at $t_e$: a, b, d (the bandit died) or f (a double kill).

So the game can last until $\tau+T_c$, and a guarantee about the *survivor* has to cover that whole
window. This is what makes row T4 need a long field (§8).

---

## 5. The fields

**The pair field.** `VRAsnap_101x102_T12_pole.npz` holds $V_{RA_1}(\cdot,T)$ on M5's $101\times102$
pole grid, every $0.25$ from $T=0$ to $T=12$, ghost rows below $R=0$ included. It is M5's pole solve
rerun on PACE to horizon 12. Its horizon-6 entry equals the laptop run's to $1.2\times10^{-7}$.

**Its mirror is free.** $V_{RA_2}=V_{RA_1}\circ S$, where $S$ swaps $\phi_1$ and $\phi_2$. On the
grid that is an axis transpose.

**What the signs mean** (Formulation §4.2, checked as guarantees):

| sign at a pair state | guarantee, within horizon $T$ |
|---|---|
| $V_{RA_1}<0$ | the attacker kills the bandit and survives |
| $V_{RA_2}>0$ | the attacker is not killed |
| $V_{RA_2}<0$ | the bandit kills the attacker and survives |

**The cooperative tube.** `VCOsnap_ell1_101x102_T12_pole.npz` holds, on the same grid,

$$V_{co}[\mathcal{l}_1](y,\tau_1)=\inf_{\sigma_i,\,\sigma_B}\ \min_{t\in[0,\tau_1]}\ \mathcal{l}_1\big(y(t)\big),$$

with both turn controls picked by one minimizer, as if the bandit were helping the attacker. The
trajectory is never stopped. $V_{co}[\mathcal{l}_1]>0$ says the attacker gets no shot within $\tau_1$,
whatever either side does. It comes from `solve_tube.py`, which is M3's single-target tube with
the bandit's control switched from max to min.

**Lookups** use M5's multilinear rule, periodic in angle. A small $R$ interpolates across $R=0$
through the ghost rows. A state with $R<0$ is never looked up, and nothing is defined beyond
$R=12$. Snapshots are read from disk on first use and kept in a cache of about 1 GB, so the 1.7 GB
fine stack fits in memory.

---

## 6. Flags, and three-valued logic

Each pair gets four **flags**, at whatever horizon a row asks for:

| flag | TRUE on | meaning, within horizon $T$ |
|---|---|---|
| $\text{win}_i(T)$ | $V_{RA_1}(\pi_i(x),T)<-\delta$ | $A_i$ kills the bandit and survives |
| $\text{safe}_i(T)$ | $V_{RA_2}(\pi_i(x),T)>\delta$ | $A_i$ is not killed |
| $\text{kill}_i(T)$ | $V_{RA_2}(\pi_i(x),T)<-\delta$ | the bandit kills $A_i$ and survives |
| $\text{tube}_i(T)$ | $V_{co}[\mathcal{l}_1](\pi_i(x),T)>\delta$ | $A_i$ gets no shot, under any controls |

**Each flag has three values**, by the reporting decision of 2026-11-16:

| value | meaning |
|---|---|
| TRUE | certified: beyond $\delta$ on the right side |
| TIE | within $\delta$ of zero: tie or graze / unknown |
| FALSE | beyond $\delta$ on the wrong side, or no field there |

**Rules combine flags by Kleene logic:** AND is the minimum and OR is the maximum. A rule that comes
out TRUE certifies the state. A rule that comes out TIE is one whose verdict turns on a value within
$\delta$ of zero, which is the tie-or-graze class. FALSE means no certificate.

**No field counts as FALSE,** so a state beyond $R=12$ can never be certified by accident. One
exception is decided exactly, the **far-field rule** of §11.

---

## 7. The team rows

These are Formulation v0.4 §7's rows, each read at the horizon its proof needs ($i\ne j$):

| row | set | certified if | horizon read | why it works |
|---|---|---|---|---|
| T1 | $\{a,b\}$ | $\text{win}_1$ or $\text{win}_2$ | $\min(\tau,T_c)$ | $A_i$ kills and survives whatever the bandit does; $A_j$ may be lost first, and then $A_i$'s kill comes in the continuation |
| T2 | $\{a,c\}$ | $\text{safe}_1$ and $\text{safe}_2$ | $\tau$ | each attacker flies its own survival law; nobody dies in the 2v1 phase |
| T3 | $\{a,b,c\}$ | $\text{win}_i(T_c)$ for some $i$, or T2 | win $T_c$, safe $\tau$ | T1's strategy gives a, b, or no touch at all, and no touch by $\tau$ is c |
| T4 | $\{a,b,c,e\}$, $\{a,b,c,d,e\}$ | $\text{safe}_1$ or $\text{safe}_2$ | $\tau+T_c$ | one attacker flies its survival law and is never killed, whatever happens to the other |
| T5 | $\{a\}$ | $\text{win}_i$ and $\text{safe}_j$ | $\tau$ for both | $A_i$ wins alone while $A_j$ stays alive until then |
| T6 | $\{a\}$ | stacked, $\pi_1=\pi_2$, and win | $\tau$ | glued attackers reproduce the 1v1 win; a null set, never sampled |

**Closing upward.** A certificate for a set is a certificate for every larger set. So after the rows
are read, `close_upward` carries each certificate up the nesting order.

**Patterns, in one line.** T1 and T6 give both strategy and response guarantees. T2–T5 give strategy
guarantees: one team strategy that beats every bandit signal (ProofCheck_PairwiseBounds §3).

---

## 8. Horizons, and why T4 needs 12

**The field only falls with horizon.** $V_{RA_1}(\cdot,T)$ is a min over a longer window as $T$
grows, so it is nonincreasing in $T$ (check F1 confirms it on the grid). That means
$\text{win}(T)$ and $\text{kill}(T)$ grow and $\text{safe}(T)$ shrinks with $T$.

**So each row reads the largest sets its proof allows.**
- A win row needs $T\le$ something. It reads the largest $T$ allowed, which gives the largest win set.
- A safe row needs $T\ge$ something. It reads the smallest $T$ allowed, which gives the largest safe set.
- Reading the wrong horizon over-claims. An earlier field over-states "safe", and a later one
  over-states "win".

**T4 is the row that needs a long field.**
- T4 promises the surviving attacker is never killed.
- After $A_j$ is lost at $t_e\le\tau$, the game runs on to $t_e+T_c$, which can be as late as
  $\tau+T_c$ (§4).
- A horizon-$T$ field only promises survival on $[0,T]$. So T4 needs $T\ge\tau+T_c$: 10 at $\tau=4$,
  12 at $\tau=6$.
- The referee check built a toy where a horizon-6 field calls a state safe and the game still ends
  in f.

**With the horizon-12 field T4 is proved at both $\tau=4$ and $\tau=6$.** Before it existed, T4 at
$\tau=6$ was read from the horizon-10 field and labeled provisional. The two readings agree to 0.01
points of share. In a separate run on $10^6$ states, T4 at $\tau=6$ read at horizons 6, 7, 8, 9 and
10 lost 0, 2, 3, 3 and 3 states. The horizon mattered for the proof, not for the numbers.

---

## 9. The bandit side: rows B1–B3

**Stage 1's labels are IN, OUT, TIE or UNKNOWN.** OUT comes from bandit rows. Each says the bandit
has a strategy that denies a team set. Each is built the same way (Formulation §7):

1. The bandit commits to one attacker, $A_i$, and flies its 1v1 kill law on pair $i$.
2. Its one nose is then dictated by pair $i$. From pair $j$'s point of view the bandit's turn is
   some signal nobody chose with $A_j$ in mind.
3. To be safe, the bandit needs $A_j$ to be harmless in the meantime, under *every* bandit turn and
   every $A_j$ turn. That is the cooperative tube.

**B1, "the bandit forces an attacker loss":**

$$\text{for some } i\ne j \text{ and some } \tau_1\in(0,\tau]:\qquad \text{kill}_i(\tau_1)\ \text{and}\ \text{tube}_j(\tau_1).$$

The union over $\tau_1$ is read on the stored snapshots. Longer $\tau_1$ helps $\text{kill}_i$ and
hurts $\text{tube}_j$, so the union matters.

**What it excludes.** A forced loss means the outcome is b, d, e or f. That excludes $\mathcal G(\{a,c\})$
and, since $\{a\}\subset\{a,c\}$, $\mathcal G(\{a\})$. `close_downward` carries the exclusion to the
smaller set.
- **For $\{a\}$ the exclusion is exact.** $\{a\}$ is read in the response pattern, and a bandit
  strategy excludes the response-pattern set.
- **For $\{a,c\}$ it needs equal upper and lower 6D values.** $\{a,c\}$ is read in the strategy
  pattern, and a bandit strategy does not by logic exclude a team strategy (Formulation §7, §1;
  unverified).

**Why a tube and not a lookup.** Checking $\pi_j(x)\in W_2$ at the start isn't enough. $W_2$ is a
guarantee for a bandit flying pair $j$'s strategy, and this bandit is busy flying pair $i$'s.
BanditBounds' turret toy shows the failure.

**The tube is the opposite of "two noses".** The team rows are closer to a two-nosed bandit: each
attacker's guarantee would hold even if the bandit could answer each pair separately. The tube
charges the bandit for having only one. The gap lies between the two.

**No state is both IN and OUT, by construction.** T2 needs $\text{safe}(\tau)$ on both pairs, and T5
needs $\text{win}(\tau)$ on one, which implies $\text{safe}(\tau)$ there, and $\text{safe}(\tau)$ on
the other. B1 needs $\text{kill}_i(\tau_1)$ on one pair for some $\tau_1\le\tau$. Since the field
only falls, $\text{kill}_i(\tau_1)$ implies $\text{kill}_i(\tau)$, which is not $\text{safe}_i(\tau)$.
The label code CONFLICT exists only to catch a code error (check S5).

**B2 and B3 change only the tube.** Same commitment, $\tau_1\le\min\{\tau,T_c\}$, and a tube that
says what happens after the loss, in the survivor's continuation:

| row | tube on pair $j$ | bandit forces | excludes | TRUE at $\tau=6$ |
|---|---|---|---|---|
| B1 | $V_{co}[\mathcal{l}_1]>\delta$: $A_j$ gets no shot | a loss: b, d, e or f | $\{a,c\}$ | 3.48 % |
| B2 | $V_{co}[V_{RA_1}(\cdot,T_c)]>\delta$: the bandit can then keep $A_j$ from killing it | e or f | $\{a,b,c\}$ | 3.20 % |
| B3 | $V_{co}[-V_{RA_2}(\cdot,T_c)]>\delta$: the bandit can then kill $A_j$ alone | f | all six | 4 states in $10^5$ |

- **B2 is almost all of B1.** Every B2 state is a B1 state, and they are 92 % of them: where the
  bandit can force a loss, it can nearly always also survive the survivor. That settles
  $\{a,b,c\}$, from 4.67 % unknown with B1 alone to 0.56 %.
- **B3 is almost empty.** It needs both attackers in the bandit's kill zone at once. Its tube holds
  on under 1 % of $\Omega$, only for $\tau_1\le0.5$.
- **Patterns.** B2 reads $V_{RA_2}$ on pair $i$ and $V_{RA_1}$ on the tube from opposite sides, so
  one stored field needs equal values for every set it excludes. B3's bound needs none, so its
  exclusion of the reach sets is exact; the avoid sets still need equal 6D values.
- **The no-conflict argument holds for all three,** since each needs $\text{kill}_i(\tau_1)$.

**The doctrine region needs no tube to rule out.** It is $\big(\mathcal G(\{a,b\})\cap\mathcal G(\{a,c\})\big)\setminus\mathcal G(\{a\})$,
where the team ordering changes what the team does. Pairwise bounds can never certify a state in it.
A T1 certificate gives $\text{win}_i$, a T2 certificate gives $\text{safe}_1$ and $\text{safe}_2$,
and together they make T5 fire, so the state is certified in $\{a\}$. The doctrine region lies
entirely in the gap.

---

## 10. Why the reach sets stay undecided

$\{a\}$ and $\{a,b\}$ are both about 82 % unknown, and that is structural.
- **IN needs one attacker already winning.** Every team row for a reach set needs some
  $\text{win}_i$. Two independent draws from $\Omega$ give that about 7 % of the time.
- **OUT needs the bandit to deny the kill.** Where neither attacker wins alone, denying it means the
  bandit keeps clear of both attackers for the whole $[0,\tau]$. With one nose it can only fly one
  pair's avoid law. A pairwise denial would need the other attacker harmless for all of $\tau$, and
  $\text{tube}(6)$ is FALSE everywhere on the grid.
- **The bandit rows help only where the bandit kills first.** B1's OUT for $\{a\}$ is 3.48 %, and
  B2's for $\{a,b\}$ 3.20 %.

So whether two attackers can make a kill that neither can make alone is exactly the question
pairwise bounds cannot answer. It is the cooperation question, and Stage 4's 6D solve is where it
gets answered.

---

## 11. Terms the checks use

- **$\delta$, one cell.** The value change across one grid cell, 0.1194 on $101\times102^2$. It is
  M5's tolerance, and every flag uses it unless swept.
- **$\Omega$.** Layer 1's live states: $R\ge0.45$, $\mathcal{l}_1>0$, $\mathcal{l}_2>0$. 890,126 nodes
  on the coarse pole grid.
- **A 6D sample.** Two independent uniform states of $\Omega$ in the chart $(R,\phi_1,\phi_2)$, so
  shares match Layer 1's node counts. Every such pair is a valid 2v1 geometry.
- **Far-field rule.** Both target sets lie in $R\le\bar R_0=3+\pi$, and $|\dot R|\le2$ under any
  controls. With the `sdist` weights each $\mathcal{l}$ is at least $(R-\bar R_0)/\sqrt5$ outside that
  radius. So from $R>\bar R_0+2T+\sqrt5\,\delta$ no touch is possible on $[0,T]$: $\text{safe}(T)$ and
  $\text{tube}(T)$ are TRUE, and $\text{win}(T)$ and $\text{kill}(T)$ FALSE, path by path. Pairs
  between $R=12$ and that radius are unknown.
- **Raw and closed sets.** *Raw* is a set from its own rows only. *Closed* is after carrying team
  certificates up and bandit exclusions down the nesting order. Labels are closed; check S4 looks at
  raw.
- **Labels.** IN if a team row certifies; OUT if a bandit row does; TIE if neither does and a deciding value on
  either side is within $\delta$; UNKNOWN otherwise.
- **Outcome of a simulated run.** A letter a–f read from Formulation §4.1's table at the first
  touch, with a single loss handed to the survivor's continuation. Two touches within $10^{-6}$ are
  one pattern.
- **$R_*(\delta)$.** The outer radius of $\{\min(V_{RA_1},V_{RA_2})\le\delta\}$ in the horizon-$T_c$
  field (Formulation v0.4 §8 item 1). Beyond it a pair is certified safe for both sides.

---

## 12. How a run is organized

`run_stage1.py` runs five stages and writes one log and one json:

| order | stage | uses | gives |
|---|---|---|---|
| 1 | field checks | the 3D field | F1–F4 |
| 1b | tube checks | the three tubes, and M5's single-target $V_1$ | U1–U6 |
| 2 | shares | $10^5$ 6D states, $\tau=4$ and $\tau=6$ | IN / OUT / TIE / UNKNOWN per set |
| 3 | set checks | the same states, plus far-field and regression samples | S1–S7 |
| 4 | spot simulations | 200 certified starts per row | P1–P8, C1–C6 |

$T_c=6$ throughout. Each bandit row's tube is loaded automatically when one exists for the grid, and
the log names any row left out; with no tube the run has no OUT labels and says so (the fine grid). `--t4-provisional` reads T4 at the
stack's last horizon when $\tau+T_c$ is beyond it, and marks every result that uses it.

---

# Part B — The checks, in the order they run

## 13. Stage 1: field and tube checks (F1–F4, U1–U6)

These look only at the 3D fields, on their real rows ($R>0$), at every stored horizon.

### F1 — monotone in horizon

- **Question.** Is $V_{RA_1}(\cdot,T)$ nonincreasing in $T$?
- **Why it matters.** §8's horizon rules rest on it: "win grows, safe shrinks", and B1's no-conflict
  argument (§9).
- **Pass if.** The largest increase between consecutive snapshots is $\le0$.
- **Result. PASS, exactly 0.** The solver's update is a min with the previous value, so this holds
  to the bit.

### F2 — the pair identity

- **Question.** Does $V_{RA_1}+V_{RA_1}\circ S\ge0$ hold on the grid?
- **Why it matters.** It is the pathwise fact $Q_1+Q_2\ge0$ (ProofCheck_PairwiseBounds §4.4): one
  player can't both win alone and be killed alone. It makes $\text{win}(T)$ imply $\text{safe}(T)$,
  which is why T5 nests inside T2.
- **Pass if.** $\ge0$, up to a fraction of a cell.
- **Result. PASS.** The minimum is $-1.19\times10^{-2}=-0.10\,\delta$, at $T=7.25$.
- **What it means.** Scheme error, the same size as M5 check 5's margins. A certified win has
  $V_{RA_1}<-\delta$, so $V_{RA_2}>0.9\,\delta$ there. In the sample, no state is in $\{a\}$ and
  outside $\{a,c\}$.

### F3 — mirror symmetry

- **Question.** Is $V_{RA_1}$ unchanged when the engagement is mirrored, $(\phi_1,\phi_2)\to(-\phi_1,-\phi_2)$?
- **Pass if.** $\max|V_{RA_1}-V_{RA_1}\circ Rf|<0.01\,\delta$, M5 check 4's bar.
- **Result. PASS at $T=6$** ($6.0\times10^{-8}$). **FAIL at $T=12$** ($1.44\times10^{-3}=0.012\,\delta$).
- **What it means.** The asymmetry grows with horizon past 6, as M5 check 4 saw on the fine grid. It
  is harmless here: check S2 finds 0 label changes under reflection. Where it sits on the coarse grid
  was not mapped.

### F4 — sign motion from horizon 6 (report only)

- **Question.** How much does the sign of $V_{RA_1}$ still move after horizon 6?
- **How.** On $\Omega$, sign classes (TRUE / TIE / FALSE, as for $\text{safe}$) at horizon 6 against
  8, 10 and 12.
- **Result.**

| to | safe nodes entering the tie band | tie nodes becoming negative | certified sign changes |
|---|---|---|---|
| 8 | 18 | 10 | 0 |
| 10 | 30 | 24 | 0 |
| 12 | 52 | 48 | 0 |

- **What it means.** At one cell of tolerance no node changes certified sign, and only 52 of the
  840,007 safe nodes are lost by horizon 12. The motion is small but still growing, which is why the
  proof of T4 needed the horizon-12 field.

### U1 — the tube sits below its target

- **Question.** Is $V_{co}[h]\le h$ at every node and horizon, for all three tubes?
- **Why it matters.** It is a min over a window that includes $t=0$, where it equals $h$.
- **Pass if.** The largest excess is $\le0$. **Result. PASS, exactly 0,** for each tube.

### U2 — the tube only falls

- **Question.** Is $V_{co}$ nonincreasing in $\tau_1$, for all three tubes?
- **Pass if.** The largest increase is $\le0$. **Result. PASS, exactly 0.** The ghost rows are
  mirrored exactly, too.

### U3 — one minimizer beats a game

- **Question.** Is $V_{co}[\mathcal{l}_1](\cdot,6)\le V_1(\cdot,6)$, M5's single-target value?
- **Why it matters.** $V_1$ lets the bandit fight the attacker's reach; $V_{co}$ lets it help. So
  $V_{co}$ can only be lower. A tube above $V_1$ would mean the solver's sign switch went wrong.
- **Pass if.** The largest excess is at most a fraction of $\delta$.
- **Result. PASS.** The largest difference is $-2.77\times10^{-2}=-0.23\,\delta$: the tube is below
  $V_1$ at every real node. The $26\times26$ test grid had shown a small excess, $6.7\times10^{-3}$,
  from its coarse scheme; at $101\times102$ there is none.

### U4 — where $A_j$ is harmless (report only)

- **Question.** On what share of $\Omega$ is $\text{tube}(\tau_1)$ TRUE?
- **Result.**

| $\tau_1$ | 0.25 | 0.5 | 1 | 2 | 3 | 4 | 6 |
|---|---|---|---|---|---|---|---|
| tube TRUE | 95.6 % | 91.8 % | 81.8 % | 49.5 % | 17.4 % | 4.5 % | 0 |

- **What it means.** With both turns working for it, an attacker reaches a firing solution from
  anywhere on the grid within 6 time units. So B1 can only certify short commitments, and §14 shows
  it does: the median witness is $\tau_1=0.75$.
- **B2's and B3's tubes.**

| $\tau_1$ | 0.25 | 0.5 | 1 | 2 | 3 | 4 | 6 |
|---|---|---|---|---|---|---|---|
| B2 tube TRUE | 90.3 % | 85.5 % | 73.6 % | 42.9 % | 17.4 % | 4.5 % | 0 |
| B3 tube TRUE | 0.87 % | 0.11 % | 0 | 0 | 0 | 0 | 0 |

  B2's is a little smaller than B1's at short $\tau_1$ and the same from $\tau_1=3$. B3's needs $A_j$
  deep in the bandit's win set for the whole commitment, which almost never holds.

### U5 — B2's and B3's tubes start where they should

- **Question.** Is $V_{co}(\cdot,0)$ equal to $V_{RA_1}(\cdot,6)$ (B2) or $-V_{RA_2}(\cdot,6)$ (B3), read
  from the field Stage 1 uses?
- **Why it matters.** It catches a tube built from the wrong snapshot, run or mirror.
- **Pass if.** Difference 0. **Result. PASS, exactly 0,** for both.

### U6 — the tubes are in order

- **Question.** Is B3's tube below B2's and below B1's at every common horizon?
- **Why it matters.** Pointwise $-V_{RA_2}\le V_{RA_1}$ (F2) and $-V_{RA_2}\le\mathcal{l}_1$ (h6), and
  $V_{co}$ keeps the order of its targets. It is what makes B3 imply B2 and B1 (S7).
- **Pass if.** Largest excess at most a fraction of $\delta$.
- **Result. PASS.** $0.099\,\delta$ against B2's tube and $0.126\,\delta$ against B1's: scheme error,
  the size of F2's.

---

## 14. Stages 2 and 3: shares and set checks (S1–S7)

### The shares

$10^5$ 6D states, $T_c=6$, $\delta$ = one cell:

| set | $\tau=4$ in | out | tie | unknown | $\tau=6$ in | out | tie | unknown |
|---|---|---|---|---|---|---|---|---|
| $\{a\}$ | 4.54 % | 3.48 % | 10.14 % | 81.84 % | 4.61 % | 3.48 % | 10.12 % | 81.79 % |
| $\{a,b\}$ | 4.79 % | 3.20 % | 10.11 % | 81.90 % | 4.87 % | 3.20 % | 10.09 % | 81.84 % |
| $\{a,c\}$ | 89.27 % | 3.48 % | 6.72 % | 0.54 % | 89.19 % | 3.48 % | 6.76 % | 0.57 % |
| $\{a,b,c\}$ | 89.52 % | 3.20 % | 6.74 % | 0.53 % | 89.45 % | 3.20 % | 6.78 % | 0.56 % |
| $\{a,b,c,e\}$ | 99.71 % | 0.00 % | 0.26 % | 0.03 % | 99.70 % | 0.00 % | 0.26 % | 0.03 % |
| $\{a,b,c,d,e\}$ | 99.71 % | 0.00 % | 0.26 % | 0.03 % | 99.70 % | 0.00 % | 0.26 % | 0.03 % |

"0.00 %" is B3's 4 states in $10^5$.

**Reading it.**
- **The avoid sets are decided up to the tie band.** $\{a,c\}$ has 0.57 % unknown. Every one of those
  states has some $\text{kill}_i$ at a $\tau_1\le\tau$, but $A_j$ can threaten within that time.
  $\{a,b,c\}$ had 4.67 % unknown with B1 alone, 73.5 % of it states where a loss is forced but could
  still be a trade. B2 settles them: 0.56 % is left.
- **The bandit rows' own tie bands add to each set's tie class:** $\{a,b\}$'s rose from 5.9 % to
  10.1 % with B2.
- **The reach sets are not decided.** §10 says why.
- **T4 adds almost everything.** $\{a,b,c,e\}$ jumps from 89.5 % (what nesting gives) to 99.7 %,
  because one safe attacker is enough.
- **The bandit rows barely depend on $\tau$:** B1 is 3.479 % at $\tau=4$ and 3.481 % at $\tau=6$, and
  B2 3.20 % at both. Their commitments are short (U4).
- **"Unknown" is an upper bound on the gap.** It also holds states that are lost or won only through
  bounds nobody has written.

**The tolerance sweep,** team side only ($\tau=4$, run of 2026-11-16 on the horizon-10 field, which
gives the same team-row values):

| $\delta$ (cells) | $\{a\}$ in / tie | $\{a,b\}$ in / tie | $\{a,c\}$ in / tie | $\{a,b,c,e\}$ in / tie |
|---|---|---|---|---|
| 0 | 6.65 % / 0 | 6.89 % / 0 | 93.13 % / 0 | 99.88 % / 0 |
| 0.25 | 6.01 % / 1.55 % | 6.25 % / 1.55 % | 92.20 % / 1.50 % | 99.84 % / 0.06 % |
| 0.5 | 5.47 % / 3.05 % | 5.73 % / 3.05 % | 91.28 % / 2.95 % | 99.81 % / 0.11 % |
| 1 | 4.54 % / 5.90 % | 4.79 % / 5.93 % | 89.27 % / 5.84 % | 99.71 % / 0.23 % |
| 2 | 3.15 % / 11.47 % | 3.43 % / 11.47 % | 85.10 % / 11.49 % | 99.39 % / 0.58 % |

**The tie band is linear in $\delta$,** at about 5.9 % per cell. A thin set of real ties would stop
growing once $\delta$ passed it; this doesn't. So the band is grid resolution. With B1's own band
counted, $\{a\}$'s tie class is 10 % at one cell. The fine grid halves the cell, and the band halves
with it: 3.1 % for $\{a\}$ at one fine cell (§16b).

### S1 — attacker swap

- **Question.** Are the labels unchanged when $A_1$ and $A_2$ trade places?
- **Pass if.** 0 mismatches. **Result. PASS, 0,** at both $\tau$, OUT included.
- **What it means.** Every rule is symmetric in the two pairs, and the code reads them the same way.
  This is a code check.

### S2 — reflection of both pairs

- **Question.** Are the labels unchanged when the whole engagement is mirrored, $(\phi_i,\psi_i)\to(-\phi_i,-\psi_i)$ for both pairs?
- **Pass if.** 0 mismatches. **Result. PASS, 0,** at both $\tau$.
- **What it means.** F3's small field asymmetry never moves a flag across $\pm\delta$.

### S3 — the far-$R_2$ limit

- **Question.** With pair 2 too far away to touch anything, does each 6D set reduce to its Layer 1
  counterpart at $\pi_1(x)$?
- **How.** 50,000 states with pair 2 beyond the far-field radius for every horizon a row reads. The
  expected labels come from Layer 1 alone:
  - $\{a\}$ and $\{a,b\}$ are IN where $\text{win}_1$;
  - $\{a,c\}$ and $\{a,b,c\}$ are IN where $\text{safe}_1$;
  - the T4 sets are IN everywhere;
  - $\{a\}$ and $\{a,c\}$ are OUT where $\text{kill}_1(\tau)$. Pair 2's tube is TRUE there, and
    $\text{kill}$ grows with $\tau_1$.
- **Pass if.** 0 mismatches. **Result. PASS, 0,** at $\tau=4$ and $6$. In this limit $\{a,c\}$ has no
  unknown states at all.
- **What it means.** The rules collapse correctly when the second attacker is out of play, and the
  far-field rule is wired the right way round on both sides.

### S4 — nesting of the raw sets (report only)

- **Question.** Before closing, does each row's set sit inside the larger sets' rows?
- **Result.** 0 violations at $\tau=4$ and $6$. Two kinds appear in other configurations, both
  expected:
  - with no T4 row, $\{a,b,c\}\not\subset\{a,b,c,e\}$, trivially;
  - at $\tau=8>T_c$, 5 states with $\{a\}\not\subset\{a,b\}$, because T5 reads $\text{win}(\tau)$ and
    T1 only $\text{win}(T_c)$.
- **What it means.** Both are bounds being weak, not wrong. The true sets nest, so closing is sound.

### S5 — no state is both IN and OUT

- **Question.** Does any state get a team certificate and a bandit exclusion for the same set?
- **Pass if.** 0. **Result. PASS, 0,** at both $\tau$, with all three bandit rows.
- **What it means.** The argument of §9 holds in the code.

### S6 — the v0.4 §8 item 1 regression, and its guard

- **Question.** With pair 2 inside the grid but far enough that it can't matter by $\tau=2$, do the
  6D sets equal Formulation v0.4's certified limits at $\pi_1$? And does v0.4's guard hold:
  $\min(V_{RA_1},V_{RA_2})>\delta$ in the horizon-$T_c$ field on all of $R\ge R_*$?
- **How.** 50,000 states with $\pi_2$ in $\Omega$ at $R_2>2\tau+R_*$, $\tau=2$. The limits are
  $\{a\}$, $\{a,b\}$: $\text{win}_1(2)$; $\{a,c\}$, $\{a,b,c\}$: $\text{safe}_1(2)$; the T4 sets:
  everything. Run at the decided $R_*=6.14$ (threshold 10.14) and at $R_*(\delta)$.
- **Pass if.** 0 mismatches, and the guard above $\delta$.
- **Result. Regression PASS** at both thresholds: 0 mismatches in every set. **Guard FAILS at
  $R_*=6.14$:** the minimum is $0.0034<\delta$, at $R=6.149$, $\phi_1=-42°$, $\phi_2=0$. **It holds
  above $R_*(\delta)=6.388$:** $0.164>\delta$.
- **What it means.**
  - At $R=6.15$ the attacker is just outside its own max-range edge, so $\mathcal{l}_1$, and with it
    $V_{RA_1}$, is positive but tiny. The tolerance band reaches out to $R_*(\delta)$, and the
    decided value 6.14 is its $\delta=0$ radius.
  - For a 6D solve, whose continuation post-states the guard protects, the slab at $\tau=2$ should
    be $R_2>4+R_*(\delta)$: 10.39 at one coarse cell, 10.25 at one fine cell (§16b). Both are still
    inside $R\le12$. The Stage 4 decisions doc already prescribes that fallback.
  - Stage 1's own regression passes either way, because it reads pair 2's flags directly instead of
    relying on post-states.

### S7 — the bandit rows nest

- **Question.** Does every B3 state also pass B2 and B1, with a B2 and B1 witness no later than B3's?
- **Why it matters.** The f condition implies the other two for the same $i$ and $\tau_1$ (Formulation
  §7), with no value equality. On the grid it rests on U6.
- **Pass if.** 0 violations. **Result. PASS, 0,** at both $\tau$. Also reported, though not
  required: no B2 state lies outside B1.

---

## 15. Stage 4: spot simulations (P1–P8, C1–C6)

### How the simulations work (read once)

- **Dynamics.** Each pair is advanced by M5's pole stepper under its own $\sigma_i$ and the shared
  $\sigma_B$, $\Delta t=2\times10^{-3}$. A pass through $R=0$ is followed exactly as in Layer 1.
- **Touches.** All four target functions are watched. A touch is located inside its step by
  bisection, as in `sim_m5`, and touches within $10^{-6}$ form one pattern.
- **Scoring.** Formulation §4.1's table, with the two clocks. A single loss hands the survivor to its
  continuation, which ends at $t_e+T_c$.
- **Attacker laws** read the snapshot nearest the remaining horizon, as in M5:
  - **kill:** $A_i$ minimizes $V_{RA_1}$ on its pair;
  - **survive:** $A_i$ maximizes $V_{RA_2}$ on its pair;
  - **pursuit:** $-\operatorname{sign}\phi_i$;
  - **straight:** $\sigma_i=0$;
  - **random:** $\pm1$, redrawn every 0.25.
- **The nine bandit laws** for the team rows:

| law | rule |
|---|---|
| avoid $A_1$, avoid $A_2$ | fly the 1v1 law that keeps that attacker from killing |
| kill $A_1$, kill $A_2$ | fly the 1v1 kill law on that attacker |
| avoid the greater threat | avoid whichever pair has the smaller $V_{RA_1}$, re-chosen every step |
| kill the weaker | kill whichever pair has the smaller $V_{RA_2}$, re-chosen every step |
| pursue nearest | pursuit heuristic on the nearer live attacker |
| random | $\pm1$, redrawn every 0.25 |
| zero | fly straight |

  A law aimed at a dead attacker switches to the survivor.
- **The seven team laws** for the bandit rows, written relative to the committed attacker $A_i$: both kill; both
  survive; $A_i$ survives and $A_j$ kills; $A_i$ kills and $A_j$ survives; both pursue; both
  straight; both random.
- **Runs that pass $R=12$** are simulated on. The dynamics hold there, and the laws read the grid's
  edge row. Those runs test that clamped law, not the certificate's strategy, so they are counted
  separately.

### P1–P8 — from certified states, the row's laws always deliver

- **Question.** Does each row's guarantee hold in simulation, against every kind of opponent?
- **How.** Up to 200 states certified by the row (TRUE, not TIE). For P1–P5 the attackers fly what
  the row's proof uses, against all nine bandit laws. For P6–P8 the bandit commits to its witness
  attacker at its witness $\tau_1$, against all seven team laws. In P7 and P8 it switches after the
  first loss to the avoid law (B2) or the kill law (B3) on the survivor, with the continuation's
  remaining horizon, and the team's laws read horizon $\tau+T_c$ so the survivor keeps fighting.

| check | row | laws | set |
|---|---|---|---|
| P1 | T1 | $A_i$ and $A_j$ kill, at $\min(\tau,T_c)$ | $\{a,b\}$ |
| P2 | T2 | both survive, at $\tau$ | $\{a,c\}$ |
| P3 | T3 kill part | $A_i$ kills at $T_c$; $A_j$ pursues | $\{a,b,c\}$ |
| P4 | T4 | $A_i$ survives at $\tau+T_c$; $A_j$ pursues | $\{a,b,c,e\}$ |
| P5 | T5 | $A_i$ kills at $\tau$; $A_j$ survives at $\tau$ | $\{a\}$ |
| P6 | B1 | the bandit kills $A_i$, at $\tau_1$ | a loss: b, d, e or f |
| P7 | B2 | kills $A_i$ at $\tau_1$, then evades the survivor | e or f |
| P8 | B3 | kills $A_i$ at $\tau_1$, then kills the survivor | f |

  $A_j$'s law in P1, P3 and P4 is arbitrary, since the row says nothing about it, and a weak one
  tests more. P3 uses only starts T2 doesn't certify, and P4 only starts T3 doesn't.
- **Pass if.** 0 outcomes outside the row's set.
- **Result. PASS: 0 failures in 23,656 runs.**

| check | $\tau=4$ | $\tau=6$ | runs past $R=12$ |
|---|---|---|---|
| P1 | 0 / 1800 | 0 / 1800 | 62, 45 |
| P2 | 0 / 1800 | 0 / 1800 | 1097, 1430 |
| P3 | 0 / 1800 | 0 / 1800 | 0, 0 |
| P4 | 0 / 1800 | 0 / 1800 | 706, 850 |
| P5 | 0 / 1800 | 0 / 1800 | 77, 62 |
| P6 | 0 / 1400 | 0 / 1400 | 497, 537 |
| P7 | 0 / 1400 | 0 / 1400 | 860, 927 |
| P8 | 0 / 28 | 0 / 28 | 0, 0 |

- **What the outcomes look like.**
  - P5 ends in a clean kill on every run.
  - P2 ends mostly in a draw, with about 5 % clean kills.
  - P4 ends in a, c or e, often e. One attacker is lost, as the row allows, and the survivor lives.
  - P6 ends mostly in e: the bandit takes $A_i$, and the survivor's game is a draw. It ends in b when
    $A_j$ later kills the bandit, and mostly in f when the team pursues. Every loss comes by $\tau_1$.
  - P7 ends in e, with f on 1–2 % of runs. P8 has only 4 certified starts in the sample, so 28
    runs per $\tau$.
  - No certified run ended in a simultaneous pattern.
- **Many P2, P4, P6 and P7 runs pass $R=12$,** because survival and commitment laws run away. None of
  them failed.

### C1–C6 — would P1–P8 catch a failure?

A check that can't fail proves nothing, so each row has negative controls.

| control | what changes | $\tau=4$ | $\tau=6$ | outcomes |
|---|---|---|---|---|
| C1, avoid rows | P2 with both attackers on the pursuit heuristic | 642 / 1800 | 689 / 1800 | b, d, e, f |
| C1, avoid rows | P4 with $A_i$ on the heuristic | 383 / 1800 | 439 / 1800 | f |
| C2, outside starts | P1's laws from starts with both $\text{win}$ FALSE | 1249 / 1800 | 1169 / 1800 | c, e, f |
| C2, outside starts | P3's laws, same | 836 / 1800 | 824 / 1800 | e, f |
| C2, outside starts | P5's laws, $\text{win}$ FALSE on both, $\text{safe}_2$ TRUE | 1474 / 1800 | 1434 / 1800 | c, e |
| C3, kill rows | P1, P3, P5 with $A_i$ on the heuristic | 0 / 1800 | 0 / 1800 | — |
| C4, wrong attacker | P6's starts, the bandit commits to $A_j$ | 664 / 1400 | 645 / 1400 | a, c |
| C4, wrong attacker | P7's starts, same | 570 / 1400 | 620 / 1400 | a, b, c |
| C4, wrong attacker | P8's starts, same | 1 / 28 | 1 / 28 | e |
| C5, no tube | some $\text{kill}_i(\tau_1)$ holds but no $\tau_1$ has $A_j$'s B1 tube; the bandit commits to $A_i$ | 221 / 1400 | 236 / 1400 | a |
| C5, no tube | the same with B2's tube | 324 / 1400 | 363 / 1400 | a, b |
| C5, no tube | the same with B3's tube | 1143 / 1400 | 1158 / 1400 | a, b, e |
| C6, wrong continuation | P7's starts, the kill law after the loss instead of avoid | 103 / 1400 | 131 / 1400 | b |

- **C1, C2, C4, C5 and C6 pass.**
  - The bandit suite kills attackers that stop flying their survival law (C1).
  - It denies kills from states the field says can't be won (C2).
  - A bandit that commits to the wrong attacker loses its guarantee (C4).
- **C5 is the control that matters for B1.** Every failure is a clean kill by $A_j$, which is exactly
  what the tube condition rules out. Without the tube the row would be wrong on about 1 run in 5.
- **C6 is the control that matters for B2.** Every failure is b: a bandit that chases the survivor
  instead of evading it gets killed. B2's tube certifies the evasion, not the chase.
- **B3's controls say little.** Its 4 starts give 28 runs, and committing to the wrong attacker
  failed only once. Its no-tube control fails on 82 % of runs.
- **C3 has no failures, and that is not a defect of P1–P5.** It is M5's check 12 again. The pursuit
  heuristic wins from $V_{RA_1}<-\delta$ as well as the value law does; M5's pole run had it beaten
  from 0 of 2377 starts. A wrong *kill law* inside the win set is hard to catch because good pursuit
  is right there. C2 covers the other direction.
- **One thing C2 shows in passing.** From starts where neither pair alone can win, the fixed laws
  still got a clean kill on up to 66 % of runs against some bandit laws (a bandit flying straight,
  in P3's control; 46 % against pursue nearest in P5's). Those bandits aren't optimal, so this is not evidence of cooperation. It is a reminder
  that "unknown" contains wins against weak bandits.

---

# Part C — Putting it together

## 16. What Stage 1 establishes

**Established.**
- **Every computed row works in simulation** (P1–P8), with controls that fail as they should (C1, C2,
  C4–C6).
- **The rules are consistent:** symmetric (S1, S2), correct in the far limit (S3) and in v0.4's
  regression (S6), nested once closed (S4), and never both IN and OUT (S5).
- **The fields support the horizon logic** (F1, U2), the pair identity holds to scheme error (F2),
  the tubes sit below their targets, start where they should and keep their order (U1, U5, U6), and
  B1's sits below the game value (U3).
- **T4 is proved at $\tau=4$ and $\tau=6$,** and every other row at both.
- **The sign of the field has nearly stopped moving after horizon 6** (F4).
- **The avoid sets are decided pairwise up to the tie band:** $\{a,c\}$ and $\{a,b,c\}$ to 0.6 %, the
  T4 sets to 0.03 %.
- **The bandit rows nest** (S7), and B3 is essentially empty: a pairwise bandit takes both attackers
  only from states where both are already in its kill zone.
- **The reach sets are not, and can't be** (§10).
- **The doctrine region is invisible to pairwise bounds** (§9).

**Not established.**
- **OUT for the avoid sets in the strategy pattern.** It needs equal upper and lower 6D values (§9).
  B2's OUT needs them for every set.
- **The bandit rows on the fine grid.** The team side is repeated at $201\times204$ (§16b). The
  bandit side would need fine tubes, which are not planned.
- **Where F2's error sits.** About 0.011 on both grids, so it doesn't shrink with the cell (§16b).
- **States with either range in $(12,\ \bar R_0+2T+\sqrt5\,\delta)$.** They are unknown; the samples
  stay inside $R\le12$.
- **The time-indexed team bound** (StateReduction §4.3(d)), which could enlarge $\{a\}$: $A_j$ only has
  to survive until $A_i$ shoots, not for all of $[0,\tau]$.
- **F3 at $T=12$, and at both horizons on the fine grid.** The mirror residual exceeds M5's bar;
  where it sits was not mapped.

---

## 16b. The second grid (G1)

- **Question.** Run again on the $201\times204$ pole field, do the team rows pass the same checks,
  and do the shares and the tie band behave as resolution says they should?
- **How.** `run_stage1.py --grid 201x204` of 2026-11-27, on `VRAsnap_201x204_T12_pole.npz`, seed 1117,
  $10^5$ states, $\delta$ = one fine cell $=0.0599$. Team rows only: no tubes were solved on this
  grid, so there is no OUT, and the states B1–B3 exclude on the coarse grid count as unknown.
- **Pass if.** The same bars as on the coarse grid. The shares are report only.
- **Result. PASS.** Every exact check is 0 again, T4 is proved at both $\tau$, and the team rows'
  spot runs have 0 failures in 18,000. The controls fail as before, with counts within 6 % of the
  coarse ones.

**The shares at equal tolerance.** One fine cell is half a coarse cell ($0.0599$ against
$0.0597$), and the coarse sweep of §14 has that point. Team rows, $\tau=4$, in / tie:

| set | coarse, 1 coarse cell | coarse, ½ coarse cell | fine, 1 fine cell |
|---|---|---|---|
| $\{a\}$ | 4.54 / 5.90 % | 5.47 / 3.05 % | 5.53 / 3.11 % |
| $\{a,b\}$ | 4.79 / 5.93 % | 5.73 / 3.05 % | 5.80 / 3.11 % |
| $\{a,c\}$ | 89.27 / 5.84 % | 91.28 / 2.95 % | 91.20 / 3.00 % |
| $\{a,b,c,e\}$ | 99.71 / 0.23 % | 99.81 / 0.11 % | 99.80 / 0.12 % |

- **At the same absolute $\delta$ the grids agree to 0.08 points.** What moves the shares is the
  tolerance, not the grid. So the coarse field's error is well under half a coarse cell nearly
  everywhere, and the coarse shares of §14 stand.
- **At one cell each, the fine tie band is about half the coarse one** (0.51–0.53), and IN gains
  most of what the band gives up. That is the prediction of the linear sweep.

**What differs on the fine grid.**

| check | $101\times102$ | $201\times204$ |
|---|---|---|
| F2, min of $V_{RA_1}+V_{RA_1}\circ S$ | $-0.10\,\delta$ ($-1.19\times10^{-2}$) | $-0.18\,\delta$ ($-1.08\times10^{-2}$) |
| F3 at $T=6$ / $12$ | $6.0\times10^{-8}$ / $1.44\times10^{-3}$ | $2.53\times10^{-3}$ / $2.42\times10^{-3}$, both above the bar |
| F4, safe nodes into the tie band, 6 → 12 | 52 of 840,007 | 326 of 6,743,165; 0 certified changes on both |
| S4, raw nesting | 0 | 42 with $\{a\}\not\subset\{a,c\}$, 1 with $\{a,b,c\}\not\subset\{a,b,c,e\}$ |
| S6, $R_*(\delta)$ and the $\tau=2$ slab | 6.388, $R_2>10.39$ | 6.254, $R_2>10.25$ |

- **F2's error doesn't shrink with the cell.** It is about 0.011 on both grids, a fixed scheme
  defect at some feature of the field (not mapped), so against the halved $\delta$ it doubles.
- **That is where S4's new cases come from.** A certified win, $V_{RA_1}<-\delta$, now only gives
  $V_{RA_2}>0.82\,\delta$. $\text{safe}$ on that pair can then read TIE, so T5 certifies $\{a\}$ and
  T2 does not certify $\{a,c\}$. The $\{a,b,c\}$ case is the same slack between T3 and T4. The true
  sets nest, and labels are closed upward, so no label changes.
- **F3 grows with resolution,** as M3 saw on the single-target field. S2 still finds 0 label
  mismatches.
- **F4 is the same share of safe nodes on both grids,** 5 and 6 per $10^5$. T4's proof holds.

---

## 17. What comes next

| item | needed for | status |
|---|---|---|
| Stage 1 on the fine field | a second grid for the shares and the tie band | **done 2026-11-27** (§16b), team rows only |
| fine-grid tubes | bandit rows on the second grid | not planned; the coarse tubes took about 93 min each, so 12 h or more each at $201\times204$ |
| $R_*(\delta)$ in the regression | Formulation §9 item 12; Stage 4's slab | 6.388 at one coarse cell, 6.254 at one fine cell (S6, §16b) |
| criteria file for Stage 2 | pre-registration | not written |

---

## 18. How to read a run

Run `python run_stage1.py` from `layer2/stage1/`. It takes about 20 minutes on one core. `--quick` is
a smoke run, and `--grid 201x204` runs the fine field. The log and json go to `stage1_out/`, which is
not committed.

| where in the log | look at | run of record |
|---|---|---|
| header | field and tubes | `101x102_T12_pole`; B1, B2, B3 tubes all named |
| `== 1` | monotone; pair identity; reflection | 0; $-0.10\,\delta$; $6.0\times10^{-8}$ and $1.44\times10^{-3}$ |
| `== 1`, sign classes | safe nodes lost from 6 to 12 | 52 |
| `== 1b` | $V_{co}\le h$; monotone; $V_{co}\le V_1$; tube start; tube order | 0; 0; $-0.23\,\delta$; 0; at most $0.13\,\delta$ |
| `== 2`, each $\tau$ | rows, the T4 note, bandit horizons | all six; "proved" at both; $\tau_1$ to $\tau$ for all three |
| `== 2` | $\{a\}$ in / out; $\{a,b,c\}$ unknown; bandit-row nesting | 4.61 % / 3.48 %; 0.56 % at $\tau=6$; all 0 |
| `== 3` | swap, reflection, far-$R_2$, conflicts | 0, 0, 0, 0 |
| `== 3`, v0.4 8.1 | guard; regression | fails at 6.14, holds above 6.388; 0 mismatches |
| `== 4`, every uncontrolled row | FAILS | 0 |
| `== 4`, controls | FAILS | positive, except the kill rows' heuristic control |

**What would be a real problem:**
- any failure in an uncontrolled row, especially "on grid";
- any swap, reflection, far-$R_2$ or regression mismatch, or any conflict;
- a C1, C2, C4, C5 or C6 control with 0 failures (B3's wrong-attacker control is too small to count);
- T4 labeled "proved" at a horizon below $\tau+T_c$;
- U1, U2 or U5 above 0, U3 or U6 clearly above 0, or any S7 violation.

**For the fine grid.** Solve the field with `LAYER1_POLE=1` set (`fields.py` refuses a field that
isn't on the pole grid), put `VRAsnap_201x204_T12_pole.npz` and `m5_201x204_T12_pole.json` in
`layer1/M5/m5_out/m5_out_V1_pole/` and run `python run_stage1.py --grid 201x204`. The log says
"tubes none", and the shares have no OUT column. It takes about 16 minutes, with peak memory about
2 GB; §16b gives its numbers. `--no-sim` skips §15's simulations, the only part
that imports jax; on Windows an Application Control policy can block jaxlib's DLLs.

---

## 19. Concepts worth having straight

- **An inner bound can't say no.** A team row certifies states in. A state it doesn't certify is
  *unknown*, never lost. Saying no is the bandit side's job.
- **Each row reads one horizon, and the wrong one over-claims.** The field only falls with horizon,
  so a win read too late, or a safe read too early, claims more than the proof gives.
- **A long game needs a long field.** The survivor's guarantee has to cover the continuation, which
  ends at $t_e+T_c$, not at $T_c$.
- **"Barely moved" is evidence, not proof.** The horizon-12 run turned T4 at $\tau=6$ from a
  provisional reading into a proved row, and changed the share by 0.01 points.
- **A tie band that grows linearly with $\delta$ is resolution, not structure.** Real forced ties sit
  on a thin set; this band scales with the cell.
- **The pairwise team is the two-nosed bound; the tube charges for one nose.** The gap, where
  cooperation lives, is between them.
- **A commitment is only as good as its tube.** The bandit can afford to ignore $A_j$ only while $A_j$
  can't get a shot. Here that is about one time unit, which is why B1's witnesses are short.
- **Some regions are structurally out of reach of a bound.** The doctrine region needs a certificate
  for $\{a,b\}$ and $\{a,c\}$ and a denial of $\{a\}$, and no pairwise rule can give that combination.
  A kill that needs both attackers can't be denied pairwise either.
- **A negative control has to be wrong where you test it.** Pursuit is a good kill law inside the
  win set, so it can't serve as the bad law there (C3). Dropping the tube is wrong exactly where B1
  would be wrong, so C5 is the right control for it.

---

## 20. What changed on 2026-11-19 and 2026-11-27

| | 2026-11-16 | 2026-11-19 |
|---|---|---|
| field | horizon 10, laptop | horizon 12, PACE |
| T4 at $\tau=6$ | provisional, read at 10 | proved, read at 12 |
| bandit side | none | B1–B3, with three tubes |
| labels | IN / TIE / UNKNOWN | IN / OUT / TIE / UNKNOWN |
| checks | F1–F4, S1–S4, P1–P5, C1–C3 | adds U1–U6, S5–S7, P6–P8, C4–C6 |
| certified runs | 18,000 | 23,656 |

**2026-11-27:** the team rows repeated on the $201\times204$ pole field (G1, §16b), 18,000 more
certified runs with 0 failures, 41,656 in all. Stage 1 closed.

---

## 21. File map

```
layer2/stage1/fields.py        snapshot stacks (lazy, 1 GB cache), lookups, the mirror, the tube loader, the far field
layer2/stage1/flags.py         split_state, three-valued win/safe/kill/tube flags, pair_flags, AND/OR
layer2/stage1/certify.py       rows T1-T6 and B1-B3 at their horizons, certify, close_upward/close_downward, shares
layer2/stage1/sample.py        uniform Omega samples and 6D pairs
layer2/stage1/checks.py        F1-F4, S1-S4, the v0.4 8.1 regression and its guard
layer2/stage1/sim2v1.py        the stopped 2v1 game with two clocks; attacker and bandit laws
layer2/stage1/spot.py          P1-P8 and the controls C1-C6
layer2/stage1/run_stage1.py    the whole sequence, U1-U6 and S5 included; writes stage1_out/stage1_<grid>.{log,json}
layer2/stage1/solve_tube.py    the cooperative tubes on the pole grid (LAYER1_POLE=1)
layer1/M5/m5_out/m5_out_V1_pole/               Stage 1's input: VRAsnap_101x102_T12_pole.npz, VCOsnap_<ell1|vra1|negvra2>_101x102_T*_pole.npz, their json
```

**Cost.** The run of record takes about 20 minutes on one core, almost all of it spot simulations.
Each of B2's and B3's tubes took about 93 minutes on the laptop.
