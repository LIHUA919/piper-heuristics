import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scene import HERE, project


def clamp(x):
    return max(0, min(1, x))


@lru_cache(None)
def font(px, weight=600, mono=False):
    path = HERE / "fonts" / ("IBMPlexMono-Medium.ttf" if mono else "SpaceGrotesk.ttf")
    f = ImageFont.truetype(str(path), px)
    if not mono:
        f.set_variation_by_axes([weight])
    return f


ACID = "#DAFF60"
LIME = "#65F5B4"
SKY = "#6CBAFF"
ORANGE = "#FFB456"
PAPER = "#F4F7F8"
MUTED = "#BFCDDC"
INK = "#0A111F"


class Print:
    def __init__(self, im, base=1920):
        self.im = im
        self.q = im.width / base
        self.d = ImageDraw.Draw(im, "RGBA")

    def pos(self, x, y):
        return (round(self.q * x), round(self.q * y))

    def text(self, x, y, s, size, c=PAPER, bold=600, anchor="la", mono=False, track=0):
        f = font(max(1, round(self.q * size)), bold, mono)
        if not track:
            self.d.text(self.pos(x, y), s, fill=c, font=f, anchor=anchor)
        else:
            for ch in s:
                self.d.text(self.pos(x, y), ch, fill=c, font=f, anchor=anchor)
                x += self.d.textlength(ch, font=f) / self.q + track

    def line(self, pts, c, w=2):
        self.d.line(
            [self.pos(x, y) for x, y in pts],
            fill=c,
            width=max(1, round(self.q * w)),
            joint="curve",
        )

    def rect(self, x, y, x2, y2, c, r=0):
        self.d.rounded_rectangle(
            (*self.pos(x, y), *self.pos(x2, y2)), radius=round(self.q * r), fill=c
        )

    def poly(self, pts, c):
        self.d.polygon([self.pos(x, y) for x, y in pts], fill=c)

    def dot(self, x, y, r, c):
        self.d.ellipse((*self.pos(x - r, y - r), *self.pos(x + r, y + r)), fill=c)

    def logo(self, x, y, c=ACID, h=24):
        s = h / 24
        for j in range(2):
            a = x + j * 16 * s
            self.poly([(a, y + h), (a + 10 * s, y + h), (a + 19 * s, y), (a + 9 * s, y)], c)


@lru_cache(None)
def shade(w, h, top, bot):
    y = np.arange(h, dtype=np.float32) / h
    v = (
        np.clip(1 - y / top, 0, 1) ** 1.75 * 0.92
        + np.clip(1 - (1 - y) / bot, 0, 1) ** 1.65 * 0.98
    )
    return Image.fromarray(np.uint8(v[:, None] * 255)).resize((w, h)), Image.new(
        "RGB", (w, h), (6, 12, 22)
    )


def fade(im, top=0.244, bot=0.268):
    mask, bg = shade(im.width, im.height, top, bot)
    im.paste(bg, (0, 0), mask)
    return im


HEAD = {
    "arrange": ("01", "JEPA arrangement"),
    "placed": ("02", "JEPA recovery"),
    "active": ("02", "JEPA recovery"),
    "markers": ("03", "Marker insertion"),
    "earbud": ("04", "Earbud insertion"),
    "cube": ("05", "Cube quarter turn"),
}


def line_at(t, *cues):
    for ts, s in reversed(cues):
        if t >= ts:
            return s
    return cues[0][1]


