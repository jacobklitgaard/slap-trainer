import io
import wave
from pathlib import Path

import numpy as np
import pytest

from bassgen.audio import (
    GHOST_POP_FILE,
    GHOST_THUMB_FILE,
    NOTE_NAMES,
    SAMPLE_RATE,
    DrumTrack,
    Samples,
    load_drums,
    load_samples,
    load_wav,
    nearest_sample,
    pitch_shift,
    render,
    sound_for,
    to_wav_bytes,
)
from bassgen.model import Hit, Pattern, Stroke


def sine(freq: float, seconds: float) -> np.ndarray:
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    return 0.5 * np.sin(2 * np.pi * freq * t)


@pytest.fixture
def samples() -> Samples:
    return Samples(
        thumb={28: sine(41, 0.3)},
        pop={40: sine(82, 0.2)},
        ghost_thumb=sine(200, 0.05),
        ghost_pop=sine(300, 0.05),
    )


def decode(wav_bytes: bytes) -> np.ndarray:
    with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
        raw = wav.readframes(wav.getnframes())
    return np.frombuffer(raw, dtype="<i2") / 32768


def test_load_samples_reads_all_notes_and_ghosts(tmp_path: Path):
    names = [
        f"{note}_{stroke}.wav" for note in NOTE_NAMES for stroke in ("thumb", "pop")
    ]
    for name in [*names, GHOST_THUMB_FILE, GHOST_POP_FILE]:
        (tmp_path / name).write_bytes(to_wav_bytes(sine(100, 0.1)))
    loaded = load_samples(tmp_path)
    assert sorted(loaded.thumb) == list(range(28, 41))  # E1 up to E2
    assert sorted(loaded.pop) == list(range(40, 53))
    assert len(loaded.ghost_thumb) > 0
    assert len(loaded.ghost_pop) > 0


def test_nearest_sample_uses_the_closest_recording_without_shifting():
    recordings = {28: sine(41, 0.3), 40: sine(82, 0.2)}
    assert nearest_sample(recordings, 40) is recordings[40]
    assert nearest_sample(recordings, 28) is recordings[28]


def test_nearest_sample_shifts_a_missing_note_from_the_closest_one():
    recordings = {28: sine(41, 0.3)}
    shifted = nearest_sample(recordings, 40)  # one octave up: half as long
    assert len(shifted) == pytest.approx(len(recordings[28]) / 2, abs=2)


def test_nearest_sample_refuses_huge_shifts():
    with pytest.raises(ValueError):
        nearest_sample({28: sine(41, 0.3)}, 60)


def test_load_wav_reports_missing_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_wav(tmp_path / "nope.wav")


def test_pitch_shift_up_one_octave_halves_the_length():
    shifted = pitch_shift(sine(100, 1.0), 12)
    assert len(shifted) == pytest.approx(SAMPLE_RATE / 2, abs=2)


def test_render_length_matches_tempo(samples: Samples):
    # 1 bar at 120 BPM = exactly 2 seconds, so the file loops without a gap
    wav = render(Pattern(bars=1, hits=()), 120, samples)
    assert len(decode(wav)) == pytest.approx(2 * SAMPLE_RATE, abs=2)


def test_hit_lands_on_its_step(samples: Samples):
    hit = Hit(step=8, stroke=Stroke.THUMB, string=0, fret=0)
    audio = decode(render(Pattern(bars=1, hits=(hit,)), 120, samples, metronome=False))
    first_sound = np.argmax(np.abs(audio) > 0.01)
    assert first_sound == pytest.approx(1.0 * SAMPLE_RATE, abs=SAMPLE_RATE * 0.01)


def test_empty_pattern_without_metronome_is_silent(samples: Samples):
    audio = decode(render(Pattern(bars=1, hits=()), 120, samples, metronome=False))
    assert not audio.any()


