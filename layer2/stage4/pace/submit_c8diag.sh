#!/bin/bash
# C8 diagnostic (decisions doc section 8, 2026-12-08): is C8's one failure the 6D laws' stored-horizon
# spacing?  Run from layer2/stage4/pace/ on a login node, after git pull:
#     bash submit_c8diag.sh
# 1. s4_c8diag_march: the G42 {a,b} solve again (run_set.sbatch, H200, float64, the production code),
#    into $WORK/c8diag/G42/ab/ with a snapshot every 0.25 (24 of 25.3 GB, 0.6 TB of scratch; delete
#    the folder when the diagnostic is scored).  About 2.7 h of march plus about 1 h of snapshot writes;
#    12 h because {a,b}'s first production job spent 5.0 h building its initial value and obstacle.
#    The snapshots are the restart points (--restart auto), so checkpoints are off (every 600 min).
# 2. s4_c8diag: tests/diag_c8_horizons.py (c8diag.sbatch), after the march completes.
set -eo pipefail
cd "$(dirname "$0")"
mkdir -p logs
ROOT=$HOME/scratch/ae8900_layer2_stage4/c8diag
SNAPS=0.25,0.5,0.75,1,1.25,1.5,1.75,2,2.25,2.5,2.75,3,3.25,3.5,3.75,4,4.25,4.5,4.75,5,5.25,5.5,5.75,6
j1=$(sbatch --parsable -J s4_c8diag_march -t 12:00:00 run_set.sbatch G42 ab \
       --tau 6 --snap-taus "$SNAPS" --checkpoint-min 600 --out "$ROOT/G42/ab")
j2=$(sbatch --parsable --dependency=afterok:$j1 c8diag.sbatch "$ROOT")
echo "fine march: job $j1; diagnostic: job $j2 (starts when $j1 completes)"
