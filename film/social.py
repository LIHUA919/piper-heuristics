"""Square social film and widescreen recovery breakdown. Timings refer to held-out traces."""

import math
import os
import subprocess
import time
from functools import lru_cache
from pathlib import Path

from cameras import ease, slide
from episodes import FPS, movie_cmd, verify_video
from hud import ACID, LIME, PAPER, Print, clamp, fade, font
from PIL import Image
from scene import HERE, Film, project
from score import score

PUB = Path(os.getenv("SOCIAL_OUT", HERE / "build" / "social-output"))


@lru_cache(maxsize=2)
def source(tag):
    return Film(tag)


def shot_at(t, shots):
    for i, (ts, tag, start, speed, first, last) in enumerate(shots):
        if t < shots[i + 1][0]:
            u = (t - ts) / (shots[i + 1][0] - ts)
            f = source(tag)
            sim = min(start + (t - ts) * speed, f.end)
            cam = slide(first, last, u) if last else first
            return f, sim, cam, speed, u


# Timing changes only affect how we sample the simulation, never its physics.
SQUARE = [
    (0.0, "placed", 21.802, 0.2, (0, -0.081, 0.022, 0, 67, 0.424, 1.29), None),
    (
        3.0,
        "placed",
        23.35,
        1.5,
        (0, -0.077, 0.04, -7, 47, 0.475, 1.24),
        (0, -0.098, 0.038, -4, 49, 0.453, 1.27),
    ),
    (
        6.0,
        "placed",
        28.82,
        1.5,
        (-0.013, -0.121, 0.038, 12, 52, 0.431, 1.23),
        (-0.016, -0.121, 0.046, 17, 42, 0.417, 1.18),
    ),
    (
        7.50,
        "placed",
        31.07,
        1.5,
        (-0.033, -0.126, 0.058, -20, 31, 0.365, 0.96),
        (-0.016, -0.107, 0.039, -4, 52, 0.39, 1.03),
    ),
    (
        10.0,
        "placed",
        34.82,
        0.5,
        (0, -0.113, 0.016, 0, 68, 0.431, 1.26),
        (0, -0.108, 0.01, 0, 72, 0.398, 1.14),
    ),
    (
        12.50,
        "arrange",
        0.01,
        0.5,
        (0, 0.024, 0.186, -12, 30, 1.32, 2.7),
        (0, 0.008, 0.18, -4, 32, 1.22, 2.59),
    ),
    (
        15.50,
        "arrange",
        0.65,
        7.0,
        (0, -0.053, 0.037, 0, 52, 0.533, 1.49),
        (0, -0.069, 0.044, -6, 49, 0.519, 1.49),
    ),
    (19.5, "active", 0.044, 0.25, (-0.067, 0.03, 0.012, 0, 61, 0.292, 0.98), None),
    (
        21.5,
        "active",
        0.57,
        1.0,
        (-0.048, 0.045, 0.048, 21, 36, 0.29, 1.12),
        (-0.055, 0.032, 0.057, 9, 30, 0.294, 1.1),
    ),
    (
        24.5,
        "markers",
        2.65,
        1.5,
        (-0.142, -0.02, 0.106, -8, 21, 0.5, 1.28),
        (-0.099, -0.014, 0.123, -3, 18, 0.519, 1.33),
    ),
    (
        25.9,
        "markers",
        4.75,
        1.5,
        (-0.008, 0, 0.092, -16, 20, 0.349, 0.92),
        (-0.003, 0, 0.084, -6, 19, 0.304, 0.99),
    ),
    (
        27.0,
        "markers",
        10.49,
        1.5,
        (0.145, -0.021, 0.105, 12, 22, 0.526, 1.43),
        (0.097, -0.017, 0.128, 4, 18, 0.531, 1.41),
    ),
    (
        28.4,
        "markers",
        12.59,
        1.5,
        (0.01, 0, 0.10, 13, 20, 0.342, 0.94),
        (0.005, 0, 0.082, 3, 24, 0.316, 1.08),
    ),
    (
        29.5,
        "earbud",
        1.65,
        1.0,
        (-0.142, -0.041, 0.025, 27, 29, 0.124, 0.79),
        (-0.14, -0.04, 0.037, 33, 19, 0.151, 0.83),
    ),
    (
        30.5,
        "earbud",
        2.65,
        1.0,
        (0.002, -0.032, 0.078, -5, 19, 0.405, 1.35),
        (0.014, -0.019, 0.092, 13, 19, 0.415, 1.37),
    ),
    (
        32.5,
        "earbud",
        4.65,
        1.0,
        (0.129, -0.012, 0.054, 23, 14, 0.193, 0.85),
        (0.132, -0.012, 0.029, 34, 21, 0.146, 0.77),
    ),
    (
        33.87,
        "earbud",
        6.02,
        1.0,
        (0.133, -0.01, 0.037, 31, 36, 0.143, 0.84),
        (0.133, -0.01, 0.032, 25, 33, 0.143, 0.84),
    ),
    (
        34.5,
        "cube",
        0.72,
        1.0,
        (0, 0, 0.162, 7, 20, 0.338, 0.97),
        (0, 0, 0.17, 14, 25, 0.253, 0.94),
    ),
    (
        35.65,
        "cube",
        1.87,
        1.0,
        (0, 0, 0.17, 19, 28, 0.211, 0.83),
        (0, 0, 0.17, 6, 40, 0.199, 0.8),
    ),
    (
        38.10,
        "cube",
        4.32,
        1.0,
        (0, 0, 0.168, 12, 21, 0.204, 0.81),
        (0, 0, 0.166, 27, 28, 0.163, 0.84),
    ),
    (
        39.5,
        "placed",
        35.12,
        0.25,
        (0, -0.027, 0.182, -8, 34, 1.269, 2.58),
        (0, -0.012, 0.173, 5, 31, 1.33, 2.59),
    ),
    (44.0,),
]


