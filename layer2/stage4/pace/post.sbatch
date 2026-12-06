#!/bin/bash
#SBATCH -J s4_post
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c4 --mem=64G
#SBATCH -t 08:00:00
#SBATCH -o logs/%x-%j.out
# postproc6d.py on one grid's production snapshots (tests/CRITERIA.md Part 7, report-only):
#   R1, R2  the L2 and L5 partitions, the doctrine region, {a,b,c,e} against {a,b,c,d,e}
#   D1      the P-symmetry diagnostic (1e7 nodes per set and tau, tau 9 and 12 included)
#   sections of every set on the mirror and stacked sections, for the dashboard
# With G30 it also runs D2 (M1 and M2 on G30).  Outputs in $WORK/post/ and $WORK/accept/.
#     sbatch post.sbatch G42      (two passes over the 28 G42 snapshots: about 1.5-3 h)
#     sbatch post.sbatch G30      (well under an hour, plus D2)
# Inputs beyond the snapshots, as for accept.sbatch: the T12 stack and the three tubes in
# $AE8900_M5_OUT (Stage 1 labels on the sections, D2), and the T10 stack (the tau = 0 sections).
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
GRID=${1:?usage: sbatch post.sbatch <grid>}
python $REPO/layer2/stage4/postproc6d.py --grid "$GRID"
if [ "$GRID" = "G30" ]; then
  python $REPO/layer2/stage4/tests/diag_m1_grid.py G30
fi
