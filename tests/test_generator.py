import pytest

from bassgen.generator import ROOT_FRET, TEMPLATES, generate
from bassgen.model import STEPS_PER_BAR, Stroke, midi_note


def test_all_templates_are_one_bar_long():
    for level, templates in TEMPLATES.items():
        for template in templates:
            assert len(template) == STEPS_PER_BAR, (level, template)


def test_same_seed_gives_same_pattern():
    assert generate("E", 4, 2, seed=42) == generate("E", 4, 2, seed=42)


def test_different_seeds_give_different_patterns():
    patterns = {generate("E", 4, 3, seed=s) for s in range(20)}
    assert len(patterns) > 1


@pytest.mark.parametrize("key", ROOT_FRET)
def test_every_bar_starts_with_root_thumb(key):
    pattern = generate(key, 8, 3, seed=7)
    for bar in range(pattern.bars):
        first = next(h for h in pattern.hits if h.step == bar * STEPS_PER_BAR)
        assert first.stroke is Stroke.THUMB
        assert first.fret == ROOT_FRET[key]


def test_pop_is_an_octave_above_root():
    pattern = generate("E", 2, 2, seed=1)
    pops = [h for h in pattern.hits if h.stroke is Stroke.POP]
    assert pops
    for hit in pops:
        assert midi_note(hit.string, hit.fret) == midi_note(0, 0) + 12


def test_rejects_unknown_key():
    with pytest.raises(ValueError):
        generate("H", 4, 1, seed=0)


@pytest.mark.parametrize("bars", [0, 9])
def test_rejects_bad_bar_count(bars):
    with pytest.raises(ValueError):
        generate("E", bars, 1, seed=0)


def test_rejects_unknown_level():
    with pytest.raises(ValueError):
        generate("E", 4, 4, seed=0)