@pytest.mark.parametrize("bpm", [10, 500])
def test_render_rejects_bad_tempo(samples: Samples, bpm: int):
    with pytest.raises(ValueError):
        render(Pattern(bars=1, hits=()), bpm, samples)


@pytest.fixture
def kit() -> dict[str, np.ndarray]:
    return {"kick": sine(60, 0.2), "snare": sine(200, 0.1), "hihat": sine(8000, 0.05)}


def test_load_drums_reads_the_three_files(tmp_path: Path):
    for name in ("kick", "snare", "hihat"):
        (tmp_path / f"{name}.wav").write_bytes(to_wav_bytes(sine(100, 0.1)))
    assert set(load_drums(tmp_path)) == {"kick", "snare", "hihat"}


def test_drums_play_from_the_first_step(samples: Samples, kit: dict):
    pattern = Pattern(bars=1, hits=())
    wav = render(pattern, 120, samples, metronome=False, drums=DrumTrack(kit, "Rock"))
    audio = decode(wav)
    assert np.abs(audio[:200]).max() > 0.01  # kick on step 0


def test_drums_do_not_change_the_length(samples: Samples, kit: dict):
    pattern = Pattern(bars=2, hits=())
    plain = decode(render(pattern, 100, samples))
    with_drums = decode(render(pattern, 100, samples, drums=DrumTrack(kit, "Funk")))
    assert len(with_drums) == len(plain)


def test_unknown_beat_is_rejected(samples: Samples, kit: dict):
    with pytest.raises(ValueError):
        render(Pattern(bars=1, hits=()), 100, samples, drums=DrumTrack(kit, "Polka"))


def test_notes_ringing_past_the_end_wrap_around_to_the_start(samples: Samples):
    hit = Hit(step=15, stroke=Stroke.THUMB, string=0, fret=0)  # 0.125 s from the end
    audio = decode(render(Pattern(bars=1, hits=(hit,)), 120, samples, metronome=False))
    assert len(audio) == pytest.approx(2 * SAMPLE_RATE, abs=2)
    assert np.abs(audio[:2000]).max() > 0.01  # the tail of the note starts the loop


def test_muted_bass_is_silent(samples: Samples):
    hit = Hit(step=0, stroke=Stroke.THUMB, string=0, fret=0)
    wav = render(
        Pattern(bars=1, hits=(hit,)), 120, samples, metronome=False, bass=False
    )
    assert not decode(wav).any()


def test_muted_bass_keeps_the_drums(samples: Samples, kit: dict):
    hit = Hit(step=0, stroke=Stroke.THUMB, string=0, fret=0)
    wav = render(
        Pattern(bars=1, hits=(hit,)),
        120,
        samples,
        metronome=False,
        drums=DrumTrack(kit, "Rock"),
        bass=False,
    )
    assert decode(wav).any()


def test_pad_adds_sound_without_changing_the_length(samples: Samples):
    pattern = Pattern(bars=2, hits=())
    plain = decode(render(pattern, 100, samples, metronome=False))
    padded = decode(render(pattern, 100, samples, metronome=False, pad_root=28))
    assert not plain.any()
    assert padded.any()
    assert len(padded) == len(plain)


def test_pad_does_not_clip(samples: Samples):
    wav = render(Pattern(bars=1, hits=()), 120, samples, metronome=False, pad_root=35)
    assert np.abs(decode(wav)).max() <= 0.91


@pytest.mark.parametrize("string", [0, 1])
def test_a_ghost_note_on_the_e_and_a_strings_sounds_like_a_thumb(
    samples: Samples, string: int
):
    ghost = Hit(0, Stroke.GHOST, string, 0)
    assert sound_for(ghost, samples) is samples.ghost_thumb


@pytest.mark.parametrize("string", [2, 3])
def test_a_ghost_note_on_the_d_and_g_strings_sounds_like_a_pop(
    samples: Samples, string: int
):
    ghost = Hit(0, Stroke.GHOST, string, 0)
    assert sound_for(ghost, samples) is samples.ghost_pop
