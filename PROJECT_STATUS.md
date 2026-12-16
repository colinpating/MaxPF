# MaxPF project status

Checked December 16, 2026. **Resume with the 2028 pick test.** The early college data build ran. The historical comparison and full league rebuild remain unverified. Keep existing pick values and title odds in place.

## What is live

- [MaxPF](https://colinpating.github.io/vibe-projects-hub/maxpf/) loaded and switched between both leagues. It showed December 14, through Week 13. Week 14 was still simulated. Check for a newer refresh before using these results.
- Engine `master` at `715fec2` includes [return from injury](https://github.com/colinpating/MaxPF/pull/15) and [one rookie draft for both reports](https://github.com/colinpating/MaxPF/pull/13). The [hub snapshot](https://github.com/colinpating/vibe-projects-hub/blob/1baf201/maxpf/data/latest.json) had 4,000 simulations per league, 12 teams each, conditional trade-back data and no league errors.
- [KTC Redux](https://colinpating.github.io/vibe-projects-hub/ktc-redux/) still has the earlier release in the hub. The changes below remain separate.

## Where to resume

1. **2028 class strength.** In the prospect model, check draft PR #5 for newer work. Start with `explore/class_strength/design.md` and `cohorts.py`. Score the early forecast against historical pick values on completed five-season outcomes in both formats. Exclude the target class’s actual NFL draft slots from predictors. Report paired error and uncertainty before deciding whether to adjust picks.
2. **2028 championship scenarios.** Use the [five-season runner](https://github.com/colinpating/MaxPF/pull/16) with full inputs. Reproduce 2027 first, including pick ownership and draft order. Compare the current veteran matching rule with 25 matches and half the age weight using the same draws. Check historical playoff and title calibration and flag trades whose direction changes. The earlier saved-roster study had a different baseline.
3. **Dashboard release.** Verify the generated pages against the final source for both leagues on phone and desktop. After approval, land [MaxPF #17](https://github.com/colinpating/MaxPF/pull/17) before [hub #13](https://github.com/colinpating/vibe-projects-hub/pull/13). Both are drafts. Keep the research runner separate.

## Evidence behind current decisions

| Work | Evidence and decision |
| --- | --- |
| Five-season simulations · #16, draft `62e7483` | Redux picked the stronger player in 66.8% of 1,152 comparisons versus 60.4% for simulated paths. Keep Redux for player choices. Only two overlapping full windows support the multi-year title comparison. |
| Trade display · #17, draft `a64eb83` | League average is 100 on the lineup index. Five-year net is in discounted points. A change in title probability requires matching paired simulations. Initial browser checks passed. Final generated pages still need verification. |
| [QB and WR scoring](https://github.com/colinpating/MaxPF/pull/14) · open `b649f85` | Draft-slot error rose from 0.146650 to 0.146714 across 18 mock leagues. Leave the default unchanged. |

## Keep this short

Read this first, then only the relevant [handoff](HANDOFF.md), plan section and current PR. Check for newer commits before resuming. At each milestone replace the affected entry with the date, tested revision, result, remaining uncertainty and next step. Keep detailed evidence in [experiments](EXPERIMENTS.md) and private inputs in their source repository.
