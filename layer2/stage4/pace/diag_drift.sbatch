#!/bin/bash
#SBATCH -J s4_drift
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -p gpu-h100
#SBATCH --gres=gpu:h100:1
#SBATCH -N1 -c8 --mem=64G
#SBATCH -t 01:30:00
#SBATCH -o logs/%x-%j.out
#SBATCH --exclude=atl1-1-03-010-1-0
# Float32 drift diagnostic (tests/diag_drift.py; decisions doc section 9, "Float32 drift"): float32
# and float64, full and half domain, G20, sets abce and a, marched to tau = 6 on one H100.  The
# result decides float32 or float64 for production, which decides how G42 and G50 fit on a GPU.
# About 30-45 min; about 10 GB of GPU memory.  If embers preempts it, resubmit with -q inferno.
# Needs the M5 field in $AE8900_M5_OUT (common.sh).
#     sbatch diag_drift.sbatch                     G20, tau 6, sets abce,a
#     sbatch diag_drift.sbatch --sets abcde        any diag_drift.py arguments
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
OUT=$WORK/diag_drift_$SLURM_JOB_ID
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
python $REPO/layer2/stage4/tests/diag_drift.py --grid G20 --tau 6 --out $OUT "$@"
echo "results: $OUT/drift.jsonl"
