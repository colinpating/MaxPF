"""Weekly disagreement review. Run after repricing and before producing suggestions."""

import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fit.ktc.one_method import NOW, RAW
from fit.young_qb.medical import unavailable

FLAW = "suspected_model_flaw"
INFO = "missing_information"
OK = "plausible_market_disagreement"
AGE = {"QB": 32, "RB": 27, "WR": 29, "TE": 30}


def evidence(raw, season, week):
    def weekly(year, cut):
        f = pd.read_parquet(
            raw / f"stats_player_week_{year}.parquet",
            filters=[("season_type", "=", "REG"), ("week", "<=", cut)],
        ).sort_values("week")
        f["usage"] = f.targets.fillna(0) + f.carries.fillna(0)
        return f

    d = weekly(season, week)
    prior = weekly(season - 1, 17).groupby("player_id").team.last()
    info = (
        pd.read_parquet(raw / "players.parquet")
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    contracts = pd.read_parquet(raw / "contracts.parquet")
    deals = contracts[
        contracts.is_active.eq(True) & contracts.year_signed.between(2000, season)
    ]
    expiring = set(deals.gsis_id[(deals.year_signed + deals.years) == season + 1])
    reserve, out = unavailable(raw, season, week)
    sched = pd.read_parquet(
        raw / "sched.parquet",
        filters=[
            ("season", "=", season),
            ("game_type", "=", "REG"),
            ("week", "<=", week),
        ],
    )
    dates = {}
    for side in ["home", "away"]:
        for key, group in sched[sched.home_score.notna()].groupby(side + "_team"):
            dates.setdefault(key, []).extend(group.week.tolist())
    active = {}
    for i, a in d.groupby("player_id"):
        team = a.team.iloc[-1]
        weeks = sorted(dates.get(team, []))
        recent = a[(a.week.isin(weeks[-4:])) & (a.team == team)]
        past = a[(a.week.isin(weeks[-8:-4])) & (a.team == team)]
        delta = recent.usage.sum() - past.usage.sum()
        active[i] = dict(
            games=len(a),
            targets=int(a.targets.sum()),
            touches=int(a.usage.sum()),
            last=int(a.week.max()),
            moved=team != prior.get(i, team) or a.team.nunique() > 1,
            shift=round(delta / 4, 1)
            if len(weeks) >= 8 and len(past) >= 3 and len(recent) >= 3
            else 0,
        )
    return active, info, expiring, reserve, out


def classify(p, r, inputs, job, year):
    active, info, expiring, reserve, out = inputs
    i = r.get("gsis")
    pos = p["p"]
    a = active.get(i, {})
    g = a.get("games", 0)
    age = p.get("age") or r.get("age")
    exp = year - p["cls"] if p.get("cls") else r.get("yexp")
    tags = [pos]
    if exp is not None:
        tags.append("rookie" if not exp else "years 2–3" if exp <= 2 else "veteran")
    if g <= 6:
        tags.append("few games")
    if age and age >= AGE[pos]:
        tags.append("aging")
    if age and age < 25:
        tags.append("under 25")
    if p.get("weight", 0) > 0.10:
        tags.append("draft weight")
    if a.get("moved"):
        tags.append("team change")
    if abs(a.get("shift", 0)) >= 3:
        tags.append("workload shift")
    if i in expiring:
        tags.append("contract year")
    status = p.get("s", "")
    if i in out or i in reserve or r.get("ir") or status:
        tags.append("availability")
    if pos == "QB" and job:
        if job["recent"] >= 0.75:
            tags.append("recent starter")
        if job["recent"] >= 0.75 and g <= 8:
            tags.append("short starting record")
        if job["g5"] < 0.6 * job["g1"]:
            tags.append("games drop")
    if pos == "TE" and a.get("targets", 0) < 35:
        tags.append("thin targets")
    if i not in info.index:
        return INFO, "NFL identity needs checking before relying on this price.", tags
    if "availability" in tags:
        if i in reserve or r.get("ir") or status in ("IR", "PUP"):
            return (
                INFO,
                f"On reserve after {g} games. Check the return plan before treating missed time as a lost job.",
                tags,
            )
        if i in out:
            return (
                INFO,
                f"Listed out ({out[i]}). Check recovery before projecting a smaller role.",
                tags,
            )
        return (
            INFO,
            f"Listed {status.lower()}. Check availability before relying on the projected workload.",
            tags,
        )
    if pos == "QB" and job:
        if job["recent"] >= 0.75:
            if "games drop" in tags:
                return (
                    FLAW,
                    f"Started {round(4 * job['recent'])} of the last four, yet projected games fall from {job['g1']:.1f} to {job['g5']:.1f} by year five.",
                    tags,
                )
            return (
                FLAW,
                f"Started {job['starts']} games. The provisional job forecast can miss development and rushing upside.",
                tags,
            )
        return (
            INFO,
            f"Only {job['starts']} starts. Verify the depth chart and the team's plan for next season.",
            tags,
        )
    if "team change" in tags:
        return (
            INFO,
            "Changed teams. Check whether the new offense will give him the same role.",
            tags,
        )
    if "thin targets" in tags:
        return (
            FLAW,
            f"Only {a.get('targets', 0)} targets. Check receiving routes before valuing him as a regular starter.",
            tags,
        )
    if "few games" in tags:
        return (
            INFO,
            f"Only {g} games with stats. Check whether injuries or competition limited opportunities.",
            tags,
        )
    if "workload shift" in tags:
        direction = "up" if a["shift"] > 0 else "down"
        return (
            INFO,
            f"Carries plus targets are {direction} {abs(a['shift']):g} per team game over the last four. Check if the role will last.",
            tags,
        )
    if "contract year" in tags:
        return (
            INFO,
            "The listed contract runs through this season. Check the next team and role.",
            tags,
        )
    if "aging" in tags:
        return (
            FLAW,
            f"At {age:.0f}, compare his current workload with the model’s assumed decline for older {pos}s.",
            tags,
        )
    if "draft weight" in tags:
        return (
            FLAW,
            f"The draft forecast still carries {p['weight']:.0%} weight after {g} games this season. Check his role against that pedigree.",
            tags,
        )
    if pos == "QB":
        return (
            OK,
            f"{g} games this season. Managers may price job security differently from expected starts.",
            tags,
        )
    if pos == "RB":
        return (
            OK,
            f"{a['touches']} carries plus targets support the workload. Buyers may discount how long it lasts.",
            tags,
        )
    if pos == "TE":
        return (
            OK,
            f"{a['targets']} targets. Check the value of an upgrade over the league’s starting tight ends.",
            tags,
        )
    return (
        OK,
        f"{a['targets']} targets. Managers may value future target growth differently from current production.",
        tags,
    )


def patterns(rows):
    out = []
    for side in ["above", "below"]:
        group = [x for x in rows if x["side"] == side and x["rank"]]
        counts = Counter(t for x in group for t in x["tags"])
        counts.update(
            f"{x['pos']} · {t}" for x in group for t in x["tags"] if t != x["pos"]
        )
        for tag, n in counts.most_common():
            if n >= 4:
                out.append(dict(side=side, tag=tag, count=n))
    return out


def build(league, roster, meta, inputs, jobs, prior, reviews=()):
    members = {(r["owner"], r["pos"], r["name"]): r for r in roster["rosters"]}
    ranked = [
        (idx, p)
        for idx, p in enumerate(league["players"])
        if p["p"] != "PICK" and p.get("gap") is not None and p.get("k")
    ]
    watch = {x["id"] for x in prior.get("flags", []) if x["type"] != OK}
    flags = []
    watch.update(prior.get("pending", []))
    approvals = {}
    for decision in reviews:
        if (
            decision["league"] != league["key"]
            or decision["market"] != meta["market"]
            or decision["week"] != meta["week"]
        ):
            continue
        if not decision["evidence"].strip() or decision["id"] in approvals:
            raise ValueError("Missing or duplicate review evidence")
        approvals[decision["id"]] = decision
    # Screen the top eligible watchlist replacements as well. Otherwise a warning
    # simply promotes an unchecked gap to the next "Shop" or "Check" slot.
    for_watch = set()
    for sign in (1, -1):
        rows = [
            (j, p)
            for j, p in ranked
            if (p["o"] == league["me"]) == (sign == 1)
            and p["gap"] * sign > 0
            and not p.get("s")
            and sum(p.get("t") or []) >= 1
        ]
        for_watch.update(
            j for j, p in sorted(rows, key=lambda x: -sign * x[1]["gap"])[:5]
        )
    for side, sign in [("above", 1), ("below", -1)]:
        matches = sorted(
            ((j, p) for j, p in ranked if sign * p["gap"] > 0),
            key=lambda x: -sign * x[1]["gap"],
        )
        for rank, (idx, p) in enumerate(matches, 1):
            r = members[p["o"], p["p"], p["n"]]
            uid = "n" + str(r["pid"])
            job = jobs.get(r.get("gsis"))
            if (
                rank > 25
                and not job
                and uid not in watch
                and idx not in for_watch
                and uid not in approvals
            ):
                continue
            kind, reason, tags = classify(p, r, inputs, job, roster["season"])
            if idx in for_watch and rank > 25:
                tags.append("watchlist candidate")
            flags.append(
                dict(
                    id=uid,
                    asset=idx,
                    name=p["n"],
                    pos=p["p"],
                    side=side,
                    rank=rank if rank <= 25 else None,
                    gap=p["gap"],
                    type=kind,
                    reason=reason,
                    tags=tags,
                )
            )
    if len({x["id"] for x in flags}) != len(flags):
        raise ValueError("Duplicate player")
    recurring = patterns(flags)
    # A whole position moving together calls the shared KTC conversion into question.
    for row in flags:
        n = next(
            (
                g["count"]
                for g in recurring
                if g["side"] == row["side"] and g["tag"] == row["pos"]
            ),
            0,
        )
        if n >= 10 and row["type"] == OK:
            fact = row["reason"].split(". ")[0]
            row.update(
                type=FLAW,
                reason=f"{fact}. {row['pos']}s account for {n} of the largest 25 gaps here. Check position pricing.",
            )
        if row["id"] in watch and row["type"] == OK:
            row["tags"].append("prior review")
            row.update(
                type=INFO,
                reason="Earlier model warning. Verify the role and availability before clearing it.",
            )
        review = approvals.pop(row["id"], None)
        if review is not None:
            if (row["gap"], row["side"]) != (review["gap"], review["side"]):
                raise ValueError("Changed price gap needs fresh review")
            row.update(type=OK, reason=review["evidence"])
            row["tags"].append("reviewed")
    if approvals:
        raise ValueError("Review does not match a current player")
    result = dict(
        schema=1, league=league["key"], **meta, flags=flags, patterns=recurring
    )
    # A temporary absence from the priced roster cannot clear an earlier warning.
    pending = sorted(watch.difference(row["id"] for row in flags))
    if pending:
        result["pending"] = pending
    return result


def run(directory, latest, previous):
    def read(path):
        return json.loads(path.read_text())

    doc = read(directory / "roster_titles.json")
    reviews = read(Path(__file__).with_name("flag_reviews.json"))
    snap = read(latest)
    week = doc["week"]
    meta = dict(
        run=snap["generated"], market=doc["ktc_asof"], built=doc["built"], week=week
    )
    if not all(r["season"] == NOW for r in snap["leagues"]):
        raise ValueError("Wrong roster season")
    inputs = evidence(Path(RAW), NOW, week)
    jobs = {}
    if week >= 14:
        qb = pd.read_csv(directory / "qb_jobs.csv")
        if qb.empty or not qb.week.eq(week).all() or not qb.season.eq(NOW).all():
            raise ValueError("Missing or stale QB diagnostics")
        if (
            qb.duplicated(["player_id", "h"]).any()
            or not qb.groupby("player_id").size().eq(5).all()
        ):
            raise ValueError("Expected five unique QB horizons")
        for i, a in qb.sort_values("h").groupby("player_id"):
            if not a.opener.notna().all():
                continue
            j = a.iloc[0]
            jobs[i] = dict(
                g1=round(j.expected_games, 2),
                g5=round(a.expected_games.iloc[-1], 2),
                recent=j.recent,
                starts=int(j.starts),
                opener=round(j.opener, 4),
                medical=bool(j.medical),
                provisional=bool(j.provisional),
            )
    notes = [
        "# Weekly model review",
        f"Week {week} · KTC {meta['market']}. Above means KTC exceeds its usual quote at this model price. Each side uses 25 rostered players, excluding picks. Watch rows cover other priced young QBs, unresolved reviews and potential watchlist replacements. Four shared tags trigger a pattern. Ten of one position trigger a check of the shared pricing curve. These are review prompts, not statistical tests.",
        "",
    ]
    for l in doc["leagues"]:
        lg = l["key"]
        (roster,) = [
            r for r in snap["leagues"] if ("superflex" in r["slots"]) == (lg == "sf")
        ]
        prior = previous / f"flags-{lg}.json"
        old = read(prior) if prior.exists() else {}
        report = build(l, roster, meta, inputs, jobs, old, reviews)
        report["jobs"] = {
            "n" + str(r["pid"]): jobs[r["gsis"]]
            for r in roster["rosters"]
            if r.get("gsis") in jobs and r["pos"] == "QB"
        }
        (directory / f"flags-{lg}.json").write_text(
            json.dumps(
                report, separators=(",", ":"), allow_nan=False, ensure_ascii=False
            )
            + "\n"
        )
        notes.extend(["## " + lg, ""])
        last = {(g["side"], g["tag"]) for g in old.get("patterns", [])}
        for g in report["patterns"]:
            status = "New" if (g["side"], g["tag"]) not in last else "Repeat"
            notes.append(f"- {status} · {g['side']} · {g['tag']} · {g['count']}/25")
        notes.extend(
            [
                "",
                "| Side | Player | Gap | Review | Signals | Reason |",
                "|---|---|---:|---|---|---|",
            ]
        )
        for r in report["flags"]:
            notes.append(
                f"| {r['side']} {r['rank'] or 'watch'} | {r['name']} | {r['gap']:+} | {r['type'].replace('_', ' ')} | {', '.join(r['tags'])} | {r['reason']} |"
            )
        notes.append("")
    (directory / "FLAGS.md").write_text("\n".join(notes))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
