#!/bin/bash
#SBATCH -J s4_bench_cpu
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -N1 -c24 --mem=128G
#SBATCH -t 01:00:00
#SBATCH -o logs/%x-%j.out
# Benchmark (decisions doc section 9) on a 24-core CPU node: G30 and G42, half domain, set {a}.
# 3 warm-up substeps, then 50 timed at G30 and 10 at G42 (a G42 substep is about a minute here, and
# embers may preempt after an hour).  Results: $WORK/bench/bench.jsonl.  No continuation field needed.
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
lscpu | grep -E "Model name|^CPU\(s\)"
python $REPO/layer2/stage4/pace/bench.py --device cpu --grid G30 --layout half --timed 50
python $REPO/layer2/stage4/pace/bench.py --device cpu --grid G42 --layout half --timed 10
