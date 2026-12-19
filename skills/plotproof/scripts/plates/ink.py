"""Small primitives for flat native SVG in PDF points, with no plotting dependencies."""

import itertools
import math
import xml.etree.ElementTree as ET
from decimal import ROUND_HALF_UP, Decimal

from geometry import require

T, V, B, O, R, S = range(6)
C = ["#006D61", "#82588D", "#356BA2", "#AD680F", "#B74532", "#607788"]
F = ["#58BBA4", "#BA90C8", "#82B5E3", "#F0B967", "#E78C7A", "#B3C5D1"]
D = ["#00594F", "#60396F", "#254F81", "#814A05", "#8A3528", "#40576A"]
INK, AX, GRID, PALE, WHITE = "#141F2B", "#415666", "#C3D0D8", "#E7EFF3", "#FFFFFF"
DASH = "2.6 1.9"
W, H, GAP = 256, 194, (171, 177)


def seq(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def num(x, places=1, sign=False):
    d = Decimal(str(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    s = format(d if d else abs(d), "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return ("+" if d > 0 and sign else "") + s.replace("-", "−")


def blend(a, b, u):
    require(-1e-10 <= u <= 1 + 1e-10, "colour outside specified scale")

    def rgb(s):
        return [int(s[i : i + 2], 16) for i in (1, 3, 5)]

    return "#" + "".join(
        f"{round(x + (y - x) * u):02X}" for x, y in zip(rgb(a), rgb(b), strict=True)
    )


def names(xs, lo=1, hi=8):
    require(
        type(xs) is list
        and lo <= len(xs) <= hi
        and all(isinstance(x, str) and x.strip() == x and x and x.isprintable() for x in xs)
        and len(set(xs)) == len(xs),
        f"expect {lo} to {hi} unique, nonempty labels",
    )
    return xs


def nums(xs, n=None, lo=-math.inf, hi=math.inf, integer=False):
    require(
        isinstance(xs, list) and xs and (n is None or len(xs) == n),
        f"expected {n or 'nonempty'} values",
    )
    require(
        all(
            type(x) in (float, int)
            and math.isfinite(x)
            and lo <= x <= hi
            and (not integer or type(x) is int)
            for x in xs
        ),
        f"expected finite values within [{lo},{hi}]" + (" (integer)" if integer else ""),
    )
    return xs


def matrix(rows, n=None, m=None, **kw):
    require(
        isinstance(rows, list) and rows and (n is None or len(rows) == n),
        "unexpected number of rows",
    )
    return [nums(row, m, **kw) for row in rows]


def ordered(xs):
    require(
        len(xs) > 1 and all(v < w for v, w in itertools.pairwise(xs)),
        "expected strictly increasing values",
    )
    return xs


def fields(data, *keys):
    require(isinstance(data, dict) and set(data) == set(keys), f"expected exactly {keys}")
    return (data[k] for k in keys)


def nice(lo, hi, steps=4):
    require(math.isfinite(lo) and math.isfinite(hi) and hi >= lo, "bad domain")
    if lo == hi:
        hi += max(abs(hi) * 0.1, 1)
    m = 10 ** math.floor(math.log10((hi - lo) / steps))
    d = min(
        k * m for k in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if k * m >= (hi - lo) / steps - 1e-14 * m
    )
    return [i * d for i in range(math.floor(lo / d + 1e-9), math.ceil(hi / d - 1e-9) + 1)]


class Scale:
    def __init__(self, ticks, start, stop, log=False):
        self.ticks = ordered(ticks)
        require(not log or ticks[0] > 0, "log axis needs positive limits")
        self.lo, self.hi = ticks[0], ticks[-1]
        self.log = log
        self.start, self.stop = start, stop

    def __call__(self, v):
        require(
            self.lo - 1e-9 * abs(self.hi - self.lo) <= v <= self.hi + 1e-9 * abs(self.hi - self.lo),
            f"{v} would be clipped by [{self.lo}, {self.hi}]",
        )
        t = (
            math.log(v / self.lo) / math.log(self.hi / self.lo)
            if self.log
            else (v - self.lo) / (self.hi - self.lo)
        )
        return self.start + (self.stop - self.start) * t


def pos(x, y, r, i, n):
    a = math.tau * i / n
    return x + math.sin(a) * r, y - math.cos(a) * r


def centers(n, left=32, right=244):
    return [left + (i + 0.5) * (right - left) / n for i in range(n)]


def text_color(fill):
    rgb = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return WHITE if sum(w * c**2.2 for w, c in zip([0.2126, 0.7152, 0.0722], rgb)) < 0.22 else INK


class Page:
    def __init__(self, title, synthetic, width=W, height=H):
        self.width, self.height = width, height
        W, H = width, height
        self.root = ET.Element(
            "svg",
            xmlns="http://www.w3.org/2000/svg",
            width=f"{W}pt",
            height=f"{H}pt",
            viewBox=f"0 0 {W} {H}",
        )
        self.count = 0
        self.ids = set()
        self.rect(0, 0, W, H, WHITE, "paper")
        if title:
            self.text(8, 10, title, 10.9, INK, "start", "title", True, True)
        if synthetic:
            self.text(248, 10, "Synthetic", 7.1, AX, "end", "example")

    def add(self, tag, key, **attrs):
        self.count += 1
        key = key or f"ink-{self.count}"
        require(key not in self.ids, f"duplicate id {key}")
        self.ids.add(key)
        return ET.SubElement(
            self.root,
            tag,
            id=key,
            **{
                k.replace("_", "-"): f"{v:.6f}" if isinstance(v, float) else str(v)
                for k, v in attrs.items()
                if v is not None
            },
        )

    def text(self, x, y, s, sz=7.6, c=INK, a="middle", key=None, b=False, serif=False):
        require(
            0 < x < self.width
            and 0 < y < self.height
            and isinstance(s, str)
            and s.strip()
            and s.isprintable(),
            f"invalid text at {x},{y}: {s!r}",
        )
        self.add(
            "text",
            key,
            x=x,
            y=y + sz * 0.345,
            fill=c,
            font_family="Liberation Serif" if serif else "Liberation Sans",
            font_size=sz,
            text_anchor=a,
            font_weight=700 if b else 400,
        ).text = s

    def rect(self, x, y, w, h, c, key=None, sw=None, stroke=None):
        require(min(w, h) >= -1e-8, "negative rectangle extent")
        self.add(
            "rect",
            key,
            x=x,
            y=y,
            width=max(w, 0),
            height=max(h, 0),
            fill=c,
            stroke_width=sw,
            stroke=stroke,
        )

    def path(self, pts, c=AX, sw=0.6, key=None, dash=None, fill="none", closed=False, alpha=None):
        require(
            len(pts) > 1 and all(math.isfinite(x) and math.isfinite(y) for x, y in pts),
            f"bad path {key}",
        )
        d = "M" + " L".join(f"{x:.6f} {y:.6f}" for x, y in pts) + (" Z" if closed else "")
        self.add(
            "path",
            key,
            d=d,
            fill=fill,
            fill_opacity=alpha,
            stroke=c,
            stroke_width=sw,
            stroke_linejoin="round",
            stroke_dasharray=dash,
        )

    def line(self, x, y, u, v, c=AX, sw=0.6, key=None, dash=None):
        self.path([(x, y), (u, v)], c, sw, key, dash)

    def circle(self, x, y, r, c, key=None, edge=WHITE, sw=0.5, alpha=None):
        require(r >= 0, "negative radius")
        self.add(
            "circle", key, cx=x, cy=y, r=r, fill=c, stroke=edge, stroke_width=sw, fill_opacity=alpha
        )

    def dot(self, x, y, j=0, key=None, r=2.65, open_=False):
        fill, edge = (WHITE, C[j]) if open_ else (C[j], WHITE)
        sw = 0.95 if open_ else 0.53
        if j in (T, S):
            self.circle(x, y, r, fill, key, edge, sw)
        elif j == V:
            self.rect(x - r * 0.86, y - r * 0.86, 1.72 * r, 1.72 * r, fill, key, sw, edge)
        else:
            n = {B: 3, O: 5, R: 4}[j]
            self.path(
                [pos(x, y, r * 1.23, i, n) for i in range(n)], edge, sw, key, fill=fill, closed=True
            )

    def bar(self, x, y, w, h, j, key=None, texture=True):
        self.rect(x, y, w, h, F[j], key)
        if texture:
            for reverse in [False, True] if j == T else [j in (V, R)]:
                d = 2.7
                while d < w + h:
                    a, b = max(0, d - h), min(w, d)
                    if b > a:
                        self.line(
                            x + (w - a if reverse else a),
                            y + d - a,
                            x + (w - b if reverse else b),
                            y + d - b,
                            C[j],
                            0.36,
                        )
                    d += 6
        if w > 0 and h > 0:
            self.rect(x, y, w, h, "none", sw=0.46, stroke=C[j])

    def note(self, s):
        self.text(W / 2, 184, s, 7.45, AX, key="note")

    def legend(self, labels, colors=None, mode="dot"):
        colors = list(range(len(labels))) if colors is None else colors
        widths = [16 + 4.2 * len(s) for s in labels]
        gap = min(18, (W - 10 - sum(widths)) / max(1, len(widths) - 1))
        require(gap >= 0, "legend too wide")
        x = (W - sum(widths) - gap * (len(widths) - 1)) / 2
        for j, (s, k, w) in enumerate(zip(labels, colors, widths, strict=True)):
            if mode == "swatch":
                self.rect(x, 180.5, 10, 7, F[k], f"key-{j}")
            elif mode == "stroke":
                self.line(x - 1, 184, x + 11, 184, C[k], 1.4, f"key-{j}", "3 2" if k == V else None)
            elif mode == "bar":
                self.bar(x, 180.5, 10, 7, k, f"key-{j}")
            else:
                if mode == "line":
                    self.line(x - 1, 184, x + 11, 184, C[k], 1.12, dash="3 2" if k == V else None)
                self.dot(x + 5, 184, k, f"key-{j}")
            self.text(x + 14, 184, s, 7.8, D[k], "start", f"legend-{j}", True)
            x += w + gap

    def unit(self, s):
        self.text(9, 24, s, 7.7, AX, "start", "unit", True)

    def xlabel(self, s):
        self.text(136, 165, s, 7.8, AX, key="x-title")

    def categories(self, labels, xs, y=154):
        for i, (x, s) in enumerate(zip(xs, labels, strict=True)):
            self.text(x, y, s, 7.6, key=f"cat-{i}")

    def xticks(
        self,
        ticks,
        left=32,
        right=242,
        bottom=144,
        top=35,
        log=False,
        grid=True,
        prefix="x",
        places=5,
    ):
        x = Scale(ticks, left, right, log)
        labels = [num(t, places) for t in ticks]
        require(len(labels) == len(set(labels)), "tick precision insufficient")
        for i, (t, s) in enumerate(zip(ticks, labels)):
            u = x(t)
            if grid and i:
                self.line(u, top, u, bottom, GRID, 0.39, dash=DASH)
            self.line(u, bottom, u, bottom + 2, key=f"{prefix}-tick-{i}")
            self.text(u, bottom + 9, s, 7.2, AX, key=f"{prefix}-label-{i}")
        self.line(left, bottom, right, bottom)
        return x

    def yticks(
        self,
        ticks,
        left=32,
        right=242,
        bottom=144,
        top=35,
        log=False,
        grid=True,
        prefix="y",
        places=5,
    ):
        y = Scale(ticks, bottom, top, log)
        labels = [num(t, places) for t in ticks]
        require(len(labels) == len(set(labels)), "tick precision insufficient")
        for i, (t, s) in enumerate(zip(ticks, labels)):
            v = y(t)
            if grid and i:
                self.line(left, v, right, v, GRID, 0.42, dash=DASH)
            self.line(left - 1.7, v, left, v, key=f"{prefix}-tick-{i}")
            self.text(left - 4, v, s, 7.2, AX, "end", f"{prefix}-label-{i}")
        self.line(left, top, left, bottom)
        self.line(left, bottom, right, bottom)
        return y

    def axes(self, xt, yt, xlabel, ylabel, **kwargs):
        self.unit(ylabel)
        self.xlabel(xlabel)
        x = self.xticks(xt, grid=False, **kwargs)
        y = self.yticks(yt, **kwargs)
        return x, y

    def xml(self):
        ET.indent(self.root)
        return ET.tostring(self.root, encoding="utf-8", xml_declaration=True)
