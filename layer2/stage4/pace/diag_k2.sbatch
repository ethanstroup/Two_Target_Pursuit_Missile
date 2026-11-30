#!/bin/bash
#SBATCH -J s4_diag_k2
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -N1 -c24 --mem=48G
#SBATCH -t 01:00:00
#SBATCH -o logs/%x-%j.out
# Diagnostic for K2.1 (not a registered test): K2's half- and full-domain solves on G20 to tau = 0.5,
# in float64 and float32, to show whether the 1.18e-5 float32 difference is round-off (float64 should
# fall to about 1e-14, as it does on a 9x14 grid).  Needs the M5 field in $AE8900_M5_OUT.
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
python $REPO/layer2/stage4/tests/diag_k2_precision.py G20 0.5 float64,float32
