"""Week 14 release cross-check against 327453a. Uses public NFL inputs, never 2026 outcomes."""

import io
import json
import subprocess
import numpy as np
import pandas as pd
import pricing as p
from roles import RAW
from medical import unavailable
from direction import curve


def verify():
    import te_evidence

    reserve, out = unavailable(RAW, 2026, 14)
    roles = pd.read_parquet(p.Y / "roles-now.parquet")
    roles = roles[roles.t.eq(2026)]
    rows = []
    for lg in p.FORMATS:
        name = "dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv"
        old = pd.read_csv(
            io.BytesIO(
                subprocess.check_output(
                    ["git", "show", "327453a:fit/ktc/current/" + name], cwd=p.HERE
                )
            )
        ).set_index("player_id")
        n = pd.read_csv(p.K / "current" / name).set_index("player_id").loc[old.index]
        new = n[p.om.YEARS]
        before = old[p.om.YEARS]
        pred = before.copy()
        # Research repricer. Rebuild exposure and all five annual contributions.
        f, pars = p.now(lg)
        f = f.merge(
            roles[roles.h.eq(1)][["player_id", "opener2", "recent_n", "starts"]].rename(
                columns={"opener2": "opener"}
            ),
            on="player_id",
        )
        f = f[f.recent_n.ge(3) & ~f.player_id.isin(reserve | set(out))].reset_index(
            drop=True
        )
        target = (
            roles.pivot(index="player_id", columns="h", values="direct2")
            .reindex(f.player_id)
            .values
        )
        r = json.loads((p.HERE / "directional.json").read_text())["A"]["rule"]
        expected = curve(f, None, target, [r])[0]
        for j in range(5):
            f[f"basejob_{j+1}"] = target[:, j]
            f[f"newjob_{j+1}"] = expected[:, j]
        z, _ = p.reprice(f, lg, pars[lg, 2026], [("basejob", 1), ("newjob", 1)], False)
        wt = np.repeat(f.weight.values[:, None], 5, axis=1)
        wt[f.year.eq(3), 4] = 0
        pred.loc[f.player_id] += (z[1] - z[0]) * (1 - wt)
        # Reconstruct the two component prices by undoing the previous blend.
        d = old[old.pos.eq("TE") & old.exp.between(0, 2) & old.prior_weight.notna()]
        board = (
            pd.read_csv(p.K / "current/prospect_recent.csv")
            .set_index("player_id")
            .loc[d.index]
        )
        shares = json.loads((p.K / f"rookie_shares_{lg}.json").read_text())["shares"][
            "TE"
        ]["share"]
        prior = np.array(
            [
                [
                    (
                        p.future(row, lg, y, shares)
                        if y - row.draft_class < len(shares)
                        else np.nan
                    )
                    for y in range(2027, 2032)
                ]
                for _, row in board.iterrows()
            ]
        )
        a = before.loc[d.index].values
        u = te_evidence.evidence(
            RAW, d.index.to_series(), board.draft_class.values, 2026, 14
        )
        w = d.prior_weight.values
        w2 = np.minimum(
            w, (w + 1 / (1 + 128 * u * (board.pick.values / 100) ** (-0.25))) / 2
        )
        np.testing.assert_allclose(n.loc[d.index].prior_weight, w2)
        pred.loc[d.index] = a + np.nan_to_num(prior - a) * ((w2 - w) / (1 - w))[:, None]
        np.testing.assert_allclose(pred, new, atol=1e-7, rtol=0)
        np.testing.assert_allclose(
            old.loc[old.pos != "TE", "prior_weight"],
            n.loc[old.pos != "TE", "prior_weight"],
        )

        def desk(x):
            return np.rint((x * p.W).round(2).sum(axis=1) * 37)

        changed = ~np.isclose(new, before, atol=1e-7, rtol=0, equal_nan=True).all(1)
        print(
            lg,
            "all forecasts match",
            len(n),
            "moved",
            n[changed].pos.value_counts().to_dict(),
        )
        keep = changed | n.name.isin(
            [
                "Jaxson Dart",
                "Drake Maye",
                "Dak Prescott",
                "Jared Goff",
                "Emmett Johnson",
                "RJ Harvey",
                "Trevor Etienne",
                "Jacory Croskey-Merritt",
                "Ashton Jeanty",
                "Ty Simpson",
                "Shedeur Sanders",
            ]
        )
        rows.append(
            pd.DataFrame(
                dict(
                    lg=lg,
                    name=n.name,
                    pos=n.pos,
                    before=desk(before),
                    after=desk(new),
                    prior_old=old.prior_weight,
                    prior_new=n.prior_weight,
                )
            )[keep]
        )
    pd.concat(rows).to_csv(p.HERE / "second_now.csv", index=False, float_format="%.5f")


if __name__ == "__main__":
    verify()
