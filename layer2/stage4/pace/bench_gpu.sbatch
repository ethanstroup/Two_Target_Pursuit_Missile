#!/bin/bash
#SBATCH -J s4_bench_gpu
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -p gpu-h100
#SBATCH --gres=gpu:h100:1
#SBATCH -N1 -c8 --mem=160G
#SBATCH -t 01:00:00
#SBATCH -o logs/%x-%j.out
#SBATCH --exclude=atl1-1-03-010-1-0
# Excluded 2026-11-29: its H100 reports MIG mode "[GPU requires reset]" and cuInit returns
# CUDA_ERROR_NO_DEVICE (job 16359105).  Remove once PACE resets it.
# Benchmark (decisions doc section 9) on one GPU: G30 and G42, half domain, set {a}, 3 warm-up then
# 50 timed substeps.  Submit after G1 passes.  Other cards:
#     sbatch -p gpu-a100 --gres=gpu:a100:1 bench_gpu.sbatch
#     sbatch -p gpu-h200 --gres=gpu:h200:1 bench_gpu.sbatch
# G42 half holds 4 arrays of 12.6 GB on the device (about 51 GB): an 80 GB card or larger.
# The host builds the initial value and obstacle (25 GB) before copying them over.
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
python $REPO/layer2/stage4/pace/bench.py --device gpu --grid G30 --layout half --timed 50
python $REPO/layer2/stage4/pace/bench.py --device gpu --grid G42 --layout half --timed 50
