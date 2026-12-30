"""Render-only model for the rigid transforms exported by capture.py. Units mm."""

import ctypes as ct
import json
import math
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import mapbox_earcut as earcut
import numpy as np
from capture import HERE, env
from PIL import Image
from shapely.affinity import rotate, translate
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from sim import letters

I = np.eye(3)


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.roll(np.roll(np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), axis, 0), axis, 1)


def norm(x):
    return x / np.maximum(1e-12, np.linalg.norm(x, axis=-1, keepdims=True))


def mat(c, t=1):
    return tuple(bytes.fromhex(c)) + (t,)


def normal(v):
    q = norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]))
    return np.repeat(q[:, None, :], 3, axis=1)


def smoothed(v):
    tri = normal(v).reshape(-1, 3)
    pts = v.reshape(-1, 3).round(4)
    _, ix = np.unique(pts, axis=0, return_inverse=True)
    m = ix.max() + 1
    n = norm(np.stack([np.bincount(ix, weights=x, minlength=m) for x in tri.T], axis=-1))[ix]
    return np.where((n * tri).sum(1, keepdims=True) > 0.82, n, tri).reshape(v.shape)


@lru_cache(None)
def cad(name):
    path = HERE / "assets" / name
    if name.endswith(".obj"):
        v = []
        n = []
        f = []
        for line in path.read_bytes().splitlines():
            if line.startswith(b"v "):
                v.append(line[2:])
            if line.startswith(b"vn "):
                n.append(line[3:])
            if line.startswith(b"f "):
                f.append(line[2:])
        a = np.fromstring(b" ".join(v), dtype=float, sep=" ").reshape(-1, 3)
        b = np.fromstring(b" ".join(n), dtype=float, sep=" ").reshape(-1, 3)
        j = (
            np.fromstring(b" ".join(f).replace(b"//", b" "), dtype=int, sep=" ").reshape(
                -1, 3, 2
            )
            - 1
        )
        return a[j[:, :, 0]] * 1000, b[j[:, :, 1]]
    t = np.fromfile(
        path, dtype=[("n", "f4", (3,)), ("v", "f4", (3, 3)), ("attr", "u2")], offset=84
    )
    v = t["v"].astype(float) * 1000
    if name in ("link7.stl", "link8.stl"):
        v = v[np.min(np.abs(v[:, :, 1]), axis=1) > 54]
    return v, smoothed(v)


ivory = mat("e6eced")
steel = mat("8593a1", 3)
coal = mat("314054", 2)
rubber = mat("212c39", 0)
ink = mat("11151f", 0)
accent = mat("dbfc5b", 2)
bodies = dict(
    gray_mat=ivory,
    light_gray_mat=mat("dee6e8"),
    light_medium_gray_mat=mat("c0cdd4"),
    medium_gray_mat=mat("687887"),
    dark_gray_mat=coal,
    darker_gray_mat=mat("233243"),
    darkest_gray_mat=mat("222f42"),
    red_mat=mat("fc673e"),
    orange_mat=mat("f79349"),
    blue_mat=mat("2976d9"),
    gray=ivory,
    black_mat=rubber,
    light_blue=mat("899cad"),
)
paints = [mat("368aff", 2), mat("45e4a1", 2), mat("ff5b46", 2), mat("ffca3b", 2)]


def pieces(g):
    if g.is_empty:
        return []
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def roundbox(w, h, r):
    r = min(w * 0.4999, h * 0.4999, r)
    return (
        box(-w * 0.5 + r, -h * 0.5 + r, w * 0.5 - r, h * 0.5 - r).buffer(r, quad_segs=6)
        if r
        else box(-w * 0.5, -h * 0.5, w * 0.5, h * 0.5)
    )


