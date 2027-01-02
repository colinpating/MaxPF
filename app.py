"""MaxPF draft-order projector (Streamlit).

Teams that miss the playoffs pick first by regular-season MaxPF, lowest first; playoff teams pick after them by playoff
finish. Banked weeks come straight from Sleeper; the rest of the season is simulated player by player.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maxpf import league as lg
from maxpf import nextseason as ns
from maxpf.report import playoff_scenarios, scenario_lines, standings, summary, slot_table, weekly_table
from maxpf.sim import simulate
from maxpf.sleeper import Sleeper, BASE

st.set_page_config(page_title='MaxPF draft order', page_icon='🏈', layout='wide')
MOCK = os.environ.get('MAXPF_MOCK_DIR')            # tests: read saved Sleeper responses instead of the API
HERE = os.path.dirname(os.path.abspath(__file__))


def client():
    if MOCK:
        def fetch(url):
            p = os.path.join(MOCK, url.replace(BASE, '').strip('/').replace('/', '_') + '.json')
            if not os.path.exists(p):
                return {} if ('stats' in url or url.endswith('players/nfl')) else []
            with open(p) as f:
                return json.load(f)
        return Sleeper(fetch)
    return Sleeper()


@st.cache_data(ttl=1800, show_spinner=False)
def find_leagues(username, season):
    c = client()
    u = c.user(username)
    if not u or not u.get('user_id'):
        return []
    return [(lg_.get('name') or lg_['league_id'], lg_['league_id']) for lg_ in c.user_leagues(u['user_id'], season)]


@st.cache_data(ttl=900, show_spinner=False)
def run(league_id, n_sims, seed, fifth_winner_first=True):
    games_csv = os.environ.get('MAXPF_GAMES_CSV')
    fetch_csv = (lambda: open(games_csv).read()) if games_csv else None
    usage_dir = os.environ.get('MAXPF_USAGE_DIR')              # tests: local copies of the usage and players files
    fetch_bytes = (lambda url: open(os.path.join(usage_dir, os.path.basename(url)), 'rb').read()) if usage_dir else None
    L = lg.load(client(), league_id, fetch_csv=fetch_csv, fetch_bytes=fetch_bytes)
    L.sim.fifth_winner_first = fifth_winner_first
    res = simulate(L.players, L.teams, L.slots, L.sim, n_sims=n_sims, seed=seed)
    nxt = None
    try:
        path = os.path.join(HERE, 'data', f'rookies_{L.season + 1}.csv')
        board = pd.read_csv(path) if os.path.exists(path) else None
        players, info, note = ns.build(L, res.slot, board, seed=seed)
        res_next = ns.simulate_next(L, players, n_sims, seed=seed)
        res_norook = ns.simulate_next(L, players, n_sims, seed=seed, without_rookies=True) if board is not None and len(board) else None
        nxt = {'res': res_next, 'norook': res_norook, 'info': info,
               'note': note or f'No {L.season + 1} rookie board in data/, so rookies are left out.',
               'board_source': ns.board_label(board)}
    except Exception as e:                      # the next-season view is extra; keep this season's results
        nxt = {'error': str(e)}
    return L, res, nxt


st.title('MaxPF draft order')
st.caption('Teams that miss the playoffs pick first, lowest MaxPF first; playoff teams pick after them by finish '
           "(the 5th-place game's winner before its loser, unless you turn that off in Settings). "
           'Points already scored come straight from Sleeper; the rest of the season is simulated.')

with st.container(border=True):
    how = st.radio('Find your league by', ['Sleeper username', 'League ID'], horizontal=True, label_visibility='collapsed')
    league_id = None
    if how == 'Sleeper username':
        username = st.text_input('Sleeper username', key='user')
        if username.strip():
            try:
                season = int(client().state().get('season') or 2026)
            except Exception:
                season = 2026
            leagues = find_leagues(username.strip(), season)
            if not leagues:
                st.warning(f'No {season} leagues found for {username}.')
            else:
                names = [n for n, _ in leagues]
                pick = st.selectbox('League', names)
                league_id = dict(leagues)[pick]
    else:
        league_id = st.text_input('Sleeper league ID', key='lid').strip() or None
    with st.expander('Settings'):
        n_sims = st.select_slider('Simulated seasons', [1000, 3000, 5000, 10000], value=3000)
        seed = st.number_input('Random seed', value=1, step=1)
        fifth_first = st.checkbox("5th-place game's winner picks before its loser", value=True,
                                  help='Your leagues decide this each year. Off: playoff teams pick strictly by finish, '
                                       'so 6th place picks right after the teams that missed the playoffs.')
    go = st.button('Project the draft order', type='primary', disabled=not league_id, width='stretch')

if go and league_id:
    with st.spinner('Pulling the league from Sleeper and simulating the rest of the season...'):
        try:
            st.session_state['out'] = run(league_id, int(n_sims), int(seed), bool(fifth_first))
        except Exception as e:
            st.error(f'Something went wrong: {e}')
            st.session_state.pop('out', None)

if 'out' not in st.session_state:
    with st.expander('How it works', expanded=False):
        st.markdown(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs', 'how_it_works.md')).read())
    st.stop()

L, res, nxt = st.session_state['out']
T = len(L.teams)
H = 35 * (T + 1) + 3                                  # show every team without scrolling the table
PCT = {c: st.column_config.NumberColumn(c, format='percent') for c in ('Pick 1', 'Top 3', 'Playoffs')}


def shade(v):
    return f'background-color: rgba(56, 139, 253, {0.08 + 0.85 * v:.2f})' if v >= 0.005 else ''


def pick_grid(probs, names, exp):
    df = pd.DataFrame(probs, columns=[str(k + 1) for k in range(probs.shape[1])])
    df.insert(0, 'Team', names)
    df = df.assign(_e=exp).sort_values('_e').drop(columns='_e').reset_index(drop=True)
    cols = [c for c in df.columns if c != 'Team']
    st.dataframe(df.style.format({c: (lambda v: '' if v < 0.005 else f'{v:.0%}') for c in cols}).map(shade, subset=cols),
                 hide_index=True, width='stretch', height=H)


def week_shade(col, low_is_more=False):
    """Darker = more MaxPF, compared within the column (one week, or one season total)."""
    v = col.astype(float)
    span = v.max() - v.min()
    f = (v - v.min()) / span if span > 0 else v * 0 + 0.5
    if low_is_more:
        f = 1 - f
    return [f'background-color: rgba(56, 139, 253, {0.05 + 0.6 * x:.2f})' for x in f]


WEEK_VIEWS = {'MaxPF each week': 'week', 'Season total to date': 'total', 'Rank in the week': 'rank'}


def week_grid_view(L, res):
    pick = st.radio('MaxPF by week', list(WEEK_VIEWS), horizontal=True, key='wk_view', label_visibility='collapsed')
    view = WEEK_VIEWS[pick]
    df = weekly_table(L, res, view)
    proj = df.attrs['proj_cols']
    wk_cols = [c for c in df.columns if c.startswith('Wk ')]
    tot_cols = ['So far', 'Proj MaxPF']
    sty = df.style.format({**{c: ('{:.0f}' if view == 'rank' else '{:,.1f}') for c in wk_cols},
                           **{c: '{:,.1f}' for c in tot_cols}})
    sty = sty.apply(week_shade, subset=wk_cols, low_is_more=view == 'rank').apply(week_shade, subset=tot_cols)
    if proj:                                            # projected weeks in muted text (the grid ignores italics)
        sty = sty.map(lambda _: 'color: #9ca3af', subset=proj)
    st.dataframe(sty, hide_index=True, width='stretch', height=H,
                 column_config={'Team': st.column_config.TextColumn('Team', pinned=True)})
    played = [c for c in wk_cols if c not in proj]
    bits = []
    if played:
        bits.append('Weeks played: the best lineup each team could have set that week, rebuilt from Sleeper\u2019s player '
                    'points (Sleeper reports Max PF only as a season total).')
    if proj:
        bits.append('(proj) weeks, in grey: the average of the simulated seasons, byes and injuries included.')
    if L.live_week:
        bits.append(f'Week {L.live_week} (live) is under way: games already final count as scored, the rest is simulated.')
    if view == 'total' and played and proj:
        bits.append('Projected weeks run on from Sleeper\u2019s own total, as the pick odds do.')
    if view == 'rank':
        bits.append('1 = the league\u2019s highest MaxPF that week.')
    bits.append('Shading compares teams within each column; darker is more MaxPF. Lowest projected MaxPF first.')
    off = L.check[L.check['Gap'].abs() >= 0.5] if played and len(L.check) else L.check.iloc[:0]
    if len(off):
        bits.append('Rebuilt weeks don\u2019t add up exactly to Sleeper\u2019s total for ' +
                    ', '.join(f'{t} ({g:+.1f})' for t, g in zip(off['Team'], off['Gap'])) + '; see the check below.')
    st.caption(' '.join(bits))


def scenarios_view(L, res):
    """The standings as they stand, and for a team in the hunt, each way its own games can go and the other games that
    move its playoff chance most."""
    names = [t.name for t in L.teams]
    rows = standings(L, res)
    live = L.live_week
    df = pd.DataFrame([{'Team': names[r['i']], 'Record': r['record'], 'PF': r['pf'],
                        **({f'Wk {live} so far': r['now']} if live else {}),
                        'Still to play': ', '.join(f"{names[x['opp']]} (wk {x['week']})" for x in r['left']),
                        'Playoffs': r['playoffs']} for r in rows])
    st.dataframe(df, hide_index=True, width='stretch', height=H, column_config={
        'Playoffs': st.column_config.NumberColumn('Playoffs', format='percent'),
        'PF': st.column_config.NumberColumn('PF', format='%.2f', help='Points for: ties in the standings go to it, as in Sleeper'),
        'Team': st.column_config.TextColumn('Team', pinned=True)})
    sc = playoff_scenarios(L, res)
    hunt = [r['i'] for r in rows if r['i'] in sc['teams']]
    bits = [f'In Sleeper\u2019s order: wins, then points for (PF), which breaks ties. The top {L.playoff_teams} make the playoffs'
            + (', division winners first' if L.sim.division is not None else '') + '.']
    if live:
        bits.append(f'Record and PF are through week {L.last_scored}; week {live} so far counts only its final games.')
    if L.sim.median_win:
        bits.append('Each week also counts a win or loss against the league median, which the paths below leave out.')
    st.caption(' '.join(bits))
    if not hunt:
        st.caption('Every team is in or out in the simulations already.')
        return
    k = st.selectbox('Scenarios for', range(len(hunt)), format_func=lambda j: names[hunt[j]], key='po_team')
    t = hunt[k]
    md = []
    for line in scenario_lines(L, sc, t):
        md.append(('    - ' + line.strip()) if line.startswith('    ') else f'- {line}')
    st.markdown('\n'.join(md))
    st.caption(f'{names[t]}\u2019s playoff chance for each way its own games can go, and how often that happens in the simulations; '
               'under each, the other games that move it most (the chance if that team wins, and if it loses). Close '
               'races come down to points for, so a win can still miss.')


st.subheader(L.name)
for n in L.notes:
    st.info(n)
tab_now, tab_next = st.tabs([f'{L.season + 1} draft (this season)', f'{L.season + 2} draft (next season)'])

with tab_now:
    left = list(L.sim.reg_weeks)
    if left and L.live_week:
        st.caption(f'Banked through week {L.last_scored}; week {L.live_week} under way (its final games as scored); '
                   f'simulating the rest of weeks {left[0]}–{left[-1]} and the playoffs '
                   f'({res.n_sims:,} seasons). {L.playoff_teams} playoff teams; slots: {L.slots.label()}.')
    elif left:
        st.caption(f'Banked through week {L.last_scored}; simulating weeks {left[0]}–{left[-1]} and the playoffs '
                   f'({res.n_sims:,} seasons). {L.playoff_teams} playoff teams; slots: {L.slots.label()}.')
    else:
        st.caption(f'Regular season complete; simulating the playoffs ({res.n_sims:,} seasons).')
    S = summary(L, res)
    st.markdown('**Pick odds**')
    st.dataframe(S, hide_index=True, width='stretch', height=H, column_config={
        **PCT, 'MaxPF so far': st.column_config.NumberColumn(format='%.1f'),
        'Proj MaxPF': st.column_config.NumberColumn('Proj MaxPF', format='%.1f', help='Regular season, average of the simulations'),
        'Exp pick': st.column_config.NumberColumn('Exp pick', format='%.1f')})
    st.markdown('**Chance of each pick**')
    pick_grid(res.slot_probs(), [t.name for t in L.teams], res.slot.mean(0))
    if L.sim.reg_weeks:
        st.markdown('**Playoff scenarios**')
        scenarios_view(L, res)
    st.markdown('**MaxPF by week**')
    week_grid_view(L, res)
    with st.expander('Check against Sleeper\u2019s Max PF'):
        ck = L.check
        st.caption(f"Each team's MaxPF rebuilt from Sleeper's weekly player points over {ck.attrs.get('weeks', 0)} completed "
                   'weeks with this tool\u2019s lineup math. A gap near zero means the lineup rules match Sleeper.')
        st.dataframe(ck, hide_index=True, width='stretch', height=H)
    with st.expander('Player levels'):
        tm = st.selectbox('Team', ['All'] + [t.name for t in L.teams], key='tm_now')
        tb = L.table if tm == 'All' else L.table[L.table.Team == tm]
        st.dataframe(tb.sort_values('Level', ascending=False), hide_index=True, width='stretch',
                     column_config={'Plays next': st.column_config.NumberColumn(format='percent')})
        st.caption('Level: expected points per game when he plays, in this league\u2019s scoring. Preseason level: from his last '
                   'seasons and age. Expected pts/G: what his targets, carries and throws this season usually produce '
                   '(nflverse usage model); the level leans partly on it. Sleeper next wk: Sleeper\u2019s projection for the next game, '
                   'in this scoring. Next game: the level for that game with Sleeper blended in (players without an injury tag). '
                   'Plays next: chance he plays his next game.')

with tab_next:
    if not nxt or 'error' in nxt:
        st.warning(f"Next season couldn't be projected: {(nxt or {}).get('error', 'unknown error')}")
    else:
        rn = nxt['res']
        st.caption(f'Each simulation ages the roster one year and uses this season’s finish to set the '
                   f'{L.season + 1} rookie draft. {nxt["note"]} Managers adjust their starting lineups after '
                   'each week. The schedule and byes are random.')
        if nxt['norook'] is not None:
            st.caption('Without picks keeps the same waiver options. From rookies shows the net change '
                       'after replacing other players in the lineup. MaxPF uses hindsight.')
        SN = ns.summary_next(L, rn, res, nxt['norook'])
        st.markdown('**Pick odds a year out**')
        st.dataframe(SN, hide_index=True, width='stretch', height=H, column_config={
            **PCT, 'Proj MaxPF': st.column_config.NumberColumn('Proj MaxPF', format='%.1f', help='Next regular season'),
            'Exp pick': st.column_config.NumberColumn('Exp pick', format='%.1f'),
            'Change vs league': st.column_config.NumberColumn(format='%+.0f', help='Change from this season\u2019s projected MaxPF, '
                                                               'relative to the league\u2019s average change'),
            'Starter PF from rookies': st.column_config.NumberColumn(format='%+.1f'),
            'From rookies': st.column_config.NumberColumn('MaxPF from rookies', format='%+.1f', help='Next season\u2019s MaxPF with the rookies minus without')})
        st.markdown('**Chance of each pick**')
        pick_grid(rn.slot_probs(), [t.name for t in L.teams], rn.slot.mean(0))
        with st.expander('Players next season'):
            tm2 = st.selectbox('Team', ['All'] + [t.name for t in L.teams], key='tm_next')
            tb2 = nxt['info'] if tm2 == 'All' else nxt['info'][nxt['info'].Team == tm2]
            st.dataframe(tb2.sort_values('Level next', ascending=False), hide_index=True, width='stretch',
                         column_config={'Gone next season': st.column_config.NumberColumn(format='percent')})
            st.caption('Level next: expected points per game next season when he plays. Gone next season: chance he plays no '
                       'games (retired, released or hurt all year). Games next: expected games next season, that chance '
                       'included. From his last three seasons, his usage, draft slot and contract, fitted on 2015–2025.')
        if nxt.get('board_source'):
            st.caption(f"Rookie board: {nxt['board_source']}.")

with st.expander('How it works'):
    st.markdown(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs', 'how_it_works.md')).read())
