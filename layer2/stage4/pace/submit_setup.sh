#!/bin/bash
# Stage 4 PACE setup, from this folder:  bash submit_setup.sh
# 1. builds environment s4 and runs the CPU unit tests in it; 2. once that succeeds, the H100 check.
if [ -n "$SLURM_JOB_ID" ]; then
  echo "This script submits jobs itself: run it on the login node with  bash $(basename "$0")  (not sbatch)." >&2
  exit 1
fi
cd "$(dirname "$0")"
mkdir -p logs
jid=$(sbatch --parsable install_env.sbatch)
echo "install_env: job $jid"
sbatch --dependency=afterok:$jid check_gpu.sbatch
squeue -u "$USER"
