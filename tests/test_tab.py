from bassgen.model import Hit, Pattern, Stroke
from bassgen.tab import render_tab

EXPECTED = (
    "   1e&a2e&a3e&a4e&a\n"
    "   T-xTP-x-T-xP-xT-\n"
    "G |----------------|\n"
    "D |----2------2----|\n"
    "A |--x---x---x--x--|\n"
    "E |0--0----0-----3-|"
)


def hits_from(template: str, root: int = 0) -> tuple[Hit, ...]:
    """Fixed hits for the tab tests: T on E, P on D, x on A, a = thumb a minor third up."""
    hits = []
    for step, char in enumerate(template):
        if char == "T":
            hits.append(Hit(step, Stroke.THUMB, 0, root))
        elif char == "P":
            hits.append(Hit(step, Stroke.POP, 2, root + 2))
        elif char == "x":
            hits.append(Hit(step, Stroke.GHOST, 1, 0))
        elif char == "a":
            hits.append(Hit(step, Stroke.THUMB, 0, root + 3))
    return tuple(hits)


def test_render_tab_one_bar():
    pattern = Pattern(bars=1, hits=hits_from("T-xTP-x-T-xP-xa-"))
    assert render_tab(pattern) == EXPECTED


def test_empty_pattern_is_all_rests():
    lines = render_tab(Pattern(bars=1, hits=())).splitlines()
    assert lines[1] == "   " + "-" * 16
    assert all(set(line.split("|")[1]) == {"-"} for line in lines[2:])


def test_two_digit_frets_keep_the_columns_aligned():
    pattern = Pattern(bars=1, hits=hits_from("T-xTP-x-T-xP-xa-", root=7))
    lines = render_tab(pattern).splitlines()
    string_rows, strokes = lines[2:], lines[1]
    assert len({len(row) for row in string_rows}) == 1  # every string row equally long
    assert len(strokes) + 1 == len(string_rows[0])  # strokes row has no closing bar
    assert "10" in lines[-1]  # the minor third above B is fret 10
