#!/bin/bash
# Chains the Part 8 jobs on one grid: starts, then the six sets (array), then the scoring.
#     cd $REPO/layer2/stage4/pace && bash submit_sims.sh G42
set -eo pipefail
GRID=${1:-G42}
mkdir -p logs
J1=$(sbatch --parsable sims_starts.sbatch "$GRID")
J2=$(sbatch --parsable --dependency=afterok:$J1 sims.sbatch "$GRID")
J3=$(sbatch --parsable --dependency=afterok:$J2 sims_score.sbatch "$GRID")
echo "starts $J1, sims $J2 (array 0-5), score $J3"
