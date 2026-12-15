import random

import pytest

from bassgen.audio import MAX_SHIFT, POP_FIRST_MIDI, THUMB_FIRST_MIDI
from bassgen.generator import (
    MAX_BARS,
    RHYTHMS,
    ROOT_FRET,
    a_string_root_fret,
    generate,
    is_valid,
    make_phrase,
    vary,
)
from bassgen.model import Stroke, midi_note

# semitones above the root that each stroke may play
THUMB_INTERVALS = {0, 3, 7, 10}  # root, third, fifth, seventh
POP_INTERVALS = {12, 10, 15, 19, 22}  # octave, seventh, then third, fifth, seventh up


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


@pytest.mark.parametrize("level", RHYTHMS)
def test_the_first_beat_of_a_bar_is_not_always_the_root(level: int):
    first_beats = set()
    for seed in range(60):
        pattern = generate("E", MAX_BARS, level, seed, a_string_chance=0)
        at_zero = {hit.step: hit for hit in pattern.hits if hit.step % 16 == 0}
        for bar in range(MAX_BARS):
            hit = at_zero.get(bar * 16)
            if hit is None:
                first_beats.add("rest")
            else:
                first_beats.add((hit.stroke, midi_note(hit.string, hit.fret)))
    assert "rest" in first_beats
    assert (Stroke.THUMB, 28) in first_beats  # the root is still the most common
    assert len(first_beats) >= 3


@pytest.mark.parametrize("level", RHYTHMS)
def test_the_root_is_only_a_part_of_the_notes_on_beat_one(level: int):
    roots = others = 0
    for seed in range(60):
        pattern = generate("E", MAX_BARS, level, seed, a_string_chance=0)
        for hit in pattern.hits:
            if hit.step % 16 == 0:
                if (hit.stroke, midi_note(hit.string, hit.fret)) == (Stroke.THUMB, 28):
                    roots += 1
                else:
                    others += 1
    assert others > 0
    assert roots < 0.8 * (roots + others)


