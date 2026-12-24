"""Footsteps and impacts of the monsters, made from filtered noise and falling tones. No recordings, so no licences.

  python make_sounds.py            writes S_Enemy_Step, S_Enemy_Scuttle and S_Enemy_Slam next to this file
"""
import wave
from pathlib import Path

import numpy as np

RATE = 48000
rng = np.random.default_rng(7)


def noise(seconds, low, high):
    """Noise between two frequencies, with soft edges."""
    n = int(seconds * RATE)
    spectrum = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / RATE)
    spectrum *= 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
    out = np.fft.irfft(spectrum, n)
    return out / np.abs(out).max()


def fall(seconds, start, end, speed):
    """A tone that drops, like a heavy thing meeting stone."""
    t = np.arange(int(seconds * RATE)) / RATE
    return np.sin(2 * np.pi * np.cumsum(end + (start - end) * np.exp(-t * speed)) / RATE)


def fade(x, attack, decay):
    t = np.arange(len(x)) / RATE
    return x * np.minimum(1, t / attack) * np.exp(-t / decay)


def mix(seconds, *parts):
    out = np.zeros(int(seconds * RATE))
    for at, gain, x in parts:
        i = int(at * RATE)
        n = min(len(x), len(out) - i)
        out[i:i + n] += gain * x[:n]
    out = np.tanh(out * 1.3)
    out[-480:] *= np.linspace(1, 0, 480)
    return out / np.abs(out).max() * 0.85


def grit(seconds, count, low, high):
    """Loose stone: many tiny ticks that thin out."""
    ticks = [(seconds * rng.random() ** 2 * 0.9, rng.uniform(0.2, 1), fade(noise(0.03, low, high), 0.0005, rng.uniform(0.002, 0.006))) for _ in range(count)]
    return mix(seconds, *ticks)


SOUNDS = {
    "S_Enemy_Step": lambda: mix(0.42, (0, 1.0, fade(fall(0.4, 95, 38, 30), 0.002, 0.075)), (0, 0.55, fade(noise(0.3, 60, 420), 0.001, 0.045)), (0.012, 0.22, fade(grit(0.35, 40, 1500, 7000), 0.004, 0.09)), (0.055, 0.25, fade(noise(0.2, 300, 1800), 0.01, 0.04))),
    "S_Enemy_Scuttle": lambda: mix(0.2, (0, 0.8, fade(noise(0.06, 1800, 6500), 0.0005, 0.006)), (0.011, 0.5, fade(noise(0.06, 2500, 9000), 0.0005, 0.005)), (0.026, 0.35, fade(noise(0.06, 1500, 6000), 0.0005, 0.007)), (0, 0.45, fade(fall(0.12, 210, 110, 40), 0.001, 0.02)), (0.03, 0.12, fade(noise(0.15, 900, 4000), 0.01, 0.03))),
    "S_Enemy_Slam": lambda: mix(1.3, (0, 1.2, fade(fall(1.2, 130, 27, 14), 0.002, 0.26)), (0, 0.9, fade(noise(0.8, 40, 700), 0.001, 0.12)), (0, 0.5, fade(noise(0.3, 900, 5000), 0.0005, 0.03)), (0.05, 0.4, fade(grit(1.1, 140, 700, 5000), 0.01, 0.35))),
}

if __name__ == "__main__":
    for name, make in SOUNDS.items():
        data = (make() * 32767).astype("<i2")
        with wave.open(str(Path(__file__).with_name(name + ".wav")), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE), w.writeframes(data.tobytes())
        print(name, f"{len(data) / RATE:.2f} s")
