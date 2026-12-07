import random

import pytest

from bassgen.generator import (
    MAX_BARS,
    RHYTHMS,
    ROOT_FRET,
    generate,
    is_valid,
    make_phrase,
    vary,
)
from bassgen.model import Stroke, midi_note

# semitones above the root that each stroke may play
THUMB_INTERVALS = {0, 7, 10}  # root, fifth, seventh
POP_INTERVALS = {12, 10, 19, 22}  # octave, seventh, fifth and seventh one octave up


@pytest.mark.parametrize("level", RHYTHMS)
def test_every_drawn_phrase_follows_the_rules(level: int):
    for seed in range(300):
        question, answer = make_phrase(random.Random(seed), level)
        assert is_valid(question, level)
        assert is_valid(answer, level)
        assert question != answer


@pytest.mark.parametrize("level", RHYTHMS)
def test_every_16th_step_gets_used(level: int):
    used = set()
    for seed in range(40):
        for hit in generate("E", MAX_BARS, level, seed).hits:
            used.add(hit.step % 16)
    assert used == set(range(16))


@pytest.mark.parametrize("level", RHYTHMS)
def test_the_notes_are_not_always_on_beat_one_and_three(level: int):
    steps = {
        hit.step % 16
        for seed in range(40)
        for hit in generate("E", MAX_BARS, level, seed).hits
        if hit.stroke is not Stroke.GHOST
    }
    assert len(steps - {0, 8}) >= 8


def test_the_levels_get_busier():
    def notes(level: int) -> int:
        return sum(len(generate("E", MAX_BARS, level, seed).hits) for seed in range(40))

    assert notes(1) < notes(2) < notes(3)


def test_same_seed_gives_the_same_pattern():
    assert generate("E", 4, 2, seed=7) == generate("E", 4, 2, seed=7)


def test_different_seeds_give_different_patterns():
    patterns = {generate("E", 4, 3, seed=seed) for seed in range(20)}
    assert len(patterns) > 1


@pytest.mark.parametrize("key", ROOT_FRET)
@pytest.mark.parametrize("level", RHYTHMS)
def test_every_bar_starts_with_the_root_on_the_thumb(key: str, level: int):
    pattern = generate(key, MAX_BARS, level, seed=3)
    root = 28 + ROOT_FRET[key]
    for bar in range(MAX_BARS):
        first = next(hit for hit in pattern.hits if hit.step == bar * 16)
        assert first.stroke is Stroke.THUMB
        assert midi_note(first.string, first.fret) == root


@pytest.mark.parametrize("key", ROOT_FRET)
@pytest.mark.parametrize("level", RHYTHMS)
def test_notes_are_root_fifth_seventh_or_octave_in_one_position(key: str, level: int):
    root_fret = ROOT_FRET[key]
    root = 28 + root_fret
    for seed in range(30):
        for hit in generate(key, MAX_BARS, level, seed).hits:
            assert root_fret <= hit.fret <= root_fret + 7  # within reach of the hand
            if hit.stroke is Stroke.GHOST:
                continue
            interval = midi_note(hit.string, hit.fret) - root
            allowed = THUMB_INTERVALS if hit.stroke is Stroke.THUMB else POP_INTERVALS
            assert interval in allowed


def test_level_one_is_only_root_and_octave():
    for seed in range(30):
        for hit in generate("E", MAX_BARS, 1, seed).hits:
            if hit.stroke is Stroke.THUMB:
                assert midi_note(hit.string, hit.fret) == 28
            elif hit.stroke is Stroke.POP:
                assert midi_note(hit.string, hit.fret) == 40


@pytest.mark.parametrize("level", RHYTHMS)
def test_ghost_notes_are_never_next_to_each_other(level: int):
    for seed in range(100):
        steps = {
            hit.step
            for hit in generate("A", MAX_BARS, level, seed).hits
            if hit.stroke is Stroke.GHOST
        }
        assert not any(step + 1 in steps for step in steps)


@pytest.mark.parametrize("level", RHYTHMS)
def test_ghost_notes_are_on_the_string_of_the_previous_note(level: int):
    for seed in range(30):
        previous = None
        for hit in generate("A", MAX_BARS, level, seed).hits:
            if hit.stroke is Stroke.GHOST:
                assert previous is not None
                assert (hit.string, hit.fret) == (previous.string, previous.fret)
            else:
                previous = hit


@pytest.mark.parametrize("level", [2, 3])
def test_the_second_bar_of_a_phrase_leads_back_with_another_tone(level: int):
    for seed in range(30):
        pattern = generate("E", MAX_BARS, level, seed)
        for bar in (1, 3, 5, 7):
            sounding = [
                hit
                for hit in pattern.hits
                if bar * 16 <= hit.step < (bar + 1) * 16
                and hit.stroke is not Stroke.GHOST
            ]
            last = sounding[-1]
            home = 28 if last.stroke is Stroke.THUMB else 40
            assert midi_note(last.string, last.fret) != home


def test_level_three_uses_all_the_tones():
    intervals = set()
    for seed in range(60):
        for hit in generate("E", MAX_BARS, 3, seed).hits:
            if hit.stroke is not Stroke.GHOST:
                intervals.add(midi_note(hit.string, hit.fret) - 28)
    assert intervals == THUMB_INTERVALS | POP_INTERVALS


def test_vary_keeps_length_step_zero_and_never_puts_ghosts_together():
    for template in ("T-x-P-x-T---P---", "T--xP-x-T-xTP-x-"):
        for seed in range(200):
            varied = vary(template, random.Random(seed), amount=0.9)
            assert len(varied) == 16
            assert varied[0] == "T"
            assert "xx" not in varied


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


def test_the_high_seventh_is_left_out_where_it_would_be_above_the_12th_fret():
    for seed in range(60):
        for hit in generate("B", MAX_BARS, 3, seed).hits:
            assert hit.fret <= 12
            if hit.stroke is Stroke.POP:
                assert midi_note(hit.string, hit.fret) - 35 != 22
