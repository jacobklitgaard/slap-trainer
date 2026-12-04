import random

from bassgen.model import (
    MAX_FRET,
    OPEN_STRING_MIDI,
    STEPS_PER_BAR,
    Hit,
    Pattern,
    Stroke,
)

MAX_BARS = 8
ROOT_FRET = {"E": 0, "F": 1, "F#": 2, "G": 3, "G#": 4, "A": 5, "A#": 6, "B": 7}
THUMB_STRINGS = (0, 1)  # thumb plays on the E and A strings
POP_STRINGS = (2, 3)  # pop plays on the D and G strings

# T = thumb, P = pop, x = ghost note, - = rest
TEMPLATES = {
    1: ["T-------P---T---", "T---P-------T-P-", "T-----P-T-------"],
    2: ["T--xP---T-x-P---", "T--TP---T--xP-x-", "T-x-P--TT---P---", "T---P-x-T-T-P---"],
    3: ["TxxTP-xTT-xTP-x-", "T-xTPxxT-TxP-xP-", "T-xT-PxTT--xP-x-"],
}

# level -> (scale as semitones above the root, chance that a note is not the root)
LEVELS = {
    1: ((0, 7), 0.2),
    2: ((0, 3, 5, 7, 10), 0.35),
    3: ((0, 3, 5, 6, 7, 10), 0.5),
}
assert set(LEVELS) == set(TEMPLATES)


def generate(key: str, bars: int, level: int, seed: int) -> Pattern:
    if key not in ROOT_FRET:
        raise ValueError(f"Unknown key '{key}'. Choose one of: {', '.join(ROOT_FRET)}")
    if not 1 <= bars <= MAX_BARS:
        raise ValueError(f"bars must be between 1 and {MAX_BARS}, got {bars}")
    if level not in TEMPLATES:
        raise ValueError(f"level must be one of {sorted(TEMPLATES)}, got {level}")

    rng = random.Random(seed)  # same seed, same pattern
    scale, chance = LEVELS[level]
    skeleton = rng.choice(TEMPLATES[level])
    root = ROOT_FRET[key]

    hits: list[Hit] = []
    for bar in range(bars):
        # even bars repeat the skeleton, odd bars are a small variation of it
        template = skeleton if bar % 2 == 0 else vary(skeleton, rng, 0.15 * level)
        hits.extend(bar_hits(template, bar, root, rng, scale, chance))
    return Pattern(bars=bars, hits=tuple(hits))


def vary(template: str, rng: random.Random, amount: float) -> str:
    """Change a few steps. Step 0 is never touched, so the bar still starts on the root."""
    chars = list(template)
    for position in range(1, len(chars)):
        roll = rng.random()
        if chars[position] == "-" and roll < amount / 3:
            chars[position] = "x"
        elif (
            chars[position] == "x"
            and roll < amount
            or chars[position] in "TP"
            and roll < amount / 3
        ):
            chars[position] = "-"
    return "".join(chars)


def fretting(midi: int, strings: tuple[int, ...]) -> tuple[int, int]:
    """Find a string and fret for the note, moving it down an octave if it is too high."""
    highest = OPEN_STRING_MIDI[strings[-1]] + MAX_FRET
    while midi > highest:
        midi -= 12
    for string in strings:
        fret = midi - OPEN_STRING_MIDI[string]
        if 0 <= fret <= MAX_FRET:
            return string, fret
    raise ValueError(f"note {midi} cannot be played on strings {strings}")


def pick_note(
    base: int, scale: tuple[int, ...], chance: float, rng: random.Random
) -> int:
    """The base note most of the time, otherwise another note from the scale."""
    if rng.random() < chance:
        return base + rng.choice(scale[1:])
    return base


def bar_hits(
    template: str,
    bar: int,
    root: int,
    rng: random.Random,
    scale: tuple[int, ...],
    chance: float,
) -> list[Hit]:
    hits = []
    string, fret = THUMB_STRINGS[0], root  # where the last played note was
    for position, char in enumerate(template):
        step = bar * STEPS_PER_BAR + position
        if char == "T":
            base = OPEN_STRING_MIDI[0] + root
            # the first note of every bar is the root
            midi = base if position == 0 else pick_note(base, scale, chance, rng)
            string, fret = fretting(midi, THUMB_STRINGS)
            hits.append(Hit(step, Stroke.THUMB, string, fret))
        elif char == "P":
            base = OPEN_STRING_MIDI[0] + root + 12  # the root one octave up
            string, fret = fretting(pick_note(base, scale, chance, rng), POP_STRINGS)
            hits.append(Hit(step, Stroke.POP, string, fret))
        elif char == "x":
            # a ghost note is muted, so it is played on the string of the last note
            hits.append(Hit(step, Stroke.GHOST, string, fret))
    return hits
