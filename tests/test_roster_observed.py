"""The roster audit can distinguish a traded rookie from a cut and a pickup."""


def test_churn_and_retention_are_separate(monkeypatch, tmp_path):
    monkeypatch.setenv('C', str(tmp_path / 'external'))
    monkeypatch.setenv('S', str(tmp_path / 'base'))
    from fit import roster_observed as obs

    teams = range(1, 13)
    picks = [dict(player_id=f'{t}-{r}', roster_id=t, round=r, metadata={'years_exp': '0'})
             for t in teams for r in range(1, 6)]
    snapshot = [dict(players=[f'{t}-1', f'{t}-2', f'{t}-3'], reserve=[f'{t}-2'], taxi=[f'{t}-3'])
                for t in teams]

    def read(key):
        if key == 'draft/d/picks':
            return picks
        if key.endswith('/rosters'):
            return snapshot
        if key == 'league/prior/matchups/17':
            return [dict(players=['vet'])]
        games = [dict(roster_id=t, players=[f'{t}-{r}' for r in range(1, 6)], starters=[f'{t}-1'])
                 for t in teams]
        if key != 'league/now/matchups/1':
            games[0]['players'][3], games[1]['players'][3] = '2-4', '1-4'
            games[0]['players'][4] = 'pickup'
        return games

    monkeypatch.setattr(obs, 'local', read)
    league = dict(league_id='now', previous_league_id='prior', draft_id='d',
                  roster_positions=['QB'], settings={'taxi_slots': 1})
    counts, rows = obs.audit(league, own=True)
    assert counts['adds_per_week'] == 1 / (12 * 13)
    assert counts['active'] == counts['taxi'] == counts['ir'] == 1
    assert sum(p['held14'] for p in rows) == 59
    assert sum(p['same14'] for p in rows) == 57
    assert sum(p['snapshot_taxi'] for p in rows) == 12
    assert sum(p['ever_started'] for p in rows) == 12


def test_pick_inventory_stays_with_the_winter_owner(monkeypatch, tmp_path):
    monkeypatch.setenv('C', str(tmp_path / 'external'))
    monkeypatch.setenv('S', str(tmp_path / 'base'))
    from fit.roster_policy import pick_counts

    rights = [dict(season='2026', round=r, roster_id=12, owner_id=1) for r in (1, 2, 5)]
    rights.append(dict(season='2027', round=1, roster_id=1, owner_id=2))
    assert pick_counts(rights, 2026, 5).tolist() == [8] + [5]*10 + [2]
