"""The list of next season's starting quarterbacks: who it moves, by how much, and that no list means no change."""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "fit/ktc")]
ns = pytest.importorskip("next_starters")
SEASON = ns.NOW + 1


def book(folder):
    """Both price files with two quarterbacks and a back."""
    d = pd.DataFrame(dict(player_id=["a", "b", "c"], name=["Al Starter", "Bo Backup Jr.", "Cy Back"], pos=["QB", "QB", "RB"], method="one"))
    d = d.assign(**{y: [5.0, 1.234567890123456, 3.0] for y in ns.YEARS})
    for name in ns.FILES.values():
        ns.save(d, folder / name)


def listed(folder, *rows, season=SEASON):
    path = folder / "qb_starters.csv"
    pd.DataFrame([(season, i, n, w, "") for i, n, w in rows], columns=ns.COLUMNS).to_csv(path, index=False)
    return path


def test_the_cut_is_the_one_we_tested():
    tested = json.loads((ROOT / "fit/versus_ktc/fixes.json").read_text())
    assert {lg: list(keep) for lg, keep in ns.KEEP.items()} == {lg: r["quarterbacks"]["end_of_season"]["cut"]["factors"] for lg, r in tested.items()}


def test_git_keeps_the_list():
    # .gitignore skips CSV files. A list left out of the commit would drop off at the next refresh without a word.
    assert subprocess.run(["git", "check-ignore", "-q", "fit/ktc/qb_starters.csv"], cwd=ROOT).returncode == 1


def test_only_a_no_moves_a_price(tmp_path):
    book(tmp_path)
    before = {lg: pd.read_csv(tmp_path / f, float_precision="round_trip").set_index("player_id") for lg, f in ns.FILES.items()}
    text = ns.apply(tmp_path, ns.read(listed(tmp_path, ("a", "Al Starter", "yes"), ("b", "bo backup jr", "No"))))
    for lg, f in ns.FILES.items():
        d, (first, later) = pd.read_csv(tmp_path / f, float_precision="round_trip").set_index("player_id"), ns.KEEP[lg]
        assert (d.loc[["a", "c"], ns.YEARS] == before[lg].loc[["a", "c"], ns.YEARS]).all(axis=None)
        assert (d.loc["b", ns.YEARS] / before[lg].loc["b", ns.YEARS]).tolist() == pytest.approx([first] + [later] * 4)
        assert d.title5["b"] == round(d.loc["b", ns.YEARS].sum(), 1)
    assert "Bo Backup Jr. $" in text and "Al Starter" not in text and "Cy" not in text
    # A second run starts from the full price, and taking the list away puts the file back.
    once = [(tmp_path / f).read_bytes() for f in ns.FILES.values()]
    ns.apply(tmp_path, ns.read(tmp_path / "qb_starters.csv"))
    assert [(tmp_path / f).read_bytes() for f in ns.FILES.values()] == once
    assert ns.apply(tmp_path, None) == ""
    for lg, f in ns.FILES.items():
        assert pd.read_csv(tmp_path / f, float_precision="round_trip").set_index("player_id").equals(before[lg])


def test_trying_a_list_changes_nothing(tmp_path, capsys, monkeypatch):
    book(tmp_path)
    once = {f.name: f.read_bytes() for f in tmp_path.iterdir()}
    path = listed(tmp_path / "..", ("b", "Bo Backup Jr.", "no"))
    monkeypatch.setattr(sys, "argv", ["next_starters.py", str(tmp_path), "--try", str(path)])
    ns.main()
    shown = capsys.readouterr().out
    assert "Bo Backup Jr. $" in shown and {f.name: f.read_bytes() for f in tmp_path.iterdir()} == once
    assert ns.apply(tmp_path, ns.read(path)).strip() == shown.strip()       # the same list, applied


def test_no_list_leaves_the_files_alone(tmp_path):
    book(tmp_path)
    once = [(tmp_path / f).read_bytes() for f in ns.FILES.values()]
    assert ns.read(tmp_path / "qb_starters.csv") is None and ns.apply(tmp_path, None) == ""
    assert [(tmp_path / f).read_bytes() for f in ns.FILES.values()] == once


def test_a_quarterback_without_an_answer_keeps_his_price_and_gets_named(tmp_path):
    book(tmp_path)
    text = ns.apply(tmp_path, ns.read(listed(tmp_path, ("b", "Bo Backup Jr.", "open"), ("a", "Al Starter", ""))))
    assert "nobody moves" in text and "no change: Al Starter" in text and "Bo" not in text


def test_mistakes_stop_the_refresh(tmp_path):
    book(tmp_path)
    for rows in ([("a", "Al Starter", "maybe")], [("a", "Al Starter", "no"), ("a", "Al Starter", "yes")]):
        with pytest.raises(ValueError):
            ns.read(listed(tmp_path, *rows))
    for row in (("zz", "Al Starter", "no"), ("a", "Bo Backup", "no"), ("c", "Cy Back", "no")):       # wrong id, wrong name, wrong position
        with pytest.raises(ValueError):
            ns.apply(tmp_path, ns.read(listed(tmp_path, row)))


def test_the_list_ends_when_its_season_starts(tmp_path):
    rows = [("b", "Bo Backup Jr.", "no")]
    assert ns.read(listed(tmp_path, *rows, season=SEASON), season=SEASON) is not None
    assert ns.read(listed(tmp_path, *rows, season=SEASON), season=SEASON + 1) is None
    with pytest.raises(ValueError):
        ns.read(listed(tmp_path, *rows, season=SEASON + 1), season=SEASON)
