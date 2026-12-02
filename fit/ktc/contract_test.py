"""Where the contract inputs help (Dec 2, 2026). Colin: "I don't get why contracts helps if they're all basically on
rookie contracts when this model is being used".

The boosted half without its contract inputs (dynasty_title.py --drop=contract: cap share, years left, rookie deal,
guaranteed share), and with only the contract's type (--drop=c_apy,c_left,c_gtd: rookie deal, veteran deal or none on
file), against the page, held out as everything else (base seasons 2014-2020, players in ten groups, the page's whole
chain refitted a base season at a time; weights_test.py's measures), each at the page's boosted share for the week.
Scored overall and within players on rookie deals, on veteran deals and with none on file at the base season (trade
accuracy within a group compares its players only with each other). Positive: the version beats the page.
--now: this year's rookie WRs and the top veterans, the boosted half with and without contracts (ten seeds).
--on-file: scored only on the player-seasons with a contract on file. "None on file" is a gap in the data, not a player
without a contract (Colin: "Why would they not have a contract at all? Every player has a contract"): OverTheCap's history
(nflverse) misses 24-29% of 2013-2014 player-seasons' contracts, 17% of 2015's, 9% of 2016's, 1-2% after and none since
2022, mostly undrafted and minimum deals; and 7% of its rows lack the NFL id it is joined on (they carry OverTheCap's own:
Kerryon Johnson, Dwayne Haskins, Tarik Cohen). No player on the page today is without one.

The page dropped the contract inputs after this (Dec 2; Colin: "Ok"); the checks it compares were run with them in
(dynasty_title.py --contracts writes the page's check of before, under the _contracts tag).

usage: python3 contract_test.py [weeks] [--now] [--on-file]    default 12,17
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import boosted
import cut_test as CT
import weights_test as WT

WEEKS = [int(w) for w in (next((a for a in sys.argv[1:] if not a.startswith('--')), '12,17')).split(',')]
VERSIONS = {'without contracts': '_drop-contract', 'contract type only': '_drop-c_apy-c_left-c_gtd'}


def kinds():
    """(player_id, t) -> rookie deal / veteran deal / none on file, the contract in force at the base season."""
    sys.argv = ['dynasty_title.py', 'sf']
    import dynasty_title as T
    F = boosted.contract_cols(boosted.add_features(T.B[(T.B.t >= 2013) & (T.B.t <= 2024)], T.d, T.LV, T.TE_BONUS, T.WEEK_NOW))
    k = np.where(F.c_rookie == 1, 'rookie deal', np.where(F.c_rookie == 0, 'veteran deal', 'none on file'))
    return pd.Series(k, index=pd.MultiIndex.from_arrays([F.player_id, F.t]))


def run(lg, suf, wk, K):
    w = boosted.share_at(wk)
    page = WT.evaluate(CT.version(CT.load(suf, wk), w=w)).reset_index(drop=True)
    kind = K.reindex(pd.MultiIndex.from_arrays([page.player_id, page.t])).fillna('none on file').values
    print(f'{lg}, week {wk} (boosted share {w:g}); page: trade acc {WT.measures(page)["acc"] * 100:.2f}%, sq err {WT.measures(page)["mse"]:.1f}')
    for vname, tag in VERSIONS.items():
        if not os.path.exists(f'{CT.W}/dynasty_title_check{suf}_boost1_s1_wk{wk}{tag}.csv'):
            continue
        O = WT.evaluate(CT.version(CT.load(suf, wk, tag), w=w)).reset_index(drop=True)
        print(f'  {vname}:')
        for name, m in [('everyone', np.ones(len(page), bool))] + [(k, kind == k) for k in ('rookie deal', 'veteran deal', 'none on file')]:
            a, b = O[m].reset_index(drop=True), page[m].reset_index(drop=True)
            d = WT.boot(a, b, n=400)
            lo, hi = np.percentile(d, [5, 95], axis=0)
            print(f'    {name:13s} {m.sum():5d} rows  trade acc {d[:, 0].mean() * 100:+.2f}pp ({lo[0] * 100:+.2f} to {hi[0] * 100:+.2f}, '
                  f'better in {(d[:, 0] > 0).mean():.0%})  sq err {d[:, 1].mean() * 100:+.1f}% ({lo[1] * 100:+.1f} to {hi[1] * 100:+.1f})')
    print(flush=True)


def now(lg='sf'):
    """The boosted half's five seasons now, ten seeds: with contracts, and without."""
    sys.argv = ['dynasty_title.py', lg]
    import dynasty_title as T
    B = T.B[((T.B.t >= 2013) & (T.B.t <= 2024)) | (T.B.t == 2026)]
    boosted.use_contracts()        # the page's inputs before Dec 2
    F = boosted.add_features(B, T.d, T.LV, T.TE_BONUS, T.WEEK_NOW)
    P, X = F[F.t <= 2024], F[F.t == 2026]
    out = X[['name', 'pos', 'age', 'pick', 'exp', 'g', 'level_raw', 'c_rookie', 'c_apy', 'c_gtd']].copy()
    out['with'] = np.mean([boosted.predict(boosted.fit(P, seed=7 + s), X).sum(axis=1) for s in range(10)], axis=0)
    full = list(boosted.FEATS)
    for col, drop in (('without', ['contract']), ('type_only', ['c_apy', 'c_left', 'c_gtd'])):
        boosted.drop_feats(drop)
        out[col] = np.mean([boosted.predict(boosted.fit(P, seed=7 + s), X).sum(axis=1) for s in range(10)], axis=0)
        boosted.FEATS[:] = full
        boosted.GFEATS[:] = full + ['posc', 'h']
    out['change'] = out['type_only'] - out['with']
    r = out[(out.exp == 0) & (out.pos == 'WR') & (out.g >= 6)].sort_values('with', ascending=False).head(10)
    print(f'{lg}: this year\'s rookie WRs, boosted half over five seasons: with contracts, without, and with the type only')
    print(r[['name', 'pick', 'c_gtd', 'with', 'without', 'type_only']].round(2).to_string(index=False))
    print(f'\n{lg}: the biggest moves with the contract type only (boosted half, five seasons)')
    big = out[out['with'] + out['type_only'] > 4]
    print(pd.concat([big.nsmallest(8, 'change'), big.nlargest(8, 'change')])[['name', 'pos', 'age', 'c_rookie', 'c_apy', 'c_gtd', 'with', 'type_only']]
          .round(3).to_string(index=False))


