import random

from bassgen.model import MAX_FRET, STEPS_PER_BAR, Hit, Pattern, Stroke

MAX_BARS = 8

# Grundtonens bånd på E-strengen. Oktaven ligger to bånd højere på D-strengen.
ROOT_FRET = {"E": 0, "F": 1, "F#": 2, "G": 3, "G#": 4, "A": 5, "A#": 6, "B": 7}

# T = tommel på grundtonen, P = pop på oktaven, x = spøgelsesnode,
# a = tommel på lille terts (tilnærmelse), - = pause
TEMPLATES = {
    1: ["T---P---T---P---", "T-x-P-x-T-x-P-x-"],
    2: ["T--TP-x-T--TP-x-", "T-xTP-x-T-xP-xa-", "T--xP-xTT--xP-x-"],
    3: ["TxxTPxxTTxxTPxPx", "T-xTPxxTT-xPxPxa"],
}


def generate(key: str, bars: int, level: int, seed: int) -> Pattern:
    """Lav et slap-mønster. Samme input giver altid samme mønster."""
    if key not in ROOT_FRET:
        raise ValueError(f"Unknown key '{key}'. Choose one of: {', '.join(ROOT_FRET)}")
    if not 1 <= bars <= MAX_BARS:
        raise ValueError(f"bars must be between 1 and {MAX_BARS}, got {bars}")
    if level not in TEMPLATES:
        raise ValueError(f"level must be one of {sorted(TEMPLATES)}, got {level}")

    rng = random.Random(seed)
    skeleton = rng.choice(TEMPLATES[level])
    root = ROOT_FRET[key]

    hits: list[Hit] = []
    for bar in range(bars):
        # Lige takter spiller skelettet rent, ulige takter får lidt variation
        template = (
            skeleton if bar % 2 == 0 else vary(skeleton, rng, amount=0.15 * level)
        )
        hits.extend(bar_hits(template, bar, root))
    return Pattern(bars=bars, hits=tuple(hits))


def vary(template: str, rng: random.Random, amount: float) -> str:
    """Tilføj eller fjern spøgelsesnoder. Trin 0 og alle T/P/a-noder røres ikke."""
    chars = list(template)
    for i, char in enumerate(chars):
        if i == 0:
            continue
        if char == "-" and rng.random() < amount / 2:
            chars[i] = "x"
        elif char == "x" and rng.random() < amount:
            chars[i] = "-"
    return "".join(chars)


def bar_hits(template: str, bar: int, root: int) -> list[Hit]:
    """Oversæt en skabelon til anslag på bassen."""
    hits = []
    for i, char in enumerate(template):
        step = bar * STEPS_PER_BAR + i
        if char == "T":
            hits.append(Hit(step, Stroke.THUMB, string=0, fret=root))
        elif char == "P":
            hits.append(Hit(step, Stroke.POP, string=2, fret=root + 2))
        elif char == "x":
            hits.append(Hit(step, Stroke.GHOST, string=1, fret=0))
        elif char == "a":
            hits.append(Hit(step, Stroke.THUMB, string=0, fret=root + 3))
    return hits


assert MAX_FRET >= max(ROOT_FRET.values()) + 3  # højeste bånd må ikke overskrides
