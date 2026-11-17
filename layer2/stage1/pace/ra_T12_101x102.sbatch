#!/bin/bash
#SBATCH -J ra_T12_101x102
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c8 --mem-per-cpu=4G
#SBATCH -t 03:00:00
#SBATCH -o logs/%x-%j.out
# V_RA1 to horizon 12 on the coarse pole grid, snapshots every 0.25 (row T4 at tau = 6; Formulation 9 item 11).
cd $SLURM_SUBMIT_DIR && source ./common.sh
srun python $REPO/layer1/M5/reach_avoid.py 101 102 12
