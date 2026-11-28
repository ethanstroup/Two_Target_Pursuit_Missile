#!/bin/bash
#SBATCH -J s4_gpucheck
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -p gpu-h100
#SBATCH --gres=gpu:h100:1
#SBATCH -N1 -c4 --mem-per-cpu=8G
#SBATCH -t 00:30:00
#SBATCH -o logs/%x-%j.out
# GPU check (decisions doc section 9): numba.cuda.is_available(), a trivial kernel, and the Stage 4
# device functions (WENO5, Hamiltonian) compiled for CUDA against their CPU builds.
# Other cards:  sbatch -p gpu-a100 --gres=gpu:a100:1 check_gpu.sbatch
#               sbatch -p gpu-h200 --gres=gpu:h200:1 check_gpu.sbatch   (H200 nodes run RHEL 9)
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
numba -s 2>&1 | grep -A30 'CUDA Information' || true
python $REPO/layer2/stage4/pace/check_gpu.py
