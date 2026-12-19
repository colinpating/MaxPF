#!/bin/bash
# Use a fresh, private, durable cache. No league or manager data are needed.
set -euo pipefail
umask 077
: "${B:?point B at the archive cache outside the checkout}"
mkdir -p "$B"
cd "$B"
mkdir -p ktc public/{ktc,dp}
if [[ ! -d dp/.git ]]; then
    git -c pack.threads=1 clone --shallow-since=2018-01-01 --single-branch --filter=blob:none --no-checkout https://github.com/dynastyprocess/data.git dp
fi
if [[ ! -d board/.git ]]; then
    git clone --depth 1 --single-branch --filter=blob:none --no-checkout https://github.com/pstiehl/Dynasty-Football-Model.git board
fi
D=ef55ad9e0b600f51be1846cbe7e98ac5d287aca3
C=4543b3bf55c468b7ca02b56197e05b381f467194
git -C board cat-file -e "$C^{commit}" 2>/dev/null || git -C board fetch --depth 1 --filter=blob:none origin "$C"
git -C dp log "$D" --before=2026-01-01 --no-renames --raw --no-abbrev --format=%cs -- files/values.csv |awk '/^20/{d=$1}/^:/{print d,$4}' >val
git -C dp ls-tree -r "$D" files/archives/fantasypros |awk '/(dynasty-overall-|ecr_)/{print $4,$3}' >ranks
git -C dp log "$D" --before=2026-01-01 --no-renames --raw --no-abbrev --format=%cs -- files/db_playerids.csv |awk '/^20/{d=substr($1,1,7)}/^:/ && !r[d]++{print d,$4}' >ids
if [[ ! -e dp.fetched ]]; then
    { cat val ranks; grep -E '^[0-9]{4}-(02|06|10|12) ' ids; } |awk '{print $2}'|git -C dp -c pack.threads=1 fetch --no-tags --no-write-fetch-head --filter=blob:none origin --stdin
    touch dp.fetched
fi
git -C board ls-tree -r --name-only "$C" data/consensus/history/|grep 'ktc_values_202[0-5]'|while read -r f; do
    test -s "ktc/${f##*/}" || git -C board show "$C:$f" >"ktc/${f##*/}"
done
get() {
    if [[ ! -s $1 ]];then
        curl -fsSL --max-time 90 "$2" -o "$1.tmp"
        mv "$1.tmp" "$1"
        sleep 1
    fi
}
get public/dp/ids.csv "https://raw.githubusercontent.com/dynastyprocess/data/$D/files/db_playerids.csv"
get public/dp/db_fpecr.parquet "https://raw.githubusercontent.com/dynastyprocess/data/$D/files/db_fpecr.parquet"
sheet='https://docs.google.com/spreadsheets/d/1n5aqip8iFCpltO8deiS7q9m3u_dFvKTZpwzfZXVTpgs/export?format=csv&gid='
get public/ktc/sf.csv "${sheet}991742784"
get public/ktc/1qb.csv "${sheet}699541356"
