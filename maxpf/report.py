"""Tables for the app and the command line."""
import numpy as np
import pandas as pd


def summary(L, res):
    """One row per team: banked and projected MaxPF, playoff chance, pick odds."""
    sp = res.slot_probs()
    T = len(L.teams)
    rows = []
    for i, t in enumerate(L.teams):
        mp = res.maxpf[:, i]
        owner = L.picks.get((L.season + 1, 1, i))
        rows.append({
            'Team': t.name,
            'Exp pick': round(float(res.slot[:, i].mean()), 2),
            'Pick 1': round(float(sp[i, 0]), 3),
            'Top 3': round(float(sp[i, :3].sum()), 3),
            'Playoffs': round(float(res.playoffs[:, i].mean()), 3),
            'Proj MaxPF': round(float(mp.mean()), 1),
            'Range (10-90%)': f"{np.percentile(mp, 10):,.0f}-{np.percentile(mp, 90):,.0f}",
            'MaxPF so far': round(t.banked_maxpf, 1),
            'Record': f"{int(t.wins)}-{int(t.losses)}" + (f"-{int(t.ties)}" if t.ties else ''),
            '1st owned by': L.teams[owner].name if owner is not None else '',
        })
    return pd.DataFrame(rows).sort_values('Exp pick').reset_index(drop=True)


def slot_table(L, res):
    sp = res.slot_probs()
    df = pd.DataFrame(sp, columns=[str(k + 1) for k in range(sp.shape[1])])
    df.insert(0, 'Team', [t.name for t in L.teams])
    df['_exp'] = res.slot.mean(0)
    return df.sort_values('_exp').drop(columns='_exp').reset_index(drop=True)
