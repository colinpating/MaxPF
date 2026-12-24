"""Compare prior-method annual forecasts with the release on settled replay years."""

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd


def check(history, lg, cash):
    """One latest capture per observed NFL week. Never use a partial outcome season."""
    weeks = {}
    for r in sorted(history, key=lambda r: r["as_of"]):
        if "shadow_overrides" in r:
            weeks[r["season"], r["week"]] = r
    scores = []
    for (base, week), r in sorted(weeks.items()):
        year = base + 1
        if year not in cash:
            continue
        changed = r["shadow_overrides"][lg]
        players = r["players"][lg]
        if not set(changed).issubset(players):
            raise ValueError("Orphan previous price")
        errors = []
        for pid, item in players.items():
            if item["method"] != "one":
                continue
            now = item["annual"][str(year)]
            old = changed.get(pid, item["annual"])[str(year)]
            settled = cash[year].get(pid, 0.0)
            errors.append([(37 * now - settled) ** 2, (37 * old - settled) ** 2])
        scores.append(np.mean(errors, 0) if len(errors) >= 100 else [np.nan] * 2)
    if len(scores) < 8 or not np.isfinite(scores[-8:]).all():
        return f"Pending ({len(scores)} settled of 8 required, {len(weeks) - len(scores)} awaiting payouts)."
    now, old = np.mean(scores[-8:], 0)
    action = "REVIEW ROLLBACK" if now > 1.05 * old else "Keep monitoring"
    return f"{action}. Last eight settled weekly MSEs average {now:.2f} vs {old:.2f} previous."


def monitor(record, root, home):
    history = [record]
    for path in Path(root).glob("*.json*"):
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt") as src:
            old = json.load(src)
        if (
            old["as_of"] < record["as_of"]
            and old.get("shadow_family") == record["shadow_family"]
        ):
            history.append(old)
    lines = [
        "Previous pricing in shadow. Review if annual dollar MSE exceeds the previous method by over 5% across eight settled weeks."
    ]
    for lg in ("sf", "1qb"):
        labels = pd.read_csv(home / f"replay_payout_{lg}.csv")
        if labels.duplicated(["pid", "season"]).any():
            raise ValueError("Duplicate settlement")
        # Only complete annual replay files promoted by the yearly scoring review.
        cash = {
            year: g.set_index("pid").cash.to_dict()
            for year, g in labels.groupby("season")
            if year < record["season"]
        }
        lines.append(
            f"{lg} · {len(record['shadow_overrides'][lg])} changed. "
            + check(history, lg, cash)
        )
    return "\n".join(lines) + "\n"
