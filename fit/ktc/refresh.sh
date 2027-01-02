#!/usr/bin/env bash
# Weekly trade prices for both leagues. See SCHEDULE.md.
# Use Node 18+ and the existing sibling prospect checkout.
set -euo pipefail
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
K=$REPO/fit/ktc
W=/tmp/nfl/ktc                  # work folder: the scripts read and write their files here
SRC=/tmp/nfl/src                # other repos' files: the hub's rosters, the KTC scrape (data only, never run)
PROS=$(python3 -I "$REPO/tools/prospect_path.py")
export PROSPECT_ROOT="$PROS"
log() { echo "[$(date -u +%H:%M:%S)] $*"; }

[ -d "$PROS/outputs" ] || { echo "Missing $PROS/outputs. Set PROSPECT_ROOT to the built prospect checkout." >&2; exit 2; }
mkdir -p "$W" "$SRC" "$K/current"
cd "$W"
rm -f "$W/previous_roster_titles.json"
if [ -f "$K/current/roster_titles.json" ]; then cp "$K/current/roster_titles.json" "$W/previous_roster_titles.json"; fi

node --version
log "python packages"
python3 -c "import numpy, pandas, scipy, sklearn, pyarrow" 2>/dev/null \
  || pip install -q --break-system-packages numpy pandas scipy scikit-learn pyarrow

log "nflverse data (this season's files fresh)"
python3 -I "$REPO/fit/download.py" /tmp/nfl/raw 2008 2026 --fresh --qb-history --skip-ep
python3 -I "$REPO/fit/ev/download.py" /tmp/nfl/raw 2026
NFL_CAPTURE=$(date -u +%Y-%m-%dT%H:%M:%SZ)
log "2026 through (week, games): $(python3 "$K/nflweek.py")"

log "rosters and draft-slot odds: the MaxPF page's latest.json (vibe-projects-hub, refreshed Tuesdays)"
rm -rf "$SRC/hub"
GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/colinpating/vibe-projects-hub "$SRC/hub"
LATEST=$SRC/hub/maxpf/data/latest.json
python3 -I -c "import json,sys; D=json.load(open(sys.argv[1])); assert len(D['leagues']) == 2 and all(not L.get('error') for L in D['leagues']), [L.get('error') for L in D['leagues']]; print('  rosters generated', D['generated'])" "$LATEST"

log "KTC's lists (flamjammy/dynastykit-ktc-scraper, scraped twice a day)"
rm -rf "$SRC/ktc"
GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/flamjammy/dynastykit-ktc-scraper "$SRC/ktc"
if python3 -I "$K/ktc_lists.py" "$SRC/ktc/docs/ktc_sf.csv" "$SRC/ktc/docs/ktc_1qb.csv" "$W/ktc.csv" \
   && python3 -I -c "import pandas as pd,sys; from datetime import datetime,timezone; t=pd.Timestamp(pd.read_csv(sys.argv[1]).scraped.iloc[0]); a=(datetime.now(timezone.utc)-t).days; print('  scrape', a, 'days old'); sys.exit(a > 4)" "$W/ktc.csv"; then
  export KTC_FILE=$W/ktc.csv
else
  cp "$K/current/ktc.csv" "$W/ktc.csv"
  export KTC_FILE=$W/ktc.csv
  echo "  KTC: the scrape is missing, broken or more than 4 days old; keeping the last good list (scraped $(python3 -I -c "import pandas as pd; print(pd.read_csv('$W/ktc.csv').scraped.iloc[0])"))"
fi

log "prospect values for the four most recent classes (the prospect model's outputs)"
python3 "$K/prospect_recent.py" "$PROS" "$W/prospect_recent.csv"
python3 -I "$REPO/fit/prize_trades/draft_scale.py" "$W" "$PROS"
export PROSPECTS_FILE=$W/prospect_recent.csv
AS_OF=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)

log "player identities and recent game counts"
python3 -I "$K/player_metadata.py" "$W/player_metadata.csv"
log "price players once per league"
python3 "$K/one_method.py" sf "$W/dynasty_title.csv" --metadata "$W/player_metadata.csv"
python3 "$K/one_method.py" 1qb "$W/dynasty_title_1qb.csv" --metadata "$W/player_metadata.csv"
# who has a new team or a new rival since the published prices, for the summary
python3 "$K/team_signs.py" "$W" "$K/current"
# quarterbacks who won't start next season, once qb_starters.csv is here (README, "A quarterback's own job"). No list, no change
python3 "$K/next_starters.py" "$W"
# what builds each price, for the Desk's player pages. Display only: without it the pages leave the chart out
log "what builds each price"
rm -f "$W/price_steps.json"
python3 "$K/price_steps.py" "$W" || { echo "  price steps: skipped, see the error above"; rm -f "$W/price_steps.json"; }

log "draft picks"
python3 "$K/pick_values.py" "$LATEST" "$K/rookie_ranks_2021-2025.csv" "$W/pick_values.json"

log "KTC against the projections"
python3 "$K/compare_ktc.py" --league sf
python3 "$K/compare_ktc.py" --league 1qb

log "Dynasty Desk roster and trade inputs"
python3 "$K/roster_titles.py" "$LATEST" "$W/roster_titles.json"
PREV=$W/previous_roster_titles.json; [ -f "$PREV" ] || PREV=-
python3 "$K/refresh_summary.py" "$PREV" "$W/roster_titles.json" > "$W/summary.txt" || { cat "$W/summary.txt"; exit 1; }
cat "$W/team_signs.txt" "$W/next_starters.txt" >> "$W/summary.txt"

python3 -I "$K/display.py" "$W"
log "review market disagreements before generating recommendations"
python3 -I "$K/disagreement.py" "$W" "$LATEST" "$K/current/desk"
mkdir -p "$W/desk"
cp "$W"/flags-{sf,1qb}.json "$W/desk/"
grep -E '^## |^- New ' "$W/FLAGS.md"
node "$K/page/desk.cjs" "$W/roster_titles.json" "$LATEST" "$W/desk"
# The calendar gate runs before the release is archived or current/ is touched.
if [ -n "${REDUX_PRIOR_ROOT:-}" ]; then
  cp "$K/current/calendar.json" "$W/previous_calendar.json"
  export REDUX_BRIDGE="$W/prior-bridge.json"
  python3 -I "$REDUX_PRIOR_ROOT/fit/ktc/reprice.py" "$W" "$LATEST" "${REDUX_ARCHIVE:-$K/archive}" "$REDUX_BRIDGE"
fi
python3 -I "$K/asof.py" "$W" "$LATEST" /tmp/nfl/raw "${REDUX_ARCHIVE:-$K/archive}" "$AS_OF" "$NFL_CAPTURE"
for f in ktc.csv prospect_recent.csv draft_scale.json dynasty_title.csv dynasty_title_1qb.csv pick_values.json ktc_vs_dynasty_title.csv \
         ktc_vs_dynasty_title_1qb.csv roster_titles.json summary.txt calendar.json display.json FLAGS.md; do
  cp "$W/$f" "$K/current/$f"
done
if [ -f "$W/price_steps.json" ]; then cp "$W/price_steps.json" "$K/current/"; else rm -f "$K/current/price_steps.json"; fi
mkdir -p "$K/current/desk"
cp "$W"/desk/{insights,trades,needs,flags}-{sf,1qb}.json "$K/current/desk/"
log "done"
cat "$W/summary.txt"
