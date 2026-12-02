import numpy as np

from bassgen.audio import SAMPLE_RATE, SAMPLES_DIR, to_wav_bytes


def tone(freq: float, seconds: float, decay: float) -> np.ndarray:
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    return 0.8 * np.sin(2 * np.pi * freq * t) * np.exp(-t / decay)


SAMPLES = {
    "thumb_E1.wav": tone(41.2, 0.5, 0.15),
    "pop_E2.wav": tone(82.4, 0.3, 0.06),
    "ghost_1.wav": tone(180.0, 0.08, 0.02),
}

SAMPLES_DIR.mkdir(exist_ok=True)
for name, audio in SAMPLES.items():
    (SAMPLES_DIR / name).write_bytes(to_wav_bytes(audio))
    print(f"wrote {SAMPLES_DIR / name}")
