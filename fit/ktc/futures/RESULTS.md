# The third rookie draft • December 20, 2026

Adding the missing draft credits every Super Dynasty roster with an average
of $645.00 and every Die Nasty roster with $568.40. The distribution depends
on who traded. Colin owns all five original rights in both leagues. His
lifetime portfolio ranks stay fourth and second.

## What was missing

Sleeper's two 2026 leagues each have 12 rosters, five rounds and pick trading
enabled. The public league settings give the round count, not a future-year
limit. The drafts endpoint lists the completed 2026 draft only. Future entries
in `traded_picks` span 2027–29. The feed has 15/10/3 entries in Super Dynasty
and 8/6/2 in Die Nasty for those years, including any transfers back.
Use the current owner of each original roster's right. Fill all other rights
with the original owner. The five 2029 transfers agree with the December 18
snapshot's transactions. No 2030 rights are inferred.

| League | Trade date | Round | Original team | Current owner |
|---|---|---:|---|---|
| SF | Nov 23 | 1 | philipsiu808 | tmunetake |
| SF | Oct 8 | 2 | hnlzack | Jojigly |
| SF | Sep 26 | 3 | hnlzack | The Strib Club |
| 1QB | Oct 6 | 3 | dysue | Ned Destroyer |
| 1QB | May 6 | 1 | Perpetual Tank (Jojigly) | The Miracle in Manoa |

The engine and publisher previously stopped after two drafts, as did the
slot curves. The price builder also counted only one year after 2031.
All three now agree on 180 rights per league, of which KTC quotes 144.
All five completed trades containing 2029 rights can now be repriced on
current rosters. That comparison says nothing about prices on the trade date.

## Price and timing

The [rule recorded before comparison](PLAN.md) uses the 2013–21 rookie
classes, weighted with the same positional prize rates and career adjustment
as the 2028 curve. Five annual columns starting at entry stand in for lifetime
winnings. One point is $37. For season index h from zero to four, divide the
slot's value by 1.08 raised to h + 2 and average the twelve slots. The
2029 rookie contributes only from 2029 in the lineup. The price also counts
2032 and 2033. The 2029 first adds $130 in SF and $123 in 1QB beyond the
lineup window. No draft class strength or team-specific finish is assumed.

All model comparisons below use the saved slot curves before rounding
individual rights and tier displays. A whole-round average is higher than
the middle four when the first few prospects are especially valuable.
KTC Mid is the comparator for the unknown slot. KTC quotes are in market
units, separate from payout dollars.

| Format | Round | 2028 mean | 2029 mean | KTC Mid 2029 | Gap to usual veteran quote |
|---|---:|---:|---:|---:|---:|
| SF | 1 | $394.29 | $365.09 | 4526 | -1251 |
| SF | 2 | $154.42 | $142.98 | 2968 | -906 |
| SF | 3 | $78.74 | $72.91 | 2213 | -531 |
| SF | 4 | $43.25 | $40.04 | 1425 | -895 |
| SF | 5 | $25.90 | $23.98 | — | — |
| 1QB | 1 | $358.61 | $332.05 | 4983 | -1072 |
| 1QB | 2 | $132.30 | $122.50 | 3599 | -825 |
| 1QB | 3 | $63.71 | $58.99 | 2577 | -688 |
| 1QB | 4 | $36.89 | $34.16 | 1831 | -922 |
| 1QB | 5 | $22.35 | $20.70 | — | — |

Each tier averages four slots. Every like-for-like 2029 slot costs 7.41% less
in model dollars than the 2028 version, exactly one extra year at 8%.

