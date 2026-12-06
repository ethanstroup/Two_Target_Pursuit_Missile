#!/bin/bash
#SBATCH -J s4_starts
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c4 --mem=48G
#SBATCH -t 02:00:00
#SBATCH -o logs/%x-%j.out
# Start states of the Part 8 simulations (tests/CRITERIA.md Part 8: G8 guarantee, C8 converse) for all
# six sets: candidates drawn uniformly over real nodes in Omega (seeds 1207-1210), each set's tau = 6
# value read once at the candidates (one sequential pass per snapshot), Stage 1 labels at the 4e6
# candidates of the two gap strata.  Writes $WORK/sims/starts_<grid>.json and .npz.
#     sbatch sims_starts.sbatch G42           (about 10-20 min)
# Inputs beyond the snapshots, as for accept.sbatch: the T12 stack and the three tubes in $AE8900_M5_OUT.
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
GRID=${1:?usage: sbatch sims_starts.sbatch <grid>}
python $REPO/layer2/stage4/simrun6d.py starts --grid "$GRID"
