#!/bin/bash
#SBATCH -J s4_sims
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c16 --mem=120G
#SBATCH -t 12:00:00
#SBATCH --array=0-5
#SBATCH -o logs/%x-%A_%a.out
# One set per array task (0-5 = a ac ab abc abce abcde): the Part 8 simulations and the dashboard's
# engagement library (tests/CRITERIA.md Part 8), with the set's value at tau = 0, 2, 4, 5, 6 held in
# memory in float32 (about 63 GB on G42; tau = 0 is built from the recipe, as the production run did,
# and kept in $WORK/sims/tau0_<grid>_<set>_f32.npy, 12.6 GB, so a rerun reads it instead).  The limit
# is 12 h because that build took 2.6 h and 5.0 h on two production nodes (1-10 min on the rest);
# G8 + C8 + LIB should take about 1-2 h after the stack is in memory.
#     G8   1500 starts x 10 bandit laws, dt 2e-3        (6D team law)
#     C8   1500 starts x 8 team laws, dt 2e-3           (6D bandit law)
#     LIB  every live node of the mirror and stacked sections, 6D team vs 6D bandit, dt 5e-3,
#          path every 0.05 (poses of the three aircraft)
# Needs $WORK/sims/starts_<grid>.npz (sims_starts.sbatch) for G8 and C8; submit_sims.sh chains them.
# Writes $WORK/sims/S8_<grid>_<set>.npz/.json and LIB_<grid>_<section>_<set>.npz.
#     sbatch sims.sbatch G42                       all six sets, everything
#     sbatch --array=2 sims.sbatch G42 LIB         one set ({a,b}), the library only
# Inputs beyond the snapshots: the T12 stack in $AE8900_M5_OUT (Stage 1's laws and the continuation),
# and the T10 stack (tau = 0 of the four sets that read the M5 field).
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
GRID=${1:?usage: sbatch sims.sbatch <grid> [G8 C8 LIB]}
shift
SETS=(a ac ab abc abce abcde)
SET=${SETS[${SLURM_ARRAY_TASK_ID:-0}]}
WHAT=${*:-G8 C8 LIB}
echo "set $SET: $WHAT"
python $REPO/layer2/stage4/simrun6d.py run --grid "$GRID" --set "$SET" --what $WHAT