# Speed labels use the exact segment rate.
def speedtext(s):
    return ("%.2f" % s).rstrip("0").rstrip(".") + "×"


def ruler(d, f, t, cam, width):
    i = f.meta["push"]["step"]
    k = round(t * 500)
    if k <= i:
        return
    j = 19 + f.meta["record"]["push_index"]
    orig = f.world[i, j, :, 3].copy()
    cur = f.world[min(k, i + 180), j, :, 3].copy()
    for p in [orig, cur]:
        p[0] -= 0.036 if f.tag == "placed" else 0.042
        p[2] = 0.011
    a, b = project([orig, cur], cam, width, width) * 1080 / width
    if abs(a[1] - b[1]) < 3:
        return
    d.line([a, b], ACID, 4)
    for x, y in (a, b):
        d.line([(x - 10, y), (x + 10, y)], ACID, 4)
    x, y = b
    dr = 1 if b[1] > a[1] else -1
    if abs(b[1] - a[1]) > 33:
        d.poly([(x - 9, y - 18 * dr), (x + 9, y - 18 * dr), (x, y)], ACID)


def cover_frame(t, width=1080, proof=False, save=False):
    f, sim, cam, rate, progress = shot_at(t, SQUARE)
    fn = HERE / "build" / "social" / f"{round(t * FPS):05}.jpg"
    if not proof and save and fn.exists():
        im = Image.open(fn).convert("RGB")
    else:
        im = f.frame(
            sim,
            cam,
            width,
            width,
            1.0 if proof else 1.5,
            0 if proof else 1,
            1 if proof else int(os.environ.get("FILM_THREADS", "3")),
        )
        if save and not proof:
            im.save(fn, quality=97, subsampling=0)
    im = fade(im, 0.275, 0.339 if t < 39.5 else 0.395)
    d = Print(im, 1080)
    # Interlocking slashes and a single baseline identify the series.
    d.logo(52, 51, h=28)
    d.text(110, 65, "PiPER   /   MUJOCO", 27, PAPER, anchor="lm", mono=True, track=1.6)
    d.text(
        1025,
        65,
        speedtext(rate) if t < 39.5 else "SIMULATION",
        30,
        ACID,
        mono=True,
        anchor="rm",
    )
    label, main, sub, when = ("", "", "", 0.0)
    if t < 3:
        ruler(d, f, sim, cam, width)
        if t < 1.97:
            label = "DISTURBANCE"
            main = "Watch the E."
        else:
            label = "AFTER PLACEMENT"
            main = "E shifts 40.53 mm."
            when = 1.97
    elif t < 6:
        label = "WHILE E IS OUT OF PLACE"
        main = "The right arm places A."
        when = 3
    elif t < 10:
        label = "SECOND PASS"
        if t < 7.45:
            main = "The left arm returns."
            when = 6
        else:
            main = "It picks up E again."
            when = 7.45
    elif t < 12.5:
        label = "FINAL POSITION"
        main = "E lands 0.043 mm"
        sub = "from its target."
        when = 10
    elif t < 15.5:
        label = "ONE PYTHON POLICY"
        main = "3,658 bytes."
        sub = "No neural nets or demos."
        when = 12.5
    elif t < 19.50:
        label = "01   /   05      ARRANGEMENT"
        main = "Spell JEPA."
        when = 15.5
    elif t < 21.50:
        label = "02   /   05      RECOVERY"
        main = "J slips mid-reach."
        when = 19.5
        ruler(d, f, sim, cam, width)
    elif t < 24.5:
        label = "02   /   05      RECOVERY"
        main = "The gripper adjusts."
        when = 21.5
    elif t < 29.5:
        label = "03   /   05      MARKERS"
        main = "Stand both upright."
        when = 24.5
    elif t < 34.5:
        label = "04   /   05      EARBUD"
        main = "Seat the earbud."
        when = 29.5
    elif t < 39.5:
        label = "05   /   05      CUBE"
        main = "Turn one layer."
        when = 34.5
        if 35.68 < t < 38.1:
            angle = math.degrees(f.hinge[round(500 * sim)])
            d.text(1025, 147, f"{max(0.0, angle):.1f}°", 41, ACID, mono=True, anchor="rm")
    else:
        label = "HELD-OUT TRIALS PASSED"
        main = "2,500 / 2,500"
        sub = "500 per task. Zero solver warnings."
        when = 39.5
    lower = 0 if not sub else 54
    shift = 14 * (1 - ease((t - when) / 0.18)) if when else 0
    if t >= 39.5:
        d.text(53, 139, "Five tasks with state feedback", 43, PAPER, 600, anchor="lm")
    d.text(56, 870 - lower + shift, label, 26, ACID, anchor="lm", mono=True, track=1.45)
    if main == "Watch the E.":
        d.text(50, 954 + shift, "Watch the ", 88, PAPER, 700, anchor="lm")
        x = 50 + d.d.textlength("Watch the ", font=font(round(88 * d.q), 700)) / d.q
        d.text(x, 954 + shift, "E.", 88, LIME, 700, anchor="lm")
    else:
        size = 95 if t >= 39.5 else 77
        while font(round(size * d.q), 700).getlength(main) > width * 0.9:
            size -= 1
        d.text(51, 952 - lower + shift, main, size, PAPER, 700, anchor="lm")
    if sub:
        d.text(55, 978 + shift, sub, 42 if t >= 39.5 else 47, PAPER, 500, anchor="lm")
    d.rect(55, 1030, 1025, 1034, (205, 222, 230, 60))
    d.rect(55, 1030, 55 + 970 * clamp(t / 43.95), 1034, ACID)
    return im


