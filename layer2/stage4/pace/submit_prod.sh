#!/bin/bash
# Submit the production runs of one grid, one H200 job per set (decisions doc section 9), from this folder:
#     bash submit_prod.sh G30                 the six G30 sets: 1 h limit, 64 GB (about 15 min of march each)
#     bash submit_prod.sh G42                 the six G42 sets: 8 h limit, 128 GB (about 2.8 h of march each)
#     bash submit_prod.sh G42 abce ab         only those sets
#     RUNSET_ARGS="--tau 9 --snap-taus 7,8,9" bash submit_prod.sh G42 abce     (tau-convergence run)
# Order: G30 first, then test K5 on its records (CRITERIA.md Part 4), then G42, then K5G42:
#     AE8900_STAGE4_RESULTS=$WORK/tests_k5 python $REPO/layer2/stage4/tests/run_tests.py K5
#     (reads six JSON records, so the login node is fine; K5G42 likewise once G42 is done).
# Score K5G42 before any tau-convergence run: that run rewrites the set's record with tau_end = 9.
# A set whose job (named s4_<grid>_<set>) is already queued or running is skipped.  Resubmitting a set is
# safe: run_set.py resumes from its newest checkpoint or snapshot, or exits at once if the run is complete.
if [ -n "$SLURM_JOB_ID" ]; then
  echo "This script submits jobs itself: run it on the login node with  bash $(basename "$0")  (not sbatch)." >&2
  exit 1
fi
set -eo pipefail
cd "$(dirname "$0")"
GRID=${1:?usage: bash submit_prod.sh <G30|G42> [sets ...]}
shift
SETS=${*:-a ac ab abc abce abcde}
case $GRID in
  G30) LIMIT=01:00:00; MEM=64G ;;
  G42) LIMIT=08:00:00; MEM=128G ;;
  *) echo "grid $GRID: the production grids are G30 and G42" >&2; exit 1 ;;
esac
mkdir -p logs
for S in $SETS; do
  NAME=s4_${GRID}_${S}
  if squeue -h -u "$USER" -n "$NAME" -o %i | grep -q .; then
    echo "$NAME is already queued or running: skipped"
    continue
  fi
  # shellcheck disable=SC2086  (RUNSET_ARGS is a list of options)
  sbatch -J "$NAME" -t "$LIMIT" --mem="$MEM" run_set.sbatch "$GRID" "$S" $RUNSET_ARGS
done
squeue -u "$USER"
