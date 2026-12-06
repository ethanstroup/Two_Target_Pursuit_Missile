#!/bin/bash
#SBATCH -J s4_c8diag
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c16 --mem=400G
#SBATCH -t 12:00:00
#SBATCH -o logs/%x-%j.out
# C8 diagnostic (decisions doc section 8, 2026-12-08), after the fine march (submit_c8diag.sh chains
# them): tests/diag_c8_horizons.py plays G8 and C8 for {a,b} on G42 with the laws reading four horizon
# tables (production 0,2,4,5,6; every 1; every 0.5; every 0.25), from one stack of 25 float32 arrays
# (316 GB at G42, hence 400 GB).  Reading the 24 snapshots takes 15 min at the 600-1000 MB/s that
# sims.sbatch saw, but job 16873078 (4 h limit) slowed to 5-20 min per snapshot after the fourth and ran
# out of time with 17 of 24 read, hence 12 h.  Comparing tau = 2, 4, 5, 6 with production takes about
# 13 min (passed in job 16873078: 0 stored nodes differ); the runs take about 3 min per table.
# Rerun after job 16873078, skipping the comparison that passed:
#     sbatch c8diag.sbatch ~/scratch/ae8900_layer2_stage4/c8diag --skip-compare "passed in job 16873078: 0 stored nodes differ at tau 2, 4, 5, 6"
# If a 400 GB node queues too long, leave out the 0.25 table (13 arrays, 164 GB):
#     sbatch --mem=220G c8diag.sbatch ~/scratch/ae8900_layer2_stage4/c8diag --tables P,I,H
# Writes $WORK/c8diag/C8DIAG_G42_ab.json and $WORK/c8diag/<table>/S8_G42_ab.npz/.json.
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
ROOT=${1:-$WORK/c8diag}
shift || true
python $REPO/layer2/stage4/tests/diag_c8_horizons.py --grid G42 --set ab --fine-root "$ROOT" --prod-root "$WORK" "$@"