def finish(name, seconds, w, h, compose, variant=0):
    pub = PUB
    pub.mkdir(exist_ok=True, parents=True)
    (HERE / "build" / "social").mkdir(exist_ok=True, parents=True)
    final = pub / (name + ".mp4")
    tmp = HERE / "build" / (name + ".mp4")
    track = HERE / "build" / (name + ".wav")
    if final.exists():
        print(final, "already rendered")
        return
    score(track, seconds, variant)
    proc = subprocess.Popen(
        movie_cmd(tmp, w, h, audio=track, crf=15, threads=1), stdin=subprocess.PIPE
    )
    t0 = time.monotonic()
    try:
        for i in range(seconds * FPS):
            im = compose(i / FPS)
            assert im.size == (w, h)
            proc.stdin.write(im.tobytes())
            if i % 90 == 0:
                print(name, i, round(time.monotonic() - t0, 2), flush=True)
            if i in (8, 74, 125, 220, 344, 692, 885, 1101, 1250):
                im.save(HERE / "preview" / f"{name}-{i}.jpg", quality=94, subsampling=0)
    finally:
        proc.stdin.close()
        status = proc.wait()
        if status:
            raise RuntimeError(status)
    verify_video(tmp, seconds * FPS, w, h)
    tmp.replace(final)
    print(final, final.stat().st_size, flush=True)


def square():
    finish(
        "watch-the-e",
        44,
        1080,
        1080,
        lambda t: cover_frame(t, 1080, False, os.environ.get("FILM_CACHE") == "1"),
    )


if __name__ == "__main__":
    square()
