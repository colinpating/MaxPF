"""Local-only trade reconstruction. No Sleeper identifiers or asset records leave scratch."""

import os
import subprocess
import json
import pickle
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from trade_boards import Prices, RAW
from trade_lifetime import (
    CLOSE,
    FORMATS,
    Replay,
    T,
    W,
    discount,
    position_map,
    quotes,
    terminal,
)
from trade_rosters import LEAGUES, restore, right

OUT = Path(os.environ["O"]).resolve()
assert not any(
    (p / ".git").is_file() or (p / ".git/HEAD").is_file() for p in (OUT, *OUT.parents)
)
ROLES = ("QB", "RB", "WR", "TE")


class Item(NamedTuple):
    key: object
    pos: str
    years: tuple
    price: float
    taxi: bool = False
    blank: bool = False


def priced(model, r, key, pos, taxi=False, asset=None):
    """Picks have five payments even when only three or four enter the lineup horizon."""
    a = key if asset is None else asset
    v = model.quote(r.lg, r.date, r.when, a) if a else None
    if v is None:
        return Item(key, pos, (0.0,) * 5, 0.0, taxi, True)
    value = v @ W
    if pos == "PICK":
        y, t, w, _ = r.when
        lag = a[0] - y
        assert lag >= 0
        original = model.quote(r.lg, r.date, r.when, (y, *a[1:]))
        assert np.allclose(v, np.r_[np.zeros(lag), original][:5])
        value = (original @ W) / 1.08**lag
    return Item(key, pos, tuple(v * W), value, taxi)


def lineup(slots, roster):
    """Five-year sum in dollars. Mirror page/lineup.cjs and vary only the reserve rule."""
    totals = np.zeros(3)
    for h in range(5):
        pool = sorted(
            ((x.years[h], x.pos) for x in roster if x.years[h] > 0), key=lambda x: -x[0]
        )
        start = 0.0
        for pos in ROLES + ("FLEX", "SUPER_FLEX"):
            for _ in range(slots[pos]):
                if pos == "SUPER_FLEX":
                    k = next(
                        (j for j, (v, p) in enumerate(pool) if p == "QB" and v >= 3.7),
                        0 if pool else None,
                    )
                else:
                    k = next(
                        (
                            j
                            for j, (_, p) in enumerate(pool)
                            if (p != "QB" if pos == "FLEX" else p == pos)
                        ),
                        None,
                    )
                if k is not None:
                    start += pool.pop(k)[0]
        totals += start
        totals[1] += 0.25 * sum(v for v, _ in pool[:4])
        totals[2] += 0.50 * sum(v for v, _ in pool[:8])
    return totals


def side(roster, incoming, outgoing, capacity, taxi):
    """One marginal legal-cut scenario. Preserve existing exemptions, never assume new IR."""
    keys = {x.key for x in outgoing}
    kept = [x for x in roster if x.key not in keys] + list(incoming)
    assert len(kept) == len(roster) - len(outgoing) + len(incoming)
    bodies = [x for x in kept if x.pos != "PICK"]
    old = [x for x in roster if x.pos != "PICK"]
    limit = max(len(old), capacity + min(taxi, sum(x.taxi for x in bodies)))
    need = max(0, len(bodies) - limit)
    # Avoid cutting a taxi-only player if doing so also consumes the freed taxi slot.
    cuts = []
    while need:
        eligible = sum(x.taxi for x in bodies)
        choices = (
            x
            for x in bodies
            if not x.taxi or eligible > taxi or limit > capacity + eligible
        )
        x = min(choices, key=lambda a: (a.price, str(a.key)))
        cuts.append(x)
        bodies.remove(x)
        kept.remove(x)
        need -= 1
    return kept, cuts


def alternatives(rosters, excluded, target=0.0):
    """One best price match per direction with a material player on each leg."""
    for j in (0, 1):
        singles = [x for x in rosters[1 - j] if x.pos != "PICK" and x.price >= 100]
        loose = [x for x in rosters[j] if x.pos != "PICK" and x.price >= 20]
        best, deal = np.inf, None
        for a, b in combinations(loose, 2):
            total = a.price + b.price
            for s in singles:
                relative = (s.price - total) / s.price
                goal = target * (1 - 2 * j)
                if abs(relative) > 0.10 or (goal != 0 and relative * goal <= 0):
                    continue
                gap = abs(relative - goal)
                if gap < best and {a.key, b.key, s.key} != excluded:
                    best, deal = gap, [[s], [a, b]]
        if deal:
            yield deal[::-1] if j else deal


