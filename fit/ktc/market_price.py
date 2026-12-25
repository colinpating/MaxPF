"""KTC scores as dollars, with the star premium its trade calculator adds.

Scores to this power add up on trades the calculator calls even (vibe-projects-hub tools/test_ktc_price.cjs). They are
then scaled so every quoted player and pick sums to our lifetime total. page/lineup.cjs holds the same power for the
page and the finder. Display guards on RB flags keep the veteran curve's `gap`.
"""

POWER = 1.9


def lifetime(p):
    return round(3700 * (sum(p["t"]) + (p.get("extra") or 0))) / 100 if p.get("t") else None


def premiums(players):
    """KTC $ minus our price, by index. Positive means KTC charges more than we would."""
    quoted = [p for p in players if p.get("t") and (p.get("k") or 0) > 0]
    if not quoted:
        return {}
    rate = sum(map(lifetime, quoted)) / sum(p["k"] ** POWER for p in quoted)
    return {
        i: round(rate * p["k"] ** POWER - lifetime(p), 2)
        for i, p in enumerate(players)
        if p.get("t") and (p.get("k") or 0) > 0
    }