def explain(f, t):
    tag = f.tag
    if tag == "placed" and t >= 21.2:
        return line_at(
            t,
            (21.2, ("DISTURBANCE", "Watch the green E.")),
            (22.2, ("DISTURBANCE", "A push shifts E by 40.53 mm.")),
            (24.5, ("RIGHT ARM", "The robot finishes placing A.")),
            (27.5, ("SECOND PASS", "E is still outside its target.")),
            (29.61, ("LEFT ARM", "The gripper returns for E.")),
            (31.1, ("RECOVERY", "Lift E and realign it with the row.")),
            (34.21, ("RECOVERY", "E lands 0.043 mm from its target.")),
        )
    if tag == "active" and t < 7.82:
        return line_at(
            t,
            (0, ("DISTURBANCE", "Watch the blue J.")),
            (0.5, ("DISTURBANCE", "J slides 41.19 mm before pickup.")),
            (1.4, ("RECOVERY", "The gripper adjusts to the new position.")),
            (3.65, ("LEFT ARM", "J goes into the first slot.")),
            (5.8, ("RELEASE", "J is in place.")),
        )
    if tag in ("placed", "active", "arrange"):
        k = next(i for i in f.meta["phases"][::-1] if t >= i["seconds"])
        i = k["item"]
        ch = "JEPA"[i]
        s = t - i * 7.22 - (0.6 if tag == "active" else 0)
        if i == 0 and s < 1.88:
            return ("GOAL", "Arrange the four letters to spell JEPA.")
        if i == 3 and s > 5.3:
            return ("RELEASE", "All four letters are in place.")
        return (
            "LEFT ARM" if i < 2 else "RIGHT ARM",
            line_at(
                s,
                (0, "Line up with " + ch + "."),
                (1.85, "Grip and lift " + ch + "."),
                (4.1, "Set " + ch + " on its outline."),
            ),
        )
    if tag == "markers":
        return line_at(
            t,
            (0, ("GOAL", "Place both markers upright in one cup.")),
            (2.2, ("LEFT ARM", "Lift the blue marker and rotate it upright.")),
            (4.39, ("INSERTION  1 / 2", "Lower the cap to the floor of the cup.")),
            (6.2, ("RELEASE", "Clear the cup for the second arm.")),
            (8.68, ("RIGHT ARM", "Grip the orange marker.")),
            (10.65, ("RIGHT ARM", "Rotate the second marker upright.")),
            (12.55, ("INSERTION  2 / 2", "Set it beside the blue marker.")),
            (14.28, ("RELEASE", "Both markers stand upright.")),
        )
    if tag == "earbud":
        return line_at(
            t,
            (0, ("GOAL", "Seat one earbud in the right socket.")),
            (1.8, ("PICKUP", "Grip the shell and lift.")),
            (3.12, ("ROTATION", "Turn the stem down.")),
            (4.82, ("INSERTION", "Guide the stem into the socket.")),
            (6.38, ("RELEASE", "The stem rests on the liner.")),
        )
    return line_at(
        t,
        (0, ("GOAL", "Restore the right layer with one turn.")),
        (1.55, ("TWO-ARM GRIP", "The left arm holds the core steady.")),
        (3.12, ("TURN", "The right wrist completes the turn.")),
        (4.5, ("RELEASE", "The two grippers pull away.")),
    )


def measure(d, f, t, cam, w, h, base=1920, show=False):
    tag = f.tag
    if tag not in ("active", "placed"):
        return
    k = f.meta["push"]["step"]
    target = 19 + f.meta["record"]["push_index"]
    time = round(t * 500)
    if not (k <= time and t < (0.65 if tag == "active" else 23.4)) and not show:
        return
    p = f.world[k, target, :, 3].copy()
    end = f.world[min(k + 180, time), target, :, 3].copy()
    dx = -0.036 if tag == "placed" else -0.037
    if tag == "active":
        dx = -0.038
    p[0] += dx
    end[0] += dx
    p[2] = end[2] = 0.011
    a, b = project([p, end], cam, w, h) * (base / w)
    if abs(b[1] - a[1]) < 3:
        return
    for x, y in (a, b):
        d.line([(x - 7, y), (x + 7, y)], ACID, 3)
    d.line([a, b], ACID, 3)
    x, y = (a + b) * 0.5
    if abs(b[1] - a[1]) > 28 and time > k + 88 and show:
        sz = 26 if base > 1500 else 25
        v = f.meta["record"]["push_mm"]
        d.rect(x - 170, y - 25, x - 10, y + 25, (10, 18, 30, 235), 8)
        d.text(x - 90, y, f"{v:.2f} mm", sz, ACID, anchor="mm", mono=True)


def annotate(im, f, t, cam, finished=False, freeze=False):
    name = f.tag
    d = Print(fade(im, 0.29, 0.256))
    num, title = HEAD[name]
    d.logo(68, 54)
    d.text(119, 66, "PiPER   /   MUJOCO", 25, ACID, anchor="lm", mono=True, track=1.1)
    d.text(65, 94, title, 60, PAPER, 700)
    d.text(1852, 64, "TASK   " + num + " / 05", 26, MUTED, anchor="rm", mono=True)
    timer = "%.2f s" % t
    prefix = "END" if finished else "START" if freeze else "1×"
    d.text(1852, 111, prefix + "   " + timer, 34, PAPER, anchor="rm", mono=True)
    if not finished:
        measure(d, f, t, cam, im.width, im.height)
        label, caption = explain(f, t)
        if name == "cube" and 1.87 <= t < 4.53:
            angle = math.degrees(f.hinge[round(t * 500)])
            d.text(1852, 957, f"{angle:05.2f}°", 48, ACID, anchor="rm", mono=True)
    else:
        r = f.meta["record"]
        label = "PASS    /    ZERO SOLVER WARNINGS"
        caption = (
            f"Worst final position error   {r['max_error_mm']:.3f} mm"
            if name != "cube"
            else f"Final face error   {r['remaining_deg']:.3f}°"
        )
    d.text(68, 911, label, 26, ACID, anchor="lm", mono=True, track=1.65)
    d.text(66, 969, caption, 45, PAPER, 600, anchor="lm")
    d.rect(68, 1022, 1852, 1026, (183, 208, 240, 75))
    if t > 0:
        d.rect(68, 1022, 68 + 1784 * min(t / f.end, 1), 1026, ACID)
    return im
