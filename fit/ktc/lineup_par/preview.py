"""Prepare a private KTC Redux variant from the checked-in page template."""
import html
import json
import re
from inputs import K


def render(i,d):
    page=(K/'page/template.html').read_text()
    def swap(a,b):
        nonlocal page
        if page.count(a)!=1:
            raise ValueError('Template has changed near '+a[:50])
        page=page.replace(a,b)
    def between(a,b,replacement):
        l=page.index(a)
        swap(page[l:page.index(b,l)],replacement)
    swap('../maxpf/','https://colinpating.github.io/vibe-projects-hub/maxpf/')
    page=re.sub('<link [^>]*fonts[^>]*>','',page)
    swap('<title>KTC Redux</title>','<title>KTC Redux · Lineup PAR preview</title>')
    swap('<h1>KTC Redux</h1>','<h1>KTC Redux · PAR preview</h1>')
    swap('tradecheck.v1','tradecheck.par.preview')
    between('<p class="lede">','<p class="jump">','''<p class="lede">Private comparison • 2027–31. One PAR estimates one extra starting point for an average team. Trade results account for your lineup and discount future seasons at 8% a year.</p>
      <a class="link" href="#rookiePar">2027 rookie board ↓</a>''')
    swap('SF_START = 0.1','SF_START = 1.5')
    swap('step = top > 40 ? 10 : 5','step = top > 600 ? 200 : top > 240 ? 100 : top > 80 ? 40 : top > 40 ? 10 : 5')
    between('const ticks = (phone ?', '.filter(x => x <= xMax)', 'const ticks = (phone ? [0,10,50,100,200,350,500,700] : [0,5,20,50,100,150,200,300,400,500,600,700])')
    between("  let ctd = '';", "  $('ex').hidden", """  const rough = dMe.reduce((acc,v,h)=>acc+v*L.title_scale[h]*Math.pow(1+L.disc,h)/100,0);
  $('ctd').textContent = (X.give.length || X.get.length)
    ? 'Average-team guide over five seasons: '+(rough>=0?'+':'')+rough.toFixed(3)+' expected titles, undiscounted. Team odds require a separate simulation.' : '';
""")
    between('      <p>Value points measure','      <p>The lineup index', '''      <p>Each season earns its fantasy points above a position-specific alternative for the games played, floored at zero for the season. Players and picks use the same scale. Future years are divided by 1.08 for each year after 2027.</p>
''')
    between('      <h3>Contenders','      <h3>Draft picks', '''      <h3>Championships</h3>
      <p>The separate title estimate uses the average relationship between PAR and incremental titles in 2015–25 replays. It removes the time discount. It is a rough estimate of the change in total wins over five championships. MaxPF’s 2027 probabilities still refer to the original teams.</p>
''')
    between('      <p>A 2027 pick','        <li>KTC is', '''      <p>2027 uses the current class with 4,000 draws of draft order and NFL slots. 2028 uses nine past classes with 2,000 draft simulations per class. Its first season is 2028. Only four seasons count through 2031.</p>
    </div>
    <div>
      <h3>Production assumptions</h3>
      <p>Superflex TE receptions earn 1.25 in 2027 and 1.00 from 2028. All other catches earn 0.50. Replacement points per game follow below.</p>
      <table class="lv"><thead><tr><th>League</th><th>QB</th><th>RB</th><th>WR</th><th>TE</th></tr></thead><tbody>__ROWS__</tbody></table>
      <p>Veterans combine age, availability and recent scoring with a boosted model at <span id="bShare"></span> weight for active players. QB estimates retain a 30% weight on recent production held flat. Age adjustments use held-out lineup points.</p>
    </div>
    <div>
      <h3>Limitations</h3><ul>
        <li>This private model uses weekly results and draft data. It omits usage shares and expected-touchdown inputs. Older veterans have substantial forecast uncertainty. A weekly stat line counts as a game.</li>
        <li>Recent draftees with fewer than four games use the remaining years of their prospect forecast where available. A dash means there is no estimate.</li>
        <li>The starter and bench rules approximate your lineup. The championship guide does not account for your playoff schedule or specific opponents.</li>
''')
    if d.get('one_method'):
        between('      <p>Veterans combine', '</p>', '''      <p>Veterans use the December 17 method fitted separately by position. It estimates the chance of playing, games if active, the share of games in seasons above replacement and the scoring margin in those seasons. This trial uses their product in fantasy points before any conversion to trade value or adjustment for low trade values.''')
    if d.get('full_features'):
        swap('It omits usage shares and expected-touchdown inputs. Older veterans have substantial forecast uncertainty.', 'It includes the usage and expected-touchdown features of the weekly model.')
    swap('__ROWS__',''.join('<tr><td>'+label+'</td>'+''.join(f'<td>{i.lv[r][p]:.2f}</td>' for p in ('QB','RB','WR','TE'))+'</tr>' for label,r in [('SF 2027','125'),('SF 2028+','100'),('1 QB','50')]))
    swap(', every Wednesday morning during the season. Scripts in MaxPF, fit/ktc.','. Private lineup PAR comparison.')
    page=re.sub(r'(?i)value (points|pts)\b','PAR',page)
    page=page.replace('8% less a year after 2027','discounted at 8% annually').replace('counting 8% less','discounted at 8% annually')
    panel='<section id="rookiePar" class="band card"><div class="wrap"><h2>2027 rookies</h2><p>Old ranks use the December 16 board. New ranks use discounted PAR across the first five seasons. Equal values share a rank.</p>'
    for lg,name in [('sf','Super Dynasty'),('1qb','Die Nasty')]:
        z=i.board[(i.board.league==lg)&(i.board.draft_class==2027)].sort_values('rank_par')
        panel+=f'<details><summary style="cursor:pointer;padding:14px 0"><b>{name} · {len(z)} prospects</b></summary><div class="scroll"><table class="list"><thead><tr><th>New</th><th class="pl">Player</th><th>Pos</th><th>Old</th><th>PAR</th></tr></thead><tbody>'
        for q in z.itertuples():
            panel+=f'<tr><td>{q.rank_par:.0f}</td><td class="pl">{html.escape(q.player)}</td><td>{q.pos}</td><td>{q.rank_before:.0f}</td><td>{q.par5:.1f}</td></tr>'
        panel+='</tbody></table></div></details>'
    swap('</main>',panel+'</div></section></main>')
    swap('/*DATA*/',json.dumps(d,separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('</','<\\/'))
    (i.out/'KTC-Redux-PAR.html').write_text(page)
