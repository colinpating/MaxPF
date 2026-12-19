"""Fit the training-constrained SF correction. Reuse the frozen 1QB control."""

import json
import shutil
import sys

import pandas as pd
from sf_gap import F, Format, O, deal, replay
from sim import solve


def choose():
    a = pd.read_csv(F / "train.csv", index_col="method")
    d = pd.read_csv(F / "gap.csv")
    real = d[(~d.hold) & (d.lg == "sf") & (d.method == "real")]
    assert len(real) == 21
    ok = abs(a.qb - real.qb.mean()) <= 0.5
    for col in ["sd", "gap", "share"]:
        lo, hi = real[col].quantile([0.1, 0.9])
        ok &= a[col].between(lo, hi)
    grid = a[ok].drop("real")
    winner = (grid.rate - a.loc["real", "rate"]).abs().idxmin()
    print("candidates", grid.index.tolist(), "winner", winner, flush=True)
    return winner


def run(mode, seed_offset=16000, draw_count=600):
    offset = seed_offset if mode == "precision" or mode.endswith("-precision") else 0
    if mode.endswith("precision") and offset <= 0:
        raise ValueError("Redraw offsets must be positive")
    mode = mode.removesuffix("-precision")
    first = json.loads((F / "best.json").read_text())
    winner = choose()
    kind = first if mode == "shape" else winner
    out = F / mode if mode in ("shape", "movement", "choice") else F
    out.mkdir(exist_ok=True, parents=True)
    for f in ["1qb.json", "1qb_base.csv"]:
        shutil.copyfile(O / f, out / f)
    draws = draw_count if offset else 150
    if mode == "movement":
        from sf_trades import apply, initial, patterns

        templates = [patterns(i, p) for i, _, test, p in initial() if not test]
    if mode == "choice":
        from sf_lineups import perturb

        sigma = json.loads((F / "noise.json").read_text())

    class Corrected(Format):
        def claims(self, own, seed, bids):
            self.rng_seed = seed
            if mode == "movement":
                return apply(self.template_pool, seed, kind, templates)
            return deal(self.template_pool, seed, kind)

        def play(self, *args, **kwargs):
            context = perturb(self, self.rng_seed, sigma) if mode == "choice" else self
            return Format.play(context, *args, **kwargs)

    data = []
    for y in range(2015, 2026):
        p = Corrected("sf", y)
        p.template_pool = Format("sf", y)
        p.template_pool.prep()
        # The parent audit supplies identical recipient and schedule RNG streams.
        result = solve(
            p,
            out / f"{mode}{offset or ''}{y}.csv",
            50173 + y * 251 + offset,
            0.1,
            0.2,
            draws,
        )
        data.append(result)
        print(y, flush=True)
    z = pd.concat(data, ignore_index=True)
    assert len(z) == 6318
    z.to_csv(out / (f"sf_{offset}.csv" if offset else "sf_base.csv"), index=False)
    k = replay.fit(z, "payout")
    print(k, flush=True)
    if not offset:
        (out / "sf.json").write_text(json.dumps(k))


if __name__ == "__main__":
    run(sys.argv[1], *map(int, sys.argv[2:]))