class Study:
    def __init__(self):
        self.pipe = subprocess.Popen(
            ["node", "trade_future.cjs"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        self.model = Prices()
        self.lookup, self.pos, _ = position_map()
        self.entries = pd.read_parquet(
            RAW / "players.parquet", columns=["gsis_id", "draft_year", "rookie_season"]
        ).set_index("gsis_id")
        self.entries = self.entries.draft_year.fillna(
            self.entries.rookie_season
        ).to_dict()
        self.replay = {lg: Replay(lg) for lg in FORMATS}
        self.close = {lg: terminal(lg, quotes())[:2] for lg in FORMATS}
        self.legs = pd.read_pickle(T / "legs.pkl")
        raw = pd.read_pickle(T / "ledger.pkl")
        self.offsets = np.r_[0, raw.identities.str.len().cumsum()]
        LEAGUES.clear()
        d, _, self.records, _ = pickle.loads((T / "raw.pkl").read_bytes())
        LEAGUES.update(d)

    def early(self, r, z):
        # No future draftee identity or eventual slot in a training close.
        cash = np.array([b[0] for b in z.cash[: 2023 - r.year]])
        a = (z.y, z.asset[1], "") if z.y >= 2023 else z.who
        q = self.model.quote(r.lg, pd.Timestamp("2023-02-01"), (2023, 2022, 17, 0), a)
        return cash @ self.days[: len(cash)] + (0 if q is None else q @ W) * discount(
            r.date, "2023-02-01"
        )

    def out(self, r, k):
        if k in self.settled:
            return self.settled[k]
        try:
            d, m, _, _ = self.close[r.lg][0](k)
        except AssertionError:
            return np.full(3, np.nan)
        c = self.days @ np.array(
            [self.replay[r.lg].dollars(k, y, 0)[0] for y in range(r.year, 2026)]
        )
        v = c + discount(r.date, CLOSE) * np.array([m, d, 0.0])
        self.settled[k] = v
        return v

    def restore(self, r):
        i, tx, _ = self.records[r.id]
        assert i == r.league
        info = LEAGUES[i]
        teams = tx["roster_ids"]
        self.days = np.array(
            [discount(r.date, f"{y}-12-31") for y in range(r.year, 2026)]
        )
        self.settled = {}
        self.slots = Counter(info["roster_positions"])
        players, picks, self.flag = restore(i, info, tx)
        self.rosters, self.capacity, self.deal = [], [], []
        self.train = 0.0 if r.year <= 2022 else np.nan
        leg = iter(
            self.legs.iloc[
                self.offsets[r.Index] : self.offsets[r.Index + 1]
            ].itertuples()
        )
        self.pieces = {}
        for j, t in enumerate(teams):
            incoming = []
            pids = [
                self.lookup[pid]
                for pid, team in (tx["adds"] or {}).items()
                if team == t
            ]
            rights = [right(p) for p in tx["draft_picks"] or [] if p["owner_id"] == t]
            for k in pids + rights:
                z = next(leg)
                if isinstance(k, tuple):
                    picks[k] = teams[1 - j]
                    assert k[:2] == z.asset[:2]
                else:
                    assert k == z.asset
                p = self.item(r, k, z.asset)
                assert np.allclose(p.years, z.model * W)
                if r.year <= 2022:
                    self.train += (1 - 2 * j) * self.early(r, z)
                self.pieces[k] = p
                incoming.append(p)
            self.deal.append(incoming)
        assert next(leg, None) is None
        self.unknown = 0
        league_teams = list(range(1, 13))
        rows = []
        for t in league_teams:
            ids = [self.lookup.get(pid) for pid in sorted(players[t])]
            eligible = [k for k in ids if self.pos.get(k) in ROLES]
            keys = eligible + [k for k in picks if picks[k] == t and k[0] <= r.year + 2]
            roster = [
                self.pieces[k] if k in self.pieces else self.item(r, k) for k in keys
            ]
            rows.append(roster)
            if t not in teams:
                continue
            self.unknown += len(ids) - len(eligible)
            assert len(set(keys)) == len(keys)
        self.capacity = [
            r.roster
            - sum(self.pos.get(self.lookup.get(pid)) not in ROLES for pid in players[t])
            for t in teams
        ]
        yr, season, week, _ = r.when
        cut = season + int(week == (16 if season <= 2020 else 17))
        rounds = info["settings"]["draft_rounds"]

        def serial(x, j):
            result = dict(o=j, p=x.pos, t=list(np.array(x.years) / 37))
            if x.pos == "PICK" and x.key[0] == yr + 2:
                result.update(generic=True, frm=x.key[2] - 1, rd=x.key[1])
            return result

        payload = dict(
            lineup={k: self.slots[k] for k in ROLES + ("FLEX",)}
            | {"SFLEX": self.slots["SUPER_FLEX"]},
            yr=yr,
            rows=[[serial(x, j) for x in row] for j, row in enumerate(rows)],
            curve=self.model.pick[r.lg, cut][: 12 * rounds].tolist(),
            tilt=float(os.environ.get("SLOT_TILT", ".25")),
        )
        print(json.dumps(payload), file=self.pipe.stdin, flush=True)
        reply = json.loads(self.pipe.stdout.readline())
        future = reply["future"]

        def projected(x):
            if x.pos != "PICK" or x.key[0] != yr + 2:
                return x
            _, rd, origin = x.key
            return x._replace(
                years=(0.0, 0.0, *(v * 37 for v in future[0][origin - 1][rd]))
            )

        self.deal = [[projected(x) for x in team] for team in self.deal]
        for j, t in enumerate(teams):
            roster = [projected(x) for x in rows[t - 1]]
            assert all(p in roster for p in self.deal[1 - j])
            for lag in [3, 4]:
                for rd, a in enumerate(future[lag - 2][t - 1][1:], 1):
                    roster.append(
                        Item(
                            ("future", lag, rd),
                            "PICK",
                            (0.0,) * lag + tuple(v * 37 for v in a),
                            0.0,
                        )
                    )
            self.rosters.append(roster)
        self.before = [lineup(self.slots, team) for team in self.rosters]
        assert np.allclose(
            [a[1] for a in self.before],
            [reply["before"][t - 1] for t in teams],
            atol=1e-6,
            rtol=0,
        )

    def item(self, r, k, a=None):
        if isinstance(k, tuple):
            return priced(self.model, r, k, "PICK", asset=a or (*k[:2], ""))
        return priced(
            self.model,
            r,
            k,
            self.pos[k],
            self.entries.get(k) == int(LEAGUES[r.league]["season"]),
        )

    def score(self, r, deal, alt=False):
        sign = [1, -1]
        v = [sum(x.price for x in team) for team in deal]
        p = v[0] - v[1]
        s = np.sign(len(deal[1]) - len(deal[0]))
        group = "consolidation" in r.types
        picks = any(x.pos == "PICK" for team in deal for x in team)
        if alt:
            model, dp, cash = sum(
                sign[j] * self.out(r, x.key) for j in range(2) for x in deal[j]
            )
        else:
            model, dp, cash = r.model_end, r.market_end, r.cash
        out = dict(
            idx=r.Index,
            lg=r.lg,
            root=r.root,
            year=r.year,
            alt=alt,
            flag=self.flag,
            old=r.full if not alt else p,
            price=p,
            market=r.market if not alt else np.nan,
            left=v[0],
            right=v[1],
            early=self.train if not alt else np.nan,
            model=model,
            dp=dp,
            cash=cash,
            fewer=s,
            consol=group and not alt,
            pure=not picks and sorted(map(len, deal)) in ([1, 2], [1, 3]),
            close=min(v) >= 0.90 * max(v),
            anypick=picks,
            blanks=sum(x.blank for team in self.rosters for x in team),
            slots=sum(len(team) for team in self.rosters),
            other=self.unknown,
        )
        cuts = []
        for j in range(2):
            kept, drop = side(
                self.rosters[j], deal[j], deal[1 - j], self.capacity[j], r.taxi
            )
            cuts.append(drop)
            diff = lineup(self.slots, kept) - self.before[j]
            intact = (
                side(self.rosters[j], deal[j], deal[1 - j], 1000, 0)[0]
                if drop
                else kept
            )
            out["desk" + str(j)] = (
                lineup(self.slots, intact)[1] - self.before[j][1] if drop else diff[1]
            )
            out["drop" + str(j)] = sum(x.price for x in drop)
            for name, val in zip(["bare", "line", "deep"], diff):
                out[name + str(j)] = val
            if not alt:
                for name, taxi, ir in [("tight", 0, 0), ("loose", r.taxi, r.ir)]:
                    _, stress = side(
                        self.rosters[j],
                        deal[j],
                        deal[1 - j],
                        self.capacity[j] + ir,
                        taxi,
                    )
                    out[name + str(j)] = sum(x.price for x in stress)
                skip = {x.key for team in deal for x in team}
                base = [x for x in self.rosters[j] if x.pos != "PICK" or x.key in skip]
                dest, _ = side(base, deal[j], deal[1 - j], self.capacity[j], r.taxi)
                out["no_bg" + str(j)] = (
                    lineup(self.slots, dest)[1] - lineup(self.slots, base)[1]
                )
        for name in ["desk", "bare", "line", "deep"] + ([] if alt else ["no_bg"]):
            out[name] = (out[name + "0"] - out[name + "1"]) / 2
        out["cut"] = sum(sign[j] * x.price for j in range(2) for x in cuts[j])
        out["ncut"] = sum(map(len, cuts))
        out["net"] = p - out["cut"]
        if not alt:
            for name in ["tight", "loose"]:
                out[name] = p - out[name + "0"] + out[name + "1"]
        cost = sum(
            (sign[j] * self.out(r, x.key) for j in range(2) for x in cuts[j]),
            np.zeros(3),
        )
        for name, x in zip(["model", "dp", "cash"], cost):
            out[name + "_net"] = out[name] - x
        return out


def check_lineup(checks):
    import json
    import subprocess

    source = """
const {teamValue}=require('../../ktc/page/lineup.cjs');
const rows=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(const [L,a,b,delta] of rows){
 let d=0;
 for(let j=0;j<5;j++)d+=37*(teamValue(L,b,j)-teamValue(L,a,j));
 if (Math.abs(d-delta)>1e-6) throw Error([delta,d].join(' '));
}
console.log(rows.length,'Desk deltas matched')
"""
    subprocess.run(
        ["node", "-e", source], input=json.dumps(checks), text=True, check=True
    )


def run():
    df = pd.read_pickle(T / "settled-private.pkl")
    df = df[df.full.notna() & df.model_end.notna()]
    study = Study()
    rows = []
    checks = []
    spread = []
    for n, r in enumerate(df.sort_values(["league", "date"]).itertuples()):
        study.restore(r)
        rows.append(study.score(r, study.deal))
        if n % 7 == 0:
            for j in range(2):
                base = study.rosters[j]
                current = side(base, study.deal[j], study.deal[1 - j], 1000, 0)[0]

                def serialize(assets):
                    return [
                        dict(p=x.pos, t=list(np.array(x.years) / 37)) for x in assets
                    ]

                checks.append(
                    [
                        dict(
                            lineup={k: study.slots[k] for k in ROLES + ("FLEX",)}
                            | {"SFLEX": study.slots["SUPER_FLEX"]}
                        ),
                        serialize(base),
                        serialize(current),
                        rows[-1]["desk" + str(j)],
                    ]
                )

        if study.flag == "verified":
            for offer in alternatives(study.rosters, set(study.pieces)):
                rows.append(study.score(r, offer, True))
            for offer in alternatives(
                study.rosters, set(study.pieces), 0.05 * (-1 if r.Index % 2 else 1)
            ):
                spread.append(study.score(r, offer, True))
        if n % 300 == 0:
            print("events", n, flush=True)
    study.pipe.stdin.close()
    assert study.pipe.wait() == 0
    check_lineup(checks)
    df = pd.DataFrame(rows)
    assert len(df[~df.alt]) == 1744
    df.to_pickle(OUT / "logic.pkl")
    pd.DataFrame(spread).to_pickle(OUT / "spread.pkl")
    print(df.groupby(["lg", "flag", "alt"]).size())
    print(df[["model", "dp", "cash", "model_net", "early"]].isna().sum())


if __name__ == "__main__":
    run()
