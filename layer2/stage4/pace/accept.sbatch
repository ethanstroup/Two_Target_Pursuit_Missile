#!/bin/bash
#SBATCH -J s4_accept
#SBATCH -A gts-jmcnabb3
#SBATCH -q inferno
#SBATCH -N1 -c4 --mem=96G
#SBATCH -t 08:00:00
#SBATCH -o logs/%x-%j.out
# The Stage 4 acceptance tests (tests/CRITERIA.md Part 6), each in its own process via run_tests.py,
# on the G42 and G30 production snapshots.  Results: $WORK/tests_accept_<job>/ (one JSON and log per
# test, and RESULTS.md); intermediate numbers in $WORK/accept/.
#     sbatch accept.sbatch L1 A1 A2 A3 A4 E123 PRED      now (needs the inputs below)
#     sbatch accept.sbatch A6                            after certify.sbatch G30 and G42 have written
#                                                        $WORK/certify_G30.json and certify_G42.json
#     sbatch accept.sbatch A7                            after the tau-convergence runs ({a,b}, {a,c} to 12)
# Inputs beyond the snapshots, not in git:
#   $AE8900_M5_OUT: VRAsnap_101x102_T12_pole.npz + m5_101x102_T12_pole.json, and the three tubes
#     VCOsnap_ell1_101x102_T12_pole.npz, VCOsnap_vra1_101x102_T6_pole.npz, VCOsnap_negvra2_101x102_T6_pole.npz
#     with their vco_*_pole.json files (A1, A4, PRED);
#   $REPO/layer2/stage2/stage2_out/stage2_101x102_sample.npz (E123, PRED).
# Memory: E123 and PRED load one 25 GB G42 array at a time; A4 runs Stage 1 on 1e6 states.
set -eo pipefail
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
export AE8900_STAGE4_RESULTS=$WORK/tests_accept_$SLURM_JOB_ID
[ $# -gt 0 ] || { echo "usage: sbatch accept.sbatch <test> [<test> ...]  (L1 A1 A2 A3 A4 A6 A7 E123 PRED)"; exit 2; }
for f in VRAsnap_101x102_T12_pole.npz m5_101x102_T12_pole.json VCOsnap_ell1_101x102_T12_pole.npz \
         vco_ell1_101x102_T12_pole.json VCOsnap_vra1_101x102_T6_pole.npz vco_vra1_101x102_T6_pole.json \
         VCOsnap_negvra2_101x102_T6_pole.npz vco_negvra2_101x102_T6_pole.json; do
  [ -f "$AE8900_M5_OUT/$f" ] || echo "warning: missing $AE8900_M5_OUT/$f (A1, A4 and PRED need it)"
done
[ -f "$REPO/layer2/stage2/stage2_out/stage2_101x102_sample.npz" ] || echo "warning: missing the Stage 2 sample (E123, PRED need it)"
python $REPO/layer2/stage4/tests/run_tests.py "$@"
