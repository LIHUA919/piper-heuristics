"""Two JEPA traces, with a time-aligned readout derived from the 500 Hz samples."""

import os
from functools import lru_cache

import numpy as np
from hud import ACID, INK, LIME, MUTED, PAPER, SKY, Print, clamp, fade, font
from PIL import Image
from social import finish, ruler, shot_at, source, speedtext

BREAKDOWN = [
    (0, "placed", 21.802, 0.2, (0, -0.098, 0.017, 0, 69, 0.422, 1.1), None),
    (
        3,
        "placed",
        22.402,
        1.5,
        (-0.002, -0.076, 0.044, -10, 46, 0.497, 1.32),
        (-0.004, -0.101, 0.034, -5, 53, 0.46, 1.21),
    ),
    (
        7,
        "placed",
        28.402,
        1,
        (-0.011, -0.114, 0.043, 11, 46, 0.426, 1.19),
        (-0.03, -0.135, 0.044, 21, 39, 0.345, 1.08),
    ),
    (
        10,
        "placed",
        31.402,
        0.5,
        (-0.03, -0.141, 0.06, -22, 31, 0.369, 0.96),
        (-0.019, -0.118, 0.046, -11, 44, 0.391, 1.03),
    ),
    (
        14,
        "placed",
        33.402,
        0.5,
        (-0.014, -0.118, 0.029, 9, 40, 0.4, 1.15),
        (0, -0.107, 0.013, 1, 57, 0.414, 1.16),
    ),
    (
        17,
        "placed",
        34.902,
        1,
        (0, -0.107, 0.013, 1, 57, 0.414, 1.16),
        (0, -0.107, 0.01, 0, 72, 0.394, 1.16),
    ),
    (18.5, "active", 0, 0.2, (-0.06, 0.029, 0.015, 0, 62, 0.305, 1.05), None),
    (
        21.5,
        "active",
        0.6,
        0.25,
        (-0.053, 0.045, 0.068, 59, 16, 0.241, 1.03),
        (-0.052, 0.047, 0.072, 66, 14, 0.252, 1.03),
    ),
    (
        23.5,
        "active",
        1.10,
        0.2,
        (-0.052, 0.047, 0.072, 66, 14, 0.252, 1.03),
        (-0.047, 0.049, 0.067, 70, 13, 0.247, 1.03),
    ),
    (
        26.5,
        "active",
        1.70,
        0.75,
        (-0.049, 0.054, 0.052, 26, 32, 0.227, 0.93),
        (-0.053, 0.052, 0.053, 12, 29, 0.242, 0.95),
    ),
    (
        28.5,
        "active",
        3.2,
        1,
        (-0.063, -0.028, 0.059, 6, 40, 0.392, 1.14),
        (-0.076, -0.079, 0.044, -8, 52, 0.399, 1.14),
    ),
    (
        32,
        "active",
        6.7,
        7.5,
        (0, -0.052, 0.041, -4, 52, 0.529, 1.38),
        (0, -0.074, 0.037, 4, 58, 0.489, 1.33),
    ),
    (35,),
]
CARDS = [
    (
        0,
        "E gets pushed.",
        "The green E is in place. A 110 ms push knocks it off target.",
        "shift",
    ),
    (
        3,
        "First, finish A.",
        "The right arm finishes placing A while E stays out of line.",
        "row",
    ),
    (
        7,
        "Check the row.",
        "The policy checks the row again. A Y offset of 10 mm or more triggers a new pickup.",
        "row",
    ),
    (
        10,
        "Lift E again.",
        "The first lift no longer counts. The gripper must lift E at least 50 mm with both fingers.",
        "lift",
    ),
    (
        14,
        "Correct the drop.",
        "A final check above the target corrects for slip in the grip.",
        "drop",
    ),
    (
        16.7,
        "Back in place.",
        "E settles 0.043 mm from its target. The largest error is 0.064 mm.",
        "drop",
    ),
    (
        18.5,
        "J moves early.",
        "In a separate trial, J slides as the left gripper approaches.",
        "shift",
    ),
    (
        21.5,
        "Check the shift.",
        "The policy compares the new position of J with its starting point.",
        "shift",
    ),
    (
        23.5,
        "Aim again.",
        "J shifted more than 10 mm. The gripper moves to the new grasp point.",
        "gap",
    ),
    (26.5, "Grasp the J.", "Both fingers close on the long stroke of J.", "j_lift"),
    (
        28.5,
        "Place the J.",
        "The arm rotates J to match its outline and sets it down.",
        "j_drop",
    ),
    (
        32,
        "Finish the row.",
        "The other letters follow. The largest final error is 0.060 mm.",
        "count",
    ),
]


