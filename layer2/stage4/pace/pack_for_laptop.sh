#!/bin/bash
# Packs what the laptop keeps of Stage 4 into one tar, $WORK/.pull/to_laptop.tar.  Run on a PACE login
# node by the laptop's pull_from_pace.py (over ssh), or by hand:
#     bash ~/Two_Target_Pursuit_Missile/layer2/stage4/pace/pack_for_laptop.sh [SINCE]
# The tar holds paths relative to the laptop's layer2/stage4/:
#     data/...          everything in $WORK (~/scratch/ae8900_layer2_stage4/) except the solver arrays
#                       (*.npy: snapshots, checkpoints, the tau = 0 caches), the M5 field copy
#                       (m5_out_V1_pole/) and .pull/ itself
#     pace/logs/...     the SLURM logs ($REPO/layer2/stage4/pace/logs/)
#     data/.last_pull   when this packing started (seconds since 1970); the laptop passes it back as SINCE
# SINCE (seconds since 1970, default 0): only files modified after it.
set -eo pipefail
WORK=${WORK:-$HOME/scratch/ae8900_layer2_stage4}              # as common.sh
LOGS=${LOGS:-$HOME/Two_Target_Pursuit_Missile/layer2/stage4/pace/logs}
SINCE=${1:-0}
[[ $SINCE =~ ^[0-9]+$ ]] || { echo "SINCE must be seconds since 1970, got '$SINCE'" >&2; exit 2; }
OUT=$WORK/.pull
TAR=$OUT/to_laptop.tar
mkdir -p "$OUT"
NOW=$(date +%s)
NEWER=()
[ "$SINCE" -gt 0 ] && NEWER=(-newermt "@$SINCE")

cd "$WORK"
find . \( -path ./.pull -o -path ./m5_out_V1_pole \) -prune -o -type f ! -name '*.npy' "${NEWER[@]}" -print0 \
    > "$OUT/data.list"
tar -cf "$TAR" --null -T "$OUT/data.list" --transform 's,^\./,data/,'
n_data=$(tr -cd '\0' < "$OUT/data.list" | wc -c)

n_logs=0
if [ -d "$LOGS" ]; then
    cd "$LOGS/.."
    find logs -type f "${NEWER[@]}" -print0 > "$OUT/logs.list"
    tar -rf "$TAR" --null -T "$OUT/logs.list" --transform 's,^,pace/,'
    n_logs=$(tr -cd '\0' < "$OUT/logs.list" | wc -c)
fi

echo "$NOW" > "$OUT/last_pull"
tar -rf "$TAR" -C "$OUT" --transform 's,^last_pull$,data/.last_pull,' last_pull
echo "packed $n_data data files and $n_logs logs$( [ "$SINCE" -gt 0 ] && echo " changed since $(date -d "@$SINCE" '+%Y-%m-%d %H:%M')" ): $TAR ($(du -h "$TAR" | cut -f1))"
