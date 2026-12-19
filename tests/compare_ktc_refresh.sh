#!/usr/bin/env bash
# Slow, optional regression check against the pre-rollover master. Both runs must
# finish on the same Phoenix day. Inputs are read-only. Use a 2026 in-season cut.
set -euo pipefail
[[ $# == 3 ]] || { echo "usage: $0 RAW_DIR LATEST_JSON KTC_CSV" >&2; exit 2; }
raw=$(realpath "$1")
LATEST=$(realpath "$2")
prices=$(realpath "$3")
repo=$(cd "$(dirname "$0")/.." && pwd)
scratch=$(mktemp -d /tmp/redux-comparison.XXXXXXXX)
trap 'rm -rf "$scratch"' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE PYTHONHASHSEED=0
cd "$repo"
mkdir "$scratch/maxpf" "$scratch/work"
git archive d818715 | tar -x -C "$scratch/maxpf"
K=$scratch/maxpf/fit/ktc
W=$scratch/work
PROS=$scratch/nfl-prospect-model
ln -s "$repo/../nfl-prospect-model" "$PROS"
ln -s "$raw" "$scratch/raw"

# Replace only the archived control's absolute input/output paths. Start at
# its first step after downloads. Keep its original page builder and summary.
(
  cd "$W"
  sed -i "s|/home/claude/|$scratch/|g; s|/tmp/nfl/raw|$scratch/raw|g; s|/tmp/nfl/ktc|$W|g" "$K"/*.py
  export RAW="$raw" KTC_FILE=$W/ktc.csv
  cp "$prices" "$KTC_FILE"
  cp "$K/current/roster_titles.json" previous_roster_titles.json
  log() { echo "master $*"; }
  sed -n '/^log "prospect values/,$p' "$K/refresh.sh" > steps.sh
  test -s steps.sh
  REPO=$scratch/maxpf; source ./steps.sh
)
bash fit/ktc/refresh.sh --offline "$raw" "$LATEST" "$prices" "$scratch/candidate"
files=("$K"/current/*.* "$K"/current/desk/*.json "$K"/season_age_{sf,1qb}.json)
[[ ${#files[@]} == 18 ]]
for file in "${files[@]}"; do
  rel=${file#"$K/"}
  cmp "$file" "$scratch/candidate/${rel#current/}"
done
echo "All 18 files are byte-identical."
cat "${files[@]}" | sha256sum
