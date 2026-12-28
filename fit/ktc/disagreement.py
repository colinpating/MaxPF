"""Weekly disagreement review. Run after repricing and before producing suggestions."""

import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fit.ktc.market_price import premiums
from fit.ktc.one_method import NOW, RAW
from fit.young_qb.medical import unavailable
from fit.young_qb.starter import enabled

FLAW = "suspected_model_flaw"
INFO = "missing_information"
OK = "plausible_market_disagreement"
AGE = {"QB": 32, "RB": 27, "WR": 29, "TE": 30}
LIGHT, EARLY = 1.25, 105  # best college season, yards per team pass attempt; NFL picks in rounds 1-3


def light_receivers(directory):
    """Tight ends drafted early who never had a real receiving role in college, with their best season's yards.

    We take early draft capital as a sign he'll be thrown to. Both our draft price and our forecasts through his fourth
    season ran high on them. Later picks earn their prices with NFL targets and came out right (rookie_classes/README.md).
    """
    d = pd.read_csv(directory / "prospect_recent.csv")
    d = d[d.college_share.le(LIGHT) & d.pick.le(EARLY)]
    return d.set_index("player_id").college_yards.astype(int).to_dict()


def evidence(raw, season, week, *, observed=None):
    def weekly(year, cut):
        f = pd.read_parquet(
            raw / f"stats_player_week_{year}.parquet",
            filters=[("season_type", "=", "REG"), ("week", "<=", cut)],
        ).sort_values("week")
        f["usage"] = f.targets.fillna(0) + f.carries.fillna(0)
        return f

    d = weekly(season, week)
    previous = weekly(season - 1, 17)
    prior = previous.groupby("player_id").team.last()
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
    active = {}
    for i, a in d.groupby("player_id"):
        team = a.team.iloc[-1]
        active[i] = dict(
            games=len(a),
            targets=int(a.targets.sum()),
            touches=int(a.usage.sum()),
            last=int(a.week.max()),
            moved=team != prior.get(i, team) or a.team.nunique() > 1,
        )
    # Two seasons through the cut. A statistical game can be one special-teams touch.
    u = pd.concat([previous, d])
    qualified = (u.usage.ge(3) & u.position.eq("RB")) | (
        u.targets.ge(3) & u.position.ne("QB")
    )
    for i, count in u[qualified].groupby("player_id").size().items():
        active.setdefault(i, {})["meaningful"] = int(count)
    starts = []
    for y in (season - 1, season):
        games = pd.read_parquet(
            raw / "sched.parquet",
            filters=[
                ("season", "=", y),
                ("game_type", "=", "REG"),
                ("week", "<=", week if y == season else 17),
            ],
        )
        games = games[games.home_score.notna()].sort_values("week")
        for side in ("home", "away"):
            starts.append(
                games[[side + "_team", side + "_qb_id", "season", "week"]].rename(
                    columns={side + "_team": "club", side + "_qb_id": "qb"}
                )
            )
    q = pd.concat(starts) if observed is None else observed
    for i, count in q.groupby("qb").size().items():
        active.setdefault(i, {})["meaningful"] = int(count)
    for _, line in q[q.season.eq(season)].sort_values("week").groupby("club"):
        ids = line.qb.tail(4).tolist()
        if (
            len(ids) == 4
            and all(pd.notna(ids))
            and ids[0] == ids[1] != ids[2] == ids[3]
        ):
            for i in (ids[1], ids[2]):
                active.setdefault(i, {})["handoff"] = True
    for state in active.values():
        state.setdefault("meaningful", 0)
    return active, info, expiring, reserve, out


def classify(p, r, inputs, job, year, light=None):
    # Check the role even on IR. Otherwise the early availability return
    # hides a second reason to withhold a trade, such as thin usage.
    kind, reason, tags = _screen(p, r, inputs, job, year, light)
    if p.get("s") == "IR" and kind == OK:
        games = inputs[0].get(r.get("gsis"), {}).get("games", 0)
        return INFO, f"On reserve after {games} games. Check his return plan.", tags + ["IR only"]
    return kind, reason, tags