def card(t):
    return next(c for c in reversed(CARDS) if t >= c[0])


@lru_cache(maxsize=16)
def series(tag, key):
    f = source(tag)
    w = f.world
    ix = f.meta["record"]["push_index"]
    ii = f.meta["record"]["push_step"]
    p = w[:, 19 + ix, :, 3]
    g = np.array(f.meta["goals"])
    norm = lambda v: np.linalg.norm(v, axis=1) * 1000
    if key == "shift":
        z = norm(p[:, :2] - p[ii, :2])
        z[:ii] = 0
        if tag == "placed":
            return "E DISPLACEMENT", z, 21.802, 22.402, 50, None, 2
        return "J DISPLACEMENT", z, 0, 1.1, 50, 10, 2
    if key == "row":
        return "E OFFSET ALONG Y", np.abs(p[:, 1] - g[ix, 1]) * 1000, 21.86, 31.402, 50, 10, 2
    if key in ("lift", "j_lift"):
        lift = np.maximum(0, 1000 * (p[:, 2] - p[0, 2]))
        if key == "lift":
            return "E LIFT HEIGHT", lift, 30.7, 33.402, 108, 50, 2
        return "J LIFT HEIGHT", lift, 1.7, 3.2, 108, 50, 2
    if key == "gap":
        goal = p[:, :2] + w[:, 19 + ix, :2, :2] @ g[ix, 3:5]
        grip = w[:, 8:10, :2, 3].mean(1)
        return "GRIPPER TO GRASP POINT  /  XY", norm(grip - goal), 1.04, 1.70, 50, None, 3
    if key == "drop":
        return "E TO TARGET  /  3D", norm(p - g[ix, :3]), 33.0, 36.45, 103, None, 3
    if key == "j_drop":
        return "J TO TARGET  /  3D", norm(p - g[ix, :3]), 3.2, 6.7, 220, None, 3
    delta = np.linalg.norm(w[:, 19:23, :, 3] - g[None, :, :3], axis=2)
    return "LETTERS WITHIN 6 MM", (delta <= 0.006).sum(1), 6.7, 29.2, 4, None, 0


def drawplot(d, f, key, sim, accent):
    title, values, t0, t1, rng, threshold, dec = series(f.tag, key)
    i = min(round(t1 * 500), max(round(t0 * 500), round(sim * 500)))
    i = min(i, len(values) - 1)
    live = values[i]
    lo = round(t0 * 500)
    hi = round(t1 * 500)
    yb = 918
    yt = 732
    xl = 73
    xr = 765
    sy = lambda y: yb - (yb - yt) * clamp(y / rng)
    sx = lambda k: xl + (xr - xl) * clamp((k - lo) / (hi - lo))
    d.text(xl, 585, title, 26, MUTED, anchor="lm", mono=True, track=0.8)
    value = f"{live:.{dec}f}" if dec else str(int(live))
    d.text(xl - 2, 657, value + (" mm" if dec else " / 4"), 64, accent, 700, "lm", mono=True)
    for x0 in np.linspace(xl, xr, 8):
        d.line([(x0, yt), (x0, yb)], (89, 117, 141, 57), 1.6)
    for y in np.linspace(yt, yb, 5):
        d.line([(xl, y), (xr, y)], (91, 121, 148, 75), 1.6)
    ids = np.unique(np.arange(lo, i + 1, max(1, int((hi - lo) / 450))).tolist() + [i])
    curve = [(sx(k), sy(values[k])) for k in ids]
    if len(curve) > 1:
        d.poly(curve + [(sx(i), yb), (xl, yb)], (77, 147, 177, 50))
        d.line(curve, accent, 5)
    if threshold:
        yy = sy(threshold)
        for x in range(xl, xr, 18):
            d.line([(x, yy), (x + 8, yy)], (245, 245, 222, 167), 2.2)
        d.text(xr - 4, yy - 20, f"{threshold} mm", 22, PAPER, anchor="rm", mono=True)
    x, y = curve[-1]
    d.dot(x, y, 12, INK)
    d.dot(x, y, 7, accent)
    d.text(xl, 956, f"{t0:.2f} s", 24, MUTED, anchor="lm", mono=True)
    d.text(xr, 956, f"{t1:.2f} s", 24, MUTED, anchor="rm", mono=True)


