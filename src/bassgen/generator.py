import random
from dataclasses import dataclass

from bassgen.model import MAX_FRET, STEPS_PER_BAR, THUMB_STRINGS, Hit, Pattern, Stroke

MAX_BARS = 8
ROOT_FRET = {"E": 0, "F": 1, "F#": 2, "G": 3, "G#": 4, "A": 5, "A#": 6, "B": 7}

# Every note is described relative to the root, so they all lie within one hand
# position: (string, frets above the root fret). 0 = E, 1 = A, 2 = D, 3 = G.
# The thumb plays only on the E and A strings, and the pops only on D and G.
# The third is the minor third, to go with the minor seventh.
THUMB_TONES = {
    "root": (0, 0),
    "third": (0, 3),
    "fifth": (1, 2),
    "seventh": (1, 5),
}
# "octave" is the root one octave up, and "high_..." is that note one octave up.
OCTAVE_OF = {
    "root": "octave",
    "third": "high_third",
    "fifth": "high_fifth",
    "seventh": "high_seventh",
}

# two pops in a row are often these two tones, in either order
PAIR_OF = {"octave": "seventh", "seventh": "octave"}
POP_TONES = {
    "octave": (2, 2),
    "seventh": (2, 0),
    "high_third": (3, 0),
    "high_fifth": (3, 4),
    "high_seventh": (3, 7),  # not in keys above A: it would be above the 12th fret
}

# The same shapes one string higher: the root is played on the A string.
# The thumb only plays the root here, because the recordings do not go higher.
# The pops play the rest. "high_third" and "high_fifth" are the third and the fifth
# themselves, on the D string (the third is two frets below the root fret).
# The octaves of the fifth and the seventh would be a long stretch from here.
A_THUMB_TONES = {
    "root": (1, 0),
}
A_POP_TONES = {
    "octave": (3, 2),
    "seventh": (3, 0),
    "high_third": (2, -2),
    "high_fifth": (2, 2),
}
# level -> chance that a bar is played with the root on the A string
A_STRING_CHANCE = {1: 0.25, 2: 0.35, 3: 0.45}

# T = thumb, P = pop, x = ghost note, - = rest.
# A bar is 16 steps. Every step is drawn by chance, also the first one, so the
# bar does not always start on the root and all 16th notes get used.


@dataclass(frozen=True)
class Rhythm:
    downbeat: float  # chance of a note on step 0, the 1 of the bar
    beat: float  # chance of a note on steps 4, 8, 12
    eighth: float  # chance on the other even steps: 2, 6, 10, 14
    sixteenth: float  # chance on the odd steps: 1, 3, 5, ...
    pop: float  # chance that a note is a pop (on steps 4 and 12 it is 0.6)
    ghost: float  # chance that a note off the beat is a ghost note
    min_rests: int
    min_ghosts: int
    min_sixteenths: int  # at least this many notes on odd steps
    pop_pairs: bool = True  # may two pops follow each other (on different tones)?
    thumb_double: float = 0.0  # chance of a thumb note repeated on the next 16th
    octave_follow: float = 0.0  # chance that a pop is the octave of the thumb before it
    pop_run: float = 0.0  # chance of a pop right after a pop, if a note is drawn there


RHYTHMS = {
    1: Rhythm(0.65, 0.75, 0.55, 0.30, 0.35, 0.45, 5, 3, 2, False, 0.40, 0.7),
    2: Rhythm(0.60, 0.80, 0.70, 0.50, 0.38, 0.50, 3, 4, 4, True, 0.50, 0.7, 0.5),
    3: Rhythm(0.60, 0.85, 0.88, 0.72, 0.40, 0.55, 2, 5, 5, True, 0.60, 0.75, 0.55),
}

# Used only if 500 draws in a row fail the rules, which should never happen.
FALLBACK_BARS = {
    1: "T--xP-xTT---P-x-",
    2: "Tx-xP-xTTx-xP-x-",
    3: "Tx-xPxTxTx-xPxTx",
}