def _screen(p, r, inputs, job, year, light):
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
    reserve_status = i in reserve or status in ("IR", "PUP", "NFI")
    if status != "IR" and (
        reserve_status or status == "Out" or (i in out and status != "Questionable")
    ):
        if reserve_status:
            return (
                INFO,
                f"On reserve after {g} games. Check his return plan.",
                tags,
            )
        return (
            INFO,
            "Reported out. Confirm when he can return.",
            tags,
        )
    if pos == "QB":
        if job and job["recent"] >= 0.75:
            if "games drop" in tags or (job["opener"] > 0.80 and job["g1"] < 10):
                return (
                    FLAW,
                    f"Started {round(4 * job['recent'])} of the last four. Projected games still fall from {job['g1']:.1f} to {job['g5']:.1f} by year five. Check job security.",
                    tags,
                )
        if a.get("handoff"):
            tags.append("change at QB")
            return (
                INFO,
                "The starting QB changed for the last two games. Check injury cover versus a permanent switch.",
                tags,
            )
        # Schedule starts cover both seasons, including weeks before the job
        # forecast runs. A job record also establishes years 1–3 if age in
        # the league is missing from both the draft and the roster.
        young = 0 <= exp <= 2 if exp is not None else job is not None
        if young and a.get("meaningful", 0) < 4:
            tags.append("thin evidence")
            return (
                INFO,
                f"Starts since last season: {a.get('meaningful', 0)}. Check the depth chart.",
                tags,
            )
        if job and job.get("shadow"):
            return (
                OK,
                f"{job['starts']} starts this season. The weekly forecast gives him a {job['opener']:.0%} chance of starting next season’s opener.",
                tags,
            )
        if job:
            return (
                OK,
                f"{job['starts']} starts this season. The provisional forecast rewards sustained starts. Managers may put a different price on job security.",
                tags,
            )
        if "aging" in tags:
            return (
                OK,
                f"At {age:.0f}, the market may discount resale. A steeper late-career cut did not improve close calls in both leagues.",
                tags,
            )
        return (
            OK,
            f"{g} games this season. Managers may price job security differently from expected starts.",
            tags,
        )
    if light is not None:
        tags.append("light college receiving")
        return (
            FLAW,
            f"Drafted early despite a small college receiving role (best season {light} yards). Our prices have run high on tight ends like this.",
            tags,
        )
    meaningful = a.get("meaningful", g)
    if meaningful < 4:
        tags.append("thin evidence")
        unit = "three carries or targets" if pos == "RB" else "three targets"
        return (
            INFO,
            f"Games with {unit} or more since last season: {meaningful}. Check his role.",
            tags,
        )
    if pos == "TE":
        return (
            OK,
            f"{a.get('targets', 0)} targets. An across-the-board TE cut failed in testing. Check his receiving role separately from blocking snaps.",
            tags,
        )
    if pos == "WR":
        if exp is not None and exp <= 2:
            return (
                OK,
                f"{a.get('targets', 0)} targets. Raising young WR prices lost $4.63 SF and $3.55 in 1QB per close decision.",
                tags,
            )
        return (
            OK,
            f"{a.get('targets', 0)} targets. Managers pay for resale. In our preliminary study, receivers ranked 13th or lower trailed similar-price alternatives. Top-12 stars were outside that test.",
            tags,
        )
    return (
        OK,
        f"{a.get('touches', 0)} carries and targets. Giving the draft less weight cost money in close trades in both leagues. Check next year's competition for carries.",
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


def build(league, roster, meta, inputs, jobs, prior, reviews=(), light=None, *, frozen=False):
    members = {(r["owner"], r["pos"], r["name"]): r for r in roster["rosters"]}
    players = [(idx, p) for idx, p in enumerate(league["players"]) if p["p"] != "PICK"]
    # KTC $ minus our price, with KTC's star premium. The same number the Desk sorts by.
    premium = premiums(league["players"])
    watch = {x["id"] for x in prior.get("flags", []) if x["type"] != OK}
    held = {row["id"]: row for row in prior.get("flags", [])} if frozen else {}
    cleared = {uid for _, uid in prior.get("passed", [])} if frozen else set()
    flags = []
    passed = []
    same_run = (
        {x["id"] for x in prior.get("flags", [])}
        if all(prior.get(k) == meta.get(k) for k in ("market", "week", "run"))
        else set()
    )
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
            for j, p in players
            if (p["o"] == league["me"]) == (sign == 1)
            and p.get("k")
            and premium.get(j, 0) * sign > 0
            and p.get("s") in ("", None, "Questionable")
            and sum(p.get("t") or []) >= 1
        ]
        for_watch.update(
            j for j, p in sorted(rows, key=lambda x: -sign * premium[x[0]])[:5]
        )

    # Ranking controls the pattern report only. Even a neutral or missing
    # quote can appear in roster insights, so screen every non-pick first.
    groups = {"above": [], "below": [], "unranked": []}
    for j, p in players:
        delta = premium.get(j, 0)
        side = "above" if delta > 0 else "below" if delta < 0 else "unranked"
        groups[side].append((j, p))

    for side, matches in groups.items():
        matches.sort(key=lambda row: -abs(premium.get(row[0], 0)))
        for rank, (idx, p) in enumerate(matches, 1):
            r = members[p["o"], p["p"], p["n"]]
            uid = "n" + str(r["pid"])
            job = jobs.get(r.get("gsis"))
            # Only a price above KTC's needs holding back.
            role = (light or {}).get(r.get("gsis")) if side == "below" else None
            if not frozen:
                kind, reason, tags = classify(p, r, inputs, job, roster["season"], role)
            elif uid in held:
                # Only picks changed. Preserve the personnel screen, recompute the market
                # scale and ordering. The light-TE hold is directional, so never infer it.
                row = held[uid]
                if row["side"] != side or "reviewed" in row["tags"]:
                    raise ValueError("Changed signal requires a full weekly review")
                kind, reason = row["type"], row["reason"]
                tags = [t for t in row["tags"] if t != "watchlist candidate"]
            elif uid in cleared and role is None:
                kind, reason, tags = OK, None, []
            else:
                raise ValueError("Missing personnel screen. Run refresh.sh")
            top = side != "unranked" and rank <= 25
            if (
                kind == OK
                and not top
                and not job
                and uid not in watch
                and uid not in same_run
                and idx not in for_watch
                and uid not in approvals
            ):
                # Compact positive decisions outside the weekly write-up.
                passed.append([idx, uid])
                continue
            if frozen and not reason:
                raise ValueError("New watchlist candidate requires a full weekly review")
            if idx in for_watch and rank > 25:
                tags.append("watchlist candidate")
            flags.append(
                dict(
                    id=uid,
                    asset=idx,
                    name=p["n"],
                    pos=p["p"],
                    side=side,
                    rank=rank if top else None,
                    gap=p.get("gap"),
                    premium=premium.get(idx),
                    type=kind,
                    reason=reason,
                    tags=tags,
                )
            )
    if len({x["id"] for x in flags} | {uid for _, uid in passed}) != len(players):
        raise ValueError("Duplicate player")
    recurring = patterns(flags)
    # Concentration is evidence to investigate. It cannot establish an individual miss.
    for row in flags:
        review = approvals.pop(row["id"], None)
        if review is not None:
            if (row["premium"], row["side"]) != (review["premium"], review["side"]):
                raise ValueError("Changed price gap needs fresh review")
            row.update(type=OK, reason=review["evidence"])
            row["tags"].append("reviewed")
    if approvals:
        raise ValueError("Review does not match a current player")
    result = dict(
        schema=1,
        league=league["key"],
        **meta,
        flags=flags,
        passed=sorted(passed),
        patterns=recurring,
    )
    # A temporary absence from the priced roster cannot clear an earlier warning.
    pending = sorted(watch.difference(row["id"] for row in flags))
    if pending:
        result["pending"] = pending
    return result


