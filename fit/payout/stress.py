"""Fresh drafts as a blind second measurement. No re-selection on those draws."""

import numpy as np
import pandas as pd
from compare import OUT, compare, fit
from engine import fixtures
from forward import W, values
from replay import COLS, Pool, T, assemble, impact


def new(lg):
    parts = []
    for y in range(2015, 2026):
        rng = np.random.default_rng(5511000 + y)
        p = Pool(lg, y)
        sums = np.zeros((len(p.test), len(COLS)))
        for _ in range(150):
            own = p.deal(rng)
            tar = rng.integers(0, T, len(p.test)).astype("i")
            fx = fixtures(40, p.reg, rng)
            _, _, _, A, B, _ = p.simulate(own, p.waivers(own), p.test, tar)
            sums += impact(A, B, tar, fx, np.full(T, -1, "i"))
        parts.append(assemble(p, sums / 150))
        print(lg, y, flush=True)
    return pd.concat(parts, ignore_index=True)


def run():
    rows = []
    for lg in ("sf", "1qb"):
        a = new(lg)
        a.to_csv(OUT / f"{lg}_seed.csv", index=False)
        print(lg, fit(a, "payout"), flush=True)
        original = pd.read_csv(OUT / f"{lg}_base.csv")
        pd.testing.assert_frame_equal(a.iloc[:, :7], original.iloc[:, :7])
        for label, s, target in [
            ("fresh", a, "payout"),
            ("all weeks", original, "extended"),
            ("constant", original, "payout"),
        ]:
            if label == "constant" and lg != "sf":
                continue
            folder = OUT / "constant" if label == "constant" else OUT
            b = pd.read_parquet(folder / f"vet_{lg}.parquet")
            d = b[b.t < 2025].copy()
            v = s.set_index(["pid", "season"])[target] * 100
            d["v"] = sum(
                w * values(v, d.player_id, d.t + i + 1) for i, w in enumerate(W)
            )
            for start, end in [(2016, 2020), (2021, 2024)]:
                rows.append(
                    compare(d[d.t.between(start, end)], lg, f"{label} {start}", "t")
                )
    pd.DataFrame(rows).to_csv(OUT / "stress.csv", index=False)


if __name__ == "__main__":
    run()
