# Layer 2 — explorer v1: the two sections and the engagement library

**AE 8900 · 2026-12-06 · Ethan Stroup**
**File:** `Two_Target_Pursuit_Missile/layer2/viz/l2_explorer.html`. One standalone page, no build step and no libraries, which opens from the filesystem like the Layer 1 explorer and follows its interface tokens (navy and teal chrome, one toolbar, a status row).
**Data:** `sections_<grid>.npz` with its `.json` (from `postproc6d.py`, CRITERIA Part 7) and the twelve `LIB_<grid>_<section>_<set>.npz` (from `simrun6d.py`, CRITERIA Part 8). Both are written on PACE; the decisions doc §9 says how to run and copy them.
**Status:** built and checked headless on the $9\times14$ stand-in files (2026-12-06). Waiting on the G42 files from PACE.

## What it shows

**The two 3D sections of the 6D state** $x=(R_1,\phi_1,\psi_1,R_2,\phi_2,\psi_2)$, each parametrized by pair 1's $y=(R,\phi,\psi)$:

| Tab | Section | State |
|---|---|---|
| Mirror formation | $\mathcal S_Q$ | $x=(y,\ Rf\,y)$: attacker 2 is attacker 1 reflected across the bandit's line of flight |
| Stacked attackers | $\mathcal S_P$ | $x=(y,\ y)$: both attackers at the same relative state |

**The slice panel** draws one plane of the section's cube at a time: $R$ fixed ($\phi$ across, $\psi$ up), $\phi$ fixed ($\psi$ across, $R$ up), or $\psi$ fixed ($\phi$ across, $R$ up). Angle axes are in radians with $\pi$ ticks. Nodes outside $\Omega$ (either pair) are grey.

**Set and color.** One of the six carried sets, or the partitions $L_2$ and $L_5$. For a set:
- **Margin**: $\pm V/\delta$, signed so that a margin above $+1$ is IN (the team is certified to force the outcome into the set), below $-1$ OUT, and between them the tie band. $\delta$ is one cell, $\Delta R$.
- **Class**: IN, TIE, OUT at $\delta$.
- **Stage 1**: the pairwise bounds' label at the same state ($\tau\ge2$): IN, TIE, UNKNOWN (the gap), OUT, CONFLICT.
- **Simulated**: the outcome of the library engagement from that node under the set's laws, at $\tau=6$. A dot marks a run that left the grid or had a simultaneous event.

A partition view colors each node by the best outcome the team is certified to guarantee under that ordering, computed in the page from the six classes ($L_2$: a, b, c, e, d, f; $L_5$: a, c, b, e, d, f). A node is hatched where a better level is only tied.

**$\tau$** steps through the stored horizons of the set: 0, 2, 4, 5 and 6, plus 9 and 12 for $\{a,b\}$ and $\{a,c\}$. The page opens on $\tau=6$.

**The engagement panel.** Clicking a node plays the library engagement from it: both sides on the selected set's 6D laws from $\tau=6$, and after a loss the survivor's 1v1 game for $T_c=6$ (CRITERIA Part 8). A partition view plays $\{a,b\}$'s engagement.
- **Plan view** of the three aircraft, in the world frame (the bandit starts at the origin heading north) or the bandit's body frame.
- **Weapon envelopes** as sectors, with Layer 0's $\beta$, $a$, $b$ and $\bar R_0$ (read from `layer0/common/barrier.js` when the page sits in the repo, an inline copy otherwise). A sector darkens when its target is inside it.
- **Trails:** faint for the whole run, solid for the part flown. A lost aircraft is marked ✕ where it was lost.
- **Range chart:** $R_1(t)$ and $R_2(t)$, with the end of the 2v1 phase dashed.
- **Playback:** play and pause, a time slider, and speeds 0.5×, 1×, 2× and 4×. Frames are stored every 0.05 and interpolated linearly between.

**Readout.** The selected node's $y$ and pair 2's state. For each of the six sets at the current $\tau$: the margin, the class, Stage 1's label, and the simulated outcome with whether it lies in the set. Then the $L_2$ and $L_5$ levels. Then the engagement: its outcome, first event, end time, who was lost and when, and whether it left the grid or had a simultaneous event.

**Keys:** arrows move the selection within the slice; Page Up and Page Down move the slice; Space plays or pauses; Esc closes a drawer.

## Loading

- **“Load folder…”** picks the folder that holds the files, and **“Load files…”** or drag and drop take them one by one. The page reads the sections file whole: about 40 MB at G42.
- **Library files are read lazily.** The page reads each library file's zip directory, its array headers and the per-node summary: node, outcome, event times, touches, offsets. When a start is selected it reads that engagement's frames from disk and nothing more. So the twelve G42 files (about 3 GB) never sit in memory. This needs `np.savez`'s uncompressed entries, which is what `simrun6d.py` writes.
- **Served over http** (for example `python -m http.server` in `layer2/`), the page loads `data/sections_<grid>.npz` next to it by itself (`?grid=G30` for the other grid). The library files still go through “Load folder…”.
- **Data folder (2026-12-07):** on the laptop the files are in `layer2/stage4/data/` (`post/` and `sims/`), kept by `layer2/stage4/pace/pull_from_pace.py`. “Load folder…” on `data/` reads the subfolders; when the folder holds sections of several grids, the page opens the library files' grid, else `?grid=`, else G42 (checked in headless Chrome with the real G30 and G42 sections files and one G42 library file). `layer2/viz/data/` (ignored by git) is needed only to serve the page over http.

## Checks (headless Chrome, $9\times14$ stand-in files)

These are checks of the page, not registered tests:
- All 14 files loaded and the status read “library 12 of 12 files”.
- Selections by mouse and by the page's API loaded their engagements. An outcome-b run showed attacker 2 lost at $t=0.673$ and the bandit at $1.734$, as the library records. An outcome-f run showed both attackers lost.
- The partition, simulated, Stage 1 and bandit-frame views all drew.
- No script errors. The one console error is the missing `barrier.js` outside the repo, which falls back to the inline copy.

## Not in v1

- A 3D view of the section, like the Layer 1 explorer's.
- GIF and video export (PNG export is in the toolbar).
- Other bandit or team laws per node: the library holds the 6D law against the 6D law only.
