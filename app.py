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
from maxpf.report import summary, slot_table
from maxpf.sim import simulate
from maxpf.sleeper import Sleeper, BASE

st.set_page_config(page_title='MaxPF draft order', page_icon='🏈', layout='wide')
MOCK = os.environ.get('MAXPF_MOCK_DIR')            # tests: read saved Sleeper responses instead of the API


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
def run(league_id, n_sims, seed):
    games_csv = os.environ.get('MAXPF_GAMES_CSV')
    fetch_csv = (lambda: open(games_csv).read()) if games_csv else None
    L = lg.load(client(), league_id, fetch_csv=fetch_csv)
    res = simulate(L.players, L.teams, L.slots, L.sim, n_sims=n_sims, seed=seed)
    return L, res


st.title('MaxPF draft order')
st.caption('Teams that miss the playoffs pick first, lowest MaxPF first; playoff teams pick after them by finish. '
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
        n_sims = st.select_slider('Simulated seasons', [1000, 2000, 5000, 10000, 20000], value=5000)
        seed = st.number_input('Random seed', value=1, step=1)
    go = st.button('Project the draft order', type='primary', disabled=not league_id, width='stretch')

if go and league_id:
    with st.spinner('Pulling the league from Sleeper and simulating the rest of the season...'):
        try:
            st.session_state['out'] = run(league_id, int(n_sims), int(seed))
        except Exception as e:
            st.error(f'Something went wrong: {e}')
            st.session_state.pop('out', None)

if 'out' not in st.session_state:
    with st.expander('How it works', expanded=False):
        st.markdown(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs', 'how_it_works.md')).read())
    st.stop()

L, res = st.session_state['out']
T = len(L.teams)
left = [w for w in L.sim.reg_weeks]
st.subheader(f'{L.name}: {L.season + 1} rookie draft')
if left:
    st.caption(f'Banked through week {L.last_scored}; simulating weeks {left[0]}–{left[-1]} and the playoffs '
               f'({res.n_sims:,} seasons). {L.playoff_teams} playoff teams; slots: {L.slots.label()}.')
else:
    st.caption(f'Regular season complete; simulating the playoffs ({res.n_sims:,} seasons).')
for n in L.notes:
    st.info(n)

S = summary(L, res)
H = 35 * (T + 1) + 3                                  # show every team without scrolling the table
st.markdown('**Pick odds**')
st.dataframe(
    S, hide_index=True, width='stretch', height=H,
    column_config={
        'Playoffs': st.column_config.NumberColumn('Playoffs', format='percent'),
        'Pick 1': st.column_config.NumberColumn('Pick 1', format='percent'),
        'Top 3': st.column_config.NumberColumn('Top 3', format='percent'),
        'MaxPF so far': st.column_config.NumberColumn(format='%.1f'),
        'Proj MaxPF': st.column_config.NumberColumn('Proj MaxPF', format='%.1f', help='Regular season, average of the simulations'),
        'Exp pick': st.column_config.NumberColumn('Exp pick', format='%.1f'),
    })

st.markdown('**Chance of each pick**')
ST = slot_table(L, res)
picks = [c for c in ST.columns if c != 'Team']
def shade(v):
    return f'background-color: rgba(56, 139, 253, {0.08 + 0.85 * v:.2f})' if v >= 0.005 else ''


st.dataframe(ST.style.format({c: (lambda v: '' if v < 0.005 else f'{v:.0%}') for c in picks}).map(shade, subset=picks),
             hide_index=True, width='stretch', height=H)

with st.expander('MaxPF by week, rest of the season'):
    wk = [w for w in L.sim.reg_weeks]
    if wk:
        idx = [L.sim.weeks.index(w) for w in wk]
        dfw = pd.DataFrame(res.week_maxpf[:, idx].round(1), columns=[f'Wk {w}' for w in wk])
        dfw.insert(0, 'Team', [t.name for t in L.teams])
        dfw['Banked'] = [round(t.banked_maxpf, 1) for t in L.teams]
        st.dataframe(dfw, hide_index=True, width='stretch', height=H)
        st.caption('Average simulated MaxPF per remaining week. Byes and injuries are in these.')
    else:
        st.write('No regular-season weeks left.')

with st.expander('Check against Sleeper’s Max PF'):
    ck = L.check
    st.caption(f"Each team's MaxPF rebuilt from Sleeper's weekly player points over {ck.attrs.get('weeks', 0)} completed "
               'weeks with this tool’s lineup math. A gap near zero means the lineup rules match Sleeper.')
    st.dataframe(ck, hide_index=True, width='stretch', height=H)

with st.expander('Player levels'):
    tm = st.selectbox('Team', ['All'] + [t.name for t in L.teams])
    tb = L.table if tm == 'All' else L.table[L.table.Team == tm]
    st.dataframe(tb.sort_values('Level', ascending=False), hide_index=True, width='stretch',
                 column_config={'Plays next': st.column_config.NumberColumn(format='percent')})
    st.caption('Level: expected points per game when he plays, in this league’s scoring. Preseason level: from his last '
               'seasons and age. Plays next: chance he plays his next game.')

with st.expander('How it works'):
    st.markdown(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs', 'how_it_works.md')).read())
