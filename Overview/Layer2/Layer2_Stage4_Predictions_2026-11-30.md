# Layer 2 — Stage 4 predictions: tests of Stage 3's analysis on the 6D solve

**AE 8900 · 2026-11-30 · Ethan Stroup**
**Status:** pre-registered 2026-11-30, before any G42 production output existed. Bars may be tightened later, never loosened. Moved unchanged from the first version of the Stage 3 criteria (its §7), when Ethan decided that Stage 3 is self-contained and builds only on Stages 1 and 2.
**Parents:** `Overview/Layer2/Layer2_Stage3_Criteria_2026-11-30.md` (§2.2 row B4 and the trimmed gap, §4 the slices and their predictions), `Overview/Layer2/Layer2_Stage2_Criteria_2026-11-28.md` §2.4 ($\rho^*$) and §6 (E1–E3), `Overview/Layer2/Layer2_Stage4_Decisions_2026-11-19.md` §2, §5, §10, `Overview/Layer2/Layer2_Roadmap_2026-11-13.md` §7.
**Code:** to be written with Stage 4's acceptance script, once G42 exists (for example `layer2/stage4/g42_slices.py`). It reads `layer2/stage3/` (B4, slice node sets) and `layer2/stage2/` (features).

---

## 0. What this is

Stage 3 makes four predictions about the 6D value that only a 6D solve can test: the shape of $V$ across the mirror formation (Stage 3 §4.2), the stacked start against the mirror seed (§4.3), the bound B4 (§2.2), and where cooperation sits relative to the Thales geometry (§3). This doc fixes their tests on G42. Stage 4 scores them alongside Stage 2's E1–E3 (Stage 2 criteria §6). Stage 3 does not depend on them.

## 1. Inputs

- G42's $V_Q^{\mathrm{II}}(\cdot,6)$ for $\{a,b\}$, and $V_Q^{\mathrm I}$ for $\{a\}$ in E4a. They are read at grid nodes through `indexmaps.to_half`, or at sample states by Stage 4's lookup.
- G42 IN means $V<-\delta_{6D}$, with $\delta_{6D}=\Delta R=0.296$.
- The 3D quantities $U$, $U_\psi$, $s$ and $\rho^*$ come from the $101\times102$ field at $\tau=6$, through Stage 2's lookups.
- Stage 1 labels at G42 nodes use $\delta_{6D}$ (Stage 4 decisions §10: the 6D $\delta$ on both sides).
- B4 and $G_{ab}^{LR}$ are Stage 3's (§2.2), at Stage 3's $\delta=0.1194$, on the Stage 2 sample.

**Slice nodes.**
- These are G42 pair-grid nodes $y$ with $R\in[1,10]$ and $y\in\Omega$, whose neighbors used below are all live (all four target functions positive). $x_Q(y)=(y,Rf\,y)$ and $x_P(y)=(y,y)$ are G42 nodes, since $Rf$ maps angle index $k$ to $(42-k)\bmod 42$.
- $h=\Delta\psi=2\pi/42$.
- $Q_{\text{gap}}$ is the set of those $y$ where the Stage 1 label of $\{a,b\}$ at $x_Q(y)$ is UNKNOWN at $\tau=6$ and $\delta_{6D}$.

**Ridge statistic.**
- $N(y)=\tfrac12\big[V(x_Q+h\,e_{\bar\psi})+V(x_Q-h\,e_{\bar\psi})\big]-V(x_Q)$, where $\pm h\,e_{\bar\psi}$ shifts both $\psi$ indices by $\pm1$.
- $r(y)=-N(y)/\big(h\,|U_\psi(y)|\big)$.
- The relaxed value $\min\{U_1,U_2\}$ has $r=1$, and a valley has $r<0$.

## 2. Bars

| # | Bar | Population | Pass if | Inconclusive if |
|---|---|---|---|---|
| M1 | **No valley:** the bandit does not turn toward one attacker on the mirror formation | $Q_{\text{gap}}$ with $\lvert U_\psi\rvert\ge0.1$ | the share with $r<-0.25$ is at most $10\,\%$ | fewer than 1000 nodes |
| M2 | **The ridge flattens at seeds** | M1's nodes, split into seeds ($\rho^*\tau>\delta$, with $\delta=0.1194$) and non-seeds ($\rho^*=0$), the rest dropped; $R$ bins $[1,4)$, $[4,7)$, $[7,10]$ | in every bin with at least 50 nodes of each class, median $r$ on seeds minus median $r$ on non-seeds is below 0 by more than 2 bootstrap standard errors (1000 resamples, seed 1130), and at least 2 bins qualify | fewer than 2 bins qualify |
| S1 | **Mirror seeds beat stacked starts** | slice nodes $y$ where $x_Q$ and $x_P$ are both UNKNOWN for $\{a,b\}$ (Stage 1, $\delta_{6D}$) and $\rho^*(x_Q)\tau>\delta$, with $\delta=0.1194$ | $(b-c)/\sqrt{b+c}\ge2$, with $b=\#(x_Q\ \text{IN},\ x_P\ \text{not IN})$ and $c=\#(x_P\ \text{IN},\ x_Q\ \text{not IN})$ | $b+c<20$ |
| E4a | **G42 respects B4** | Stage 2 sample, B4 TRUE, $R_1,R_2\le10$ | 0 states that G42 labels IN for $\{a\}$ or $\{a,b\}$ | — |
| E4b | **Cooperation favors the Thales geometry** | coop$^{LR}$: the $G_{ab}^{LR}$ states that G42 labels IN for $\{a,b\}$ | $P(\lvert\Delta\rvert>2\beta\mid\text{coop}^{LR})\ge p+2\sqrt{p(1-p)/n}$, where $p=P(\lvert\Delta\rvert>2\beta\mid G_{ab}^{LR})$ and $n$ is the number of coop$^{LR}$ states | $n<100$ |

- **Why E4b uses the trimmed gap.** B4 states cannot be cooperation states (E4a), and B4 removes mostly states with $|\Delta|\le2\beta$. Against the untrimmed $G_{ab}$, the enrichment would follow from B4 alone.
- **Reading a failure.**
  - M1: on G42 the bandit leaves the mirror formation. Either that contradicts Stage 3 §4.2's reading of BanditBounds §3, or it is resolution.
  - M2, with M1 passing: the drain model is wrong about where the ridge flattens.
  - S1: a stacked start is no worse for the team than a seed.
  - E4a: a scheme error in the 6D solve, or a flaw in Stage 3's LR2. This one is a real problem.
  - E4b: at $\tau=6$ on G42, cooperation does not concentrate where the bandit cannot face both attackers. That says where cooperation lies; it contradicts nothing.
- **Caveat**, as for E1–E3: G42 has 5.25 cells across $\beta$ and an expected tie band of 15–20 %. A ridge or a valley is resolved by one cell, so a weak result may be resolution.

## 3. Report-only

- the same bars at $\tau=4$;
- $N$ along the team's normal direction, $\phi_1+\phi_2$;
- $r$ against $\rho^*$;
- S1 on non-seeds;
- on the stacked slice, the share that G42 labels IN for $\{a,b\}$ outside the 1v1 win set (the stacked gain);
- E4b against the untrimmed $G_{ab}$;
- M1, M2 and E4a on $R\in(10,12]$.
