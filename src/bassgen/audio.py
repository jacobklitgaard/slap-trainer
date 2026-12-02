import io
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from bassgen.drums import DRUM_NAMES, drum_hits
from bassgen.model import STEPS_PER_BAR, Hit, Pattern, Stroke, midi_note

SAMPLE_RATE = 44100
SAMPLES_DIR = Path(__file__).parent / "samples"

# File name and the pitch (MIDI) each recording has
THUMB_FILE, THUMB_MIDI = "thumb_E1.wav", 28  # open E string
POP_FILE, POP_MIDI = "pop_E2.wav", 40  # E one octave up
GHOST_FILE = "ghost_1.wav"

MIN_BPM, MAX_BPM = 40, 240
MAX_SHIFT = 12  # largest pitch shift in semitones
TAIL_SECONDS = 1.0  # room for the last note to ring out
PEAK = 0.9

DRUMS_DIR = SAMPLES_DIR / "drums"
DRUM_GAIN = {"kick": 0.8, "snare": 0.7, "hihat": 0.4}


@dataclass(frozen=True)
class DrumTrack:
    kit: dict[str, np.ndarray]  # drum name -> sample
    beat: str  # a key in DRUM_BEATS


@dataclass(frozen=True)
class Samples:
    thumb: np.ndarray
    pop: np.ndarray
    ghost: np.ndarray


def load_wav(path: Path) -> np.ndarray:
    """Read a 16-bit WAV as a mono array with values between -1 and 1."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing sample file: {path}")
    with wave.open(str(path), "rb") as wav:
        if wav.getsampwidth() != 2:
            raise ValueError(f"{path.name} must be 16-bit")
        if wav.getframerate() != SAMPLE_RATE:
            raise ValueError(f"{path.name} must be {SAMPLE_RATE} Hz")
        channels = wav.getnchannels()
        raw = wav.readframes(wav.getnframes())
    data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768
    return data.reshape(-1, channels).mean(axis=1)


def load_samples(directory: Path = SAMPLES_DIR) -> Samples:
    return Samples(
        thumb=load_wav(directory / THUMB_FILE),
        pop=load_wav(directory / POP_FILE),
        ghost=load_wav(directory / GHOST_FILE),
    )


def load_drums(directory: Path = DRUMS_DIR) -> dict[str, np.ndarray]:
    return {name: load_wav(directory / f"{name}.wav") for name in DRUM_NAMES}


def pitch_shift(sample: np.ndarray, semitones: int) -> np.ndarray:
    """Change pitch by playing faster/slower (this also changes the length)."""
    if semitones == 0:
        return sample
    ratio = 2 ** (semitones / 12)
    positions = np.arange(0, len(sample) - 1, ratio)
    return np.interp(positions, np.arange(len(sample)), sample)


def click(accent: bool) -> np.ndarray:
    t = np.arange(int(0.03 * SAMPLE_RATE)) / SAMPLE_RATE
    freq = 2000 if accent else 1400
    return np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.006)


def sound_for(hit: Hit, samples: Samples) -> np.ndarray:
    if hit.stroke is Stroke.GHOST:
        return samples.ghost
    if hit.stroke is Stroke.THUMB:
        source, base = samples.thumb, THUMB_MIDI
    else:
        source, base = samples.pop, POP_MIDI
    shift = midi_note(hit.string, hit.fret) - base
    if abs(shift) > MAX_SHIFT:
        raise ValueError(f"pitch shift of {shift} semitones is too large")
    return pitch_shift(source, shift)


def mix_in(buffer: np.ndarray, sound: np.ndarray, start: int, gain: float) -> None:
    end = min(start + len(sound), len(buffer))
    buffer[start:end] += gain * sound[: end - start]


def render(
    pattern: Pattern,
    bpm: int,
    samples: Samples,
    metronome: bool = True,
    drums: DrumTrack | None = None,
) -> bytes:
    """Mix the pattern into a 16-bit mono WAV and return the file's bytes."""
    if not MIN_BPM <= bpm <= MAX_BPM:
        raise ValueError(f"bpm must be between {MIN_BPM} and {MAX_BPM}, got {bpm}")

    step_samples = 60 / bpm / 4 * SAMPLE_RATE  # one 16th-note step
    length = int(pattern.total_steps * step_samples + TAIL_SECONDS * SAMPLE_RATE)
    buffer = np.zeros(length)

    if metronome:
        for step in range(0, pattern.total_steps, 4):
            accent = step % STEPS_PER_BAR == 0
            mix_in(buffer, click(accent), round(step * step_samples), 0.25)

    if drums is not None:
        for name, step in drum_hits(drums.beat, pattern.bars):
            gain = DRUM_GAIN[name]
            mix_in(buffer, drums.kit[name], round(step * step_samples), gain)

    for hit in pattern.hits:
        gain = 0.6 if hit.stroke is Stroke.GHOST else 0.9
        mix_in(buffer, sound_for(hit, samples), round(hit.step * step_samples), gain)

    peak = np.max(np.abs(buffer))
    if peak > 0:
        buffer *= PEAK / peak
    return to_wav_bytes(buffer)


def to_wav_bytes(audio: np.ndarray) -> bytes:
    pcm = (audio * 32767).astype("<i2")
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm.tobytes())
    return out.getvalue()