@pytest.mark.parametrize("level", RHYTHMS)
def test_a_ghost_note_never_comes_before_the_first_note_of_a_bar(level: int):
    for seed in range(100):
        pattern = generate("E", MAX_BARS, level, seed)
        for bar in range(MAX_BARS):
            in_bar = [hit for hit in pattern.hits if hit.step // 16 == bar]
            assert in_bar[0].stroke is not Stroke.GHOST


@pytest.mark.parametrize("key", ROOT_FRET)
@pytest.mark.parametrize("level", RHYTHMS)
def test_notes_are_root_fifth_seventh_or_octave_in_one_position(key: str, level: int):
    root_fret = ROOT_FRET[key]
    root = 28 + root_fret
    for seed in range(30):
        for hit in generate(key, MAX_BARS, level, seed, a_string_chance=0).hits:
            assert root_fret <= hit.fret <= root_fret + 7  # within reach of the hand
            if hit.stroke is Stroke.GHOST:
                continue
            interval = midi_note(hit.string, hit.fret) - root
            allowed = THUMB_INTERVALS if hit.stroke is Stroke.THUMB else POP_INTERVALS
            assert interval in allowed


def test_level_one_is_only_root_and_octave():
    for seed in range(30):
        for hit in generate("E", MAX_BARS, 1, seed, a_string_chance=0).hits:
            if hit.stroke is Stroke.THUMB:
                assert midi_note(hit.string, hit.fret) == 28
            elif hit.stroke is Stroke.POP:
                assert midi_note(hit.string, hit.fret) == 40


def ghost_pairs(level: int, seeds: range = range(100)):
    """Pairs of ghost notes on two 16ths in a row inside one bar."""
    for seed in seeds:
        hits = generate("E", MAX_BARS, level, seed).hits
        ghosts = {hit.step: hit for hit in hits if hit.stroke is Stroke.GHOST}
        for step, hit in ghosts.items():
            after = ghosts.get(step + 1)
            if after is not None and step // 16 == (step + 1) // 16:
                yield hit, after


@pytest.mark.parametrize("level", RHYTHMS)
def test_two_ghost_notes_in_a_row_do_happen_and_are_thumb_ghost_notes(level: int):
    pairs = list(ghost_pairs(level))
    assert pairs
    for first, second in pairs:
        assert first.string in (0, 1)
        assert second.string in (0, 1)


@pytest.mark.parametrize("level", RHYTHMS)
def test_ghost_notes_are_on_the_string_of_the_previous_note(level: int):
    for seed in range(30):
        hits = generate("A", MAX_BARS, level, seed).hits
        pops = {hit.step for hit in hits if hit.stroke is Stroke.POP}
        ghosts = {hit.step for hit in hits if hit.stroke is Stroke.GHOST}
        previous = None
        for hit in hits:
            if hit.stroke is Stroke.GHOST:
                assert previous is not None
                near = {hit.step - 1, hit.step + 1} & (pops | ghosts)
                if previous.stroke is Stroke.THUMB or not near:
                    assert (hit.string, hit.fret) == (previous.string, previous.fret)
            else:
                previous = hit


@pytest.mark.parametrize("level", RHYTHMS)
def test_a_ghost_note_right_before_or_after_a_pop_is_a_thumb_ghost_note(level: int):
    checked = 0
    for seed in range(60):
        hits = generate("E", MAX_BARS, level, seed).hits
        pops = {hit.step for hit in hits if hit.stroke is Stroke.POP}
        for hit in hits:
            if hit.stroke is not Stroke.GHOST:
                continue
            for step in (hit.step - 1, hit.step + 1):
                if step in pops and step // 16 == hit.step // 16:
                    assert hit.string in (0, 1)
                    checked += 1
    assert checked > 50


@pytest.mark.parametrize("level", RHYTHMS)
def test_ghost_notes_are_played_on_all_four_strings(level: int):
    strings = {
        hit.string
        for seed in range(60)
        for hit in generate("E", MAX_BARS, level, seed).hits
        if hit.stroke is Stroke.GHOST
    }
    assert strings == {0, 1, 2, 3}


@pytest.mark.parametrize("chance", [0.0, 1.0])
@pytest.mark.parametrize("level", RHYTHMS)
def test_thumb_notes_are_on_the_e_and_a_strings_and_pops_on_d_and_g(
    level: int, chance: float
):
    for key in ROOT_FRET:
        for seed in range(10):
            for hit in generate(key, MAX_BARS, level, seed, chance).hits:
                if hit.stroke is Stroke.THUMB:
                    assert hit.string in (0, 1)
                elif hit.stroke is Stroke.POP:
                    assert hit.string in (2, 3)


@pytest.mark.parametrize("level", [2, 3])
def test_the_second_bar_of_a_phrase_leads_back_with_another_tone(level: int):
    for seed in range(30):
        pattern = generate("E", MAX_BARS, level, seed, a_string_chance=0)
        for bar in (1, 3, 5, 7):
            sounding = [
                hit
                for hit in pattern.hits
                if bar * 16 <= hit.step < (bar + 1) * 16
                and hit.stroke is not Stroke.GHOST
            ]
            if len(sounding) < 2:
                continue  # a bar with only one note has nothing to lead back from
            last = sounding[-1]
            home = 28 if last.stroke is Stroke.THUMB else 40
            assert midi_note(last.string, last.fret) != home


def test_level_three_uses_all_the_tones():
    intervals = set()
    for seed in range(60):
        for hit in generate("E", MAX_BARS, 3, seed, a_string_chance=0).hits:
            if hit.stroke is not Stroke.GHOST:
                intervals.add(midi_note(hit.string, hit.fret) - 28)
    assert intervals == THUMB_INTERVALS | POP_INTERVALS


def test_vary_keeps_the_length_and_step_zero():
    for template in ("T-x-P-x-T---P---", "T--xP-x-T-xTP-x-"):
        for seed in range(200):
            varied = vary(template, random.Random(seed), amount=0.9)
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


def test_the_high_seventh_is_left_out_where_it_would_be_above_the_12th_fret():
    for seed in range(60):
        for hit in generate("B", MAX_BARS, 3, seed).hits:
            assert hit.fret <= 12
            if hit.stroke is Stroke.POP:
                assert midi_note(hit.string, hit.fret) - 35 != 22


def pop_pairs(level: int, seeds: range = range(100)):
    """Every two pops on neighbouring 16ths, wrapping round the end of the loop."""
    for seed in seeds:
        pattern = generate("E", MAX_BARS, level, seed)
        pops = {hit.step: hit for hit in pattern.hits if hit.stroke is Stroke.POP}
        for step, hit in pops.items():
            after = pops.get((step + 1) % (MAX_BARS * 16))
            if after is not None:
                yield hit, after


@pytest.mark.parametrize("level", RHYTHMS)
def test_the_same_pop_tone_is_never_played_twice_in_a_row(level: int):
    for first, second in pop_pairs(level):
        assert midi_note(first.string, first.fret) != midi_note(
            second.string, second.fret
        )


def test_level_one_has_no_two_pops_in_a_row():
    assert not list(pop_pairs(1))


@pytest.mark.parametrize("level", [2, 3])
def test_two_pops_in_a_row_do_happen_when_the_tones_differ(level: int):
    assert list(pop_pairs(level))


def test_where_the_root_is_on_the_a_string():
    assert a_string_root_fret(ROOT_FRET["E"]) == 7  # E on the A string: E2
    assert a_string_root_fret(ROOT_FRET["G"]) == 10
    assert a_string_root_fret(ROOT_FRET["A"]) == 0  # the open A string
    assert a_string_root_fret(ROOT_FRET["B"]) == 2


@pytest.mark.parametrize("key", [key for key in ROOT_FRET if key != "G#"])
@pytest.mark.parametrize("level", RHYTHMS)
def test_the_a_string_position_has_the_same_intervals_as_the_e_string(
    key: str, level: int
):
    root = 33 + a_string_root_fret(ROOT_FRET[key])  # the root note on the A string
    for seed in range(20):
        pattern = generate(key, MAX_BARS, level, seed, a_string_chance=1.0)
        for hit in pattern.hits:
            if hit.stroke is Stroke.GHOST:
                continue
            interval = midi_note(hit.string, hit.fret) - root
            allowed = {0} if hit.stroke is Stroke.THUMB else {12, 10, 7, 3}
            assert interval in allowed


def test_a_key_without_room_on_the_a_string_stays_on_the_e_string():
    # G# on the A string would be the 11th fret: no room for the octave above it
    for seed in range(20):
        on_a = generate("G#", MAX_BARS, 3, seed, a_string_chance=1.0)
        on_e = generate("G#", MAX_BARS, 3, seed, a_string_chance=0.0)
        assert on_a == on_e


@pytest.mark.parametrize("level", RHYTHMS)
def test_the_root_is_played_on_both_the_e_string_and_the_a_string(level: int):
    strings = {
        hit.string
        for seed in range(30)
        for hit in generate("E", MAX_BARS, level, seed).hits
        if hit.stroke is Stroke.THUMB and midi_note(hit.string, hit.fret) % 12 == 4
    }
    assert strings == {0, 1}


@pytest.mark.parametrize("key", ROOT_FRET)
@pytest.mark.parametrize("level", RHYTHMS)
def test_every_note_is_within_reach_of_a_recording(key: str, level: int):
    thumb = range(THUMB_FIRST_MIDI - MAX_SHIFT, THUMB_FIRST_MIDI + 13 + MAX_SHIFT)
    pop = range(POP_FIRST_MIDI - MAX_SHIFT, POP_FIRST_MIDI + 13 + MAX_SHIFT)
    for chance in (0.0, 1.0):
        for seed in range(10):
            for hit in generate(key, MAX_BARS, level, seed, chance).hits:
                midi = midi_note(hit.string, hit.fret)
                if hit.stroke is Stroke.THUMB:
                    assert midi in thumb
                elif hit.stroke is Stroke.POP:
                    assert midi in pop


def pop_intervals(level: int, key: str = "E") -> set[int]:
    root = 28 + ROOT_FRET[key]
    return {
        midi_note(hit.string, hit.fret) - root
        for seed in range(60)
        for hit in generate(key, MAX_BARS, level, seed, a_string_chance=0).hits
        if hit.stroke is Stroke.POP
    }


def test_level_three_plays_the_octave_of_the_root_third_fifth_and_seventh():
    assert {12, 15, 19, 22} <= pop_intervals(3)


def test_level_two_plays_the_octave_of_the_root_third_and_fifth_but_not_the_seventh():
    intervals = pop_intervals(2)
    assert {12, 15, 19} <= intervals
    assert 22 not in intervals


def test_level_one_plays_only_the_octave_of_the_root():
    assert pop_intervals(1) == {12}


def test_the_third_is_a_minor_third():
    thumbs = {
        midi_note(hit.string, hit.fret) - 28
        for seed in range(60)
        for hit in generate("E", MAX_BARS, 3, seed, a_string_chance=0).hits
        if hit.stroke is Stroke.THUMB
    }
    assert 3 in thumbs
    assert 4 not in thumbs


def thumb_doubles(level: int, seeds: range = range(100)):
    """Pairs of thumb notes on two 16ths in a row inside one bar."""
    for seed in seeds:
        pattern = generate("E", MAX_BARS, level, seed)
        by_step = {hit.step: hit for hit in pattern.hits}
        for step, hit in by_step.items():
            after = by_step.get(step + 1)
            same_bar = step // 16 == (step + 1) // 16
            if same_bar and after and Stroke.THUMB is hit.stroke is after.stroke:
                yield pattern, hit, after


@pytest.mark.parametrize("level", RHYTHMS)
def test_thumb_double_strokes_are_on_the_same_tone(level: int):
    for pattern, first, second in thumb_doubles(level):
        bar = second.step // 16
        last_in_bar = max(
            hit.step
            for hit in pattern.hits
            if hit.step // 16 == bar and hit.stroke is not Stroke.GHOST
        )
        if bar % 2 == 1 and second.step == last_in_bar:
            continue  # the end of the second bar of a phrase leads back with another tone
        assert (first.string, first.fret) == (second.string, second.fret)


@pytest.mark.parametrize("level", RHYTHMS)
def test_thumb_double_strokes_are_common(level: int):
    doubles = sum(1 for _ in thumb_doubles(level))
    assert doubles >= 0.3 * 100 * MAX_BARS


def pops_close_after_a_thumb(level: int, seeds: range = range(100)):
    """Pairs of a thumb note and a pop at most two 16ths later in the same bar."""
    for seed in seeds:
        previous = None
        for hit in generate("E", MAX_BARS, level, seed, a_string_chance=0).hits:
            if hit.stroke is Stroke.GHOST:
                continue
            if (
                hit.stroke is Stroke.POP
                and previous is not None
                and previous.stroke is Stroke.THUMB
                and hit.step - previous.step <= 2
                and hit.step // 16 == previous.step // 16
            ):
                yield previous, hit
            previous = hit


@pytest.mark.parametrize("level", RHYTHMS)
def test_a_pop_after_a_thumb_note_is_often_the_same_tone_an_octave_up(level: int):
    pairs = list(pops_close_after_a_thumb(level))
    octaves = [
        1
        for thumb, pop in pairs
        if midi_note(pop.string, pop.fret) - midi_note(thumb.string, thumb.fret) == 12
    ]
    assert len(pairs) > 100
    assert len(octaves) >= 0.6 * len(pairs)


def test_every_tone_gets_its_octave_after_it():
    octave_of = set()
    for thumb, pop in pops_close_after_a_thumb(3):
        interval = midi_note(pop.string, pop.fret) - midi_note(thumb.string, thumb.fret)
        if interval == 12:
            octave_of.add(midi_note(thumb.string, thumb.fret) - 28)
    assert octave_of == {0, 3, 7, 10}  # root, third, fifth and seventh


@pytest.mark.parametrize("level", [2, 3])
def test_a_seventh_and_an_octave_often_follow_each_other_as_pops(level: int):
    pairs = [
        {midi_note(a.string, a.fret) - 28, midi_note(b.string, b.fret) - 28}
        for a, b in pop_pairs(level)
    ]
    seventh_octave = [pair for pair in pairs if pair == {10, 12}]
    assert len(seventh_octave) >= 0.1 * len(pairs)
    