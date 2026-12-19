#!/usr/bin/env bash
# The trade check's weekly refresh (Colin, Nov 30, 2026: "add a regular refresh with the rest"): the latest NFL games,
# rosters and draft-slot odds, prospect values and KTC values; the projections refitted on them, the page rebuilt.
#
# Requires Node 18+ for the shared lineup calculator and six public current/desk JSON files.
# Needs sibling maxpf and nfl-prospect-model clones. Online mode downloads all other inputs.
#
# Writes the record to fit/ktc/current/ (ktc.csv, prospect_recent.csv, pick_values.json, dynasty_title.csv,
# dynasty_title_1qb.csv, ktc_vs_dynasty_title*.csv, roster_titles.json, index.html, summary.txt) and the fitted
# season-by-age correction to fit/ktc/season_age_<league>.json. The page to publish is fit/ktc/current/index.html; the
# note for Colin is fit/ktc/current/summary.txt. Exits non-zero, with current/ left as the last good build's, if any
# step or the final check (refresh_summary.py) fails.
#
# usage: bash fit/ktc/refresh.sh [--offline RAW LATEST KTC_CSV NEW_OUTPUT_DIR]
set -euo pipefail
export OMP_WAIT_POLICY=${OMP_WAIT_POLICY:-PASSIVE}
K=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd "$K/../.." && pwd)
PROS=$(dirname "$REPO")/nfl-prospect-model
PINNED=
RAW=/tmp/nfl/raw
DEST=$K/current
AGE_DEST=$K
if (( $# )); then
  [[ $# == 5 && $1 == --offline ]] || { echo "usage: $0 [--offline RAW LATEST KTC_CSV NEW_OUTPUT_DIR]"; exit 2; }
  RAW=$(realpath "$2")
  LATEST=$(realpath "$3")
  PINNED=$(realpath "$4")
  mkdir "$5"  # refuse to replace a snapshot in offline mode
  DEST=$(realpath "$5")
  AGE_DEST=$DEST
fi
export RAW
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
export KTC_WORK=$W KTC_AGE_DIR=$W
SRC=$W/src
log() { echo "[$(date -u +%H:%M:%S)] $*"; }

[ -d "$PROS/outputs" ] || { echo "missing $PROS: clone colinpating/nfl-prospect-model there"; exit 2; }
[ -d "$K" ] || { echo "missing $K: clone colinpating/maxpf to $REPO"; exit 2; }
mkdir -p "$SRC" "$DEST"
cd "$W"
rm -f "$W/previous_roster_titles.json"
if [ -f "$K/current/roster_titles.json" ]; then cp "$K/current/roster_titles.json" "$W/previous_roster_titles.json"; fi

node --version
log "python packages"
python3 -c "import numpy, pandas, scipy, sklearn, lightgbm, pyarrow, requests" 2>/dev/null \
  || pip install -q --break-system-packages numpy pandas scipy scikit-learn lightgbm pyarrow requests

if [[ -z ${PINNED:-} ]]; then
  log "nflverse data (season from the fresh schedule)"
  python3 -I "$REPO/fit/download.py" "$RAW" 2008 --scheduled --fresh
  log "rosters and draft-slot odds from MaxPF"
  GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/colinpating/vibe-projects-hub "$SRC/hub"
  LATEST=$SRC/hub/maxpf/data/latest.json
  log "KTC lists"
  GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/flamjammy/dynastykit-ktc-scraper "$SRC/ktc"
  if ! python3 -I "$K/ktc_lists.py" "$SRC/ktc/docs/ktc_sf.csv" "$SRC/ktc/docs/ktc_1qb.csv" "$W/ktc.csv" \
     || ! python3 -I -c "import pandas as pd,sys; from datetime import datetime,timezone; t=pd.Timestamp(pd.read_csv(sys.argv[1]).scraped.iloc[0]); a=(datetime.now(timezone.utc)-t).days; print('  scrape', a, 'days old'); sys.exit(a > 4)" "$W/ktc.csv"; then
    cp "$K/current/ktc.csv" "$W/ktc.csv"
    log "KTC unavailable or stale, kept the last good list"
  fi
else
  cp "$PINNED" "$W/ktc.csv"
fi
export KTC_FILE=$W/ktc.csv
python3 "$K/nflweek.py" "$LATEST"

log "prospect values for the four most recent classes (the prospect model's outputs)"
python3 "$K/prospect_recent.py" "$PROS" "$W/prospect_recent.csv"
export PROSPECTS_FILE=$W/prospect_recent.csv

log "projections: Super Dynasty"
# next season's expected week-1 quarterbacks, once jobs are clear in the offseason (qbjob_test.py; README, "A
# quarterback's own job"): every other QB is scaled down. No file, no change.
STARTERS_ARG=""
if [ -f "$K/qb_starters.csv" ]; then STARTERS_ARG="--starters=$K/qb_starters.csv"; log "  QB starters list: $K/qb_starters.csv"; fi
python3 "$K/dynasty_title.py" sf $STARTERS_ARG
log "projections: Die Nasty"
python3 "$K/dynasty_title.py" 1qb $STARTERS_ARG

# since Dec 17, 2026 (Colin): one aging method for every position replaces the season-by-season values; the old
# projections stay in old_tYYYY columns. To go back, drop these three lines.
log "one aging method, every position"
python3 "$K/one_method.py" sf "$W/dynasty_title.csv"
python3 "$K/one_method.py" 1qb "$W/dynasty_title_1qb.csv"

log "draft picks"
python3 "$K/pick_values.py" "$LATEST" "$K/rookie_ranks_2021-2025.csv" "$W/pick_values.json"

log "KTC against the projections"
python3 "$K/compare_ktc.py" --league sf --tep 0
python3 "$K/compare_ktc.py" --league 1qb

log "page"
python3 "$K/roster_titles.py" "$LATEST" "$W/roster_titles.json"
python3 "$K/page/build.py" "$W/roster_titles.json" "$W/index.html"
PREV=$W/previous_roster_titles.json; [ -f "$PREV" ] || PREV=-
python3 "$K/refresh_summary.py" "$PREV" "$W/roster_titles.json" > "$W/summary.txt" || { cat "$W/summary.txt"; exit 1; }

node "$K/page/desk.cjs" "$W/roster_titles.json" "$LATEST" "$W/desk"
for f in ktc.csv prospect_recent.csv dynasty_title.csv dynasty_title_1qb.csv pick_values.json ktc_vs_dynasty_title.csv \
         ktc_vs_dynasty_title_1qb.csv roster_titles.json index.html summary.txt; do
  cp "$W/$f" "$DEST/$f"
done
cp "$W"/season_age_{sf,1qb}.json "$AGE_DEST/"
mkdir -p "$DEST/desk"
cp "$W"/desk/{insights,trades,needs}-{sf,1qb}.json "$DEST/desk/"
log "done"
cat "$W/summary.txt"
