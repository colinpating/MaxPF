#!/bin/bash
# From the MaxPF root. RAW points to the Week 14 nflverse cache.
set -eu
dest=${1:?private scratch directory}
mkdir -p "$dest/raw" "$dest/vintage/fit/lifetime"
for file in "$RAW"/*.parquet; do
   if [ ! -e "$dest/raw/${file##*/}" ]; then ln -s "$file" "$dest/raw/"; fi
done
for y in {1999..2007}; do
    name=stats_player_week_$y.parquet
    if [ ! -e "$dest/raw/$name" ]; then
      curl -fsSL "https://github.com/nflverse/nflverse-data/releases/download/stats_player/$name" -o "$dest/raw/$name.part"
      mv "$dest/raw/$name.part" "$dest/raw/$name"
    fi
done
# Last locally available snapshot of the archived replay engine. Verify 2015 first.
git archive e3a55e4 maxpf fit/history.py fit/calibrate_levels.py fit/leagues | tar -xf - -C "$dest/vintage"
cp fit/lifetime/replay.py "$dest/vintage/fit/lifetime/"
[ -e "$dest/vintage/raw" ] || ln -s "$(realpath "$dest/raw")" "$dest/vintage/raw"
for lg in sf 1qb; do
    python "$dest/vintage/fit/lifetime/replay.py" "$dest/vintage" "$lg" {2015..2005}
done
