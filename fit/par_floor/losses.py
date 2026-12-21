"""The subset where a projected starter really did miss the bar. Diagnostic only."""

from pricing import LG, B, D, data, np, pd, slopes

rows = []
for l in LG:
    d = data(l, 2025)
    early = d[d.season <= 2020]
    late = d[d.season > 2020].copy()
    late["raw_fit"] = slopes(early, late, "raw_signed", "cash", 1e15)
    late["season_fit"] = slopes(early, late, "seasonal", "cash", 1e15)
    v = pd.read_pickle(B / f"{l}-pred.pkl")
    v = v[(v.kind != "pick") & (v.t <= 2024)].copy()
    v["forecast"] = v.base0 * 37
    v["season"] = v.t + 1
    a = late.merge(
        v[["season", "player_id", "forecast"]].rename(columns={"player_id": "pid"}),
        how="left",
        validate="1:1",
    )
    for k, g in [
        ("all", a),
        ("below", a[a.signed < 0]),
        ("positive", a[a.signed > 0]),
        ("over74", a[a.forecast >= 74]),
        ("over74below", a[(a.forecast >= 74) & (a.signed < 0) & (a.g >= 8)]),
    ]:
        rows.append(
            dict(
                lg=l,
                group=k,
                n=len(g),
                starters=g.starts.mean(),
                bust=g.bust.sum() / g.starts.sum(),
                cost=g.shortfall.mean(),
                projected=g.trusted.mean(),
                miss=g.trusted_bust.sum() / g.trusted.sum(),
                pain=g.trusted_loss.sum() / g.trusted_bust.sum(),
                cash=g.cash.mean(),
                loss_rate=(g.cash < 0).mean(),
                yearly=g.season_fit.mean(),
                unfloored_rmse=np.sqrt(((g.raw_fit - g.cash) ** 2).mean()),
                mean_start_par=g.start.mean(),
            )
        )
pd.DataFrame(rows).to_csv(D / "losses.csv", index=False, float_format="%.5f")
