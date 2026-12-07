from bassgen.model import STEPS_PER_BAR, Pattern

STRING_ORDER = (3, 2, 1, 0)
STRING_LABELS = {0: "E", 1: "A", 2: "D", 3: "G"}
COUNT = tuple(c for beat in "1234" for c in (beat, "e", "&", "a"))  # 1 e & a 2 e ...
STEPS_PER_BEAT = 4
CELL = 3  # every 16th note is three characters wide, so two-digit frets fit


def render_tab(pattern: Pattern, bars_per_line: int = 2) -> str:
    hit_at = {hit.step: hit for hit in pattern.hits}

    def beats(cells: list[str], gap: str = " ") -> str:
        """Join the 16 cells of a bar, with a gap between the beats."""
        groups = [
            "".join(cells[start : start + STEPS_PER_BEAT])
            for start in range(0, STEPS_PER_BAR, STEPS_PER_BEAT)
        ]
        return gap.join(groups)

    def bar_rows(bar: int) -> tuple[str, str, dict[int, str]]:
        counts = beats([c.ljust(CELL) for c in COUNT])
        strokes = []
        rows: dict[int, list[str]] = {s: [] for s in STRING_ORDER}
        for position in range(STEPS_PER_BAR):
            hit = hit_at.get(bar * STEPS_PER_BAR + position)
            strokes.append((hit.stroke.value if hit else ".").ljust(CELL))
            for s in STRING_ORDER:
                cell = "-"
                if hit and hit.string == s:
                    cell = "x" if hit.stroke.value == "x" else str(hit.fret)
                rows[s].append(cell.ljust(CELL, "-"))
        return counts, beats(strokes), {s: beats(rows[s]) for s in STRING_ORDER}

    lines = []
    for first in range(0, pattern.bars, bars_per_line):
        last = min(first + bars_per_line, pattern.bars)
        group = [bar_rows(b) for b in range(first, last)]
        width = len(group[0][0])
        names = [f"Bar {bar + 1}".ljust(width) for bar in range(first, last)]
        lines.append("   " + " ".join(names))
        lines.append("   " + " ".join(g[0] for g in group))
        lines.append("   " + " ".join(g[1] for g in group))
        for s in STRING_ORDER:
            lines.append(
                f"{STRING_LABELS[s]} |" + "|".join(g[2][s] for g in group) + "|"
            )
        lines.append("")
    return "\n".join(lines).rstrip()