def shape3d(shape, h, bevel):
    # Extrude the union of the true stroke footprints. Polygon holes are preserved.
    for poly in pieces(shape):
        if not isinstance(poly, Polygon) or poly.area < 1.0e-6:
            continue
        poly = orient(poly, sign=1)
        rings = [np.array(r.coords[:-1]) for r in (poly.exterior, *poly.interiors)]
        allpoints = np.vstack(rings)
        n = len(allpoints)
        outward = []
        idx = []
        q = 0
        for p in rings:
            e = norm(np.roll(p, -1, 0) - p)
            e = np.column_stack((e[:, 1], -e[:, 0]))
            ns = norm(e + np.roll(e, 1, 0))
            outward.append(ns)
            idx.extend(q + np.roll(np.arange(len(p)), -1))
            q += len(p)
        nxt = np.array(idx)
        ix = np.arange(n)
        nxy = np.vstack(outward)
        diff = allpoints[nxt] - allpoints
        a = norm(diff)
        L = np.maximum(0.7, (nxy * np.column_stack((a[:, 1], -a[:, 0]))).sum(1))
        ends = np.cumsum([len(p) for p in rings], dtype=np.uint32)
        tops = allpoints - nxy * (bevel / L[:, None])
        adj = earcut.triangulate_float64(tops, ends).reshape(-1, 3)

        def points(xy, z):
            return np.column_stack((xy, np.full(n, z)))

        for sign in (-1, 1):
            pts = points(tops, sign * h * 0.5)
            yield pts[adj], np.tile([0, 0, sign], (len(adj), 3, 1))
        ids = np.vstack((np.stack((ix, nxt, n + nxt), 1), np.stack((ix, n + nxt, n + ix), 1)))
        if bevel:
            layers = []
            for sign, arcs in [
                (-1, np.linspace(math.pi / 2, 0, 4)),
                (1, np.linspace(0, math.pi / 2, 4)),
            ]:
                for ang in arcs:
                    p = points(
                        allpoints - nxy * (bevel * (1 - math.cos(ang)) / L[:, None]),
                        sign * (h * 0.5 - bevel + bevel * math.sin(ang)),
                    )
                    normals = points(nxy * math.cos(ang), sign * math.sin(ang))
                    layers.append((p, normals))
            for (p0, n0), (p1, n1) in zip(layers, layers[1:]):
                yield np.vstack((p0, p1))[ids], np.vstack((n0, n1))[ids]
        else:
            p = np.vstack((points(allpoints, -h / 2), points(allpoints, h / 2)))[ids]
            yield p, normal(p)


