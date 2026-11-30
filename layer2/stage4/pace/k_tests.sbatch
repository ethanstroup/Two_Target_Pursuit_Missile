#!/bin/bash
#SBATCH -J s4_ktests
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -N1 -c24 --mem=64G
#SBATCH -t 02:00:00
#SBATCH -o logs/%x-%j.out
# Stage 4 Part 2 tests on a CPU node (tests/CRITERIA.md, Part 2): the pre-registered PACE confirmation
# run of K1, K2, K3 at tau = 2, plus U4 and C1.  The tests to run are the arguments:
#     sbatch k_tests.sbatch U4 C1 K1      about 15 min
#     sbatch k_tests.sbatch K2            about 15 min
#     sbatch -q inferno k_tests.sbatch K3 about 65 min (six G20 solves, 10-11 min each on 24 cores)
# or all three at once:  bash submit_k_tests.sh
# The limit is 2 h (raised from 1 h on 2026-11-30: K3 at tau = 2 hit the 1 h limit in job 16400260).
# embers may preempt a job after 1 h, so K3 is safer on inferno (24 cores for an hour is a few cents).
# Needs the M5 continuation field in $AE8900_M5_OUT (common.sh): U4, K2 and K3 read it.
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
export AE8900_K_TAU=${AE8900_K_TAU:-2}
export AE8900_STAGE4_RESULTS=$WORK/tests_k_tau${AE8900_K_TAU}_$SLURM_JOB_ID
for f in m5_101x102_T10_pole.json VRAsnap_101x102_T10_pole.npz; do
  [ -f "$AE8900_M5_OUT/$f" ] || { echo "missing $AE8900_M5_OUT/$f (copy it from the laptop's layer1/M5/m5_out/m5_out_V1_pole/)"; exit 2; }
done
tests="${@:-U4 C1 K1}"
echo "tests: $tests   tau = $AE8900_K_TAU   threads = $NUMBA_NUM_THREADS   results: $AE8900_STAGE4_RESULTS"
python $REPO/layer2/stage4/tests/run_tests.py $tests
