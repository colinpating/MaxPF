"""Local benchmark only. Consume the public dated FF Today regular-season tables."""

import json
import re
import html
import unicodedata

import pandas as pd
from build import OUT, RAW
from evaluate import scores, ARMS
from model import reception_points

DATES = {2022: "9/5/2022", 2023: "9/7/2023", 2024: "9/2/2024", 2025: "8/31/2025"}
POS_IDS = {"RB": 20, "WR": 30, "TE": 40}


def read_page(path, pos, year):
    text = path.read_text(encoding="latin1")
    assert f"Updated: {DATES[year]}" in text
    rows = []
    for tr in re.split("</TR>", text, flags=re.I):
        if "/stats/players/" not in tr:
            continue
        m = re.search("/stats/players/([0-9]+)/[^>]*>([^<]+)</A>", tr, re.I)
        name = html.unescape(m[2])
        vals = [
            re.sub("<[^>]*>", "", x).strip()
            for x in re.findall("<td[^>]*>(.*?)</td>", tr[m.end() :], re.S | re.I)
        ]
        team = vals[0]
        numbers = [float(v.replace(",", "")) for v in vals[2:-1]]
        if pos == "TE":
            assert len(numbers) == 3
            numbers += [0, 0, 0]
        assert len(numbers) == 6, (path, name, vals)
        if pos == "RB":
            numbers = numbers[3:] + numbers[:3]
        catches, receiving, rtd, attempts, rushing, ctd = numbers
        rows.append(
            dict(
                t=year - 1,
                pos=pos,
                expert_id=m[1],
                name=name,
                team=team,
                catches=catches,
                yards=receiving + rushing,
                tds=rtd + ctd,
            )
        )
    assert len(rows) == text.count("/stats/players/") > 0
    return rows


def clean(name):
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"\s+(jr\.?|sr\.?|ii|iii|iv|v)$", "", name)
    return re.sub("[^a-z]", "", name)


def expert():
    rows = []
    for year in DATES:
        for pos, p in POS_IDS.items():
            for page in range(3 if p == 30 else 2):
                rows += read_page(OUT / f"fft_{year}_{p}_{page}", pos, year)
    d = pd.DataFrame(rows)
    assert not d.duplicated(["t", "expert_id"]).any()
    d["key"] = d.name.map(clean).replace(
        {"kennethgainwell": "kennygainwell", "jodyfortson": "josephfortson", "scottymiller": "scottmiller"}
    )
    return d


def consensus():
    # Private aggregate benchmarking only. The 2023 archive is dated after that season.
    rows = []
    for year, date in {2022: "Sep 8, 2022", 2024: "Sep 4, 2024", 2025: "Sep 3, 2025"}.items():
        for pos in POS_IDS:
            path = OUT / f"{pos.lower()}{year%100}"
            d = json.JSONDecoder().raw_decode(path.read_text().split("window.FP.reportConfig = ")[1])[0]
            assert d["title"] == f"Fantasy Football Projections ({year})"
            assert d["subtitle"] == f"Consensus last updated {date}"
            assert any(x["id"] == "week" and x["selected"] == "draft" for x in d["filters"])
            assert len(d["table"]["rows"]) == 10
            for x in d["table"]["rows"]:
                rows.append(
                    dict(
                        pos=pos,
                        t=year - 1,
                        expert_id=x["id"],
                        key=clean(x["player"]["name"]),
                        catches=x["rec_att"],
                        yards=x["rec_yds"] + x.get("rush_yds", 0),
                        tds=x["rec_tds"] + x.get("rush_tds", 0),
                        fumbles=x["fumbles"],
                    )
                )
    return pd.DataFrame(rows)


def match(z, expert_data):
    info = pd.read_parquet(RAW / "players.parquet", columns=["display_name", "gsis_id"])
    z = z.copy()
    z["key"] = z.player_id.map(info.drop_duplicates("gsis_id").set_index("gsis_id").display_name).map(clean)
    keys = ["pos", "key", "t"]
    a = z.drop_duplicates(keys + ["player_id"])
    dup = a.duplicated(keys, keep=False)
    print("duplicate model keys", a.loc[dup, "key"].unique())
    z = z[~z.key.isin(a.loc[dup, "key"])]
    assert not expert_data.duplicated(keys).any()
    out = z.merge(expert_data, on=keys, validate="many_to_one")
    assert out.groupby(["expert_id"]).player_id.nunique().max() == 1
    print("from", len(expert_data), "matched", len(out) // 2)
    assert out.groupby("player_id").expert_id.nunique().max() == 1
    return out


def run(source, filename):
    z = pd.read_parquet(OUT / "pred.parquet")
    d = match(z[(z.t >= 2021) & (z.h == 1)], source())
    assert not d.duplicated(["t", "league", "player_id"]).any()
    p = d.yards * 0.1 + 6 * d.tds + d.catches * reception_points(d) - 2 * d.get("fumbles", 0)
    d["expert"] = (p / 17 - d.lv).clip(lower=0) * 16
    d["common"] = (p / 17 - d.lv).clip(lower=0) * d.gamehat
    d["weight"] = 1.0
    tab = scores(d, ARMS + ["expert", "common"], True)
    print(tab.loc[tab.base == 0, tab.columns[:14]].round(3).to_string(index=False))
    tab.to_csv(OUT / filename, index=False)


if __name__ == "__main__":
    run(expert, "benchmark.csv")
    run(consensus, "consensus.csv")