| Format | Tier | 2028 | 2029 | KTC 2028 | KTC 2029 | KTC change |
|---|---|---:|---:|---:|---:|---:|
| SF | Early 1st | $572.40 | $530.00 | 5719 | 4857 | -15.1% |
| SF | Mid 1st | $349.75 | $323.84 | 4870 | 4526 | -7.1% |
| SF | Late 1st | $260.73 | $241.42 | 4555 | 4086 | -10.3% |
| SF | Early 2nd | $200.88 | $186.00 | 3439 | 3148 | -8.5% |
| SF | Mid 2nd | $147.87 | $136.91 | 3207 | 2968 | -7.5% |
| SF | Late 2nd | $114.51 | $106.03 | 2998 | 2766 | -7.7% |
| SF | Early 3rd | $94.79 | $87.77 | 2571 | 2396 | -6.8% |
| SF | Mid 3rd | $78.06 | $72.28 | 2391 | 2213 | -7.4% |
| SF | Late 3rd | $63.37 | $58.68 | 2360 | 2075 | -12.1% |
| SF | Early 4th | $51.65 | $47.83 | 1804 | 1659 | -8.0% |
| SF | Mid 4th | $42.77 | $39.60 | 1749 | 1425 | -18.5% |
| SF | Late 4th | $35.32 | $32.70 | 1572 | 1247 | -20.7% |
| 1QB | Early 1st | $571.56 | $529.23 | 5944 | 5470 | -8.0% |
| 1QB | Mid 1st | $307.15 | $284.40 | 5414 | 4983 | -8.0% |
| 1QB | Late 1st | $197.12 | $182.52 | 5109 | 4589 | -10.2% |
| 1QB | Early 2nd | $159.89 | $148.05 | 4136 | 3882 | -6.1% |
| 1QB | Mid 2nd | $134.10 | $124.17 | 3901 | 3599 | -7.7% |
| 1QB | Late 2nd | $102.90 | $95.27 | 3645 | 3433 | -5.8% |
| 1QB | Early 3rd | $77.35 | $71.62 | 3034 | 2685 | -11.5% |
| 1QB | Mid 3rd | $61.80 | $57.23 | 2865 | 2577 | -10.1% |
| 1QB | Late 3rd | $51.98 | $48.13 | 2663 | 2362 | -11.3% |
| 1QB | Early 4th | $43.79 | $40.54 | 2159 | 1904 | -11.8% |
| 1QB | Mid 4th | $36.46 | $33.76 | 1992 | 1831 | -8.1% |
| 1QB | Late 4th | $30.43 | $28.18 | 1805 | 1576 | -12.7% |

## Team reconciliation

The first two columns sum lifetime asset dollars to the cent, including
picks at the current owner. The final columns give lineup ranks after filling
slots and weighting four reserves at 25%. Each triplet runs from 2029 to
2031. All 2027 and 2028 lineup scores and ranks match the prior release.

### Super Dynasty

| Team | Before | After | Added | Portfolio rank | Lineup before | Lineup after |
|---|---:|---:|---:|---:|---:|---:|
| Jojigly | $6,206.75 | $6,994.73 | $787.98 | 1 → 1 | 1 / 1 / 2 | 1 / 1 / 2 |
| The Strib Club (Fuks808) | $5,655.82 | $6,373.73 | $717.91 | 2 → 2 | 3 / 2 / 1 | 3 / 2 / 1 |
| Rb Factory (whiteclawbrando) | $5,452.32 | $6,097.32 | $645.00 | 3 → 3 | 2 / 3 / 3 | 2 / 3 / 3 |
| cpdodger | $5,212.56 | $5,857.56 | $645.00 | 4 → 4 | 6 / 6 / 5 | 6 / 6 / 7 |
| kmunes | $5,170.01 | $5,815.01 | $645.00 | 5 → 5 | 5 / 5 / 7 | 5 / 5 / 4 |
| hnlzack | $5,077.88 | $5,506.99 | $429.11 | 6 → 6 | 4 / 4 / 4 | 4 / 4 / 5 |
| dysue | $4,476.63 | $5,121.63 | $645.00 | 7 → 7 | 11 / 11 / 10 | 11 / 10 / 10 |
| ianakamine | $4,385.61 | $5,030.61 | $645.00 | 8 → 8 | 8 / 7 / 6 | 7 / 7 / 6 |
| Save Me Spencer (kittkaneko) | $4,380.43 | $5,025.43 | $645.00 | 9 → 9 | 10 / 9 / 8 | 9 / 9 / 8 |
| mohtani808 | $4,347.50 | $4,992.50 | $645.00 | 10 → 10 | 9 / 8 / 9 | 8 / 8 / 9 |
| tmunetake | $3,707.77 | $4,717.86 | $1,010.09 | 12 → 11 | 12 / 12 / 12 | 12 / 12 / 11 |
| philipsiu808 | $4,148.81 | $4,428.72 | $279.91 | 11 → 12 | 7 / 10 / 11 | 10 / 11 / 12 |

