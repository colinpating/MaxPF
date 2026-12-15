#!/usr/bin/env bash
# Run from the MaxPF checkout. Requires the standard packages, LightGBM and scikit-learn.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/fit/ktc:$PWD/fit:$PWD"
export OMP_WAIT_POLICY=PASSIVE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
mkdir -p /tmp/nfl/{raw,ktc}
python - <<'PY'
from download import REL, EP, get
import time
def fetch(url, path):
    for i in range(3):
        try:
            return get(url, path)
        except OSError:
            if i == 2:
                raise
            time.sleep(2)
out = '/tmp/nfl/raw'
for source, name in [('players/players','players'), ('schedules/games','sched')]:
    fetch(f'{REL}/{source}.parquet', f'{out}/{name}.parquet')
for year in range(2012, 2027):
    for base, prefix in [(REL + '/stats_player', 'stats_player_week'), (EP, 'ep_weekly')]:
        filename = f'{prefix}_{year}.parquet'
        fetch(f'{base}/{filename}', f'{out}/{filename}')
PY
python -u fit/window_inputs.py "$1" --week=17
mode=${3:-all}
if [[ "$mode" != "swaps" ]]; then python -u fit/window_eval.py "$1" "$2"; fi
if [[ "$mode" != "rosters" ]]; then python -u fit/window_trades.py "$1"; fi
