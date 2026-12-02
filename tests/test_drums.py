import pytest

from bassgen.drums import DRUM_BEATS, DRUM_NAMES, drum_hits
from bassgen.model import STEPS_PER_BAR


@pytest.mark.parametrize("beat", DRUM_BEATS)
def test_every_beat_has_all_drums_with_16_steps(beat: str):
    rows = DRUM_BEATS[beat]
    assert set(rows) == set(DRUM_NAMES)
    for row in rows.values():
        assert len(row) == STEPS_PER_BAR
        assert set(row) <= {"x", "-"}


def test_beat_repeats_every_bar():
    one_bar = drum_hits("Rock", 1)
    two_bars = drum_hits("Rock", 2)
    assert len(two_bars) == 2 * len(one_bar)
    assert ("kick", STEPS_PER_BAR) in two_bars  # kick on step 0 of bar 2
