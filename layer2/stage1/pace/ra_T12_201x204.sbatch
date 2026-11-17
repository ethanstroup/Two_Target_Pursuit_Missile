#!/bin/bash
#SBATCH -J ra_T12_201x204
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c16 --mem-per-cpu=4G
#SBATCH -t 16:00:00
#SBATCH -o logs/%x-%j.out
# V_RA1 to horizon 12 on the fine pole grid (second grid for the sign comparison and the tie band volume).
cd $SLURM_SUBMIT_DIR && source ./common.sh
srun python $REPO/layer1/M5/reach_avoid.py 201 204 12
