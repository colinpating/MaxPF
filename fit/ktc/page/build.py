"""Build the weekly page. Resolve label tokens before adding the raw data blob."""

from datetime import date
import json
from pathlib import Path
from string import Template
import sys


class Page(Template):
    delimiter = '@@'


# Preserve the published wording byte for byte until the final regular week.
ORIGINAL = {
    'basis': 'with past forecasts cut at week <span class="wk">12</span> of their season, where 2026 is now',
    'training': 'It learns from 2010–24 forecasts and what players did in 2011–25: 1,986 players and about 13,700 player-seasons.',
    'premium': "Super Dynasty's tight end catches count 1.25 in 2027 and 1.00 after, when the levels are 7.8 for backs, 8.3 for receivers and 7.7 for tight ends:",
    'sfBars': '<td>13.4</td><td>7.9</td><td>8.4</td><td>8.0</td>',
    'positions': ': now receivers, and tight ends a little',
    'lock': 'Forecasts locked on December 17, 2026, before the low-value discount was added, will be scored on the 2026 season through week 17 (14 weeks were already played) and on 2027.',
    'stats': 'through week <span class="wk">12</span>',
    'schedule': ', every Wednesday morning during the season',
    'firstDraft': "A 2027 pick is worth the prospect model's value points over a player's first five seasons (its dashboard's, which count each season after the first 8% less, as here) for the players likely to be there in the consensus rookie order, using a separate forecast for each of 2027–31.",
    'draftNote': "2027 picks depend on the prospect model and consensus order, so April’s draft will move them. Players outside the model and the 2028 picks use historical estimates with 1.25 per tight end catch in Super Dynasty. The 2028 picks average nine classes and depend on a projected 2027 season.",
    'draftJs': "`${y0} picks: the prospect model's ${y0} class as the rookie draft will go after April's NFL draft, each prospect's NFL pick drawn around his big-board rank and his place in the draft moved by it, as past post-draft drafts moved; on past classes the NFL draft changed round-1 slot values little and later rounds more.${moved} `",
}


def render(data):
    years = data['leagues'][0]['years']
    first, second, _, _, last = years
    season = first - 1
    if years != list(range(first, first + 5)) or any(l['years'] != years for l in data['leagues']):
        raise ValueError('Inconsistent league windows')
    window = f'{first}–{last % 100:02d}'
    text = dict(ORIGINAL)
    text.update(
        first=first,
        second=second,
        last=last,
        short=f'{first % 100:02d}',
        season=season,
        previous=season - 1,
        recent=f'{season - 1}–{season % 100:02d}',
        window=window,
        asciiWindow=window.replace('–', '-'),
        pickRange=f'{first}–{(first + 2) % 100:02d}',
    )
    dated = data.get('complete') or first != 2027
    for key, field in [('kAsof', 'ktc_asof'), ('fKtc', 'ktc_asof'), ('fRos', 'asof'), ('fBuilt', 'built')]:
        text[key] = date.fromisoformat(data[field]).strftime('%b %-d, %Y') if dated else 'Nov 30, 2026'
    if dated:
        if data['season'] != season or data['trained_through'] != season - int(not data['complete']):
            raise ValueError('Forecast dates disagree with training metadata')
        text['pickRange'] = f'{first}–{second % 100:02d}'
        through = data['trained_through']
        text.update(
            basis=(
                'using complete fantasy seasons'
                if data['complete']
                else f"with each base season cut at Week {data['week']}"
            ),
            training=f'It learns from forecasts since 2010 and completed seasons through {through}.',
            positions='',
            lock='The separate December 17, 2026 forecasts were locked before the low-value discount for scoring through Week 17 of 2026 and on 2027.',
            stats=f"through {season} Week {data['week']}"
            + (' (full fantasy season)' if data['complete'] else ''),
            schedule='',
            firstDraft=f"A {first} pick uses the prospect model and consensus order for the {first} draft.",
            draftNote=f"{first} picks use the prospect board and simulated draft order.",
            draftJs="`${y0} picks use the prospect board and simulated draft order.${moved} `",
        )
        if first >= 2028:
            text.update(
                premium="Super Dynasty veteran projections count tight end catches at 1.00 throughout this window.",
                sfBars='<td>13.4</td><td>7.8</td><td>8.3</td><td>7.7</td>',
            )
    if data.get('historical_first'):
        text.update(
            firstDraft=f"A {first} pick uses the historical value at its projected spot.",
            draftNote=f"The {first} board is unavailable. Both drafts use historical averages.",
            draftJs="`${y0} picks use the same historical classes as ${y1}, with five seasons counted. `",
        )
    html = Page(Path(__file__).with_name('template.html').read_text()).substitute(text)
    assert html.count('/*DATA*/') == 1
    blob = json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    return html.replace('/*DATA*/', blob)


if __name__ == '__main__':
    html = render(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(html)
    print('wrote', sys.argv[2], len(html), 'characters')
