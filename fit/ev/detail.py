"""Comparable early-back decisions and current quotes across the offense variants."""

from fit.ev.evaluate import test, book, pd, np
from fit.ev.optimize import MODES
from fit.ev.situation import TMP, OUT, NAMES, EXTRA
from fit.rb_efficiency.scoring import price
from tempfile import TemporaryDirectory


def main():
    results = []
    players = []
    for m in MODES + ["selected", "previous"]:
        pred = pd.read_parquet(
            TMP / (m + ".parquet")
            if m != "previous"
            else EXTRA / "routes/all/pred.parquet"
        )
        for lg in ("sf", "1qb"):
            with TemporaryDirectory() as d:
                v = price(lg, pred, __import__("pathlib").Path(d))
                p = pd.read_csv(f"{d}/current-{lg}.csv")
                players.append(p.assign(arm=m, league=lg).query("name in @NAMES"))
            v["base"] = v.earned + v.balance * 37
            v["E"] = v["shift"]
            v["endE"] = 2 * (v.blend - v.base)
            i, j, w = book(v)
            mask = v.anchor.to_numpy()[i]
            i, j = i[mask], j[mask]
            w = (
                1
                / np.bincount(i)[i]
                / v.loc[v.anchor].groupby("t").anchor.sum().loc[v.t.values[i]].values
                / v.t.nunique()
            )
            res = test(v, (i, j, w), lg, "", "E")
            u = v[v.anchor]
            for key in ["old", "new"]:
                res["rb_rmse_" + key] = np.sqrt(np.mean((u[key] - u.blend) ** 2))
            results.append(dict(arm=m, **res))
    pd.DataFrame(results).to_csv(OUT / "variants.csv", index=False, float_format="%.7f")
    pd.concat(players).to_csv(OUT / "backs.csv", index=False, float_format="%.5f")
    a = pd.read_parquet(TMP / "input.parquet")
    hist = [
        "Todd Gurley",
        "Saquon Barkley",
        "David Johnson",
        "Najee Harris",
        "Le'Veon Bell",
        "Breece Hall",
        "Joe Mixon",
        "Derrick Henry",
    ]
    a[(a.name.isin(NAMES) & (a.t == 2026)) | a.name.isin(hist)][
        [
            "name",
            "t",
            "week",
            "carries",
            "carry",
            "ypc",
            "other",
            "ex",
            "dd",
            "rd",
            "hybrid",
            "boxes",
            "tracked",
            "ngs",
            "blocking",
            "yprr",
            "tprr",
            "carry1",
        ]
    ].to_csv(OUT / "situations.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
