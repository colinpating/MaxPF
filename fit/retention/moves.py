"""As-of team changes from dated draft and trade files and public NFL offseason reports."""

from pathlib import Path
import os, re, urllib.request
import pandas as pd
from bs4 import BeautifulSoup
from expert import clean
from build import RAW

R = Path(os.environ.get("ROLES", "/tmp/maxpf-retention"))
TEAMS = dict(
    zip(
        "Cardinals Falcons Ravens Bills Panthers Bears Bengals Browns Cowboys Broncos Lions Packers Texans Colts Jaguars Chiefs Raiders Chargers Rams Dolphins Vikings Patriots Saints Giants Jets Eagles Steelers 49ers Seahawks Buccaneers Titans Commanders".split(),
        "ARI ATL BAL BUF CAR CHI CIN CLE DAL DEN DET GB HOU IND JAX KC LV LAC LA MIA MIN NE NO NYG NYJ PHI PIT SF SEA TB TEN WAS".split(),
    )
)
TEAMS.update(Redskins="WAS", Team="WAS")
NORMAL = dict(
    STL="LA",
    SD="LAC",
    OAK="LV",
    GNB="GB",
    KAN="KC",
    TAM="TB",
    SFO="SF",
    SDG="LAC",
    NWE="NE",
    NOR="NO",
    LAR="LA",
    LVR="LV",
    JAC="JAX",
    WSH="WAS",
)


def get(path):
    target = R / path.split("/")[-1]
    if not target.exists():
        url = "https://github.com/nflverse/nflverse-data/releases/download/" + path
        with urllib.request.urlopen(url, timeout=90) as src:
            target.write_bytes(src.read())
    return pd.read_parquet(target)


def signings():
    rows = []
    for url in Path(__file__).with_name("sources.txt").read_text().splitlines():
        year = int(url.split("/")[-1][:4])
        path = R / f"fa{year}"
        if not path.exists():
            with urllib.request.urlopen(url, timeout=60) as src:
                path.write_bytes(src.read())
        page = BeautifulSoup(path.read_text(), "html.parser")
        assert page.select("time") and all(x["datetime"][:10] <= f"{year}-08-31" for x in page.select("time"))
        team = None
        seen = set()
        for node in page.select("h3,div.body-1-sans,p,li"):
            title = " ".join(node.get_text(" ", strip=True).replace("\ufeff", "").split())
            if node.name in ("h3", "div"):
                if year in (2020, 2021) and node.name == "div" and not title and team == "PHI":
                    title = "Washington Team"
                if title and title.split()[-1] in TEAMS:
                    team = TEAMS[title.split()[-1]]
                    seen.add(team)
                continue
            if team is None:
                continue
            if year <= 2020:
                m = re.match(r"^([^,:]{2,36})\s*,\s*(QB|RB|WR|TE)\s*:", title)
                if not m:
                    continue
                name, pos = m.groups()
            else:
                m = re.match(r"^(QB|RB|TE|WR)\s+([^:]{2,36}):", title)
                if not m:
                    continue
                pos, name = m.groups()
            if not re.search(r"sign|agreed|extension|franchise|acquired|trade|return|tender", title, re.I):
                continue
            rows.append(dict(t=year - 1, team=team, pos=pos, key=clean(name.strip()), name=name.strip()))
        assert seen == set(TEAMS.values())
        print(year, len(seen), sum(a["t"] == year - 1 for a in rows), set(TEAMS.values()) - seen)
    return pd.DataFrame(rows).drop_duplicates()


def context():
    picks = get("draft_picks/draft_picks.parquet")
    p = picks[picks.season.between(2011, 2025) & picks.position.isin(["QB", "RB", "TE", "WR"])].copy()
    p["team"] = p.team.replace(NORMAL)
    assert set(p.team) <= set(TEAMS.values())
    p["t"] = p.season - 1
    p["pos"] = p.position
    p["draft"] = ((301 - p.pick.clip(upper=300)) / 300) ** 5
    p["first"] = (p.pick <= 32).astype(float)
    p["high"] = (p.pick <= 10).astype(float)
    p.groupby(["t", "team", "pos"])[["draft", "first", "high"]].max().to_parquet(R / "draft.parquet")
    meta = pd.read_parquet(
        RAW / "players.parquet", columns=["gsis_id", "pfr_id", "display_name"]
    ).drop_duplicates("gsis_id")
    trade = get("trades/trades.parquet")
    trade = trade[trade.pick_season.isna() & trade.pfr_id.notna()].copy()
    dt = pd.to_datetime(trade.trade_date)
    trade["t"] = dt.dt.year - 1
    trade = trade[(dt.dt.month <= 8) & trade.t.between(2010, 2024)].sort_values("trade_date")
    trade["player_id"] = trade.pfr_id.map(
        meta.dropna(subset="pfr_id").drop_duplicates("pfr_id").set_index("pfr_id").gsis_id
    )
    trade["team"] = trade.received.replace(NORMAL)
    base = pd.read_parquet(Path(os.environ["OUT"]) / "panel.parquet")
    base = base[base.h == 1][["t", "player_id", "pos"]]
    base["key"] = base.player_id.map(meta.set_index("gsis_id").display_name).fillna("").map(clean)
    k = ["pos", "key", "t"]
    fa = signings()
    n = fa.groupby(k).team.nunique()
    f = fa.set_index(k).loc[n[n == 1].index].reset_index().drop_duplicates(k)
    signed = base[~base.duplicated(k, False)].merge(f, on=k, validate="1:1")
    updates = [signed, trade.dropna(subset="player_id")]
    depth = get("depth_charts/depth_charts_2025.parquet")
    depth = depth[depth.dt < "2025-09-01"].copy()
    depth = depth[depth.dt == depth.dt.max()]
    print("August depth", len(depth), depth.dt.max(), depth.team.nunique())
    updates.append(depth.rename(columns={"gsis_id": "player_id"}).assign(t=2024))
    moves = pd.concat(
        [j[["player_id", "team", "t"]].dropna() for j in updates], ignore_index=True
    ).drop_duplicates(["player_id", "t"], keep="last")
    moves["team"] = moves.team.replace(NORMAL)
    print("signings", len(signed), "trade", len(trade), "teams", set(moves.team) - set(TEAMS.values()))
    moves.to_parquet(R / "moves.parquet")


if __name__ == "__main__":
    context()
