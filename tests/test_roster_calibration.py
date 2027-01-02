from fit.roster_calibration import factors

import pandas as pd
import pytest


def test_calibration_uses_only_earlier_years_outside_the_held_history():
    # League A has more verified teams. Years and leagues still count equally.
    frame = pd.DataFrame([
        (2024, 'A', 10, 100, 110, 90, 90), (2024, 'A', 10, 100, 110, 90, 90),
        (2024, 'B', 9, 100, 90, 80, 500), (2025, 'C', 10, 100, 120, 80, 88),
        (2025, 'held', 10, 100, 500, 90, 500), (2026, 'D', 10, 100, 800, 90, 600)],
        columns=['season', 'history', 'skill', 'pred', 'actual', 'pf', 'starter'])
    assert factors(frame, 2026, 'held') == pytest.approx({'pred': 1.1, 'pf': 1.05})
    with pytest.raises(ValueError):
        factors(frame, 2024)