def wrap(d, txt, start, x, size, maxlen, step, color=MUTED):
    a = ""
    f = font(round(size * d.q), 500)
    for token in txt.split():
        nxt = (a + " " + token).strip()
        if f.getlength(nxt) / d.q > maxlen:
            d.text(x, start, a, size, color, 500, anchor="lm")
            start += step
            a = token
        else:
            a = nxt
    d.text(x, start, a, size, color, 500, anchor="lm")
    return start


def panel(t, w=1920, proof=False):
    factor = w / 1920
    size = round(1080 * factor)
    board = Image.new("RGB", (w, size), "#091321")
    d = Print(board)
    if t >= 35:
        return end_pair(t, board, proof)
    f, sim, cam, rate, u = shot_at(t, BREAKDOWN)
    one = f.tag == "placed"
    accent = LIME if one else SKY
    time, title, desc, key = card(t)
    quality = 0 if proof else 1
    im = f.frame(
        sim,
        cam,
        size,
        size,
        1 if proof else 1.33,
        quality,
        1 if proof else int(os.environ.get("FILM_THREADS", "3")),
    )
    fade(im, 0.19, 0.18)
    g = Print(im, 1080)
    if t < 3 or 18.5 <= t < 21.5:
        ruler(g, f, sim, cam, size)
    g.text(52, 63, "MUJOCO    /    " + f"{sim:05.2f} s", 29, PAPER, mono=True, anchor="lm")
    g.text(1029, 63, speedtext(rate), 32, ACID, mono=True, anchor="rm")
    it = round(sim * 500)
    jj = f.meta["record"]["push_index"]
    if f.mask[it, jj] in (3, 12):
        g.dot(62, 1013, 8, accent)
        g.text(87, 1013, "TWO-FINGER CONTACT", 26, PAPER, mono=True, anchor="lm", track=1.1)
    board.paste(im, (w - size, 0))
    d.logo(72, 50, h=28)
    d.text(
        129, 65, "JEPA   /   DISTURBANCE RECOVERY", 27, PAPER, mono=True, anchor="lm", track=1
    )
    d.line([(71, 136), (765, 136)], (152, 181, 199, 112), 1.5)
    d.text(
        72,
        205,
        "01   AFTER PLACEMENT" if one else "02   BEFORE PICKUP",
        29,
        accent,
        mono=True,
        anchor="lm",
        track=1.25,
    )
    sz = 76
    while font(round(sz * d.q), 700).getlength(title) > d.q * 694:
        sz -= 1
    d.text(68, 301, title, sz, PAPER, 700, "lm")
    last = wrap(d, desc, 393, 72, 36, 694, 48)
    assert last <= 538, (last, title)
    drawplot(d, f, key, sim, accent)
    d.line([(71, 1020), (765, 1020)], (157, 176, 198, 85), 4)
    d.line([(71, 1020), (71 + 694 * clamp(t / 35), 1020)], accent, 4)
    return board


def end_pair(t, board, proof):
    w, h = board.size
    d = Print(board)
    d.logo(72, 49, h=28)
    d.text(129, 64, "JEPA   /   HELD-OUT RESULTS", 28, PAPER, mono=True, anchor="lm", track=1.1)
    d.text(1848, 64, "MUJOCO     /     0.1×", 26, MUTED, mono=True, anchor="rm")
    d.text(66, 192, "500 / 500", 106, ACID, 700, "lm")
    d.text(608, 197, "disturbance trials passed", 64, PAPER, 600, "lm")
    for i, tag in enumerate(("placed", "active")):
        f = source(tag)
        sim = (21.762 if not i else 0.054) + (t - 35) * 0.1
        cam = (
            (0, -0.099, 0.019, 0, 69, 0.305, 1.16)
            if not i
            else (-0.012, 0.022, 0.011, 0, 63, 0.281, 1.07)
        )
        width = round(870 * w / 1920)
        height = round(494 * w / 1920)
        im = f.frame(
            sim,
            cam,
            width,
            height,
            1 if proof else 1.28,
            0 if proof else 1,
            1 if proof else int(os.environ.get("FILM_THREADS", "3")),
        )
        x = 72 + 906 * i
        board.paste(im, d.pos(x, 302))
        d.text(x, 868, "260" if not i else "240", 64, LIME if not i else SKY, 700, "lm")
        d.text(
            x + 150, 870, "after placement" if not i else "before pickup", 47, PAPER, 600, "lm"
        )
    d.text(72, 987, "Worst final position error   0.131 mm", 33, MUTED, 500, "lm")
    d.text(1848, 987, "0 solver warnings", 33, MUTED, 500, "rm")
    return board


if __name__ == "__main__":
    finish("jepa-recovery-explained", 40, 1920, 1080, panel, 1)
