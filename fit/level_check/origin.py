"""Reconstruct both published Redux title tables and inspect the started-lineup replays."""

import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from thresholds import FIT, SETS, om


def archived(commit, file):
    return subprocess.check_output(
        ["git", "-C", str(FIT.parent), "show", f"{commit}:fit/{file}"]
    )


def estimators():
    # Isolate the actual estimator functions without loading simulator inputs again.
    code = (FIT / "calibrate_levels.py").read_text()
    ns = {"np": np, "POS": om.POS, "least_squares": least_squares}
    exec(code[code.index("def value(") : code.index("def summarize(")], ns)  # noqa: S102 - trusted repository source
    return ns


def check(folder):
    ns = estimators()
    for variant, commit in [("nov", "09c5c2d^"), ("dec", "09c5c2d")]:
        data = []
        for lg, config in [("sf", "superflex"), ("1qb", "1qb")]:
            d = pd.read_csv(
                io.BytesIO(archived(commit, f"ktc/replay_title_odds_{lg}.csv"))
            )
            meta = json.loads(archived(commit, f"leagues/{config}_levels.json"))
            assert meta["runs"].get("waivers", False) == (variant == "dec")
            est = ns["fit_title"](d, False)
            np.testing.assert_allclose(
                [est[p] for p in om.POS],
                [meta["title_linear"][p]["est"] for p in om.POS],
                atol=1e-5,
            )
            print(variant, lg, est)
            data.append([round(est[p], 3) for p in om.POS])
            if variant == "dec" and lg == "1qb":
                np.testing.assert_allclose(
                    [meta["started"][p]["est"] for p in om.POS],
                    list(SETS["live"]["50"].values()),
                    atol=5e-9,
                    rtol=0,
                )
        a = np.array(data)
        avg = a[:, 1:3].mean(0)
        for row, rule in zip(a, ["125", "50"]):
            row[[0, 3]] += np.mean(avg - row[1:3])
            row[1:3] = avg
            np.testing.assert_allclose(
                row, list(SETS[variant][rule].values()), atol=1e-6
            )
    for file, key in [
        ("now125", "125"),
        ("now100", "100"),
        ("oldsuperflex", "125"),
        ("old1qb", "50"),
    ]:
        for historical in (False, True):
            d = replay_rows(folder, file, historical)
            compare(ns, file + ("_archive" if historical else ""), key, d)


def replay_rows(folder, file, historical=True):
    d = pd.read_csv(folder / (file + ".csv"))
    if historical:
        corrected = pd.read_csv(folder / (file + "_archive.csv"))
        assert set(corrected.season) == {2024, 2025}
        d = pd.concat([d[d.season < 2024], corrected], ignore_index=True)
    assert len(d) == 6318 and d.season.nunique() == 11
    return d


def compare(ns, file, key, d):
    for name, fit in [
        ("started", ns["fit_points"](d, "d_started")),
        ("MaxPF", ns["fit_points"](d, "d_maxpf", True)),
        ("title", ns["fit_title"](d, False)),
    ]:
        v = np.array([fit[p] for p in om.POS])
        if name == "started" and file in (
            "now125_archive",
            "now100_archive",
            "old1qb_archive",
        ):
            np.testing.assert_allclose(
                v, list(SETS["live"][key].values()), rtol=0, atol=5e-9
            )
        print(
            file,
            name,
            v.round(6),
            "max diff vs live",
            abs(v - np.array(list(SETS["live"][key].values()))).max(),
        )
    if file.startswith("old"):
        lg = "1qb" if key == "50" else "sf"
        ref = pd.read_csv(FIT / f"ktc/replay_title_odds_{lg}.csv")
        aligned = ref.merge(d, on=["pid", "season"], validate="one_to_one")
        assert len(aligned) == len(ref) == len(d)
        if file.endswith("_archive"):
            np.testing.assert_array_equal(aligned.pos_x, aligned.pos_y)
        print("position differences", (aligned.pos_x != aligned.pos_y).sum())
        for col in ("pts", "g"):
            np.testing.assert_array_equal(aligned[col + "_x"], aligned[col + "_y"])
        delta = abs(aligned.d_title_x - aligned.d_title_y)
        miss = delta > 1e-10
        if file.endswith("_archive"):
            assert not miss.any()
        print(
            file,
            "title matched",
            (~miss).sum(),
            "max difference in pp",
            100 * delta.max(),
            "unmatched by year",
            aligned.loc[miss, "season"].value_counts().to_dict(),
        )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