class Scene:
    def __init__(self, tag):
        self.mesh = []
        self.ids = []
        self.colors = []
        self.tag = tag
        self.meta = json.loads((HERE / f"traces/{tag}.json").read_text())
        self.je = tag in ("placed", "active", "arrange")
        self.bud = tag == "earbud"
        self.pen = tag == "markers"
        self.xml = ET.parse(env.PIPER)
        self.make_arms()
        if self.je:
            self.glyphs()
        elif self.bud:
            self.earphones()
        elif self.pen:
            self.pens()
        else:
            self.block()
        self.mesh = np.ascontiguousarray(np.vstack(self.mesh), dtype="f4")
        self.ids = np.ascontiguousarray(np.concatenate(self.ids), dtype="i4")
        self.colors = np.ascontiguousarray(np.vstack(self.colors), dtype="f4")
        assert self.mesh.shape == (len(self.ids), 3, 6)

    def add(self, body, paint, v, n=None, pos=(0, 0, 0), R=I):
        if len(v) == 0:
            return
        vert = (np.asarray(v) @ R.T + np.array(pos)) * 0.001
        ns = normal(vert) if n is None else n @ R.T
        self.mesh.append(np.concatenate((vert, ns), axis=2).astype("f4"))
        self.ids.append(np.full(len(vert), body, dtype="i4"))
        self.colors.append(np.tile(paint, (len(vert), 1)).astype("f4"))

    def solid(self, b, c, shape, h, pos, bv=0, R=I):
        for v, n in shape3d(shape, h, bv):
            self.add(b, c, v, n, pos, R)

    def box(self, b, c, pos, size, r=0, bv=0, R=I):
        self.solid(b, c, roundbox(size[0], size[1], r), size[2], pos, bv, R)

    def cyl(self, b, c, pos, rad, h, bv=0, R=I, seg=12):
        self.solid(b, c, Point(0, 0).buffer(rad, quad_segs=seg), h, pos, bv, R)

    def ball(self, b, c, pos, size, R=I):
        a, t = np.meshgrid(
            np.linspace(0, 2 * math.pi, 49), np.linspace(-math.pi / 2, math.pi / 2, 25)
        )
        v = np.stack(
            (np.cos(a) * np.cos(t), np.sin(a) * np.cos(t), np.sin(t)), axis=-1
        ).reshape(-1, 3)
        q = np.arange(len(v)).reshape(t.shape)[:-1, :-1].ravel()
        ix = np.vstack((np.array([q, q + 1, q + 50]).T, np.array([q + 50, q + 49, q]).T))
        self.add(b, c, (v * size)[ix], norm(v / np.array(size))[ix], pos, R)

    def make_arms(self):
        meshes = {
            Path(m.get("file")).stem: m.get("file") for m in self.xml.findall(".//asset/mesh")
        }
        for i, body in enumerate(self.xml.find("worldbody/body").iter("body")):
            for g in body.findall("geom"):
                if g.get("class") != "visual":
                    continue
                name = meshes[g.get("mesh")]
                v, n = cad(name)
                R = rot(2, math.pi / 2) if name == "link6.stl" else I
                paint = bodies.get(g.get("material"), ivory)
                if i == 0:
                    paint = coal
                if i == 6:
                    paint = mat("455568", 2)
                if i > 6:
                    paint = mat("778798", 3)
                for b in (i + 1, i + 10):
                    self.add(b, paint, v, n, R=R)
        mounts = env.scene(self.meta["task"], self.meta["seed"])[1]
        for a, m in enumerate(mounts):
            b = 1 + 9 * a
            h = m[2] * 1e3
            if h:
                self.cyl(b, coal, (0, 0, -h / 2), 61, h, 1.6)
                self.cyl(b, steel, (0, 0, -2.1), 61.4, 4, 1)
                self.cyl(b, ink, (0, 0, -h + 3), 62, 6, 1)
                self.cyl(b, mat("358bff" if not a else "ff693f"), (0, 0, -8), 61.4, 3, 0.5)
                for j in range(8):
                    self.cyl(
                        b,
                        rubber,
                        (53 * math.cos(j * math.pi / 4), 53 * math.sin(j * math.pi / 4), 0),
                        3,
                        1,
                        0,
                        seg=4,
                    )
            for i, side in ((7, -1), (8, 1)):
                w = 9 if self.bud else 13 if self.je else 24
                depth = 3.5 if self.bud else 5 if self.je else 7
                self.box(b + i, rubber, (0, side * 29, -depth / 2), (w, 58, depth), 0.8, 0.25)
                self.box(b + i, steel, (0, side * 48, -depth - 2), (w + 0.1, 28, 5), 1.45, 0.38)
                self.box(b + i, coal, (0, side * 61, -12.1), (35, 11.75, 20.6), 2.2, 1.2)
                self.box(
                    b + i,
                    mat("8dd9ff" if not a else "ff9971"),
                    (0, side * 40, -depth - 4.55),
                    (w - 0.6, 2, 0.6),
                    0.3,
                    0.08,
                )
                for y in (48, 54):
                    self.cyl(b + i, ink, (0, side * y, -depth - 4.5), 1.9, 1, 0.18, seg=3)
                for y in (9, 13, 17, 21, 25, 29):
                    self.box(
                        b + i, mat("344359", 0), (0, side * y, -depth), (w - 0.5, 1, 0.24), 0.14
                    )

    def glyphs(self):
        for i, ch in enumerate("JEPA"):
            strokes = []
            for x, y, theta, l in letters.segments(ch):
                ll = l * 500 + (1.5 if l < 0.02 else 0.5)
                stroke = box(-ll, -5.25, ll, 5.25)
                strokes.append(
                    translate(rotate(stroke, theta, use_radians=True), x * 1000, y * 1000)
                )
            shape = (
                unary_union(strokes)
                .buffer(0.8, quad_segs=3)
                .buffer(-1.8, quad_segs=3)
                .buffer(1.0, quad_segs=4)
                .simplify(0.075)
            )
            self.solid(19 + i, paints[i], shape, 10, (0, 0, 0), 0.68)
            guide = shape.buffer(0.7, quad_segs=3).difference(shape.buffer(-0.12, quad_segs=3))
            x, y = self.meta["goals"][i][:2]
            self.solid(0, mat("627689", 6), guide, 0.01, (x * 1000, y * 1000, 0.03))
        for x in [-164, 164]:
            for y in (-158, -66):
                self.box(
                    0, mat("a1b4be", 6), (x - math.copysign(6, x), y, 0.025), (12, 1.1, 0.016)
                )
                self.box(
                    0,
                    mat("a1b4be", 6),
                    (x, y - math.copysign(6, y + 112), 0.025),
                    (1.1, 12, 0.016),
                )

    def pens(self):
        axis = rot(1, math.pi / 2)
        for b, col in ((19, mat("2c87ff", 2)), (20, mat("ff6541", 2))):
            self.cyl(b, ivory, (0, 0, 0), 8.5, 122, 0.85, axis)
            self.box(b, col, (25, 0, 0), (8, 18, 32), 1.2, 0.6, axis)
            self.box(b, steel, (0, 0, -7.5), (96, 8, 3), 0.7, 0.5)
            self.cyl(b, col, (-51, 0, 0), 8.57, 20, 0.6, axis)
            self.cyl(b, col, (51, 0, 0), 8.57, 19, 0.6, axis)
            self.box(b, col, (-60.5, 0, 0), (13, 13, 3), 2, 0.4, axis)
            self.cyl(b, col, (-38, 0, 0), 8.54, 2, 0.35, axis)
            self.cyl(b, coal, (42, 0, 0), 8.61, 2, 0.25, axis)
            self.cyl(b, coal, (60.2, 0, 0), 6.3, 2, 0.5, axis)
            for j in range(5):
                self.cyl(b, col, (-9 + j * 2, 0, 0), 8.61, 0.8, 0.1, axis)
        wall = Point(0, 0).buffer(38, 32) - Point(0, 0).buffer(34, 32)
        self.cyl(21, mat("8bafbb", 2), (0, 0, 2), 38, 4, 1)
        self.solid(21, mat("8bb4b5", 2), wall, 62, (0, 0, 35), 0.7)
        self.solid(21, mat("c9e0dc", 2), wall, 0.95, (0, 0, 65.7), 0.35)
        for z in (6, 10):
            self.solid(
                21,
                mat("43656c"),
                Point(0, 0).buffer(38.1, 24) - Point(0, 0).buffer(37.8, 24),
                1.4,
                (0, 0, z),
            )

    def earphones(self):
        b = 19
        case = 20
        snow = mat("f4f7fc", 1)
        gloss = mat("f7f8ff", 1)
        dim = mat("c6d3dc", 1)
        axis = rot(1, math.pi / 2)
        self.cyl(b, snow, (-16, 0, -4), 4, 24, 0.68, axis)
        self.box(b, steel, (-28, 0, -3.95), (8.1, 4.8, 2), 1.2, 0.3, axis)
        self.cyl(b, steel, (-26.2, 0, -4), 4.03, 0.95, 0.2, axis)
        self.ball(b, gloss, (0.65, 0, 2.1), (10.6, 8.6, 8), rot(1, 1.02))
        self.box(b, snow, (0, 0, 0), (8, 17.3, 7), 2.2, 0.9)
        self.ball(b, ink, (4, -0.9, 10.25), (3.5, 4.65, 1.27), rot(1, 0.46))
        self.ball(b, ink, (-0.4, -4, -5.4), (2.75, 1.4, 0.84), rot(0, -0.8))
        self.ball(b, ink, (-18, -3.98, -4), (0.85, 0.18, 0.66))
        self.ball(b, ink, (7.5, -3.2, 1.3), (1.29, 1.1, 0.7))
        caseXY = roundbox(60, 36, 12)
        sockets = caseXY
        lower = caseXY
        for x in (-13, 13):
            sockets = sockets - Point(x, 0).buffer(11.75, 20)
            lower = lower - Point(x + (4 if x > 0 else -4), 0).buffer(5.45, 20)
        self.solid(case, snow, caseXY, 6, (-13, 0, 3), 2.7)
        self.solid(case, snow, lower, 18, (-13, 0, 15), 0.65)
        self.solid(case, dim, sockets, 6, (-13, 0, 27), 0.3)
        self.box(case, coal, (-13, 17, 26), (43, 5, 4), 1.4, 1)
        self.box(case, steel, (-13, 18.2, 28.1), (40, 4.5, 4), 1.5, 1)
        self.box(case, ink, (-13, -18, 16), (4, 0.8, 2), 0.3, 0.3)
        self.ball(case, accent, (-13, -18.5, 16), (0.94, 0.3, 0.94))
        lid = rot(0, -0.555)
        p = np.array([-13.0, 28.7, 40.0])
        hinge = lid @ rot(0, math.pi / 2)
        self.box(case, snow, p, (56, 30.6, 11.2), 9, 3.8, hinge)
        for side in (-1, 1):
            self.ball(
                case,
                dim,
                p + hinge @ np.array([side * 12.7, 0, 5.5]),
                (10.6, 10.4, 0.45),
                hinge,
            )

    def block(self):
        self.box(0, coal, (-10, 0, 70), (34, 56, 140), 3, 1)
        self.box(0, steel, (-10, 0, 136), (34.1, 56.1, 4), 2, 0.5)
        self.box(0, rubber, (-10, 0, 5), (35, 57, 10), 4, 1)
        for i, x in enumerate((-20, 0, 0)):
            b = 19 if i < 2 else 20
            for j, y in enumerate((-20, 0, 20)):
                for k, z in enumerate((-20, 0, 20)):
                    p = np.array([x, y, z])
                    self.box(b, ink, p, (19.8, 19.8, 19.8), 1.85, 1.4)
                    for ok, axis, sign, color in [
                        (i == 0, 0, -1, "e44436"),
                        (i == 2, 0, 1, "ff742b"),
                        (j == 0, 1, -1, "1dde8b"),
                        (j == 2, 1, 1, "287dff"),
                        (k == 0, 2, -1, "ffce22"),
                        (k == 2, 2, 1, "f3f6fc"),
                    ]:
                        if ok:
                            r = (
                                rot(1, math.pi / 2)
                                if axis == 0
                                else rot(0, math.pi / 2)
                                if axis == 1
                                else I
                            )
                            self.box(
                                b,
                                mat(color, 2),
                                p + I[axis] * (9.94 * sign),
                                (17.65, 17.65, 0.36),
                                1.55,
                                0.13,
                                r,
                            )