# level -> (thumb tones, pop tones, thumb chance, pop chance).
# The chances are for a tone other than the first one, which is the "home" tone:
# the root for the thumb and the octave of the root for the pop.
# Level 2 has the octaves of the root, third and fifth, level 3 also of the seventh.
LEVELS = {
    1: (("root",), ("octave",), 0.0, 0.0),
    2: (
        ("root", "fifth", "third"),
        ("octave", "seventh", "high_third", "high_fifth"),
        0.35,
        0.6,
    ),
    3: (
        ("root", "fifth", "third", "seventh"),
        ("octave", "seventh", "high_third", "high_fifth", "high_seventh"),
        0.55,
        0.8,
    ),
}
assert set(LEVELS) == set(RHYTHMS) == set(FALLBACK_BARS) == set(A_STRING_CHANCE)


def a_string_root_fret(root: int) -> int:
    """The fret on the A string with the same note name as the root.

    Keys from A and up have it at the same pitch as the E string root.
    For E to G# it is one octave higher.
    """
    return root - 5 if root >= 5 else root + 7


def generate(
    key: str,
    bars: int,
    level: int,
    seed: int,
    a_string_chance: float | None = None,
) -> Pattern:
    if key not in ROOT_FRET:
        raise ValueError(f"Unknown key '{key}'. Choose one of: {', '.join(ROOT_FRET)}")
    if not 1 <= bars <= MAX_BARS:
        raise ValueError(f"bars must be between 1 and {MAX_BARS}, got {bars}")
    if level not in RHYTHMS:
        raise ValueError(f"level must be one of {sorted(RHYTHMS)}, got {level}")

    rng = random.Random(seed)  # same seed, same pattern
    phrase = make_phrase(rng, level)
    thumb_tones, pop_tones, thumb_chance, pop_chance = LEVELS[level]
    root = ROOT_FRET[key]
    if a_string_chance is None:
        a_string_chance = A_STRING_CHANCE[level]
    # the A string shape needs room for the octave two frets above its root
    a_string_fits = a_string_root_fret(root) + 2 <= MAX_FRET

    hits: list[Hit] = []
    for bar in range(bars):
        on_a_string = rng.random() < a_string_chance and a_string_fits
        template = phrase[bar % 2]  # bar 1, 2, 1, 2 ...
        if bar >= 2:  # the phrase comes round again: change it a little
            template = vary(template, rng, 0.2 * level)
        # the second bar of a phrase ends on a different tone, leading back to the root
        leads_back = bar % 2 == 1
        hits.extend(
            bar_hits(
                template,
                bar,
                root,
                rng,
                thumb_tones,
                pop_tones,
                thumb_chance,
                pop_chance,
                RHYTHMS[level].octave_follow,
                leads_back,
                on_a_string,
            )
        )
    return Pattern(bars=bars, hits=tuple(hits))


def roll_bar(rng: random.Random, rhythm: Rhythm) -> str:
    """Draw a bar step by step."""
    chars: list[str] = []
    for position in range(STEPS_PER_BAR):
        if position == 0:
            chance = rhythm.downbeat
        elif position % 4 == 0:
            chance = rhythm.beat
        elif position % 2 == 0:
            chance = rhythm.eighth
        else:
            chance = rhythm.sixteenth
        # both numbers are always drawn, so the random numbers stay in step
        has_note, kind = rng.random(), rng.random()
        previous = chars[-1] if chars else "-"
        if has_note >= chance:
            # no note here by chance, but a thumb note may be struck twice in a row
            double = previous == "T" and kind < rhythm.thumb_double
            chars.append("T" if double else "-")
            continue
        sounding_before = any(char in "TP" for char in chars)
        pop = 0.6 if position % 8 == 4 else rhythm.pop  # backbeat: steps 4 and 12
        if previous == "P":
            pop = max(pop, rhythm.pop_run)  # pops often come in runs
        # never a ghost on a beat, and a ghost needs a note before it in the bar
        ghost = 0.0 if position % 4 == 0 or not sounding_before else rhythm.ghost
        if kind < pop:
            note = "P"
        elif kind < pop + ghost and previous != "x":
            note = "x"
        else:
            note = "T"
        if note == "P" and previous == "P" and not rhythm.pop_pairs:
            note = "T"  # level 1 has only one pop tone, so two pops would be the same
        chars.append(note)
    return "".join(chars)


