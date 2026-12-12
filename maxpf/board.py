"""Who is likely there at each of your picks in the coming rookie draft (Dec 12, 2026; Colin: the prospect model "is
for figuring out who to draft").

Each simulated season's draft order (this season's simulation) is played out pick by pick: every other team takes the
best player left in the consensus of published rookie rankings and mocks for the league's format, with the same shuffle
the next-season projection uses (managers rank differently, roughly as much as those sources disagree: rank plus a
normal draw with sd 1.5 + 0.2 x rank), and the manager takes the best player left on the NFL prospect model's board for
the league (its title odds over a player's first five seasons, each after the first counting 8% less). So at each of
the manager's picks: how often each player is still there, how often the model's board would take him, and where the
consensus usually takes him, which is what says whether there's room to trade back or a reason to trade up.
"""
import numpy as np
import pandas as pd

from .nextseason import board_titles, board_values


def label(overall, T):
    """Overall pick (1-based) as round.pick, e.g. 14 -> '2.02' in a 12-team draft."""
    r, k = divmod(int(round(overall)) - 1, T)
    return f'{r + 1}.{k + 1:02d}'


def at_my_picks(L, slot, board, own, me, seed=1, top=8, min_avail=0.05):
    """slot: (n, T) this season's draft slots by original team. board: the consensus (data/rookies_<year>.csv); own: the
    prospect model's board (data/prospect_model_<year>.csv). Returns {} when there's nothing to show."""
    if me is None or board is None or not len(board) or own is None or not len(own):
        return {}
    n, T = slot.shape
    S1 = L.season + 1
    rounds = L.draft_rounds
    snake = getattr(L, 'draft_type', 'linear') == 'snake'
    b = board.assign(v=board_values(board, L.format)).sort_values('v', ascending=False).reset_index(drop=True)
    K = len(b)
    rounds = max(0, min(rounds, K // T))
    mine = [(rd, o) for rd in range(1, rounds + 1) for o in range(T) if L.picks.get((S1, rd, o), o) == me]
    if not mine:
        return {'picks': []}
    # the model's title odds for each board player in this league's format (NaN: not on the model's board)
    ot = pd.Series(board_titles(own, L.format).values, index=own.player.values)
    ot = ot[~ot.index.duplicated()]
    model = b.player.map(ot).astype(float).values
    has = np.isfinite(model)
    model_rank = np.full(K, np.nan)
    order_m = np.argsort(-np.where(has, model, -np.inf))
    model_rank[order_m[:has.sum()]] = np.arange(1, has.sum() + 1)
    rng = np.random.default_rng(seed)
    rank = np.arange(1, K + 1)
    noisy = rank[None, :] + rng.standard_normal((n, K)) * (1.5 + 0.2 * rank[None, :])
    mval = np.where(has, model, -1.0)                                    # off the model's board: after everyone on it
    # where each player goes when every team drafts by the consensus (the global shuffled order): the yardstick for
    # trading back or up
    went_c = np.argsort(np.argsort(noisy, axis=1), axis=1) + 1
    typical = np.median(went_c, axis=0)
    sure = np.maximum(1, np.floor(np.percentile(went_c, 20, axis=0)))   # the latest pick at which he's there 80% of the time
    # the draft as it would go: the others by the consensus, the manager by the model's board
    team_at = np.argsort(slot, axis=1)                                   # (n, T): original team at slot 1, 2, ...
    taken = np.zeros((n, K), bool)
    rows = np.arange(n)
    acc = {(rd, o): {'avail': np.zeros(K), 'took': np.zeros(K), 'spot': np.zeros(n)} for rd, o in mine}
    for rd in range(1, rounds + 1):
        own_rd = np.array([L.picks.get((S1, rd, o), o) for o in range(T)])
        for k in range(T):
            o = team_at[:, T - 1 - k if snake and rd % 2 == 0 else k]
            overall = (rd - 1) * T + k + 1
            is_me = own_rd[o] == me
            who = np.where(is_me, np.where(taken, -np.inf, mval).argmax(1), np.where(taken, np.inf, noisy).argmin(1))
            for (r2, o2), a in acc.items():
                if r2 != rd:
                    continue
                hit = is_me & (o == o2)
                if hit.any():
                    a['avail'] += (~taken[hit]).sum(0)
                    a['spot'][hit] = overall
                    np.add.at(a['took'], who[hit], 1)
            taken[rows, who] = True
    out = []
    for (rd, o), a in acc.items():
        avail, took, spot = a['avail'] / n, a['took'] / n, a['spot']
        if not (spot > 0).all():
            continue
        cand = [j for j in np.argsort(-np.where(has, model, -1.0)) if avail[j] >= min_avail][:top]
        rows_out = [{'player': b.player[j], 'pos': b.pos[j], 'avail': round(float(avail[j]), 3), 'took': round(float(took[j]), 3),
                     'model_title': round(float(model[j]), 4) if has[j] else None,
                     'model_rank': int(model_rank[j]) if has[j] else None, 'consensus': int(j) + 1,
                     'goes': label(round(typical[j]), T), 'goes_n': round(float(typical[j]), 1), 'sure': label(sure[j], T)} for j in cand]
        # the board's most frequent choice here, and how often the consensus would leave him a few picks later
        fav = int(np.argmax(took))
        later = {str(d): round(float((went_c[:, fav] >= spot + d).mean()), 3) for d in (2, 4)}
        out.append({'round': rd, 'from': L.teams[o].name, 'own': o == me, 'exp': round(float(spot.mean()), 2),
                    'range': [label(np.percentile(spot, 10), T), label(np.percentile(spot, 90), T)],
                    'fav': b.player[fav], 'fav_pos': b.pos[fav], 'fav_share': round(float(took[fav]), 3), 'fav_later': later,
                    'rows': rows_out})
    out.sort(key=lambda z: z['exp'])
    return {'season': S1, 'picks': out, 'n': n}
