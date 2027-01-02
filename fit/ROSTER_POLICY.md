# How roster limits change next season

January 2, 2027 · Draft · [Replay](roster_policy.py) · [Observed rosters](roster_observed.py) · [Implementation](../maxpf/roster.py)

**Use the league rules even when they expose a scoring miss.** The earlier decision to keep unlimited depth let surplus players partly offset low scoring projections. This supersedes the roster recommendation in [the original replay](ROSTER_REPLAY.md). The same forecast still updates starters weekly and uses shuffled consensus for opponents. Simulated trades remain [research](MOVEMENT.md).

## Decisions before scoring

- Allow the offseason draft to finish. Then cut to 20 starters and bench players in Super Dynasty or 21 in Die Nasty. Both leagues allow five eligible taxi players and up to two reserve slots. Read the actual settings at load time. Do not recut banked or live weeks.
- Use the projected lineup including flex and superflex, then favor the first three rookie rounds over fringe depth. In 22 active peer seasons from 2024–25, 790 of 792 rookies from these rounds were on some roster in Week 1. Priority is a proxy for future value. The scoring draw for an incoming player with no games no longer erases his roster cost. Explicit sales and the no-draft scenario do remove the player.
- Preserve eligible taxi carryovers. A rookie can stay for his second season under the one-year experience limit. Park lower immediate contributors. Taxi players count in [Sleeper MaxPF](https://support.sleeper.com/en/articles/4028606-do-taxi-players-count-toward-max-pf). Promote to start, including flex starts, using only earlier games and current availability. No demotion after promotion.
- The NFL model combines departure and injury. Keep a veteran still on an NFL team who projects at or above his position average on a no-games draw. Treat other veteran exits as departures at camp. Two successive missed games approximate an Out tag in leagues that accept Out on IR. Byes neither initiate nor end that spell. Reconcile space on return.
- A waiver pickup uses an ordinary opening, temporary IR space or a real bench cut. A dropped player stays gone. Keep one representative waiver option per skill position and stream K or DEF only for an opening there. This still simplifies a shared market, especially simultaneous injuries at the same position. Weekly matchup lists lack historical medical and taxi designations, so precise activation and promotion dates are unverified.
- Run the same decisions without the incoming class. The difference includes cuts, promotions and replacement pickups. Removing rookies from observed lineups cannot recover those decisions, so observed rookie points are a separate attribution check.