def is_valid(bar: str, level: int) -> bool:
    rhythm = RHYTHMS[level]
    sixteenths = sum(1 for step in range(1, STEPS_PER_BAR, 2) if bar[step] != "-")
    return (
        len(bar) == STEPS_PER_BAR
        and bar.lstrip("-")[:1] in ("T", "P")  # the first sound is not a ghost note
        and "xx" not in bar  # never two ghost notes in a row
        and (rhythm.pop_pairs or "PP" not in bar)
        # a pop at the end and one at the start would be two pops in a row
        and not (bar[0] == "P" and bar[-1] == "P")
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

    Step 0 is never touched, so a bar keeps the same start when it comes round again.
    """
    chars = list(template)
    for position in range(1, len(chars)):
        roll = rng.random()
        char = chars[position]
        if char == "-" and roll < amount / 2:
            next_char = chars[position + 1] if position + 1 < len(chars) else "-"
            note_before = any(char in "TP" for char in chars[:position])
            if note_before and chars[position - 1] != "x" and next_char != "x":
                chars[position] = "x"
        elif char in "xTP" and roll < amount / 4:  # a ghost note or a note drops out
            chars[position] = "-"
    for position, char in enumerate(chars):  # a ghost note needs a note before it
        if char in "TP":
            break
        chars[position] = "-"
    return "".join(chars)


def playable(
    options: tuple[str, ...], tones: dict[str, tuple[int, int]], root: int
) -> tuple[str, ...]:
    """Leave out tones that do not exist in this position or are off the fretboard."""
    return tuple(
        name
        for name in options
        if name in tones and 0 <= root + tones[name][1] <= MAX_FRET
    )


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
    thumb_chance: float,
    pop_chance: float,
    octave_follow: float = 0.0,
    leads_back: bool = False,
    on_a_string: bool = False,
) -> list[Hit]:
    if on_a_string:
        thumb_table, pop_table = A_THUMB_TONES, A_POP_TONES
        base = a_string_root_fret(root)
    else:
        thumb_table, pop_table = THUMB_TONES, POP_TONES
        base = root
    thumb_tones = playable(thumb_tones, thumb_table, base)
    pop_tones = playable(pop_tones, pop_table, base)
    played = [i for i, char in enumerate(template) if char in "TP"]
    last = played[-1]
    hits = []
    home_string = 1 if on_a_string else 0  # the string of the root, played by the thumb
    string, fret = home_string, base  # where the last played note was
    last_pop = None  # the tone of the last pop, to avoid playing it twice in a row
    last_thumb = "root"  # the tone of the last thumb note, for double strokes
    last_sound = None  # (position, stroke, tone) of the last thumb or pop note
    for position, char in enumerate(template):
        step = bar * STEPS_PER_BAR + position
        force = leads_back and position == last and position != 0
        if char == "T":
            if position > 0 and template[position - 1] == "T" and not force:
                tone = last_thumb  # a double stroke: the same tone again
            else:
                tone = pick_tone(thumb_tones, thumb_chance, rng, force)
            last_thumb = tone
            last_sound = (position, Stroke.THUMB, tone)
            string, offset = thumb_table[tone]
            fret = base + offset
            hits.append(Hit(step, Stroke.THUMB, string, fret))
        elif char == "P":
            options = pop_tones
            if position > 0 and template[position - 1] == "P":
                # two pops in a row must be different tones
                options = tuple(name for name in pop_tones if name != last_pop)
            follow = rng.random()  # always drawn, so the random numbers stay in step
            swap = rng.random()  # same here
            tone = pick_tone(options, pop_chance, rng, force)
            if position > 0 and template[position - 1] == "P" and not force:
                # two pops in a row: often the seventh and the octave of the root
                other = PAIR_OF.get(last_pop)
                if swap < 0.6 and other in options:
                    tone = other
            if last_sound and last_sound[1] is Stroke.THUMB and not force:
                # a pop close after a thumb note is often the same tone, an octave up
                octave = OCTAVE_OF[last_sound[2]]
                close = position - last_sound[0] <= 2
                if close and follow < octave_follow and octave in options:
                    tone = octave
            last_pop = tone
            last_sound = (position, Stroke.POP, tone)
            string, offset = pop_table[tone]
            fret = base + offset
            hits.append(Hit(step, Stroke.POP, string, fret))
        elif char == "x":
            # a ghost note is muted, so it is played on the string of the last note,
            # but right before or after a pop it is a thumb ghost note on the root
            before = position > 0 and template[position - 1] == "P"
            after = position + 1 < len(template) and template[position + 1] == "P"
            if (before or after) and string not in THUMB_STRINGS:
                hits.append(Hit(step, Stroke.GHOST, home_string, base))
            else:
                hits.append(Hit(step, Stroke.GHOST, string, fret))
    return hits
