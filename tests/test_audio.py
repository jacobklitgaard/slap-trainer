import io
import wave
from pathlib import Path

import numpy as np
import pytest

from bassgen.audio import (
    SAMPLE_RATE,
    DrumTrack,
    Samples,
    load_drums,
    load_samples,
    load_wav,
    pitch_shift,
    render,
    to_wav_bytes,
)
from bassgen.model import Hit, Pattern, Stroke


def sine(freq: float, seconds: float) -> np.ndarray:
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    return 0.5 * np.sin(2 * np.pi * freq * t)


@pytest.fixture
def samples() -> Samples:
    return Samples(thumb=sine(41, 0.3), pop=sine(82, 0.2), ghost=sine(200, 0.05))


def decode(wav_bytes: bytes) -> np.ndarray:
    with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
        raw = wav.readframes(wav.getnframes())
    return np.frombuffer(raw, dtype="<i2") / 32768


def test_load_samples_reads_the_three_files(tmp_path: Path):
    for name in ("thumb_E1.wav", "pop_E2.wav", "ghost_1.wav"):
        (tmp_path / name).write_bytes(to_wav_bytes(sine(100, 0.1)))
    loaded = load_samples(tmp_path)
    assert len(loaded.thumb) == int(0.1 * SAMPLE_RATE)


def test_load_wav_reports_missing_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_wav(tmp_path / "nope.wav")


def test_pitch_shift_up_one_octave_halves_the_length():
    shifted = pitch_shift(sine(100, 1.0), 12)
    assert len(shifted) == pytest.approx(SAMPLE_RATE / 2, abs=2)


def test_render_length_matches_tempo(samples: Samples):
    # 1 bar at 120 BPM = 2 seconds, plus 1 second of tail
    wav = render(Pattern(bars=1, hits=()), 120, samples)
    assert len(decode(wav)) == pytest.approx(3 * SAMPLE_RATE, abs=2)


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
