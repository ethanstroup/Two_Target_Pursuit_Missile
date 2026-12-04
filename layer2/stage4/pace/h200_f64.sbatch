#!/bin/bash
#SBATCH -J s4_h200_f64
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -p gpu-h200
#SBATCH --gres=gpu:h200:1
#SBATCH -N1 -c8 --mem=128G
#SBATCH -t 01:30:00
#SBATCH -o logs/%x-%j.out
# Float64 on an H200 (decisions doc section 9, "Precision and grids"), one job:
#   1. test G2 (tests/CRITERIA.md, Part 3): the float64 build on the GPU against the float64 CPU
#      build, and K2 and K3 repeated on the GPU in float64 to tau = 2.  About 30 min.
#   2. benchmark, float64, half domain, set {a}: G30 and G42 (G42 holds 4 arrays of 25 GB on the card,
#      101 GB, so it needs the H200; the host builds 2 of them first, about 51 GB).  About 10 min.
# gpu-h200 allows at most 8 CPUs per GPU (sbatch refuses -c16, 2026-11-30).
# First job on the H200 nodes (RHEL 9), so it also shows whether s4 runs there.  inferno, not embers:
# it may pass the one-hour preemption point (cost about $1).  Needs the M5 field in $AE8900_M5_OUT.
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
export AE8900_STAGE4_RESULTS=$WORK/tests_g2_$SLURM_JOB_ID
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
cat /etc/redhat-release 2>/dev/null || true
python $REPO/layer2/stage4/tests/run_tests.py G2 || echo "*** G2 did not pass (see above); the benchmarks still run"
python $REPO/layer2/stage4/pace/bench.py --device gpu --grid G30 --layout half --dtype float64 --timed 50
python $REPO/layer2/stage4/pace/bench.py --device gpu --grid G42 --layout half --dtype float64 --timed 50
echo "G2 results: $AE8900_STAGE4_RESULTS   benchmark lines: $WORK/bench/bench.jsonl"
