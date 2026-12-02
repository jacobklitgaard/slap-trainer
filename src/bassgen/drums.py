from bassgen.model import STEPS_PER_BAR

# One row per drum, 16 characters per bar: x = hit, - = rest
DRUM_BEATS = {
    "Rock": {
        "kick": "x-------x-x-----",
        "snare": "----x-------x---",
        "hihat": "x-x-x-x-x-x-x-x-",
    },
    "Funk": {
        "kick": "x--x--x---x--x--",
        "snare": "----x-------x---",
        "hihat": "xxxxxxxxxxxxxxxx",
    },
}
DRUM_NAMES = ("kick", "snare", "hihat")


def drum_hits(beat: str, bars: int) -> list[tuple[str, int]]:
    """All (drum, step) hits for the beat, repeated over the given number of bars."""
    if beat not in DRUM_BEATS:
        raise ValueError(
            f"Unknown beat '{beat}'. Choose one of: {', '.join(DRUM_BEATS)}"
        )
    hits = []
    for bar in range(bars):
        for name, row in DRUM_BEATS[beat].items():
            for position, char in enumerate(row):
                if char == "x":
                    hits.append((name, bar * STEPS_PER_BAR + position))
    return hits