### Die Nasty

| Team | Before | After | Added | Portfolio rank | Lineup before | Lineup after |
|---|---:|---:|---:|---:|---:|---:|
| Perpetual Tank (Jojigly) | $5,594.03 | $5,830.38 | $236.35 | 1 → 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| cpdodger | $4,856.62 | $5,425.02 | $568.40 | 2 → 2 | 3 / 2 / 2 | 4 / 3 / 2 |
| kmunes | $4,640.91 | $5,209.31 | $568.40 | 3 → 3 | 4 / 7 / 7 | 3 / 7 / 7 |
| Med Tent (jakefuj) | $4,415.58 | $4,983.98 | $568.40 | 4 → 4 | 2 / 3 / 4 | 2 / 2 / 3 |
| Ned Destroyer (whiteclawbrando) | $3,927.92 | $4,555.31 | $627.39 | 5 → 5 | 6 / 4 / 3 | 6 / 6 / 4 |
| The Kaneko Klan Killah (Fuks808) | $3,817.29 | $4,385.69 | $568.40 | 6 → 6 | 8 / 9 / 9 | 8 / 9 / 9 |
| Team ianakamine (ianakamine) | $3,671.14 | $4,239.54 | $568.40 | 8 → 7 | 5 / 6 / 6 | 5 / 4 / 6 |
| dysue | $3,718.50 | $4,227.91 | $509.41 | 7 → 8 | 9 / 8 / 8 | 9 / 8 / 8 |
| The Miracle in Manoa (kittkaneko) | $3,321.12 | $4,221.57 | $900.45 | 11 → 9 | 12 / 12 / 10 | 12 / 12 / 10 |
| Tanking Again? (ianoya) | $3,561.99 | $4,130.39 | $568.40 | 9 → 10 | 7 / 5 / 5 | 7 / 5 / 5 |
| tmunetake | $3,445.07 | $4,013.47 | $568.40 | 10 → 11 | 10 / 11 / 12 | 10 / 10 / 11 |
| mohtani808 | $3,259.33 | $3,827.73 | $568.40 | 12 → 12 | 11 / 10 / 11 | 11 / 11 / 12 |

## How to use it

- A contender gets no lineup help from this pick for two seasons. It can
  still buy help now. A rebuilding manager owns a chance at the very top
  of the draft and can hold the pick through injuries or job changes.
  SF also gives rookie QBs two starting opportunities.
- A distant team's lineup and future MaxPF are uncertain. The uniform prior
  avoids declaring a rebuilding roster a lock for 1.01 three drafts out.
  In 1QB the difference between an early and late first is about $347.
  Check that range when an owner has a particularly durable core.
- On Dec 18 KTC's Mid first falls 7.1% in SF and 8.0% in 1QB. Both are
  close to the model's time discount. The larger SF early-first markdown
  may reflect managers' doubts about predicting a bottom-four finish,
  the attraction of known names, or wanting points sooner. A negative
  gap against veterans alone does not establish a bargain.
- The calculator can price all five rounds manually. The finder requires a
  KTC quote, so fifths stay out. Fourteen SF and five 1QB saved one-for-one
  examples use 2029 picks, all with Colin sending a 2029 pick. None improves
  both lineups at the default horizon. Clear the two-lineup filter to
  inspect these examples. The finder checks a narrow price band and the
  existing sale floor. Trades are closed in this snapshot.
- Colin's roster prices rise in both leagues. His 2031 SF lineup rank falls
  from fifth to seventh as rivals fill more open slots. Even unchanged players
  have different marginal costs when a future flex replacement is available.
  Jeanty's price holds, while removing him now costs $735 instead of $738
  over 2027–31. The chart's KTC-to-dollar normalization includes 48 more
  quoted rights in each league. Raw quotes and individual player gaps hold.

## Controls

The Dec 18 roster and KTC snapshots and the Week 14 player projections
are unchanged. The Dec 20 review was reindexed against the expanded
inventory without changing any player's review. Matched all earlier rights,
player records, draft tiers and forecast data, including odds, schedules,
banked results and history. The archived simulation repricer reproduces
both regenerated price files. No prospect rerank, 2026 outcome evaluation
or forecast lock edit. The new inventory does not simulate a third draft
order or produce new title odds.
