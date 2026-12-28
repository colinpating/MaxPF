"""Publish the Dynasty Desk price rows, lineup logic and reports to a local Pages checkout.

Then the hub's own two steps that depend on them: next season's play for the resale scenario and the stamp on the page's files.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.desk import LEAGUES
from tools.rookie_sync import check_curve, draft_sync
from tools.desk_values import values, profile_basis
from tools.refresh_tank_values import refresh


def slots(source, key):
    """What each exact slot in next year's rookie draft is worth, 1.01 on. An owned pick shows only where it's projected."""
    spots = json.loads((source / "pick_values.json").read_text())[key]["spots_2027"]
    return [round(37 * sum(v / 1.08 ** i for i, v in enumerate(spot)), 2) for spot in spots]


def copy(hub):
    source = ROOT / "fit/ktc/current"
    season = hub / "maxpf/data/latest.json"
    original = season.read_bytes()
    snapshot = json.loads(original)
    if {x["id"] for x in snapshot["leagues"]} != set(LEAGUES) or len(snapshot["leagues"]) != 2:
        raise ValueError("Review league rollover")
    snapshot_prices = json.loads((source / "roster_titles.json").read_text())
    if {x["key"] for x in snapshot_prices["leagues"]} != set(LEAGUES.values()):
        raise ValueError("Missing Desk prices")
    refresh(snapshot)
    files = []
    extra = {}
    display = json.loads((source / "display.json").read_text())
    book = json.loads((source / 'pick_values.json').read_text())
    for key in LEAGUES.values():
        check_curve(ROOT / 'data', key, book[key])
        board = json.loads((hub / 'nfl-prospect-model' / f'board-{key}.json').read_text())
        prices = slots(source, key)
        sync = draft_sync(ROOT / 'data', key, board, prices)
        flags = {p["name"]: display[key]["flags"][p["gsis"]]
                 for league in snapshot["leagues"] if LEAGUES[league["id"]] == key
                 for p in league["rosters"] if p["pos"] == "RB" and p.get("gsis") in display[key]["flags"]}
        audit_file = source / "desk" / f"flags-{key}.json"
        review = hashlib.sha256(audit_file.read_bytes()).hexdigest()
        audit = json.loads(audit_file.read_text())
        blocked = {f["asset"]: f["reason"] for f in audit["flags"] if f["type"] != "plausible_market_disagreement"}
        league, = [x for x in snapshot_prices["leagues"] if x["key"] == key]
        provisional = {f["asset"] for f in audit["flags"]
                       if audit["jobs"].get(f["id"], {}).get("provisional")}
        reserve = {f["asset"] for f in audit["flags"] if f["type"] == "missing_information"
                   and "availability" in f["tags"] and "IR only" in f["tags"]}
        ir = [i for i, p in enumerate(league["players"]) if p.get("s") == "IR"
              and (i not in blocked or i in reserve) and i not in provisional and p["n"] not in flags]
        for tab in ("needs", "trades", "insights"):
            file = source / "desk" / f"{tab}-{key}.json"
            report = json.loads(file.read_text())
            if (report["run"] != snapshot["generated"] or report["league"] != key
                    or report["market"] != snapshot_prices["ktc_asof"] or report["built"] != snapshot_prices["built"]
                    or report["rosters"] != snapshot_prices["asof"] or report["week"] != snapshot_prices["week"]
                    or report["years"] != league["years"]):
                raise ValueError("Refresh prices against the current MaxPF run first")
            if report["review"] != review:
                raise ValueError("Refresh the Desk after reviewing this week's gaps")
            if tab == "trades":
                plan = report.get("plan", {})
                if plan.get("owner") != league["me"] or plan.get("method") != "starters-v1":
                    raise ValueError("Rebuild the weekly team plan with the finder")
                if plan.get("prizes") != dict(method="paired-v1", paths=32768, rate=.08, primary="lineup", years=5):
                    raise ValueError("Missing paired payout run")
                if report["recent"] != league["trades"]:
                    raise ValueError("Refresh league trades with the roster")
                packages = plan["packages"] + plan["uneven"]
                for idea in packages:
                    left, right = idea["out"], idea["into"]
                    ids = left + right
                    partner = league["players"][right[0]]["o"]
                    if ((len(left), len(right)) not in ((1, 2), (2, 1), (2, 2)) or
                            len(ids) != len(set(ids)) or partner == league["me"] or
                            any(league["players"][i]["o"] != league["me"] for i in left) or
                            any(league["players"][i]["o"] != partner for i in right)):
                        raise ValueError("Package does not match roster ownership")
                for row in report["comparisons"] + packages:
                    result = row["prize"]
                    delta = result["us"] - result["finish"] - result["weekly"] - result["tail"]
                    if not abs(delta) <= .020001 or min(result["se"], result["otherSe"]) < 0:
                        raise ValueError("Check the paired payout components")
                watch = set(plan["sell"] + plan["monitor"] + [t["id"] for t in plan["targets"]])
                actions = set(watch)
                for package in packages:
                    actions.update(package["out"] + package["into"])
                for offer in plan["offers"]:
                    actions.update((offer["out"], offer["into"]))
                    a, b = (league["players"][offer[k]] for k in ("out", "into"))
                    deal = report["comparisons"][offer["index"]]
                    if (a["o"] != league["me"] or b["o"] == league["me"] or
                            (a["n"], b["n"], league["teams"][b["o"]]) !=
                            (deal["send"], deal["receive"], deal["partner"])):
                        raise ValueError("Offer no longer matches the finder")
                for i in actions:
                    p = league["players"][i]
                    if i in ir and i not in watch:
                        continue
                    if i in blocked or i in provisional or p.get("s") or p["n"] in flags:
                        raise ValueError("Team plan includes a player under review")
            if tab == "insights" and report.get("ir") != ir:
                raise ValueError("Refresh the IR trade warnings with this review")
            if tab == "insights" and report["tiers"] != [
                    {k: p[k] for k in ("n", "k", "gap", "t5")} for p in league["ktc_picks"]]:
                raise ValueError("Stale KTC pick curve")
            if tab == "insights" and report["checks"] != {str(i): reason for i, reason in blocked.items()}:
                raise ValueError("Inconsistent player warnings")
            if report.get("rbFlags") != flags:
                raise ValueError("Rebuild all reports with the same RB cohorts")
            if tab == "needs" and any(report.get(k) != display[key][k] for k in ("levels", "blends", "hiddenRB")):
                raise ValueError("Rebuild the prospect display metadata")
            if tab == "needs":
                roster, = [x for x in snapshot["leagues"] if LEAGUES[x["id"]] == key]
                if any(audit[k] != report[k] for k in ("run","league","built","week","market")):
                    raise ValueError("Review this week's gaps before copying the Desk")
                rights = [(r["season"], r["round"], r["from"], r["owner"]) for r in roster["pick_owners"]]
                priced = [(r["season"], r["rd"], r["frm"], r["o"]) for r in league["players"] if r["p"] == "PICK"]
                if sorted(rights) != sorted(priced):
                    raise ValueError("Rebuild pick prices with the current MaxPF inventory")
                identities = {(r["owner"], r["pos"], r["name"]): "n"+str(r["pid"]) for r in roster["rosters"]}
                screened = audit["passed"] + [[f["asset"], f["id"]] for f in audit["flags"]]
                expected = [[i, identities[p["o"], p["p"], p["n"]]]
                            for i, p in enumerate(league["players"]) if p["p"] != "PICK"]
                if sorted(screened) != expected:
                    raise ValueError("Incomplete roster screen before building Insight comparisons")
                for flag in audit["flags"]:
                    p = league["players"][flag["asset"]]
                    if (p["n"], p["p"], p.get("gap"), identities[p["o"], p["p"], p["n"]]) != (
                            flag["name"], flag["pos"], flag["gap"], flag["id"]):
                        raise ValueError("Stale market review")
                files.append(audit_file)
                basis = profile_basis(league, report, roster)
                basis["review"] = review
                for flag in audit["flags"]:
                    if flag["asset"] not in blocked:
                        basis["rows"][flag["id"]]["context"] = flag["reason"]
                extra[f"basis-{key}.json"] = json.dumps(basis,
                    separators=(",", ":"), allow_nan=False) + "\n"
                extra[f"values-{key}.json"] = json.dumps(dict(values(league, report, blocked), review=review, future=report["future"], slots=prices, draftSync=sync), allow_nan=False,
                                                          separators=(",", ":")) + "\n"
            files.append(file)
    with tempfile.TemporaryDirectory(dir=hub.parent) as temp:
        for file in files:
            Path(temp, file.name).write_bytes(file.read_bytes())
        extra["lineup.js"] = (source.parent / "page/lineup.cjs").read_text().split("// Node exports")[0]
        if "function teamValue(" not in extra["lineup.js"]:
            raise ValueError("Missing lineup calculations")
        finder = (source.parent / "page/finder.cjs").read_text()
        extra["finder.js"] = finder.split("// Browser code\n", 1)[1].split("// Node exports")[0]
        if "function finderPrice(" not in extra["finder.js"]:
            raise ValueError("Missing finder rules")
        # Bind the cold price rows to the exact lazy files used by the calculator.
        # No executable page or second public roster is needed for the release check.
        for key in LEAGUES.values():
            name = f"values-{key}.json"
            price_rows = json.loads(extra[name])
            linked = [f"{part}-{key}.json" for part in ("basis", "trades", "insights", "needs")]
            linked += ["lineup.js", "finder.js", name]
            price_rows["files"] = {
                part: hashlib.sha256(extra[part].encode() if part in extra
                                     else Path(temp, part).read_bytes()).hexdigest()
                for part in linked
            }
            extra[name] = json.dumps(price_rows, allow_nan=False, separators=(",", ":")) + "\n"
        for name, content in extra.items():
            file = Path(temp, name)
            file.write_text(content)
            files.append(file)
        updated = Path(temp, "latest.json")
        updated.write_text(json.dumps(snapshot, allow_nan=False, separators=(",", ":")))
        if original != season.read_bytes():
            raise ValueError("MaxPF changed during the copy")
        for file in files:
            Path(temp, file.name).replace(hub / "ktc-redux" / file.name)
        updated.replace(season)


if __name__ == "__main__":
    hub = Path(sys.argv[1]).resolve()
    copy(hub)
    for command in (["build_resale_play.py", ROOT], ["research_study.py", "--copy"]):
        subprocess.run([sys.executable, "-I", hub / "tools" / command[0], *command[1:]], check=True)
