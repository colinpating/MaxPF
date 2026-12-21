# MaxPF work instructions

Read [Colin’s football principles](PRINCIPLES.md) first.

## Start or resume

- Start with [PROJECT_STATUS.md](PROJECT_STATUS.md). Read only the relevant sections of [HANDOFF.md](HANDOFF.md) and [PLAN.md](PLAN.md). Check the requested PR's **current** head, checks, open review threads and local changes. A dated note may be stale.
- Pick up from the latest pushed work on that branch. If the same task is still running elsewhere, review read-only until the other writer stops. Use separate branches for independent work. Preserve unrelated changes.
- For a review, examine the actual diff against the base. Try to disprove the main claim with a small counterexample or a test. Report the impact, evidence and a concrete fix. Keep edits separate from review unless asked to make them.

## Leave the next session ready

- Use a focused branch and PR against `master` for development. Push a useful checkpoint early and after meaningful milestones, including before switching agents. Use the PR description for the current goal, completed work, tests and next step.
- Refresh the affected entry in [PROJECT_STATUS.md](PROJECT_STATUS.md) at each milestone. Keep it concise and distinguish published results, drafts and unfinished tests.
- Update [HANDOFF.md](HANDOFF.md) when work spans sessions or leaves a decision open. Replace stale status for the same task and keep unrelated entries. Record lasting evidence and rejected alternatives in [EXPERIMENTS.md](EXPERIMENTS.md) with a source link. Skip empty bookkeeping.
- When monitoring a PR, check new review comments and failed checks against the latest commit. Fix verified problems, rerun the relevant checks and push together. Stop if feedback repeats or requires a decision. Leave merging to the owner unless requested.
- Give a short mobile update with the result, old → new numbers if relevant, what ran, what remains unverified and the PR link. Keep credentials and private session links out of commits and PR text.

## Checks

- Run `python -m pytest tests` for engine changes. For a quick lineup check use `python -I tests/test_lineup.py`. See [README.md](README.md) for mock leagues and [fit/README.md](fit/README.md) for backtests. Record unavailable inputs and skipped runs.
- If the change affects a hub page or its numbers, prepare the matching update in `vibe-projects-hub` in the same session per the README. Link related PRs and say which should land first. A scheduled run uses the merged engine. Check the generated data before calling the page current.
- For rookie lists, edit the source in the prospect model. Run the README's export and consensus steps here, then compare both formats with the prospect model's `tools/check_maxpf_board.py` when available. Keep only intended public exports here.

## Code Review Rules

- Trace a team from banked weeks through the playoff bracket and draft order. Check byes, IR, taxi, flex eligibility, traded picks and the configurable fifth-place rule. Reconcile known weekly scores to the kept-roster MaxPF before evaluating predictions.
- Match the baseline and challenger on seasons, rosters, scoring, cutoffs and random draws where possible. Check held-out error, signed bias, interval coverage and pick probabilities separately. Distinguish improvements from seed variation.
- Check for future information entering a forecast. In an experiment replacing one input, verify other inputs really stay fixed, including availability when changing points per game.
- Check the [live PAR table and conversions](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft) against both pricing paths. Verify that a rookie pick, NFL draft slot, player value and title probability retain their own units. Check both league formats, TE premium and the different time horizons.

### Football sense

For every research result, model change and PR review, raise these questions without waiting for Colin to ask.

- **Model first.** Before calling a model–market gap an inefficiency, have we checked the [weekly disagreement audit](fit/ktc/current/FLAGS.md) and ruled out a model flaw? What evidence would change the call? Investigate repeated misses and fix confirmed flaws proactively, without waiting for Colin. Which player-specific evidence undermines this price? Withhold suggestions for a material risk such as uncertain recovery, a recent change of starter, too little opportunity or an implausible projection. Treat position clusters, age, contract dates and routine workload changes as review prompts. Cite failed corrections and credible market explanations, then recheck old warnings against current evidence.
- **NFL context.** Why is the player here? Was he injured, blocked, benched or moved into a new scheme? What changed in coaching, contract, free agency or team investment? Would a scout or beat writer recognize this role and find the price plausible?
- **Manager psychology.** Could recency, rookie fever, name value, fear of age or a preference for consolidating explain the market price? What does the other manager gain, and would a leaguemate accept this offer?
- **Usefulness.** Which offseason or draft decision changes for Colin? What single sentence would belong on Dynasty Desk?
- **Surprises.** Which few player prices and recommended trades are hardest to believe? Show them before and after. Is each a real insight, missing information, a model flaw or a bug? Where the model disagrees with intuition, what evidence explains why?
