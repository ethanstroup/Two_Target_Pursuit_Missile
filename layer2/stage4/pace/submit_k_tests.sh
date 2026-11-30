#!/bin/bash
# Submit the PACE confirmation run of the Part 2 tests (tau = 2) as three CPU jobs, from this folder:
#     bash submit_k_tests.sh
if [ -n "$SLURM_JOB_ID" ]; then
  echo "This script submits jobs itself: run it on the login node with  bash $(basename "$0")  (not sbatch)." >&2
  exit 1
fi
cd "$(dirname "$0")"
mkdir -p logs
sbatch k_tests.sbatch U4 C1 K1
sbatch k_tests.sbatch K2
sbatch -q inferno k_tests.sbatch K3      # about 65 min: past the 1 h embers preemption window
squeue -u "$USER"
