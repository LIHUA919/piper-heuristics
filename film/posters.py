"""Original titles over the same held-out rigid-body poses. For GitHub and X."""

import os
import subprocess

import numpy as np
from hud import ACID, LIME, MUTED, PAPER, Print, fade, font
from PIL import Image
from scene import HERE
from social import PUB, SQUARE, shot_at, source


def banner(cam=None, t=31.70, w=1280, proof=False):
    cam = cam or (-0.158, -0.119, 0.055, 8, 40, 0.35, 1.18)
    h = w // 2
    im = source("placed").frame(
        t,
        cam,
        w,
        h,
        1 if proof else 2,
        0 if proof else 1,
        1 if proof else int(os.getenv("FILM_THREADS", "3")),
    )
    x = np.linspace(0, 1, w)
    f = np.clip((x - 0.305) / 0.28, 0, 1)
    alpha = np.round(255 * (1 - 0.998 * (f * f * (3 - 2 * f))))
    mask = Image.fromarray(alpha[None, :].astype("u1")).resize((w, h))
    im.paste(Image.new("RGB", (w, h), "#081320"), (0, 0), mask)
    d = Print(im, 1280)
    d.logo(71, 79, ACID, 28)
    d.text(127, 93, "PiPER   /   MUJOCO", 25, PAPER, mono=True, anchor="lm", track=1.36)
    d.text(64, 230, "Five tasks.", 91, PAPER, 700, "lm")
    d.text(64, 330, "3,658 bytes.", 90, ACID, 700, "lm")
    d.text(71, 466, "2,500 / 2,500", 46, PAPER, 700, "lm")
    d.text(72, 526, "held-out trials passed", 34, MUTED, 500, "lm")
    return im


def post_square(w=1080, proof=False):
    im = source("placed").frame(
        31.55,
        (-0.009, -0.131, 0.045, 11, 40, 0.436, 1.16),
        w,
        w,
        1 if proof else 1.65,
        0 if proof else 1,
        1 if proof else int(os.getenv("FILM_THREADS", "3")),
    )
    fade(im, 0.282, 0.407)
    d = Print(im, 1080)
    d.logo(53, 59, ACID, 28)
    d.text(111, 73, "PiPER   /   MUJOCO", 27, PAPER, mono=True, anchor="lm", track=1.4)
    d.text(1027, 73, "SIMULATION", 26, MUTED, mono=True, anchor="rm")
    d.text(52, 822, "Watch the ", 92, PAPER, 700, "lm")
    x = 52 + d.d.textlength("Watch the ", font=font(round(d.q * 92), 700)) / d.q
    d.text(x, 822, "E.", 92, LIME, 700, "lm")
    d.text(56, 932, "Five tasks in 3,658 bytes of Python.", 45, PAPER, 500, "lm")
    d.rect(56, 1006, 1026, 1011, ACID)
    return im


def loop_frame(i, w=896):
    t = i / 10
    h = w // 2
    frame = HERE / "build" / "social" / f"{3 * i:05}.jpg"
    if frame.is_file():
        photo = Image.open(frame).resize((h, h), Image.Resampling.LANCZOS)
    else:
        f, sim, cam, rate, _ = shot_at(t, SQUARE)
        photo = f.frame(sim, cam, h, h, 1.5, 1, 2)
    im = Image.new("RGB", (w, h), "#09131f")
    im.paste(photo, (h, 0))
    d = Print(im, 896)
    d.logo(31, 29, ACID, 16)
    d.text(65, 37, "JEPA   /   RECOVERY", 15, PAPER, mono=True, anchor="lm", track=1.3)
    label = "AFTER PLACEMENT"
    lines = ["Watch", "the E."]
    notes = ["The green E is already", "in its slot."]
    speed = "0.2×"
    if t >= 1.9:
        label = "DISTURBANCE"
        lines = ["E shifts", "40.53 mm."]
        notes = ["A 110 ms push moves E", "out of the row."]
    if t >= 3.0:
        label = "RIGHT ARM"
        lines = ["Finish", "placing A."]
        notes = ["The green E stays", "out of line."]
        speed = "1.5×"
    if t >= 6.0:
        label = "SECOND PASS"
        lines = ["Return", "for E."]
        notes = ["The left arm picks E up", "a second time."]
    if t >= 10.0:
        label = "FINAL POSITION"
        lines = ["0.043 mm", "from target."]
        notes = ["All four letters pass", "the pose checks."]
        speed = "0.5×"
    d.text(32, 107, label, 16, ACID, mono=True, anchor="lm", track=0.9)
    for k, s in enumerate(lines):
        d.text(
            28,
            175 + k * 61,
            s,
            58,
            LIME if k == 1 and t < 1.9 or t >= 10 and k == 0 else PAPER,
            700,
            "lm",
        )
    for k, s in enumerate(notes):
        d.text(31, 318 + k * 30, s, 23, MUTED, 500, "lm")
    d.text(31, 405, "MUJOCO", 15, MUTED, mono=True, anchor="lm", track=0.8)
    d.text(413, 405, speed, 18, PAPER, mono=True, anchor="rm")
    d.rect(0, 444, 448, 447, (77, 92, 110))
    d.rect(0, 444, 448 * i / 124, 447, ACID)
    return im


def posters():
    PUB.mkdir(exist_ok=True, parents=True)
    banner().save(PUB / "github-preview.jpg", quality=96, subsampling=0)
    post_square().save(PUB / "x-cover.jpg", quality=96, subsampling=0)
    w = 896
    scratch = HERE / "build" / "gif"
    scratch.mkdir(exist_ok=True, parents=True)
    for i in range(125):
        loop_frame(i, w).save(scratch / f"{i:03}.png", compress_level=2)
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-filter_complex_threads",
            "1",
            "-threads",
            "1",
            "-framerate",
            "10",
            "-i",
            str(scratch / "%03d.png"),
            "-filter_complex",
            "split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
            "-threads",
            "1",
            "-loop",
            "0",
            str(PUB / "jepa-recovery.gif"),
        ],
        check=True,
    )
    print("Generated GitHub and X previews", flush=True)


if __name__ == "__main__":
    posters()