def asptr(a):
    return a.ctypes.data_as(ct.c_void_p)


@lru_cache(None)
def backend():
    lib = ct.CDLL(str(HERE / "build" / "raster.so"))
    lib.render.argtypes = [ct.c_int] * 6 + [ct.c_void_p] * 6
    lib.render.restype = None
    return lib


class Film:
    def __init__(self, tag):
        self.tag = tag
        self.model = m = Scene(tag)
        self.meta = m.meta
        tr = np.load(HERE / f"traces/{tag}.npz")
        self.world = tr["world"]
        self.mask = tr["mask"]
        self.hinge = tr["hinge"]
        self.end = self.meta["record"]["seconds"]

    def frame(self, t, cam, w=1280, h=720, ss=1, quality=0, threads=3):
        m = self.model
        W = int(w * ss)
        H = int(h * ss)
        pose = self.world[min(len(self.world) - 1, max(0, round(t * 500)))].astype(
            "f4", order="C"
        )
        cam = np.ascontiguousarray(cam, dtype="f4")
        assert len(cam) == 7 and m.ids.max() < len(pose)
        pixels = np.empty((H, W, 3), dtype="u1")
        backend().render(
            W,
            H,
            3200 if quality else 1800,
            quality,
            threads,
            len(m.ids),
            asptr(m.mesh),
            asptr(m.ids),
            asptr(m.colors),
            asptr(pose),
            asptr(cam),
            asptr(pixels),
        )
        im = Image.fromarray(pixels)
        if ss != 1:
            im = im.resize((w, h), Image.Resampling.LANCZOS)
        return im


def project(xyz, cam, w, h):
    center = np.array(cam[:3])
    a, e = np.radians(cam[3:5])
    fw = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)])
    rt = np.array([np.cos(a), np.sin(a), 0.0])
    up = np.cross(rt, fw)
    v = np.asarray(xyz) - center + fw * cam[6]
    f = h * cam[6] / cam[5]
    return (
        np.array([(w - 1) / 2, (h - 1) / 2])
        + f * np.stack([v @ rt, -v @ up], axis=-1) / (v @ fw)[..., None]
    )
