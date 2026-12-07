import random
from dataclasses import dataclass

from bassgen.model import MAX_FRET, STEPS_PER_BAR, Hit, Pattern, Stroke

MAX_BARS = 8
ROOT_FRET = {"E": 0, "F": 1, "F#": 2, "G": 3, "G#": 4, "A": 5, "A#": 6, "B": 7}

# Every note is described relative to the root, so they all lie within one hand
# position: (string, frets above the root fret). 0 = E, 1 = A, 2 = D, 3 = G.
THUMB_TONES = {
    "root": (0, 0),
    "fifth": (1, 2),
    "seventh": (2, 0),
}
POP_TONES = {
    "octave": (2, 2),
    "seventh": (2, 0),
    "high_fifth": (3, 4),  # the fifth, one octave up
    "high_seventh": (3, 7),  # the seventh, one octave up (not in keys above A)
}

# T = thumb, P = pop, x = ghost note, - = rest.
# A bar is 16 steps. Every step is drawn by chance, so all 16th notes get used.


@dataclass(frozen=True)
class Rhythm:
    beat: float  # chance of a note on steps 4, 8, 12 (step 0 is always the root)
    eighth: float  # chance on the other even steps: 2, 6, 10, 14
    sixteenth: float  # chance on the odd steps: 1, 3, 5, ...
    pop: float  # chance that a note is a pop (on steps 4 and 12 it is 0.6)
    ghost: float  # chance that a note off the beat is a ghost note
    min_rests: int
    min_ghosts: int
    min_sixteenths: int  # at least this many notes on odd steps
    pop_pairs: bool = True  # may two pops follow each other (on different tones)?


RHYTHMS = {
    1: Rhythm(0.85, 0.50, 0.25, 0.3, 0.45, 5, 3, 2, pop_pairs=False),
    2: Rhythm(0.92, 0.70, 0.50, 0.3, 0.50, 3, 4, 4),
    3: Rhythm(0.97, 0.88, 0.72, 0.3, 0.55, 2, 5, 5),
}

# Used only if 500 draws in a row fail the rules, which should never happen.
FALLBACK_BARS = {
    1: "T--xP-xTT---P-x-",
    2: "Tx-xP-xTTx-xP-x-",
    3: "Tx-xPxTxTx-xPxTx",
}

# level -> (thumb tones, pop tones, chance of a tone other than the first one).
# The first tone is the "home" tone: the root for thumb, the octave for pop.
LEVELS = {
    1: (("root",), ("octave",), 0.0),
    2: (("root", "fifth"), ("octave", "seventh", "high_fifth"), 0.35),
    3: (
        ("root", "fifth", "seventh"),
        ("octave", "seventh", "high_fifth", "high_seventh"),
        0.55,
    ),
}
assert set(LEVELS) == set(RHYTHMS) == set(FALLBACK_BARS)


def generate(key: str, bars: int, level: int, seed: int) -> Pattern:
    if key not in ROOT_FRET:
        raise ValueError(f"Unknown key '{key}'. Choose one of: {', '.join(ROOT_FRET)}")
    if not 1 <= bars <= MAX_BARS:
        raise ValueError(f"bars must be between 1 and {MAX_BARS}, got {bars}")
    if level not in RHYTHMS:
        raise ValueError(f"level must be one of {sorted(RHYTHMS)}, got {level}")

    rng = random.Random(seed)  # same seed, same pattern
    phrase = make_phrase(rng, level)
    thumb_tones, pop_tones, chance = LEVELS[level]
    root = ROOT_FRET[key]

    hits: list[Hit] = []
    for bar in range(bars):
        template = phrase[bar % 2]  # bar 1, 2, 1, 2 ...
        if bar >= 2:  # the phrase comes round again: change it a little
            template = vary(template, rng, 0.2 * level)
        # the second bar of a phrase ends on a different tone, leading back to the root
        leads_back = bar % 2 == 1
        hits.extend(
            bar_hits(
                template, bar, root, rng, thumb_tones, pop_tones, chance, leads_back
            )
        )
    return Pattern(bars=bars, hits=tuple(hits))


def roll_bar(rng: random.Random, rhythm: Rhythm) -> str:
    """Draw a bar step by step. Step 0 is always a thumb note."""
    chars = ["T"]
    for position in range(1, STEPS_PER_BAR):
        if position % 4 == 0:
            chance = rhythm.beat
        elif position % 2 == 0:
            chance = rhythm.eighth
        else:
            chance = rhythm.sixteenth
        # both numbers are always drawn, so the random numbers stay in step
        has_note, kind = rng.random(), rng.random()
        if has_note >= chance:
            chars.append("-")
            continue
        pop = 0.6 if position % 8 == 4 else rhythm.pop  # backbeat: steps 4 and 12
        ghost = 0.0 if position % 4 == 0 else rhythm.ghost  # never a ghost on a beat
        if kind < pop:
            note = "P"
        elif kind < pop + ghost and chars[-1] != "x":
            note = "x"
        else:
            note = "T"
        if note == "P" and chars[-1] == "P" and not rhythm.pop_pairs:
            note = "T"  # level 1 has only one pop tone, so two pops would be the same
        chars.append(note)
    return "".join(chars)


