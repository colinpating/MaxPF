"""Rejoin a matching Redux build to a saved MaxPF run without rerunning simulations.

python -I tools/refresh_tank_values.py path/to/latest.json > /tmp/latest.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.publish import KTC_REDUX, with_ktc
from maxpf.tank import spot_values, POINT


def reprice(tank, key, path):
    """Reprice the same simulated slots, including traded rights. A new curve
    invalidates the paired errors, which require the original joint draws."""
    if tank.get("basis") != "five-season-all-prizes":
        return  # legacy snapshots are never presented as payout comparisons
    values = spot_values(path, {"superflex": key == "sf"}, tank["season"])
    if values is None:
        raise ValueError("Missing current draft curve")
    curve = values.round(8).tolist()
    if curve == tank["curve"]:
        return

    def value(row):
        total = 0
        for identity, counts in row["slots"].items():
            first = (int(identity.split("-")[0]) - 1) * len(counts)
            total += sum(n * curve[first+i] for i,n in enumerate(counts)) / sum(counts)
        return total

    base = tank["base"]
    before = value(base)
    base["pick_value"] = round(before, 2)
    rows = tank["rows"] + tank["ladder"]
    if tank.get("skip_waivers"):
        rows.append(tank["skip_waivers"])
    for row in rows:
        after = value(row)
        cost = (base["prizes"] - row["prizes"]) / POINT
        if "pick_value" in row:
            row["pick_value"] = round(after, 2)
        row.update(gain=round(after-before, 2), gain_cash=round((after-before) * POINT, 4),
                   net=round(after-before-cost, 2))
        row.pop("net_se", None)
        row.pop("gain_se", None)
    tank["curve"] = curve
    tank["repriced"] = True


def refresh(snapshot, path=KTC_REDUX):
    source = json.loads(Path(path).read_text())
    if not source.get('built') or source['asof'] != snapshot['generated'][:10]:
        raise ValueError("Redux must use this MaxPF roster date")
    for league in snapshot['leagues']:
        matches = [g for g in source['leagues'] if g['name'] == league['name']]
        if len(matches) != 1:
            raise ValueError("Expected one matching league")
        g = matches[0]
        # Sleeper counts playoff legs. Redux's NFL window stops at week 17.
        # Compare the completed regular season, still checking the exact run below.
        end = league.get('reg_end', max(league['last_scored'], source['week']))
        if (league.get('error') or league['next'].get('error') or league['updated'] != snapshot['generated']
                or min(league['last_scored'], end) != min(source['week'], end) or g['teams'] != league['teams']
                or g['me'] != league['me']):
            raise ValueError("League data stale or teams changed")
        # The date alone cannot distinguish two simulations on the same day.
        saved = {row['i']: row for row in league['next']['rows']}
        odds = g['maxpf_next']['rows']
        if (len(odds) != len(saved) or not odds or
                any(any(saved.get(row['i'], {}).get(key) != value for key, value in row.items())
                    for row in odds)):
            raise ValueError("Redux and MaxPF contain different simulation results")
        for tab in ('now', 'next'):
            tank = league[tab].get('tank')
            if not tank:
                continue
            if (tank.get('ktc_asof') or '') > source['built']:
                raise ValueError("Refusing an older Redux build")
            ours = [(p['n'], p['p']) for p in g['players'] if p['o'] == g['me']]
            for row in tank['rows']:
                if ours.count((row['player'], row['pos'])) != 1:
                    raise ValueError("Check player identity and ownership before refreshing")
                for field in ('t5', 'later', 'k'):
                    row.pop(field, None)
            if 'basis' in tank:
                reprice(tank, g['key'], Path(path).with_name('pick_values.json'))
            with_ktc(tank, g['name'], g['me'], path)
            if tank.get('ktc_asof') != source['built']:
                raise ValueError("Redux join failed")
    return snapshot


if __name__ == '__main__':
    json.dump(refresh(json.loads(Path(sys.argv[1]).read_text())), sys.stdout, separators=(',', ':'))
