#!/bin/bash
#SBATCH -J s4_env
#SBATCH -A gts-jmcnabb3
#SBATCH -q embers
#SBATCH -N1 -c4 --mem-per-cpu=4G
#SBATCH -t 01:00:00
#SBATCH -o logs/%x-%j.out
# Build the Stage 4 environment s4 on a compute node (never the login node), then run the CPU unit
# tests U1-U3, U5 in it.  Conda packages first, pip last (PACE_Setup section 3).  No GPU needed here.
set -eo pipefail
module load miniforge/24.3.0
if conda env list | awk '{print $1}' | grep -qx s4; then
  echo "environment s4 already exists; to rebuild: conda env remove -n s4"; exit 1
fi
mamba create -y -n s4 -c conda-forge python=3.11 numpy scipy numba numba-cuda "cuda-version=12" cuda-nvcc cuda-nvrtc
conda activate s4
pip install "hj_reachability==0.7.0"
python - <<'PY'
import numpy, numba, jax, hj_reachability, sys
print('python', sys.version.split()[0], '| numpy', numpy.__version__, '| numba', numba.__version__,
      '| jax', jax.__version__, '| hj_reachability', hj_reachability.__version__)
try:
    import numba_cuda; print('numba-cuda', numba_cuda.__version__)
except Exception as e:
    print('numba-cuda import failed:', e)
PY
conda list | grep -E "^(numba|numba-cuda|cuda-version|cuda-nvcc|cuda-nvrtc|numpy) " || true
cd "$SLURM_SUBMIT_DIR" && source ./common.sh
export AE8900_STAGE4_RESULTS=$WORK/tests_cpu_$SLURM_JOB_ID
# A failing unit test (U3.3 is a recorded, accepted FAIL) must not fail this job: check_gpu.sbatch
# waits on it with afterok, which only means the environment was built.
python $REPO/layer2/stage4/tests/run_tests.py || echo "unit tests: at least one FAIL, see $AE8900_STAGE4_RESULTS/RESULTS.md (the environment is built)"
