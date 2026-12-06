#!/bin/bash
#SBATCH -J s4_s8score
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c1 --mem=8G
#SBATCH -t 00:20:00
#SBATCH -o logs/%x-%j.out
# Scores G8, C8 and O8 (tests/CRITERIA.md Part 8) from $WORK/sims/ into $WORK/tests_sims_<job>/.
#     sbatch sims_score.sbatch G42
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export AE8900_S8_GRID=${1:-G42}
export AE8900_STAGE4_RESULTS=$WORK/tests_sims_$SLURM_JOB_ID
python $REPO/layer2/stage4/tests/run_tests.py G8 C8 O8
