import io
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from bassgen.drums import DRUM_NAMES, drum_hits
from bassgen.model import STEPS_PER_BAR, THUMB_STRINGS, Hit, Pattern, Stroke, midi_note
from bassgen.pad import make_pad

SAMPLE_RATE = 44100
SAMPLES_DIR = Path(__file__).parent / "samples"
BASS_DIR = SAMPLES_DIR / "bassnotes"
DRUMS_DIR = SAMPLES_DIR / "drums"

# The recordings in BASS_DIR: one octave, from E up to E2, for thumb and pop.
# File names look like "F#_thumb.wav", and the list below is in pitch order.
NOTE_NAMES = ("E", "F", "F#", "G", "G#", "A", "A#", "B", "C", "C#", "D", "D#", "E2")
THUMB_FIRST_MIDI = 28  # E_thumb.wav is E1
POP_FIRST_MIDI = 40  # E_pop.wav is E2 (change to 28 if the pops are one octave lower)
# A ghost note sounds like a thumb on the E and A strings, and like a pop on D and G.
GHOST_THUMB_FILE = "ghost_thumb.wav"
GHOST_POP_FILE = "ghost_pop.wav"

MIN_BPM, MAX_BPM = 40, 240
MAX_SHIFT = 12  # largest pitch shift in semitones
PEAK = 0.9
DRUM_GAIN = {"kick": 0.8, "snare": 0.7, "hihat": 0.4}
PAD_GAIN = 0.2
ATTACK_THRESHOLD = 0.05  # the attack starts when the sound reaches 5% of its peak
LEAD_IN = int(0.001 * SAMPLE_RATE)  # keep 1 ms before the attack


@dataclass(frozen=True)
class DrumTrack:
    kit: dict[str, np.ndarray]  # drum name -> sample
    beat: str  # a key in DRUM_BEATS


@dataclass(frozen=True)
class Samples:
    thumb: dict[int, np.ndarray]  # MIDI note -> recording
    pop: dict[int, np.ndarray]
    ghost_thumb: np.ndarray  # a ghost note on the E and A strings
    ghost_pop: np.ndarray  # a ghost note on the D and G strings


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


def trim_start(sample: np.ndarray) -> np.ndarray:
    """Cut the silence before the attack, so the sound starts exactly on the beat."""
    peak = np.max(np.abs(sample)) if len(sample) else 0
    if peak == 0:
        return sample
    attack = int(np.argmax(np.abs(sample) > ATTACK_THRESHOLD * peak))
    return sample[max(0, attack - LEAD_IN) :]


def load_sample(path: Path) -> np.ndarray:
    return trim_start(load_wav(path))


def load_stroke(directory: Path, stroke: str, first_midi: int) -> dict[int, np.ndarray]:
    return {
        first_midi + offset: load_sample(directory / f"{name}_{stroke}.wav")
        for offset, name in enumerate(NOTE_NAMES)
    }


def load_samples(directory: Path = BASS_DIR) -> Samples:
    return Samples(
        thumb=load_stroke(directory, "thumb", THUMB_FIRST_MIDI),
        pop=load_stroke(directory, "pop", POP_FIRST_MIDI),
        ghost_thumb=load_sample(directory / GHOST_THUMB_FILE),
        ghost_pop=load_sample(directory / GHOST_POP_FILE),
    )


def load_drums(directory: Path = DRUMS_DIR) -> dict[str, np.ndarray]:
    return {name: load_sample(directory / f"{name}.wav") for name in DRUM_NAMES}


def pitch_shift(sample: np.ndarray, semitones: int) -> np.ndarray:
    """Change pitch by playing faster/slower (this also changes the length)."""
    if semitones == 0:
        return sample
    ratio = 2 ** (semitones / 12)
    positions = np.arange(0, len(sample) - 1, ratio)
    return np.interp(positions, np.arange(len(sample)), sample)


def nearest_sample(recordings: dict[int, np.ndarray], midi: int) -> np.ndarray:
    """Pick the recording closest in pitch and shift it the rest of the way."""
    closest = min(recordings, key=lambda recorded: abs(recorded - midi))
    shift = midi - closest
    if abs(shift) > MAX_SHIFT:
        raise ValueError(f"pitch shift of {shift} semitones is too large")
    return pitch_shift(recordings[closest], shift)


def click(accent: bool) -> np.ndarray:
    t = np.arange(int(0.03 * SAMPLE_RATE)) / SAMPLE_RATE
    freq = 2000 if accent else 1400
    return np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.006)


def sound_for(hit: Hit, samples: Samples) -> np.ndarray:
    if hit.stroke is Stroke.GHOST:
        if hit.string in THUMB_STRINGS:
            return samples.ghost_thumb
        return samples.ghost_pop
    recordings = samples.thumb if hit.stroke is Stroke.THUMB else samples.pop
    return nearest_sample(recordings, midi_note(hit.string, hit.fret))


def mix_in(buffer: np.ndarray, sound: np.ndarray, start: int, gain: float) -> None:
    """Add a sound at `start`. What runs past the end wraps around to the beginning,
    so the ring-out of the last notes blends into the first bar when the loop restarts."""
    sound = sound[: len(buffer)]
    first = min(len(sound), len(buffer) - start)
    buffer[start : start + first] += gain * sound[:first]
    buffer[: len(sound) - first] += gain * sound[first:]


def render(
    pattern: Pattern,
    bpm: int,
    samples: Samples,
    metronome: bool = True,
    drums: DrumTrack | None = None,
    bass: bool = True,
    pad_root: int | None = None,
) -> bytes:
    """Mix the pattern into a 16-bit mono WAV that loops without a gap."""
    if not MIN_BPM <= bpm <= MAX_BPM:
        raise ValueError(f"bpm must be between {MIN_BPM} and {MAX_BPM}, got {bpm}")

    step_samples = 60 / bpm / 4 * SAMPLE_RATE  # one 16th-note step
    length = round(pattern.total_steps * step_samples)  # exactly the bars, no tail
    buffer = np.zeros(length)

    if metronome:
        for step in range(0, pattern.total_steps, 4):
            accent = step % STEPS_PER_BAR == 0
            mix_in(buffer, click(accent), round(step * step_samples), 0.25)

    if drums is not None:
        for name, step in drum_hits(drums.beat, pattern.bars):
            gain = DRUM_GAIN[name]
            mix_in(buffer, drums.kit[name], round(step * step_samples), gain)

    if pad_root is not None:  # MIDI note of the root: turns the synth pad on
        buffer += PAD_GAIN * make_pad(pad_root, length, pattern.bars, SAMPLE_RATE)

    if bass:
        for hit in pattern.hits:
            gain = 0.6 if hit.stroke is Stroke.GHOST else 0.9
            start = round(hit.step * step_samples)
            mix_in(buffer, sound_for(hit, samples), start, gain)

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
