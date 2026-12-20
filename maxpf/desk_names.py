"""Sleeper labels for the two public leagues. Never used for trade research."""
import re

LEAGUES = {"1312929287795400704": "sf", "1312235232723730432": "1qb"}


def validate(names, me):
    if (len(names) != 12 or len(set(names)) != 12 or me not in range(12)
            or names[me] != "cpdodger" and not names[me].endswith(" (cpdodger)")
            or any(not name or re.fullmatch(r"Team \d+", name)
                   or re.search(r"[<>|\x00-\x1f]|\d{17,}|https?://", name) for name in names)):
        raise ValueError("Unexpected public team label")


def labels(lid, rosters, users, owner):
    if lid not in LEAGUES or [r["roster_id"] for r in rosters] != list(range(1, 13)):
        raise ValueError("Unexpected public roster set")
    profiles = {u["user_id"]: u for u in users}
    me, = [i for i, r in enumerate(rosters)
           if owner == r.get("owner_id") or owner in (r.get("co_owners") or [])]
    names = []
    for roster in rosters:
        user = profiles[roster["owner_id"]]
        display = (user.get("display_name") or "").strip()
        if not display:
            raise ValueError("Missing Sleeper display name")
        team = ((roster.get("metadata") or {}).get("team_name")
                or (user.get("metadata") or {}).get("team_name") or "").strip()
        names.append(f"{team} ({display})" if team and team != display else display)
    validate(names, me)
    return names


def rename_history(entries, previous, current):
    """The roster index is stable within a season. Never join by a changed name."""
    if not entries:
        return
    if len(previous) != 12 or len(set(previous)) != 12:
        raise ValueError("Missing previous roster order")
    by_name = dict(zip(previous, current, strict=True))
    for entry in entries:
        for period in ("now", "next"):
            if period in entry:
                entry[period] = {by_name[k]: v for k, v in entry[period].items()}
