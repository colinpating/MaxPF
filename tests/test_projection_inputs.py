"""NFL pricing reads player metadata and does not inherit old forecasts."""
import numpy as np
import pandas as pd
import pytest

from fit.ktc import one_method as om
from fit.ktc.player_metadata import COLUMNS


def players():
    # Exactly four recent games, three without a prior, no games with a prior.
    return pd.DataFrame([
        ("a", "A", "QB", 1, 3, 25., 75., 2.),
        ("b", "B", "RB", 3, 0, 27., 300., 5.),
        ("c", "C", "TE", 0, 0, 22., 22., 0.),
    ], columns=COLUMNS)


def test_fresh_metadata_and_legacy_csv_are_equivalent(tmp_path):
    path = tmp_path / "players.csv"
    source = players()
    source.to_csv(path, index=False)
    pd.testing.assert_frame_equal(om.read_metadata(path), source)
    # Inherited prices, manual cuts and comparison fields must never be inputs.
    for col in om.YEARS:
        source[col] = 700
        source['before_' + col] = 800
        source['old_' + col] = 900
    source.assign(method='old', marcel5=9, boosted5=11, prior_weight=.8).to_csv(path, index=False)
    pd.testing.assert_frame_equal(om.read_metadata(path), players())
    pd.concat([source, source.iloc[:1]]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="identity"):
        om.read_metadata(path)


def test_unpriced_rows_stay_missing_and_priors_are_eligible():
    frame = players()
    values = np.array([[0.] * 5, [np.nan] * 5, [0.5] * 5])
    board = pd.DataFrame(dict(player_id=["c"]))
    om.label_prices(frame, values, board)
    assert frame.method.tolist() == ["one", "old", "one"]
    assert frame.loc[1, om.YEARS].isna().all()
    assert frame.loc[0, om.YEARS].eq(0).all()
    assert frame.loc[2, om.YEARS].eq(.5).all()


@pytest.mark.parametrize("index,value", [(0, np.nan), (1, 0), (2, -1), (2, np.inf)])
def test_no_fallback_for_incomplete_or_extraneous_forecasts(index, value):
    values = np.array([[0.] * 5, [np.nan] * 5, [.5] * 5])
    values[index, 2] = value
    with pytest.raises(ValueError, match="projection|forecast"):
        om.label_prices(players(), values, pd.DataFrame(dict(player_id=["c"])))


def test_reader_keeps_zero_distinct_from_missing_after_discount(tmp_path):
    from fit.ktc import next_starters, price_rows, recal
    source = players().assign(prior_weight=[np.nan, np.nan, .75])
    om.label_prices(source, np.array([[0.] * 5, [np.nan] * 5, [.5] * 5]), source.iloc[[2]])
    path = tmp_path / 'prices.csv'
    next_starters.save(source, path)
    years = range(om.NOW + 1, om.NOW + 6)
    nominal = price_rows.read(path, years)
    assert pd.isna(pd.read_csv(path).set_index('player_id').loc['b', 'title5'])
    for rows in (nominal, recal.discount(nominal)):
        values = rows.set_index('player_id')
        assert values.loc['a', 'title5'] == 0
        assert pd.isna(values.loc['b', 'title5'])
        assert values.loc['c', 'title5'] > 0
    for i, col, bad in [(0, 'method', 'old'), (0, om.YEARS[0], np.nan),
                        (1, om.YEARS[-1], 0), (1, 'prior_weight', .1),
                        (2, 'player_id', 'a'), (2, 'g', -1)]:
        broken = players().merge(source[['player_id', 'prior_weight', 'method', *om.YEARS]], on='player_id')
        broken.loc[i, col] = bad
        broken.to_csv(path, index=False)
        with pytest.raises(ValueError):
            price_rows.read(path, years)


def test_trade_download_skips_only_expected_points(monkeypatch, tmp_path):
    import sys
    from fit import download

    calls = set()
    monkeypatch.setattr(download, 'get', lambda url, path, fresh=False: calls.add(path))
    monkeypatch.setattr(download, 'real_starters', lambda _: None)
    args = ['download.py', str(tmp_path), '2008', '2026', '--fresh', '--qb-history']
    monkeypatch.setattr(sys, 'argv', args)
    download.main()
    all_files = calls.copy()
    calls.clear()
    monkeypatch.setattr(sys, 'argv', [*args, '--skip-ep'])
    download.main()
    assert calls == all_files - {str(tmp_path / f'ep_weekly_{y}.parquet') for y in range(2008, 2027)}
    assert len(all_files) == len(calls) + 19
    assert str(tmp_path / 'contracts.parquet') in calls
