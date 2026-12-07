import pytest

from bassgen.model import Hit, Pattern, Stroke
from bassgen.tab import render_tab

# T on E fret 0, P on D fret 2 (step 4), ghost on E (step 6), thumb on A fret 12.
HITS = (
    Hit(0, Stroke.THUMB, 0, 0),
    Hit(4, Stroke.POP, 2, 2),
    Hit(6, Stroke.GHOST, 0, 0),
    Hit(8, Stroke.THUMB, 1, 12),
)

EXPECTED = [
    "   Bar 1",
    "   1  e  &  a   2  e  &  a   3  e  &  a   4  e  &  a",
    "   T  .  .  .   P  .  x  .   T  .  .  .   .  .  .  .",
    "G |------------ ------------ ------------ ------------|",
    "D |------------ 2----------- ------------ ------------|",
    "A |------------ ------------ 12---------- ------------|",
    "E |0----------- ------x----- ------------ ------------|",
]


def lines_of(pattern: Pattern, **options: int) -> list[str]:
    return [line.rstrip() for line in render_tab(pattern, **options).splitlines()]


def test_a_bar_is_drawn_with_counts_strokes_and_four_strings():
    assert lines_of(Pattern(bars=1, hits=HITS)) == EXPECTED


def test_the_four_string_rows_have_the_same_length_with_two_digit_frets():
    rows = lines_of(Pattern(bars=2, hits=HITS))[3:7]
    assert len({len(row) for row in rows}) == 1


def column(step: int) -> int:
    """Where a 16th note starts in a line: 3 for the label, 13 per beat, 3 per 16th."""
    return 3 + (step // 4) * 13 + (step % 4) * 3


def test_every_16th_note_lines_up_under_its_count():
    lines = lines_of(Pattern(bars=1, hits=HITS))
    counts, strokes, g_row, d_row, a_row, e_row = lines[1:7]
    assert counts[column(0)] == "1"
    assert counts[column(4)] == "2"
    assert counts[column(6)] == "&"  # the "and" of beat 2
    assert (strokes[column(4)], d_row[column(4)]) == ("P", "2")
    assert (strokes[column(6)], e_row[column(6)]) == ("x", "x")
    assert (strokes[column(8)], a_row[column(8) : column(8) + 2]) == ("T", "12")
    assert g_row[column(0)] == "-"


def test_the_beats_are_separated_so_the_rhythm_is_easy_to_read():
    string_row = render_tab(Pattern(bars=1, hits=HITS)).splitlines()[3]
    assert string_row[3:].count(" ") == 3  # a gap between the four beats


def test_bars_are_named_and_wrap_onto_new_lines():
    text = render_tab(Pattern(bars=3, hits=HITS), bars_per_line=2)
    blocks = text.split("\n\n")
    assert len(blocks) == 2  # bars 1-2 on the first line, bar 3 on the second
    assert "Bar 1" in blocks[0]
    assert "Bar 2" in blocks[0]
    assert "Bar 3" in blocks[1]
    assert "Bar 2" not in blocks[1]


@pytest.mark.parametrize("bars", [1, 2, 8])
def test_an_empty_pattern_is_all_dashes(bars: int):
    text = render_tab(Pattern(bars=bars, hits=()))
    for line in text.splitlines():
        if line[:2] in ("E ", "A ", "D ", "G "):
            assert set(line[3:]) <= {"-", "|", " "}
