from bassgen.model import STEPS_PER_BAR, Pattern, Stroke

STRING_ORDER = (3, 2, 1, 0)  # G, D, A, E: højeste streng øverst
STRING_LABELS = {0: "E", 1: "A", 2: "D", 3: "G"}
COUNT = "1e&a2e&a3e&a4e&a"  # tælletal for de 16 trin i en takt


def render_tab(pattern: Pattern, bars_per_line: int = 2) -> str:
    """Tegn mønstret som tekst-tabulatur med anslag og tælletal."""
    # Bånd fra 10 og op fylder to tegn, så så skal alle trin være to tegn brede
    width = 2 if any(hit.fret >= 10 for hit in pattern.hits) else 1
    hit_at = {hit.step: hit for hit in pattern.hits}

    def bar_rows(bar: int) -> tuple[str, str, dict[int, str]]:
        counts, strokes = "", ""
        strings = {s: "" for s in STRING_ORDER}
        for i in range(STEPS_PER_BAR):
            hit = hit_at.get(bar * STEPS_PER_BAR + i)
            counts += COUNT[i].ljust(width)
            strokes += (hit.stroke.value if hit else "-").ljust(width)
            for s in STRING_ORDER:
                text = ""
                if hit is not None and hit.string == s:
                    text = "x" if hit.stroke is Stroke.GHOST else str(hit.fret)
                strings[s] += text.ljust(width, "-")
        return counts, strokes, strings

    lines: list[str] = []
    for first in range(0, pattern.bars, bars_per_line):
        last = min(first + bars_per_line, pattern.bars)
        group = [bar_rows(bar) for bar in range(first, last)]
        lines.append("   " + " ".join(counts for counts, _, _ in group))
        lines.append("   " + " ".join(strokes for _, strokes, _ in group))
        for s in STRING_ORDER:
            row = "|".join(strings[s] for _, _, strings in group)
            lines.append(f"{STRING_LABELS[s]} |{row}|")
        lines.append("")
    return "\n".join(lines).rstrip()
