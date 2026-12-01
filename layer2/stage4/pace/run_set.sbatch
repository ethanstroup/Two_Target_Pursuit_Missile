#!/bin/bash
#SBATCH -J s4_run
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -p gpu-h200
#SBATCH --gres=gpu:h200:1
#SBATCH -N1 -c8 --mem=128G
#SBATCH -t 08:00:00
#SBATCH -o logs/%x-%j.out
# One production run (decisions doc section 9): one set on one grid, float64, half domain, to tau = 6,
# on one H200, by run_set.py.  Normally submitted by submit_prod.sh, which names the job s4_<grid>_<set>
# and sets the time limit per grid:
#     bash submit_prod.sh G30                    the six G30 sets (about 15 min of march each)
#     bash submit_prod.sh G42                    the six G42 sets (about 2.8 h of march each)
#     sbatch -J s4_G42_abce run_set.sbatch G42 abce
# Arguments after the set go to run_set.py (for the tau-convergence run: --tau 9 --snap-taus 7,8,9).
# run_set.py's --restart auto makes a resubmitted job continue from its newest checkpoint or snapshot,
# and makes a finished run exit at once; after a NaN stop it refuses (exit 2) until the NaN
# checkpoint is looked at and removed.  Output: $WORK/<grid>/<set>/ (config.out_dir), with
# run_<set>_<grid>_half.log and .json beside the snapshots.
# gpu-h200 allows at most 8 CPUs per GPU.  G42 float64 holds 4 x 25.3 GB on the card (101.5 GB of the
# H200's 150 GB, job 16405378) and peaks near 55 GB of host memory while it builds the initial value
# and obstacle, then holds 2 x 25 GB for the monitor.  inferno, not embers: a G42 run passes the
# one-hour preemption point.
# Sets ab, abc, abce, abcde need the M5 continuation field in $AE8900_M5_OUT (common.sh).
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
GRID=${1:?usage: sbatch run_set.sbatch <grid> <set> [run_set.py options]}
SET=${2:?usage: sbatch run_set.sbatch <grid> <set> [run_set.py options]}
shift 2
case $SET in
  a|ac) ;;
  *) for f in m5_101x102_T10_pole.json VRAsnap_101x102_T10_pole.npz; do
       [ -f "$AE8900_M5_OUT/$f" ] || { echo "missing $AE8900_M5_OUT/$f (copy it from the laptop's layer1/M5/m5_out/m5_out_V1_pole/)"; exit 3; }
     done ;;
esac
nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used --format=csv
python $REPO/layer2/stage4/run_set.py --set "$SET" --grid "$GRID" --domain half --device gpu --dtype float64 "$@"
