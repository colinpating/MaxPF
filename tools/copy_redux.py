"""Copy the current Redux page and both Desk reports to a local Pages checkout."""
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.desk import LEAGUES
from tools.refresh_tank_values import refresh


def copy(hub):
    source = ROOT / "fit/ktc/current"
    season = hub / "maxpf/data/latest.json"
    original = season.read_bytes()
    snapshot = json.loads(original)
    if {x["id"] for x in snapshot["leagues"]} != set(LEAGUES) or len(snapshot["leagues"]) != 2:
        raise ValueError("Review league rollover")
    page = source / "index.html"
    embedded = json.loads(page.read_text().split('id="data">')[1].split('</script>')[0])
    if embedded != json.loads((source / "roster_titles.json").read_text()):
        raise ValueError("Rebuild the HTML from current rosters first")
    refresh(snapshot)
    files = [page]
    for key in LEAGUES.values():
        model, = [league for league in embedded["leagues"] if league["key"] == key]
        for tab in ("needs", "trades", "insights"):
            file = source / "desk" / f"{tab}-{key}.json"
            report = json.loads(file.read_text())
            if (report["years"] != model["years"] or report["week"] != embedded["week"]
                    or report["rosters"] != embedded["asof"]
                    or report["run"] != snapshot["generated"] or report["league"] != key
                    or report["market"] != embedded["ktc_asof"] or report["built"] != embedded["built"]):
                raise ValueError("Refresh Redux against the current MaxPF run first")
            files.append(file)
    with tempfile.TemporaryDirectory(dir=hub.parent) as temp:
        for file in files:
            Path(temp, file.name).write_bytes(file.read_bytes())
        updated = Path(temp, "latest.json")
        updated.write_text(json.dumps(snapshot, allow_nan=False, separators=(",", ":")))
        if original != season.read_bytes():
            raise ValueError("MaxPF changed during the copy")
        for file in files:
            Path(temp, file.name).replace(hub / "ktc-redux" / file.name)
        updated.replace(season)


if __name__ == "__main__":
    copy(Path(sys.argv[1]).resolve())
