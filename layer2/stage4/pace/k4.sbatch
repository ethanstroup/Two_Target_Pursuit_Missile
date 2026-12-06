#!/bin/bash
#SBATCH -J s4_k4
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c24 --mem=128G
#SBATCH -t 20:00:00
#SBATCH -o logs/%x-%j.out
# Test K4 (tests/CRITERIA.md Part 9): the custom kernel against hj_reachability 0.7.0 doing the same
# 6D solve (ref_hjr.py), G20, full domain, float64, both on the CPU, sets {a} and {a,b,c,e}, to
# tau = 2, compared at every interval end.  hj_reachability needs about 30 GB at G20 in float64.
# Measured (job 16732983): hj_reachability about 6.4 h per set to tau = 2 ({a}: 23,086 s), the kernel
# about 13 min ({a}: 759 s); both sets take about 14 h, hence 20 h.  One set alone:
#     AE8900_K4_SETS=abce sbatch k4.sbatch
# Needs the M5 field (T10 stack) in $AE8900_M5_OUT for {a,b,c,e}.  Records: $WORK/tests_k4_<job>/.
#     sbatch k4.sbatch
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
export AE8900_STAGE4_RESULTS=$WORK/tests_k4_$SLURM_JOB_ID
python $REPO/layer2/stage4/tests/run_tests.py K4
