# Ordered RB correction · early freeze, December 19

[Registered plan](PLAN2.md) · [Audit](audit2.csv) · [Slot priors](slots2.csv) · [Era estimates](era2_train.csv) · [Yearly trend](trend2_train.csv) · [Grid](grid2.csv) · [Frozen parameters](winner2.json)

Only labels through 2015 enter this selection. The 2014 cohort contributes year 2 for training and retention. Its full two-season era contrast waits for confirmation. The earlier retention study already saw the later players.

## Data gate

The nflverse draft file lists 168 RBs from 1999–2007. Its 150 GSIS IDs plus ten unique matches on normalized full name, rookie season, position and school cover 160 (95.2%). Eight unidentified draft picks with blank career games keep zero production. Of 168 picks, 146 (86.9%) link to at least one regular-season statistical week and 127 (75.6%) to one in their draft year. There are no duplicate RB draft slots, linked IDs, season or weekly keys. All 12,879 RB statistical weeks reconcile to 1,273 season lines on carries, targets, receptions, rushing and receiving yards, PPR, half-PPR and games. Identical checks pass for 2008, 2014 and 2022. The audit includes the NFL finale, weeks 1–17 through 2020 and 1–18 from 2021. The model counts weeks with stats, cuts at 14, pays through 16 or 17 respectively and floors weekly scores at zero.

For the historical extension, build a slot-only prior in relative PAR for each career year from earlier fully observed labels, using a Gaussian kernel with width 0.85 log2 slots. The 1999 draft starts cold. These estimates document the available prior. Only realized relative production enters the older training block. No college or cash labels are inferred for those classes. The private prospect worktree holds the inputs and all individual links.

## Borrowing and fit

At eight or more games through Week 14, the adjusted R1–3 minus later gap for the next two seasons is +43.2 PAR in 1999–2007 and +34.4 in 2008–13. Year-2 retention of team RB touch share is +27.8 and +9.1 percentage points in 1999–2007 and 2008–14. Both pairs of whole-class intervals overlap. Each era has its own regression on class indicators and the registered controls. Trend rows show each class's adjusted difference using the shared within-era slopes. Both formats use half-PPR for RB.

For the correction, count each player-target season once across overlapping checkpoints. Separately within each vintage, residualize capital against public controls, modulate by horizon or workload, then partial out controls for both response and design. Estimate a through-origin payout rate and the live price's implied capital coefficients in modern training only. Subtract those coefficients from the production signal before fitting nonnegative ridge increments in a shared model. Every held-out early class is excluded from those estimates. Fit per league, select one specification across leagues. MSE uses both checkpoints. Decision gain and the first-round constraint use year one.

## Frozen choice

The 480 settings include 288 that produce no change on the early folds. All remaining settings worsen absolute first-round bias in at least one league. Grid order breaks the exact tie in favor of modern-only, constant tier increments with penalty 1 and strength 0.25. Both increments fit to zero. The best down-weighted (0.1) and fully pooled rules also give zero. Equal error qualifies the older data for borrowing but does not establish a benefit. In SF for example, conditional on the same inputs, the modern annual R1 over R2–3 increment is −1.40 relative PAR, versus +24.51 in the old sample. Modern live prices already contain +1.01 value points of that increment, equivalent to about 12 PAR.

Since a zero correction produces a mechanical tie, also freeze two **descriptive only** comparisons from the same grid with nonzero final coefficients in both leagues. These were added after seeing training results, before confirmation. They cannot replace the registered winner. Minimum first-round deterioration then MSE selects row 236 (full pooling, volume modulation, penalty 200, strength 0.25). Highest average early dollars then MSE selects row 157 (full pooling, horizon fade, penalty 200, strength 0.5). That second rule adds $0.90/$0.42 per early decision but increases first-round absolute bias by $6.56/$9.05 in SF/1QB.
