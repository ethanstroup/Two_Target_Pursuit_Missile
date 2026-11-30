# Sourced by every Stage 4 job.  Repo in home, outputs in scratch (PACE_Setup section 3).
# Environment s4 (install_env.sbatch): conda packages numba + numba-cuda + CUDA 12 libraries, then
# hj_reachability by pip.  Kept apart from hji so a conda install cannot disturb hji's pip JAX.
module load miniforge/24.3.0
conda activate s4
export REPO=$HOME/Two_Target_Pursuit_Missile
export WORK=$HOME/scratch/ae8900_layer2_stage4
export PYTHONUNBUFFERED=1
# The M5 continuation field (VRAsnap_101x102_T10_pole.npz and m5_101x102_T10_pole.json) is not in git
# (m5_out/ is ignored).  Copy both from the laptop's layer1/M5/m5_out/m5_out_V1_pole/ to this folder.
# config.M5_OUT reads AE8900_M5_OUT.  (Rebuilt 2026-11-28 after the Part 2 copy was overwritten.)
export AE8900_M5_OUT=${AE8900_M5_OUT:-$WORK/m5_out_V1_pole}
mkdir -p "$WORK" "$AE8900_M5_OUT"