def is_valid(bar: str, level: int) -> bool:
    rhythm = RHYTHMS[level]
    sixteenths = sum(1 for step in range(1, STEPS_PER_BAR, 2) if bar[step] != "-")
    return (
        len(bar) == STEPS_PER_BAR
        and bar[0] == "T"
        and "xx" not in bar  # never two ghost notes in a row
        and (rhythm.pop_pairs or "PP" not in bar)
        and bar.count("-") >= rhythm.min_rests  # room to breathe
        and bar.count("x") >= rhythm.min_ghosts
        and sixteenths >= rhythm.min_sixteenths
    )


def make_bar(rng: random.Random, level: int) -> str:
    for _ in range(500):
        bar = roll_bar(rng, RHYTHMS[level])
        if is_valid(bar, level):
            return bar
    return FALLBACK_BARS[level]


def make_phrase(rng: random.Random, level: int) -> tuple[str, str]:
    """Two bars: the answer keeps the first half of the question, then goes its own way."""
    question = make_bar(rng, level)
    for _ in range(500):
        answer = question[:8] + make_bar(rng, level)[8:]
        if answer != question and is_valid(answer, level):
            return question, answer
    return question, vary(question, rng, 0.6)


def vary(template: str, rng: random.Random, amount: float) -> str:
    """Change a few steps, never two ghost notes next to each other.

    Step 0 is never touched, so the bar still starts on the root.
    """
    chars = list(template)
    for position in range(1, len(chars)):
        roll = rng.random()
        char = chars[position]
        if char == "-" and roll < amount / 2:
            next_char = chars[position + 1] if position + 1 < len(chars) else "-"
            if chars[position - 1] != "x" and next_char != "x":
                chars[position] = "x"
        elif char in "xTP" and roll < amount / 4:  # a ghost note or a note drops out
            chars[position] = "-"
    return "".join(chars)


def playable(
    options: tuple[str, ...], tones: dict[str, tuple[int, int]], root: int
) -> tuple[str, ...]:
    """Leave out tones that would land above the 12th fret in this key."""
    return tuple(name for name in options if root + tones[name][1] <= MAX_FRET)


def pick_tone(
    options: tuple[str, ...], chance: float, rng: random.Random, force: bool = False
) -> str:
    """The home tone most of the time, otherwise one of the other tones."""
    other = rng.random() < chance  # always drawn, so the random numbers stay in step
    if (other or force) and len(options) > 1:
        return rng.choice(options[1:])
    return options[0]


def bar_hits(
    template: str,
    bar: int,
    root: int,
    rng: random.Random,
    thumb_tones: tuple[str, ...],
    pop_tones: tuple[str, ...],
    chance: float,
    leads_back: bool = False,
) -> list[Hit]:
    thumb_tones = playable(thumb_tones, THUMB_TONES, root)
    pop_tones = playable(pop_tones, POP_TONES, root)
    played = [i for i, char in enumerate(template) if char in "TP"]
    last = played[-1]
    hits = []
    string, fret = 0, root  # where the last played note was
    last_pop = None  # the tone of the last pop, to avoid playing it twice in a row
    for position, char in enumerate(template):
        step = bar * STEPS_PER_BAR + position
        force = leads_back and position == last and position != 0
        if char == "T":
            # the first note of every bar is the root
            tone = (
                "root" if position == 0 else pick_tone(thumb_tones, chance, rng, force)
            )
            string, offset = THUMB_TONES[tone]
            fret = root + offset
            hits.append(Hit(step, Stroke.THUMB, string, fret))
        elif char == "P":
            options = pop_tones
            if position > 0 and template[position - 1] == "P":
                # two pops in a row must be different tones
                options = tuple(name for name in pop_tones if name != last_pop)
            tone = pick_tone(options, chance, rng, force)
            last_pop = tone
            string, offset = POP_TONES[tone]
            fret = root + offset
            hits.append(Hit(step, Stroke.POP, string, fret))
        elif char == "x":
            # a ghost note is muted, so it is played on the string of the last note
            hits.append(Hit(step, Stroke.GHOST, string, fret))
    return hits
