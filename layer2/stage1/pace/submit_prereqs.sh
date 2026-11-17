#!/bin/bash
# Submit the Stage 1 prerequisites from this folder:  bash submit_prereqs.sh [fine]
# Outputs land in ~/scratch/ae8900_layer2_stage1/m5_out/.  Copy the coarse ones to the laptop's
# layer1/M5/m5_out/m5_out_V1_pole/ (VRAsnap_101x102_T12_pole.npz, m5_101x102_T12_pole.json, VCO*).
cd "$(dirname "$0")"
mkdir -p logs
sbatch ra_T12_101x102.sbatch
sbatch tube_ell1_101x102.sbatch
if [ "$1" = "fine" ]; then sbatch ra_T12_201x204.sbatch; fi
squeue -u "$USER"
