from tools import desk_values


def test_suffix_changes_require_unique_name_and_position(tmp_path, monkeypatch):
    (tmp_path / 'ktc_2026-12-03.csv').write_text(
        'name,pos,sf\nLuther Burden,WR,6040\nKC Concepcion,WR,4985\nKC Concepcion,QB,20\n'
        'Jake Smith,RB,30\nJake Smith Jr.,RB,40\nBen Smith,WR,50\n')
    monkeypatch.setattr(desk_values, 'HISTORY', tmp_path)
    monkeypatch.setattr(desk_values, 'roster_comparisons', lambda *_: {})
    monkeypatch.setattr(desk_values, 'validate', lambda *_: None)
    players = [dict(n=n, p=p) for n, p in [
        ('Luther Burden III', 'WR'), ('KC Concepcion Jr.', 'WR'),
        ('Jake Smith', 'RB'), ('Ben Smith', 'WR'), ('Ben Smith II', 'WR')]]
    out = desk_values.values(dict(teams=[], key='sf', me=0, players=players, lineup=[]),
                             dict(run='', market='2026-12-18', needs={}))
    assert [a['history'][0] for a in out['assets']] == [6040, 4985, None, None, None]
