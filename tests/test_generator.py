import random

import pytest

from bassgen.generator import (
    LEVELS,
    MAX_BARS,
    ROOT_FRET,
    TEMPLATES,
    generate,
    vary,
)
from bassgen.model import Stroke, midi_note

ALL_TEMPLATES = [(level, t) for level, ts in TEMPLATES.items() for t in ts]


@pytest.mark.parametrize(("level", "template"), ALL_TEMPLATES)
def test_templates_are_valid(level: int, template: str):
    assert len(template) == 16
    assert set(template) <= set("TPx-")
    assert template[0] == "T"
    assert template.count("-") >= 4  # room to breathe


def test_every_level_has_a_scale():
    assert set(LEVELS) == set(TEMPLATES)


def test_same_seed_gives_the_same_pattern():
    assert generate("E", 4, 2, seed=7) == generate("E", 4, 2, seed=7)


def test_different_seeds_give_different_patterns():
    patterns = {generate("E", 4, 3, seed=seed) for seed in range(20)}
    assert len(patterns) > 1


@pytest.mark.parametrize("key", ROOT_FRET)
@pytest.mark.parametrize("level", TEMPLATES)
def test_every_bar_starts_with_the_root_on_the_thumb(key: str, level: int):
    pattern = generate(key, MAX_BARS, level, seed=3)
    root = 28 + ROOT_FRET[key]
    for bar in range(MAX_BARS):
        first = next(hit for hit in pattern.hits if hit.step == bar * 16)
        assert first.stroke is Stroke.THUMB
        assert midi_note(first.string, first.fret) == root


@pytest.mark.parametrize("key", ROOT_FRET)
@pytest.mark.parametrize("level", TEMPLATES)
def test_notes_belong_to_the_scale_and_the_right_strings(key: str, level: int):
    scale = LEVELS[level][0]
    root = 28 + ROOT_FRET[key]
    for seed in range(30):
        for hit in generate(key, MAX_BARS, level, seed).hits:
            if hit.stroke is Stroke.GHOST:
                continue
            assert (midi_note(hit.string, hit.fret) - root) % 12 in scale
            allowed = (0, 1) if hit.stroke is Stroke.THUMB else (2, 3)
            assert hit.string in allowed


@pytest.mark.parametrize("level", TEMPLATES)
def test_ghost_notes_are_on_the_string_of_the_previous_note(level: int):
    for seed in range(30):
        previous = None
        for hit in generate("A", MAX_BARS, level, seed).hits:
            if hit.stroke is Stroke.GHOST:
                assert previous is not None
                assert (hit.string, hit.fret) == (previous.string, previous.fret)
            else:
                previous = hit


def test_higher_levels_use_more_than_the_root_and_octave():
    pitches = set()
    for seed in range(30):
        for hit in generate("E", MAX_BARS, 3, seed).hits:
            if hit.stroke is not Stroke.GHOST:
                pitches.add(midi_note(hit.string, hit.fret) % 12)
    assert len(pitches) >= 5


def test_vary_keeps_length_and_step_zero():
    template = "T--xP---T-x-P---"
    for seed in range(50):
        varied = vary(template, random.Random(seed), amount=0.6)
        assert len(varied) == 16
        assert varied[0] == "T"


def test_rejects_unknown_key():
    with pytest.raises(ValueError):
        generate("H", 4, 2, seed=1)


@pytest.mark.parametrize("bars", [0, MAX_BARS + 1])
def test_rejects_bad_bar_count(bars: int):
    with pytest.raises(ValueError):
        generate("E", bars, 2, seed=1)


def test_rejects_unknown_level():
    with pytest.raises(ValueError):
        generate("E", 4, 4, seed=1)