def on_file(K):
    """The same, scored only on player-seasons with a contract on file: every player has a contract, and the ones
    missing are gaps in the data (OverTheCap's history thin before 2017, some rows without the NFL id), which no player
    on the page has today."""
    for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
        for wk in WEEKS:
            w = boosted.share_at(wk)
            page = WT.evaluate(CT.version(CT.load(suf, wk), w=w)).reset_index(drop=True)
            k = K.reindex(pd.MultiIndex.from_arrays([page.player_id, page.t])).fillna('none on file').values
            m = k != 'none on file'
            out = [f'{lg[:5]} wk{wk} ({m.sum()} of {len(m)} rows)']
            for vname, tag in VERSIONS.items():
                O = WT.evaluate(CT.version(CT.load(suf, wk, tag), w=w)).reset_index(drop=True)
                d = WT.boot(O[m].reset_index(drop=True), page[m].reset_index(drop=True), n=400)
                lo, hi = np.percentile(d[:, 0], [5, 95])
                out.append(f'{vname}: {d[:, 0].mean() * 100:+.2f}pp ({lo * 100:+.2f} to {hi * 100:+.2f}, better in {(d[:, 0] > 0).mean():.0%}), '
                           f'sq err {d[:, 1].mean() * 100:+.1f}%')
            print('  '.join(out), flush=True)


if __name__ == '__main__':
    if '--now' in sys.argv:
        now()
        sys.exit()
    if '--on-file' in sys.argv:
        on_file(kinds())
        sys.exit()
    K = kinds()       # the same player-seasons and contracts in both leagues
    for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
        for wk in WEEKS:
            run(lg, suf, wk, K)
