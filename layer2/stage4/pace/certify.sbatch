#!/bin/bash
#SBATCH -J s4_certify
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c2 --mem=16G
#SBATCH -t 04:00:00
#SBATCH -o logs/%x-%j.out
# certify6d.py on one grid's production snapshots (decisions doc sections 6, 10): classes IN / TIE / OUT
# of all six sets at tau = 2, 4, 5, 6, delta = 0, 0.5, 1, 2 cells, shares on the full grid and on
# R_1, R_2 <= 10.  Each snapshot is read one R_1 row at a time, one sequential read per row
# (snapread.py; the job log gives each snapshot's read time and MB/s).  Progress goes to
# $WORK/certify_<grid>.<job>.part.json; on completion the results are merged into
# $WORK/certify_<grid>.json (same set and tau replaced, every other entry kept), so a rerun or a
# partial run never shrinks that file, and a killed job leaves it as it was.
#     sbatch certify.sbatch G30     (a few minutes)
#     sbatch certify.sbatch G42     (24 snapshots of 25 GB, each read once, plus about 1.5 min of counting each)
#     sbatch certify.sbatch G42 --sets ab ac --taus 9,12      (the tau-convergence snapshots, when done)
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
GRID=${1:?usage: sbatch certify.sbatch <grid>}
shift
python $REPO/layer2/stage4/certify6d.py --grid "$GRID" "$@"