def job_inputs(qb, season, week, *, shadow=False):
    """Read the pricing signal at this cut. A shadow audit takes all five unrounded horizons."""
    jobs = {}
    if qb.empty or not qb.week.eq(week).all() or not qb.season.eq(season).all():
        raise ValueError("Missing or stale QB diagnostics")
    if (
        not qb.h.isin([1, 2, 3, 4, 5]).all()
        or qb.duplicated(["player_id", "h"]).any()
        or not qb.groupby("player_id").size().eq(5).all()
    ):
        raise ValueError("Expected five unique QB horizons")
    for i, a in qb.sort_values("h").groupby("player_id"):
        if not a.opener.notna().all():
            continue
        j = a.iloc[0]
        jobs[i] = dict(
            g1=j.expected_games if shadow else round(j.expected_games, 2),
            g5=(
                a.expected_games.iloc[-1]
                if shadow
                else round(a.expected_games.iloc[-1], 2)
            ),
            recent=j.recent,
            starts=int(j.starts),
            opener=j.opener if shadow else round(j.opener, 4),
            medical=bool(j.medical),
            provisional=bool(j.provisional),
        )
        if shadow:
            jobs[i].update(
                risk=1.0 - j.opener,
                share=j.start_share,
                exposure=a.expected_games.to_list(),
                shadow=True,
            )
    return jobs


