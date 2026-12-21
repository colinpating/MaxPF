"""Small deterministic checks. Rebuilding the source panels requires the local archives."""

import importlib.util
from pathlib import Path

D = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("research_scores", D / "score.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
pd = s.pd
np = s.np


def test_book_is_live_matched_and_counts_nonflips():
    a = pd.DataFrame(
        dict(
            player_id=["a", "b", "c", "d"],
            t=[2020] * 4,
            old=[100, 115, 108, 145],
            new=[112, 110, 120, 99],
            truth=[25, 10, 0, 100],
            earned=[-1, 0, 1, 2],
        )
    )
    x = s.paired(a.iloc[:1], a).iloc[0]
    assert x.pairs == 2 and x.flips == 1
    assert x.gain == 7.5 and x.paid == -0.5
    a.loc[1, "new"] = 112
    assert s.paired(a.iloc[:1], a).gain.item() == 3.75


def test_block_means_and_excluded_class_coverage():
    x = pd.DataFrame(
        dict(
            player_id=["a", "b", "a"],
            draft_round=[1, 3, 1],
            t=[2019, 2019, 2020],
            old=[1, 2, 3],
            new=[1, 2, 3],
            truth=[1, 2, 5],
            earned=[1, 2, 5],
            pairs=[1] * 3,
            flips=[0] * 3,
            gain=[0] * 3,
            paid=[0] * 3,
        )
    )
    for roster in (True, False):
        r = s.review(x, "dummy", "sf", 0, cls=roster, B=500)
        assert r["bias0"] == -1 and r["baseerrorlo"] == r["baseerrorhi"] == 0
        assert r["cover0"] == 0.5 and r["width0"] == 2
        assert r["interval0"] == 12 and r["rmse0"] == np.sqrt(2)


def test_archive():
    count = 0
    for name in ("nfl", "starts", "markets", "previous", "late"):
        a = pd.read_csv(D / f"{name}.csv")
        b = pd.read_csv(D / f"{name}-examples.csv")
        count += a.id.nunique()
        assert set(a.id) == set(b.id) and b.groupby("id").name.nunique().eq(5).all()
        assert a.groupby("id").lg.nunique().eq(2).all()
        assert b.t.max() <= 2025 and (a.pairs >= a.flips).all()
        assert a.cover1.between(0, 1).all()
        np.testing.assert_allclose((a.hi - a.lo) / 1.4, a.mde, atol=2e-6)
    assert count == 62
