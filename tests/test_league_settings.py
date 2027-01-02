"""League settings survive a season in progress: divisions, the league-median game and rookie rounds come through load()
whatever else it fetches. Until Dec 12, 2026 the loop over Sleeper's weekly projections reused the settings' variable
name, so in season every league loaded with no divisions, no median game and 4 rookie rounds (Die Nasty has 2 divisions
and both leagues draft 5 rounds). A made-up 12-team league, no network.

  python -m pytest tests/test_league_settings.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
from maxpf import league as lg

POS = ('QB', 'RB', 'WR', 'TE')
LAST = 13                                         # weeks 1-13 scored, week 14 the last regular-season week


def offline(*args, **kwargs):                     # nflverse files and the NFL schedule: unreachable, as load allows
    raise OSError('offline')


class FakeSleeper:
    """Answers load()'s calls like Sleeper would for a 12-team league after week 13."""

    def __init__(self, settings):
        self.settings = settings
        self.db = {f'{q}{t}': {'position': q, 'team': 'KC', 'full_name': f'{q} {t}', 'birth_date': '2000-01-01',
                               'years_exp': 3} for t in range(12) for q in POS}

    def league(self, lid):
        return {'league_id': lid, 'name': 'Fake', 'season': '2026', 'status': 'in_season',
                'settings': dict(self.settings, last_scored_leg=LAST, playoff_week_start=15, playoff_teams=6),
                'roster_positions': ['QB', 'RB', 'WR', 'TE', 'FLEX', 'BN'],
                'scoring_settings': {'pass_yd': 0.04, 'pass_td': 4, 'rush_yd': 0.1, 'rec': 0.5, 'rec_yd': 0.1}}

    def state(self):
        return {'season': '2026', 'season_type': 'regular', 'week': LAST + 1}

    def rosters(self, lid):
        return [{'roster_id': t + 1, 'owner_id': str(t), 'players': [f'{q}{t}' for q in POS],
                 'settings': {'division': 1 + t % 2, 'wins': 6, 'losses': 7, 'fpts': 1300, 'ppts': 1500}}
                for t in range(12)]

    def users(self, lid):
        return [{'user_id': str(t), 'display_name': f'Team {t}'} for t in range(12)]

    def players(self):
        return self.db

    def season_stats(self, season, final=True):
        return {pid: {'gp': 16, 'rush_yd': 900, 'rec': 40, 'rec_yd': 400} for pid in self.db} if season == 2025 else {}

    def week_stats(self, season, week, final=True):
        return {pid: {'gp': 1, 'rush_yd': 60, 'rec': 3, 'rec_yd': 30} for pid in self.db}

    def matchups(self, lid, week, final=False):
        if week > 14:
            return []
        return [{'roster_id': t + 1, 'matchup_id': 1 + t // 2, 'points': 100.0} for t in range(12)] if week > LAST else []

    def week_projections(self, season, week):
        # the stat lines the old loop left in the settings' place: no divisions, no median, no draft_rounds in them
        return {pid: {'stats': {'rush_yd': 50, 'rec': 3, 'rec_yd': 25}} for pid in self.db}

    def traded_picks(self, lid):
        return []


def load(settings):
    return lg.load(FakeSleeper(settings), 'fake', fetch_csv=offline, fetch_bytes=offline)


def test_load_enforces_next_season_limits_without_recutting_the_current_roster():
    L = load(dict(taxi_slots=5, taxi_years=1, reserve_slots=2, reserve_allow_out=1))
    assert L.roster_limits == lg.Limits(6, 5, 2, 1)
    assert L.sim.roster_limits is None


def test_divisions_median_and_rounds_survive_the_projection_loop():
    L = load({'divisions': 2, 'league_average_match': 1, 'draft_rounds': 5})
    assert L.sim.division == [1 + t % 2 for t in range(12)]
    assert L.sim.median_win is True
    assert L.draft_rounds == 5
    assert any('Division winners' in n for n in L.notes)
    assert any("Sleeper's projections for week 14" in n for n in L.notes)    # the projection loop did run


def test_league_without_divisions():
    L = load({'draft_rounds': 4})
    assert L.sim.division is None and L.sim.median_win is False and L.draft_rounds == 4


if __name__ == '__main__':
    test_divisions_median_and_rounds_survive_the_projection_loop()
    test_league_without_divisions()
    print('ok')


def test_super_dynasty_catch_rule():
    settings = dict(rec=0.5, bonus_rec_te=0.75, rec_yd=0.1)
    league = dict(name='Super Dynasty', roster_positions=['SUPER_FLEX'], scoring_settings=settings)
    catches = dict(rec=4, bonus_rec_te=4)
    assert lg.sc.league_points(catches, lg.forecast_scoring(league)) == 4
    assert lg.sc.league_points(dict(rec=4), lg.forecast_scoring(league)) == 2
    assert lg.forecast_scoring(dict(league, name='Another league')) is settings
    assert lg.forecast_scoring(dict(league, roster_positions=['QB'])) is settings
    assert settings['bonus_rec_te'] == 0.75


def test_super_dynasty_rescores_history_and_weekly_projection():
    class Dynasty(FakeSleeper):
        def league(self, lid):
            values = super().league(lid)
            values['name'] = 'Super Dynasty'
            values['roster_positions'].insert(4, 'SUPER_FLEX')
            values['scoring_settings']['bonus_rec_te'] = 0.75
            return values

    league = lg.load(Dynasty({}), 'fake', fetch_csv=offline, fetch_bytes=offline)
    assert league.format['superflex'] and league.format['tep']
    te = next(x for x in league.raw if x['pos'] == 'TE')
    # No separate bonus_rec_te in this fixture, including in the projections.
    assert te['hist'][0] == (170 / 16, 16)
    assert te['c'] == 12
    assert (league.table.loc[league.table.Pos == 'TE', 'Sleeper next wk'] == 10.5).all()
    assert (league.table.loc[league.table.Pos == 'WR', 'Sleeper next wk'] == 9).all()


def test_public_desk_uses_roster_order_without_fetching_usernames():
    client = FakeSleeper({})

    def forbidden(_):
        raise AssertionError("The public export must not request manager profiles")

    client.users = forbidden
    league = lg.load(client, 'fake', fetch_csv=offline, fetch_bytes=offline, public_owner='1')
    assert [t.name for t in league.teams] == ['cpdodger' if i == 2 else f'Team {i}' for i in range(1, 13)]


def test_public_desk_uses_sleeper_names_in_approved_league_only():
    from maxpf.desk_names import LEAGUES
    client = FakeSleeper({})
    client.users = lambda _: [
        {"user_id": str(i), "display_name": "cpdodger" if i == 1 else f"Owner{i}",
         "metadata": {"team_name": "Running room " if i == 4 else ""}}
        for i in reversed(range(12))]
    for lid in LEAGUES:
        league = lg.load(client, lid, fetch_csv=offline, fetch_bytes=offline, public_owner='1')
        assert [t.name for t in league.teams][:5] == [
            'Owner0', 'cpdodger', 'Owner2', 'Owner3', 'Running room (Owner4)']


def test_secondary_fantasy_position_counts_for_history_and_next_season():
    client = FakeSleeper({})
    client.db['WR0'].update(position='DB', fantasy_positions=['DB', 'WR'])
    client.db['RB0'].update(position='FB', fantasy_positions=['RB'])
    league = lg.load(client, 'fake', fetch_csv=offline, fetch_bytes=offline)
    for rows in ([(p.pid, p.pos) for p in league.players],
                 [(r['pid'], r['pos']) for r in league.raw]):
        assert [p for pid, p in rows if pid == 'WR0'] == ['WR']
        assert [p for pid, p in rows if pid == 'RB0'] == ['RB']
    # A receiver cannot fill both WR and flex. A pure DB cannot be started.
    client.db['D'] = dict(position='DB', fantasy_positions=['DB'])
    game = dict(roster_id=1, players=['WR0', 'RB0', 'D'],
                players_points={'WR0': 12.5, 'RB0': 4.75, 'D': 31})
    rosters = [dict(settings=dict(ppts=17, ppts_decimal=25))]
    check, weeks = lg.rebuild_check(rosters, ['A'], {1: [game]}, client.db,
                                    lg.parse_slots(['RB', 'WR', 'FLEX']), 14, {1: 0})
    assert weeks[1] == [17.25] and check.Gap.tolist() == [0]


def test_fantasy_position_fallback_preserves_supported_primary_and_defense():
    db = {'a': dict(position='TE', fantasy_positions=['WR', 'TE']),
          'b': dict(fantasy_positions=['DB', 'WR']),
          'c': dict(position='DB', fantasy_positions=['DB'])}
    assert lg.player_info('a', db)[0] == 'TE'
    assert lg.player_info('b', db)[0] == 'WR'
    assert lg.player_info('c', db)[0] == 'DB'
    assert lg.player_info('KC', db)[0] == 'DEF'