def run(directory, latest, previous, *, frozen=False):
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
    inputs = None if frozen else evidence(Path(RAW), NOW, week)
    light = light_receivers(directory)
    jobs = (
        job_inputs(pd.read_csv(directory / "qb_jobs.csv"), NOW, week)
        if enabled(week) and not frozen
        else {}
    )
    notes = [
        "# Weekly model review",
        f"Week {week} · KTC {meta['market']}. Above means KTC $, with its star premium, exceeds our price. Each side uses 25 rostered players, excluding picks. Every player is screened. Watch rows include all additional holds, young QBs, unresolved reviews and potential watchlist replacements. Four shared tags trigger a pattern. Shared tags invite investigation. Only material player-level risks withhold suggestions. See [research and thresholds](../REVIEW.md).",
        "",
    ]
    for l in doc["leagues"]:
        lg = l["key"]
        (roster,) = [
            r for r in snap["leagues"] if ("superflex" in r["slots"]) == (lg == "sf")
        ]
        prior = previous / f"flags-{lg}.json"
        old = read(prior) if prior.exists() else {}
        if frozen and (reviews or any(old.get(k) != meta[k] for k in ("market", "week", "run"))):
            raise ValueError("Need the same reviewed market, NFL week and roster run")
        report = build(l, roster, meta, inputs, jobs, old, reviews, light, frozen=frozen)
        report["jobs"] = old["jobs"] if frozen else {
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
        counts = Counter(r["type"] for r in report["flags"])
        notes.append(
            f"{counts[OK] + len(report['passed'])} eligible, {counts[INFO]} missing material evidence, {counts[FLAW]} suspected errors. A cleared review does not guarantee an offer.\n"
        )
        last = {(g["side"], g["tag"]) for g in old.get("patterns", [])}
        for g in report["patterns"]:
            status = "New" if (g["side"], g["tag"]) not in last else "Repeat"
            notes.append(f"- {status} · {g['side']} · {g['tag']} · {g['count']}/25")
        notes.extend(
            [
                "",
                "| Side | Player | KTC $ minus ours | Review | Signals | Reason |",
                "|---|---|---:|---|---|---|",
            ]
        )
        for r in report["flags"]:
            quote = "—" if r["premium"] is None else f"{'−' if r['premium'] < 0 else '+'}${abs(r['premium']):,.0f}"
            notes.append(
                f"| {r['side']} {r['rank'] or 'watch'} | {r['name']} | {quote} | {r['type'].replace('_', ' ')} | {', '.join(r['tags'])} | {r['reason']} |"
            )
        notes.append("")
    (directory / "FLAGS.md").write_text("\n".join(notes))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
