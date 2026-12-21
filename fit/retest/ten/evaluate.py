"""Keep the original matching, block estimator and resampling. Drop people from both sides."""

from pathlib import Path
import sys, os

D = Path(__file__).resolve().parent
X = Path(os.environ["X"]) if "X" in os.environ else None
sys.path.insert(0, str(D.parent))
from score import pd, np, review, save
from functools import lru_cache


@lru_cache(maxsize=1)
def names():
    return (
        pd.read_parquet(Path(os.environ["RAW"]) / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
        .display_name
    )


def edges(v, m):
    for t, b in v.groupby("t"):
        q = b[m.loc[b.index]]
        p = q.old.to_numpy()[:, None]
        o = b.old.to_numpy()
        i, j = np.where(
            (abs(p - o) <= np.maximum(37, p * 0.25))
            & (q.player_id.to_numpy()[:, None] != b.player_id.to_numpy())
        )
        a = q.iloc[i]
        other = b.iloc[j]
        yield pd.DataFrame(
            dict(
                t=t,
                player_id=a.player_id.values,
                peer=other.pid.values if "pid" in other else other.player_id.values,
                old=a.old.values,
                new=a.new.values,
                truth=a.truth.values,
                earned=a.earned.values,
                b0=other.old.values,
                b1=other.new.values,
                y=other.truth.values,
                e=other.earned.values,
            )
        )


def influence(z):
    # Reweight after removal, including every appearance as peer or pick realization.
    out = []
    for t, h in z.groupby("t"):
        i, a = pd.factorize(h.player_id)
        j, b = pd.factorize(h.peer)
        count = np.bincount(i)
        gain = np.bincount(i, h.gain)
        total = gain / count
        change = np.zeros(len(b))
        lost = np.zeros(len(b))
        u, inv, n = np.unique(i * len(b) + j, return_inverse=True, return_counts=True)
        g = np.bincount(inv, h.gain)
        a1, a2 = np.divmod(u, len(b))
        valid = a[a1] != b[a2]
        rest = count[a1] - n
        effect = (gain[a1] - g) / np.maximum(1, rest) - total[a1]
        np.add.at(change, a2[valid], effect[valid])
        np.add.at(lost, a2[valid], rest[valid] == 0)
        ix = a.union(b)
        delta = pd.Series(change, index=b).reindex(ix, fill_value=0) - pd.Series(
            total, index=a
        ).reindex(ix, fill_value=0)
        num = len(a) - pd.Series(lost, index=b).reindex(ix, fill_value=0) - ix.isin(a)
        assert (num > 0).all(), "Player deletion leaves an empty origin"
        out.append((t, total.mean(), (total.sum() + delta) / num))
    ys = pd.Series({t: y for t, y, _ in out})
    drops = pd.DataFrame({t: val for t, y, val in out}).fillna(ys).mean(axis=1)
    return ys, drops


def run(k, lg, v, m, tag="selected", custom=None, check=True):
    ids = names()
    z = pd.concat(edges(v, m), ignore_index=True) if custom is None else custom.copy()
    sign = 0.5 * (np.sign(z.new - z.b1) - np.sign(z.old - z.b0))
    z["gain"] = sign * (z.truth - z.y)
    z["paid"] = sign * (z.earned - z.e)
    z["flips"] = (sign != 0).astype(int)
    a = (
        z.groupby(["t", "player_id"], sort=False)
        .agg(
            gain=("gain", "mean"),
            paid=("paid", "mean"),
            flips=("flips", "sum"),
            pairs=("peer", "size"),
        )
        .reset_index()
    )
    x = (
        v[m]
        .merge(a, how="left", on=["t", "player_id"], validate="1:1")
        .fillna({"pairs": 0, "flips": 0, "gain": 0, "paid": 0})
    )
    kw = (
        dict(seed=210126, B=5000)
        if k
        in (
            "A03",
            "A60",
            "lineup",
            "both",
            "stack",
            "stack60",
            "joint",
            "pair",
            "body",
            "plusTail",
            "plusWeekly",
        )
        else {}
    )
    r = review(x, k, lg, tag, **kw)
    if check:
        source, key = dict(
            A02=("previous", "med"),
            A03=("previous", "disp"),
            A08=("nfl", "qseat"),
            A13=("nfl", "relief"),
            A14=("nfl", "pedigree"),
            A24=("markets", "crowd"),
            A31=("late", "offseason"),
            A42=("nfl", "guard"),
            A60=("starts", "floor"),
            A83=("markets", "swap"),
        )[k]
        ref = (
            pd.read_csv(D.parent / f"{source}.csv")
            .query("id==@key and lg==@lg")
            .iloc[0]
        )
        for col in ["n", "matched", "years", "pairs", "rmse0", "bias0"]:
            assert abs(ref[col] - r[col]) < 1e-5, (k, col, ref[col], r[col])
    ys, players = influence(z)
    np.testing.assert_allclose(ys.mean(), r["gain"], atol=1.0e-7)
    loo = (ys.sum() - ys) / (len(ys) - 1)
    top = (players - ys.mean()).abs().idxmax()
    r.update(
        dropYearLow=loo.min(),
        dropYearHigh=loo.max(),
        driver=ids.get(top, "unlinked"),
        without=players[top],
        dropPlayerLow=players.min(),
        dropPlayerHigh=players.max(),
        positive=(ys > 0).sum(),
    )
    if not r["flips"]:
        r.update(mde=np.nan, driver="none")
    by = pd.DataFrame(dict(year=ys.index, gain=ys.values, without=loo.values)).assign(
        id=k, lg=lg, rule=tag
    )
    x["name"] = x.player_id.map(ids)
    print(
        k,
        lg,
        tag,
        r["flips"],
        round(r["gain"], 3),
        round(r["lo"], 2),
        r["driver"],
        flush=True,
    )
    return r, x.assign(id=k, lg=lg), by


def write(outputs, tag):
    r, x, y = zip(*outputs)
    save(r, x, D, tag)
    pd.concat(y).to_csv(D / (tag + "-years.csv"), index=False, float_format="%.6f")
