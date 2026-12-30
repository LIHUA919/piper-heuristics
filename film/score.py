"""An original small synthesizer score. It is entirely procedural, with no samples."""

import math
import wave

import numpy as np


def score(out, seconds=44, variant=0):
    rate = 48000
    track = np.zeros((round(rate * seconds), 2), dtype=np.float32)
    rng = np.random.default_rng(238 + variant)

    def place(t, x, pan=0):
        k = round(t * rate)
        m = min(len(track) - k, len(x))
        if k < 0 or m <= 0:
            return
        track[k : k + m, 0] += x[:m] * math.sqrt(1 - pan)
        track[k : k + m, 1] += x[:m] * math.sqrt(1 + pan)

    def osc(start, pitch, dur, gain, mode="key", pan=0):
        t = np.arange(round(dur * rate)) / rate
        f = 440 * 2 ** ((pitch - 69) / 12)
        a = 2 * math.pi * f * t
        if mode == "key":
            env = (1 - np.exp(-t * 240)) * np.exp(-4 * t / dur)
            sig = (
                np.sin(a + np.sin(a * 2.005) * 0.65 * np.exp(-t * 10))
                + 0.33 * np.sin(a * 2.01) * np.exp(-t * 7)
                + 0.14 * np.sin(a * 3)
            )
        elif mode == "pad":
            env = (1 - np.exp(-t * 5)) * np.sin(math.pi * t / dur) ** 0.58
            sig = (np.sin(a) + 0.52 * np.sin(a * 1.004) + 0.22 * np.sin(a * 1.999)) / 1.6
        elif mode == "sub":
            env = (
                (1 - np.exp(-t * 72)) * np.exp(-1.95 * t / dur) * np.minimum(1, (dur - t) * 20)
            )
            sig = np.tanh(1.3 * np.sin(a) + 0.30 * np.sin(2 * a) + 0.12 * np.sin(3 * a))
        elif mode == "bell":
            env = (1 - np.exp(-t * 570)) * np.exp(-6 * t / dur)
            sig = (
                np.sin(a) + 0.18 * np.sin(2.35 * a) + 0.09 * np.sin(5.13 * a) * np.exp(-t * 12)
            )
        place(start, sig * env * gain * np.minimum(1, (dur - t) * 38), pan)

    def drum(s, kind, g, pan=0):
        t = np.arange(round(0.5 * rate)) / rate
        v = rng.normal(0, 1, len(t))
        if kind == "kick":
            x = np.sin(2 * math.pi * (49 * t + 2.9 * (1 - np.exp(-t * 41)))) * np.exp(
                -t * 11
            ) + 0.05 * v * np.exp(-t * 334)
        elif kind == "snap":
            x = 0.23 * v * (np.exp(-t * 24) + np.exp(-np.abs(t - 0.012) * 146)) + 0.45 * np.sin(
                t * 1220
            ) * np.exp(-30 * t)
        elif kind == "tick":
            x = 0.44 * np.diff(v, prepend=0) * np.exp(-t * 95)
        elif kind == "slide":
            x = np.convolve(v, np.ones(16) * 0.22, "same") * np.sin(np.pi * t * 2) ** 2 * 0.37
            x += 0.13 * np.sin(2 * np.pi * (172 * t + 280 * t * t)) * np.sin(np.pi * t * 2) ** 3
        elif kind == "tap":
            x = np.exp(-t * 60) * (0.55 * np.sin(t * 4823) + 0.27 * np.sin(t * 7328) + 0.36 * v)
        place(s, x * g * (1 - np.exp(-t * 1500)), pan)

    chords = [
        (38, [53, 57, 60, 64]),
        (34, [53, 57, 60, 62]),
        (41, [53, 57, 60, 67]),
        (36, [52, 55, 62, 64]),
    ]
    for bar in range(math.ceil(seconds / 2)):
        root, ch = chords[(bar + variant) % 4]
        t = bar * 2
        for i, p in enumerate(ch):
            osc(t + 0.021 * i, p, 3.12, 0.033, "pad", [-0.42, 0.17, -0.24, 0.4][i])
        energy = 0.45 if bar < 2 else 1
        if variant:
            energy *= 0.72
        if bar >= (seconds / 2) - 2:
            energy = 0.42
        for b in [0, 0.75, 1.5]:
            if bar % 3 == 1 and b == 0.75:
                continue
            osc(
                t + b,
                root - (12 if root > 40 and b == 0.75 else 0),
                0.75 if b == 0 else 0.46,
                0.159 * energy,
                "sub",
            )
        if bar >= 2 and bar < seconds / 2 - 1:
            for b in [0, 1, 1.75] if bar % 2 == 1 else [0, 0.875, 1.25]:
                drum(t + b, "kick", 0.255 * energy)
            for b in (0.5, 1.5):
                drum(t + b, "snap", 0.148 * energy)
            for j, b in enumerate([0.25, 0.625, 0.875, 1.25, 1.75]):
                drum(
                    t + b, "tick", energy * (0.041 if j in (0, 3) else 0.022), (-1) ** j * 0.38
                )
        for j, b in enumerate(
            ([0, 0.375, 0.75, 1.25] if bar % 2 == 0 else [0.25, 0.75, 1.125, 1.625])
        ):
            note = ch[([0, 2, 3, 1], [1, 3, 0, 2], [0, 1, 2, 3], [3, 2, 1, 0])[bar % 4][j]] + 12
            v = [0.068, 0.04, 0.06, 0.036][j] * min(1, energy + 0.17)
            if bar % 4 == 3 and j > 1:
                continue
            osc(t + b, note, 0.83, v, "key", (-1) ** j * 0.25)
            osc(t + b + 0.255, note, 0.78, v * 0.18, "key", (-1) ** (j + 1) * 0.58)
    if not variant:
        for t in [1.0, 20.5]:
            drum(t, "tap", 0.25, -0.21)
            drum(t, "slide", 0.151, 0.04)
        for t in (4.22, 5.25, 7.34, 9.53, 23.42, 26.66, 29.16, 29.8, 33.66, 35.34, 37.8):
            drum(t, "tap", 0.113)
        for j, t in enumerate((2, 10, 12.5, 15.5, 19.5, 24.5, 29.5, 34.5, 39.5)):
            osc(t, [76, 77, 74, 72, 76, 74, 77, 76, 81][j], 1.02, 0.073, "bell", 0.21)
            if t in (10, 39.5):
                osc(t + 0.235, 86, 1.81, 0.034, "bell", -0.3)
    else:
        for t in (0.99, 19.97):
            drum(t, "tap", 0.21)
            drum(t, "slide", 0.13)
    for p in (62, 69, 76, 77):
        osc(seconds - 1.95 + (p - 62) * 0.022, p, 1.85, 0.056, "key")
    track[:2400] *= np.linspace(0, 1, 2400)[:, None]
    track[-rate:] *= np.linspace(1, 0, rate)[:, None]
    x = np.tanh(track * 2.4)
    track = 0.83 * x / np.max(np.abs(x))
    with wave.open(str(out), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(np.rint(track * 32767).astype("<i2").tobytes())
