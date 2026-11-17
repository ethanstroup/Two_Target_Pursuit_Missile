#!/bin/bash
#SBATCH -J tube_ell1_101x102
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c8 --mem-per-cpu=4G
#SBATCH -t 03:00:00
#SBATCH -o logs/%x-%j.out
# Cooperative tube V_co[ell_1] to horizon 12, snapshots every 0.25 (bandit row B1).
cd $SLURM_SUBMIT_DIR && source ./common.sh
srun python $REPO/layer2/stage1/pace/solve_tube.py 101 102 12 ell1
