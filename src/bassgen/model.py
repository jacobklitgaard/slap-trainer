from dataclasses import dataclass
from enum import Enum

STEPS_PER_BAR = 16  # ét trin er en 16-dels node
OPEN_STRING_MIDI = (28, 33, 38, 43)  # E1, A1, D2, G2 (standardstemning EADG)
MAX_FRET = 12
THUMB_STRINGS = (0, 1)  # E and A: the thumb plays here, the pops play on D and G


class Stroke(Enum):
    THUMB = "T"
    POP = "P"
    GHOST = "x"


@dataclass(frozen=True)
class Hit:
    """Ét anslag: hvornår, hvordan og hvor på bassen."""

    step: int  # position i mønstret, 0 = første 16-dels trin
    stroke: Stroke
    string: int  # 0 = E, 1 = A, 2 = D, 3 = G
    fret: int

    def __post_init__(self) -> None:
        if self.step < 0:
            raise ValueError(f"step must be >= 0, got {self.step}")
        if not 0 <= self.string < len(OPEN_STRING_MIDI):
            raise ValueError(f"string must be 0-3, got {self.string}")
        if not 0 <= self.fret <= MAX_FRET:
            raise ValueError(f"fret must be 0-{MAX_FRET}, got {self.fret}")


@dataclass(frozen=True)
class Pattern:
    """Et mønster over et antal takter."""

    bars: int
    hits: tuple[Hit, ...]

    def __post_init__(self) -> None:
        if self.bars < 1:
            raise ValueError(f"bars must be >= 1, got {self.bars}")
        for hit in self.hits:
            if hit.step >= self.total_steps:
                raise ValueError(f"hit at step {hit.step} is outside the pattern")

    @property
    def total_steps(self) -> int:
        return self.bars * STEPS_PER_BAR


def midi_note(string: int, fret: int) -> int:
    """MIDI-nummer for en tone. Én halvtone er 1, så en oktav er 12."""
    return OPEN_STRING_MIDI[string] + fret
