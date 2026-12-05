import numpy as np

# Root, fifth and octave. There is no third, so the pad is neither major nor minor.
PAD_INTERVALS = (0, 7, 12)
PAD_OCTAVES_UP = 2  # the pad sits two octaves above the bass root
DETUNE = (0.997, 1.003)  # two slightly out-of-tune copies of every note: a warm chorus
HARMONICS = ((1, 1.0), (2, 0.35), (3, 0.15))  # (which overtone, how loud)
SWELL_DEPTH = 0.25  # how much the volume breathes, once per bar


def midi_to_hz(midi: float) -> float:
    return 440 * 2 ** ((midi - 69) / 12)


def make_pad(root_midi: int, length: int, bars: int, sample_rate: int) -> np.ndarray:
    """A sustained synth chord that loops without any click.

    Every sine wave is tuned so it fits a whole number of cycles into the loop.
    Then the end of the sound joins the start exactly, whatever the tempo is.
    The tuning error is only a few cents, which you cannot hear in a pad.
    """
    seconds = length / sample_rate
    t = np.arange(length) / sample_rate
    rng = np.random.default_rng(0)  # fixed seed: the pad sounds the same every time
    out = np.zeros(length)
    for interval in PAD_INTERVALS:
        base = midi_to_hz(root_midi + 12 * PAD_OCTAVES_UP + interval)
        for detune in DETUNE:
            for harmonic, weight in HARMONICS:
                cycles = max(1, round(base * detune * harmonic * seconds))
                # a random start for every wave, so they do not all peak together
                phase = rng.uniform(0, 2 * np.pi)
                out += weight * np.sin(2 * np.pi * cycles * t / seconds + phase)
    # the volume swells once per bar, in time with the music
    out *= (1 - SWELL_DEPTH) + SWELL_DEPTH * np.cos(2 * np.pi * bars * t / seconds)
    return out / np.max(np.abs(out))
