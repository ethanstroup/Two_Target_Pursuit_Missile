#!/bin/bash
#SBATCH -J s4_gpucheck
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -p gpu-h100
#SBATCH --gres=gpu:h100:1
#SBATCH -N1 -c4 --mem-per-cpu=8G
#SBATCH -t 00:30:00
#SBATCH -o logs/%x-%j.out
#SBATCH --exclude=atl1-1-03-010-1-0
# Excluded 2026-11-29: its H100 reports MIG mode "[GPU requires reset]" and cuInit returns
# CUDA_ERROR_NO_DEVICE (job 16359105).  Remove once PACE resets it.
# GPU check (decisions doc section 9): numba.cuda.is_available(), a trivial kernel, and the Stage 4
# device functions (WENO5, Hamiltonian) compiled for CUDA against their CPU builds.
# Other cards:  sbatch -p gpu-a100 --gres=gpu:a100:1 check_gpu.sbatch
#               sbatch -p gpu-h200 --gres=gpu:h200:1 check_gpu.sbatch   (H200 nodes run RHEL 9)
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
# Node-level checks (added 2026-11-29): job 16292454 had cuInit -> 100 (CUDA_ERROR_NO_DEVICE) from
# libcuda.so.1 itself while nvidia-smi listed the H100, so look below Python: MIG mode, compute mode,
# the device nodes (CUDA needs /dev/nvidia-uvm, nvidia-smi does not) and the driver library found.
echo "--- node: $(hostname)"; cat /proc/driver/nvidia/version 2>/dev/null || true
nvidia-smi -L || true
nvidia-smi --query-gpu=index,uuid,mig.mode.current,compute_mode --format=csv || true
ls -l /dev/nvidia* 2>&1 || true
ldconfig -p 2>/dev/null | grep -i 'libcuda\.so' || true
numba -s 2>&1 | grep -A30 'CUDA Information' || true
python $REPO/layer2/stage4/pace/check_gpu.py
