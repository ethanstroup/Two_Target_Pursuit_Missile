# Sourced by every Stage 1 prerequisite job.  Repo in home, outputs in scratch (PACE_Setup section 3).
module load miniforge/24.3.0
conda activate hji
export REPO=$HOME/Two_Target_Pursuit_Missile
export WORK=$HOME/scratch/ae8900_layer2_stage1
export LAYER1_POLE=1
export PYTHONUNBUFFERED=1
mkdir -p "$WORK"
cd "$WORK"
python -c "import jax, hj_reachability as hj; print('jax', jax.__version__, 'devices', jax.devices())"
