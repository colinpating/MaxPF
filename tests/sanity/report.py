"""Run manually. Every question is advisory, including missing evidence."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
K = ROOT / "fit/ktc"
C = K / "current"
sys.path.insert(0, str(K))
import one_method as om
from career_model import extend
from credibility import weekly_weight
from te_evidence import fade
from prospect_years import annual_prices


def read(path):
    return json.loads(path.read_text())


def report():
    stamp = read(C / "desk/trades-sf.json")
    cut = stamp["week"]
    now = stamp["years"][0] - 1
    lines = [
        "# Football sanity report",
        "",
        f"Week {cut} snapshot built {stamp['built']} · advisory only. SF first. A price point is $37. Prices use the discounted annual columns. Flags start a conversation, thresholds are illustrations. Historical trade checks use their own recorded comparisons. Fixed-game examples use Week 14.",
        "",
        "| Question | Read | Evidence and interpretation |",
        "|---|---|---|",
    ]

    def show(title, flag, msg):
        lines.append(f"| {title} | {'Look' if flag else 'OK'} | {msg} |")

    def section(fn):
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - a failed diagnostic must not block
            lines.append(
                f"| {fn.__name__} | Missing | {type(e).__name__} · check inputs before drawing conclusions. |"
            )

    spec = read(ROOT / "fit/blend/frozen.json")["winner"]
    years = [f"t{y}" for y in stamp["years"]]
    w = 1.08 ** -np.arange(5)

    def price(s):
        d = pd.read_csv(C / f"dynasty_title{s}.csv")
        d["price"] = d[years].values @ w
        return d

    sf, one = price(""), price("_1qb")

    def wt(pos, g=0, e=0, week=14):
        return weekly_weight([pos], [g], [e], week, spec)[0]

    @section
    def rookie_questions():
        sitters = sf.query(
            "pos=='QB' and exp==0 and prior_weight==prior_weight"
        ).sort_values(["g", "pick"])
        r = sitters.iloc[0]
        show(
            "Sitting QB",
            r.prior_weight < 0.2,
            f"{r['name']}, {r.g:.0f} statistical games, {r.prior_weight:.1%} draft weight and {r.price:.2f} points. A plan to sit could look like failure.",
        )
        gap = wt("QB") - wt("QB", 13)
        show(
            "Job vs clock",
            gap < 0.01,
            f"A rookie QB playing 13 games instead of zero loses only {100 * gap:.2f} extra percentage points of draft weight. The calendar does most of the work.",
        )
        diff = wt("RB") - wt("RB", 13)
        show(
            "Blocked early back",
            diff < 0.03,
            f"A blocked second-round RB and a 13-game regular differ by {100 * diff:.2f} percentage points of draft weight. Check who took the carries.",
        )
        bar = om.LV[om.RULE["sf"][0]]["RB"]
        d = sf.query(
            f"pos=='RB' and exp==0 and pick>100 and g>=8 and level>{bar}"
        ).sort_values("level", ascending=False)
        if len(d):
            r = d.iloc[0]
            show(
                "Late RB with a role",
                r.prior_weight > 0.5,
                f"{r['name']} at pick {r.pick:.0f} has a {r.level:.1f} scoring level but still {r.prior_weight:.0%} draft weight. Ask whether the job survives free agency.",
            )
        else:
            show(
                "Late RB with a role",
                True,
                "No eight-game late rookie above the SF level this week.",
            )
        r = sf.query("pos=='RB' and exp==0 and pick<=32").sort_values("price").iloc[-1]
        show(
            "Investment vs breakout",
            r.level < om.LV["100"]["RB"],
            f"{r['name']} costs {r.price:.1f} despite scoring at a {r.level:.1f} level in {r.g:.0f} games. Check the price against the route back to touches.",
        )

        def te_weight(games, snaps):
            return float(fade(wt("TE", games), 100, np.asarray(snaps / 700), 14))

        diff = te_weight(0, 0) - te_weight(1, 20)
        show(
            "First TE target",
            diff > 0.1,
            f"Pick 100 at Week 14, zero snaps to 20 snaps and one statistical game costs {100*diff:.1f} percentage points. Check blocking versus receiving.",
        )
        te = sf.query("pos=='TE' and exp<=2 and prior_weight==prior_weight")
        ceiling = weekly_weight(te.pos, te.career_games, te.exp, cut, spec)
        raised = te.prior_weight.values > ceiling + 1e-8
        show(
            "No new TE credit for sitting",
            bool(raised.any()),
            f"{int(raised.sum())} of {len(te)} linked TEs above calendar weight. The provisional update can only lower it.",
        )
        show(
            "TE use beyond the box score",
            True,
            f"Pick 100 at 12 games and 400 snaps retains {te_weight(12,400):.1%}. Check routes. LaPorta and Bowers exposed recent overpricing risk.",
        )
        diff = wt("WR", 1)
        show(
            "Thin WR evidence",
            diff < 0.1,
            f"One game leaves {diff:.1%} at Week 14. Check whether the receiver was available.",
        )
        q = sf.query("prior_weight==prior_weight and career_games<=3")
        show(
            "Thin-sample leaders",
            q.price.max() > 3,
            f"{len(q)} linked players have ≤3 career games. Highest is {q.loc[q.price.idxmax(), 'name']} at {q.price.max():.2f}. Check role before making an offer.",
        )
        show(
            "Injury vs benching",
            True,
            f"Identical four-game RBs get {wt('RB', 4):.1%} even with different medical histories. The live weight cannot distinguish them.",
        )
        g = max(abs(wt(p, i) - wt(p, i + 1)) for p in om.POS for i in range(16))
        show(
            "Fourth game or other cliff",
            g > 0.05,
            f"Calendar component only. Largest isolated step across games 0–16 is {100 * g:.2f} percentage points.",
        )
        g = max(wt(p, 0, 0, i) - wt(p, 0, 0, i + 1) for p in om.POS for i in range(14))
        show(
            "Early calendar",
            g > 1 / 7 + 1e-9,
            f"Largest weekly loss at fixed zero games is {g:.1%}. Check sudden changes in the absence of evidence.",
        )

    @section
    def context():
        x = pd.read_csv(ROOT / "fit/absence/coverage.csv").set_index("season").loc[now]
        if x.last_week != cut:
            raise ValueError("Dated NFL context unavailable")
        show(
            "RB competition",
            x.early_rb_blocks > 0,
            f"{x.early_rb_blocks} low weeks for top-100 backs behind a first option who played. Chart rank alone cannot assign blame.",
        )
        show(
            "Repeated injury reports",
            x.six_medical_weeks > 0,
            f"{x.six_medical_weeks} young players have at least six medical weeks. Check clearance before extrapolating missed games.",
        )

    @section
    def career_questions():
        a = pd.read_csv(ROOT / "fit/longrun/transitions.csv").query("lg=='sf'")
        show(
            "Exits in aging",
            a.exits.min() == 0,
            f"{a.exits.sum()} exits in the transition audit. Missing next years count, including retirement. Exit is not a confirmed retirement.",
        )
        show(
            "Returns after missing a year",
            a.returns.sum() > 0 and not read(K / "adjacent.json")["sf"]["survival"][1],
            f"{a.returns.sum()} historical returns. Check how many comebacks the selected simulation permits.",
        )
        for p in ["QB", "WR"]:
            x = sf[(sf.pos == p) & (sf.age < 28) & (sf.price >= 3)]
            show(
                p + " after year five",
                x.tail_points.median() <= 0,
                f"{len(x)} young {p}s above three have median estimated tail {x.tail_points.median():.2f} before normalization. Do not add it twice.",
            )
        for p in om.POS:
            peak = 0
            for config in read(K / "adjacent.json").values():
                a = pd.DataFrame(
                    {
                        "age": np.arange(23, 34),
                        "pos": p,
                        "live": 10.0,
                        "k": 0.08,
                        "beta": -0.2,
                        "par": 30.0,
                    }
                )
                fac, _ = extend(a, config)
                peak = max(peak, np.max(abs(np.diff(fac) / fac[:-1])))
                if (np.diff(fac) > 1e-9).any():
                    peak = np.inf
            show(
                p + " ages 23–33",
                peak > 0.05001,
                f"At fixed year-five strength the largest annual factor change across formats is {peak:.2%}. Check for bumps over 5% or increases.",
            )

    @section
    def leagues():
        z = sf.merge(one, on="player_id", suffixes=("", "1"))
        q = z[z.pos.eq("QB")].nlargest(24, "price")
        show(
            "Second QB slot",
            (q.price < q.price1).any(),
            f"{sum(q.price > q.price1)}/24 top SF QBs cost more than in 1QB. Investigate any inversion.",
        )
        te = z[z.pos.eq("TE")].nlargest(12, "price")
        show(
            "TE premium response",
            te.price.median() < te.price1.median(),
            f"Same top 12 TEs have median {te.price.median():.2f} vs {te.price1.median():.2f}. Both scoring and replacement move.",
        )
        show(
            "TE rule date",
            om.RULE != {"sf": ["100"] * 5, "1qb": ["50"] * 5},
            "Catch settings through all five seasons "
            + str(om.RULE["sf"])
            + " / "
            + str(om.RULE["1qb"])
            + " in hundredths.",
        )
        for l, ref in [
            ("100", [13.43, 7.84, 8.29, 7.74]),
            ("50", [17.72, 8.54, 9.05, 7.48]),
        ]:
            gap = np.array([om.LV[l][p] for p in om.POS]) - ref
            show(
                ("SF" if l == "100" else "1QB") + " replacement",
                max(abs(gap)) > 1,
                "Payout threshold minus old started-lineup proxy at the same catch scoring, QB/RB/WR/TE "
                + "/".join(f"{x:+.2f}" for x in gap)
                + ". Different targets and replay settings can explain a point or more.",
            )
        m = pd.read_csv(C / "ktc_vs_dynasty_title.csv")
        m = m.dropna(subset=["title5"]).merge(
            sf[["player_id", "price"]], on="player_id", validate="one_to_one"
        )
        err = max(abs(m.price - m.title5))
        show(
            "Discount once",
            err > 0.001,
            f"Largest difference from the public SF comparison is {err:.5f} points. The comparison columns already include the discount.",
        )
        h = pd.read_csv(C / "prospect_recent.csv")
        for lg in om.RULE:
            annual_prices(h, lg, h["title_" + lg])
        show(
            "Prospect units",
            False,
            f"Annual columns reconcile for {len(h)} prospects in both formats.",
        )
        for lg in om.RULE:
            p = np.array(read(C / "pick_values.json")[lg][f"spots_{now + 1}"]) @ w
            show(
                lg + " slot order",
                max(np.diff(p)) > 0.02,
                f"First and twelfth cost {p[0]:.2f} and {p[11]:.2f}. Largest later-slot advantage {max(0, max(np.diff(p))):.2f}.",
            )

    @section
    def distant_picks():
        curves = read(C / "pick_values.json")
        for league in read(C / "roster_titles.json")["leagues"]:
            key = league["key"]
            draft = now + 3
            rights = [p for p in league["players"] if p.get("season") == draft and p["p"] == "PICK"]
            slots = np.array(curves[key][f"spots_{draft}"])
            n = len(league["teams"])
            rounds = slots.reshape(-1, n, 5).mean(axis=1) @ (w / 1.08**2)
            bad = len({(r["rd"], r["frm"]) for r in rights}) != len(slots) or len(rights) != len(slots)
            for r in rights:
                cost = sum(r["t"]) + r.get("extra", 0)
                bad |= any(r["t"][:2]) or abs(cost - rounds[r["rd"] - 1]) * 37 >= 0.005
            show(
                key + " third draft",
                bad,
                f"{len(rights)} rights. A generic first averages ${37 * rounds[0]:.2f}. "
                f"Check for no contribution before {draft} and full prices through {draft + 4}.",
            )

    @section
    def projected_drafts():
        for key in ("sf", "1qb"):
            rows = read(C / f"desk/needs-{key}.json")["future"]
            curve = np.array(read(C / "pick_values.json")[key][f"spots_{now+3}"]).reshape(-1, 12, 5)
            targets = curve.sum(axis=1)
            bad = len(rows) != 3
            for j, draft in enumerate(rows):
                payments = np.array([t[1:] for t in draft])
                weights = 1.08 ** -np.arange(2+j, 5, dtype=float)
                bad |= payments.shape != (12, len(curve), 3-j) or np.any(payments < 0)
                bad |= not np.allclose(payments.sum(axis=0), targets[:, :3-j]*weights, atol=.000061, rtol=0)
            slots = [t[0] for draft in rows for t in draft]
            show(key + " projected drafts", bad,
                 f"Mean slots {min(slots):.1f}–{max(slots):.1f}. Check one full class per draft from "
                 f"{now+3} through {now+5}, discounted only once. Only the first has trade rights.")

    @section
    def market_review():
        for league in ["sf", "1qb"]:
            audit = read(C / f"desk/flags-{league}.json")
            insights = read(C / f"desk/insights-{league}.json")
            group = audit["flags"]
            blocked = {
                r["asset"]
                for r in group
                if r["type"] != "plausible_market_disagreement"
            }
            leaks = blocked.intersection(insights["cleared"]) | blocked.difference(
                map(int, insights["checks"])
            )
            show(
                league + " unresolved reviews",
                bool(leaks),
                f"{len(blocked)} reviews pending, {len(leaks)} conflicting watchlist entries. Check both sides before calling a gap a bargain.",
            )
            clear = [x for x in group if x["asset"] not in blocked]
            rank = [x for x in clear if x["rank"]]
            passed = len(audit["passed"])
            show(
                league + " eligible price gaps",
                len(rank) < 10,
                f"{len(rank)}/50 leaders and {len(clear)+passed}/{len(group)+passed} audited names eligible. A cluster alone must not suppress a signal.",
            )
            suspect = [p["name"] for p in group if p["type"] == "suspected_model_flaw"]
            show(
                league + " forecast concerns",
                bool(suspect),
                ", ".join(suspect) or "None",
            )
            heavy = [
                f"{x['tag']} {x['count']}/25 {x['side']}"
                for x in audit["patterns"]
                if x["tag"] in om.POS and x["count"] >= 10
            ]
            show(
                league + " position concentration",
                bool(heavy),
                (", ".join(heavy) or "No position reaches ten")
                + ". Above means KTC pays more than usual. Check the shared quote curve and lineup scarcity.",
            )
        if cut < 14:
            show(
                "Starter update",
                False,
                "Before Week 14 the provisional correction is off.",
            )
            return
        report = read(C / "desk/flags-sf.json")
        jobs = report["jobs"]
        qbs = {p["id"]: p["name"] for p in report["flags"] if p["pos"] == "QB"}
        active = {
            qbs[i]: x
            for i, x in jobs.items()
            if i in qbs and x["recent"] >= 0.75 and not x["medical"]
        }
        cliffs = [
            f"{n} {j['g1']:.1f} → {j['g5']:.1f}"
            for n, j in active.items()
            if j["g5"] < 0.6 * j["g1"]
        ]
        show(
            "Young starter games",
            bool(cliffs) or not active,
            (", ".join(cliffs) or "No steep declines")
            + f". Of {len(active)} priced starters with at least three of four starts, check any projected games decline over 40% by year five.",
        )
        top = sf.query("pos=='QB' and pick==1 and exp<=2").name
        first = {n: j for n, j in active.items() if n in set(top)}
        show(
            "No. 1 picks with the job",
            not first or any(j["opener"] < 0.70 for j in first.values()),
            (
                ", ".join(f"{n} {j['opener']:.0%}" for n, j in first.items())
                or "No comparables"
            )
            + ". Check next opening day odds under 70%. These are a diagnostic, never a second multiplier.",
        )
        held = [i for i, j in jobs.items() if j["medical"]]
        show(
            "Injury vs QB job loss",
            any(jobs[i]["provisional"] for i in held),
            f"{len(held)} medical exceptions. Reserve status or a recent Out report must preserve the old games forecast.",
        )
        missed = [n for n, j in active.items() if j["opener"] > 0.80 and j["g1"] < 10]
        show(
            "Opening job vs workload",
            bool(missed),
            (", ".join(missed) or "None")
            + ". Check a likely starter over 80% with fewer than ten projected games next season.",
        )

    @section
    def trade_questions():
        d = pd.read_csv(ROOT / "fit/blend/decisions.csv")
        for _, r in d.query("test=='draft' and segment=='wrqb'").iterrows():
            show(
                r.lg + " rookie WR vs QB2",
                r.hit_new < 0.45 or r.cash_hi < 0,
                f"{r.pairs} pairs, {r.flips} flips from the old switch, {r.hit_new:.1%} hits. Repeated opponents make this volatile.",
            )
        html = (C / "index.html").read_text()
        js = html[html.index("const ktcNear") :].split("return {t1:")[0]
        js += "return {t1:" + html.split("return {t1:", 1)[1].split("\n}", 1)[0] + "\n}"
        r = json.loads(
            subprocess.check_output(
                [
                    "node",
                    "-e",
                    js
                    + "; console.log(JSON.stringify(ktcCalc([8000],[4000,4000],9999)))",
                ],
                text=True,
            )
        )
        show(
            "Consolidation",
            r["t1"] <= r["t2"],
            f"The live calculator assigns {r['t1']:.0f} vs {r['t2']:.0f} to 8000 vs two 4000s. A manager giving up the star may ask for more.",
        )

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    try:
        print(report(), end="")
    except Exception as e:  # noqa: BLE001 - a failed diagnostic must not block
        print(f"Advisory run incomplete ({type(e).__name__}). Check local inputs.")
