from bassgen.generator import bar_hits, generate
from bassgen.model import Pattern
from bassgen.tab import render_tab

EXPECTED = (
    "   1e&a2e&a3e&a4e&a\n"
    "   T-xTP-x-T-xP-xT-\n"
    "G |----------------|\n"
    "D |----2------2----|\n"
    "A |--x---x---x--x--|\n"
    "E |0--0----0-----3-|"
)


def test_renders_the_known_example():
    pattern = Pattern(bars=1, hits=tuple(bar_hits("T-xTP-x-T-xP-xa-", 0, 0)))
    assert render_tab(pattern) == EXPECTED


def test_empty_pattern_is_all_rests():
    tab = render_tab(Pattern(bars=1, hits=()))
    assert "x" not in tab.splitlines()[2:]
    assert tab.splitlines()[-1] == "E |----------------|"


def test_string_lines_stay_aligned_with_two_digit_frets():
    tab = render_tab(generate("B", 4, 3, seed=1))  # B giver bånd 10
    string_rows = [
        line for line in tab.splitlines() if line[:2] in ("G ", "D ", "A ", "E ")
    ]
    assert len({len(line) for line in string_rows[:4]}) == 1
