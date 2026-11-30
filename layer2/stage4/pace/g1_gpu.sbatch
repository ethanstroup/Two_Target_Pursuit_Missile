#!/bin/bash
#SBATCH -J s4_g1
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -p gpu-h100
#SBATCH --gres=gpu:h100:1
#SBATCH -N1 -c8 --mem=64G
#SBATCH -t 00:45:00
#SBATCH -o logs/%x-%j.out
#SBATCH --exclude=atl1-1-03-010-1-0
# Excluded 2026-11-29: its H100 reports MIG mode "[GPU requires reset]" and cuInit returns
# CUDA_ERROR_NO_DEVICE (job 16359105).  Remove once PACE resets it.
# Test G1 (tests/CRITERIA.md, Part 2): rhs_kernel's CUDA variant on the GPU against the CPU build, G20.
# Submit only after check_gpu.sbatch prints "1. cuda.is_available(): True".  Needs the M5 field
# in $AE8900_M5_OUT (common.sh).
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
export AE8900_STAGE4_RESULTS=$WORK/tests_g1_$SLURM_JOB_ID
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
python $REPO/layer2/stage4/tests/run_tests.py G1
