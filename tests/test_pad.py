import numpy as np
import pytest

from bassgen.pad import make_pad, midi_to_hz

SAMPLE_RATE = 44100


@pytest.mark.parametrize("bpm", [40, 90, 133, 240])
@pytest.mark.parametrize("bars", [1, 4, 8])
def test_the_pad_loops_without_a_click(bpm: int, bars: int):
    length = round(bars * 16 * 60 / bpm / 4 * SAMPLE_RATE)
    pad = make_pad(28, length, bars, SAMPLE_RATE)
    seam = abs(pad[0] - pad[-1])  # the step from the last sample back to the first
    biggest_step = np.max(np.abs(np.diff(pad)))
    assert seam <= biggest_step


def test_the_pad_is_never_louder_than_one():
    pad = make_pad(35, 3 * SAMPLE_RATE, 2, SAMPLE_RATE)
    assert np.max(np.abs(pad)) == pytest.approx(1.0)


def test_the_pad_is_the_same_every_time():
    first = make_pad(30, SAMPLE_RATE, 1, SAMPLE_RATE)
    second = make_pad(30, SAMPLE_RATE, 1, SAMPLE_RATE)
    assert np.array_equal(first, second)


def loud_frequencies(root: int) -> np.ndarray:
    length = 4 * SAMPLE_RATE
    spectrum = np.abs(np.fft.rfft(make_pad(root, length, 2, SAMPLE_RATE)))
    freqs = np.fft.rfftfreq(length, 1 / SAMPLE_RATE)
    return freqs[spectrum > 0.3 * spectrum.max()]


def test_the_pad_contains_root_fifth_and_octave():
    loud = loud_frequencies(28)
    for interval in (0, 7, 12):
        target = midi_to_hz(28 + 24 + interval)
        assert np.any(np.abs(loud - target) < target * 0.01)


def test_the_pad_has_no_third():
    loud = loud_frequencies(28)
    for third in (3, 4, 15, 16):  # minor and major third, also one octave up
        target = midi_to_hz(28 + 24 + third)
        assert not np.any(np.abs(loud - target) < target * 0.01)


def test_the_pad_follows_the_root():
    assert loud_frequencies(33).min() > loud_frequencies(28).min()
