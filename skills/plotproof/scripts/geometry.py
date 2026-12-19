"""Independent checks for flat, explicitly styled native SVG in PDF points.

Read evidence from the SVG, never a second copy of the drawing parameters.
The caller supplies the reference records, axis calibration and required IDs.
Unsupported coordinate systems should fail, not silently bypass verification.
"""

import hashlib
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


class Mismatch(ValueError):
    pass


def require(ok, msg):
    if not ok:
        raise Mismatch(msg)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def close(observed, expected, tolerance, name="value"):
    x, y, tol = map(float, (observed, expected, tolerance))
    require(
        all(map(math.isfinite, (x, y, tol))) and tol >= 0 and abs(x - y) <= tol,
        f"{name}: observed {observed}, expected {expected} ± {tolerance}",
    )


@dataclass(frozen=True)
class Axis:
    """Calibrate from two independently verified ticks: (position, value) twice."""

    p0: float
    v0: float
    p1: float
    v1: float
    log: bool = False

    def __post_init__(self):
        require(
            all(math.isfinite(v) for v in (self.p0, self.p1, self.v0, self.v1))
            and self.p0 != self.p1
            and self.v0 != self.v1,
            "invalid calibration",
        )
        require(not self.log or min(self.v0, self.v1) > 0, "nonpositive log tick")

    def read(self, p):
        t = (float(p) - self.p0) / (self.p1 - self.p0)
        if self.log:
            return math.exp(math.log(self.v0) + t * (math.log(self.v1) - math.log(self.v0)))
        return self.v0 + t * (self.v1 - self.v0)


NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
PAIR = rf"({NUMBER})(?:\s*,\s*|\s+)({NUMBER})"


def points(path):
    """Read one absolute M/L path. Do not approximate splines, steps or arcs."""
    d = path.get("d", "").strip()
    cmd = rf"\s*[ML]\s*{PAIR}"
    require(
        re.fullmatch(rf"M\s*{PAIR}(?:\s*L\s*{PAIR})*\s*[Zz]?", d),
        f"unsupported path for {path.get('id')}: {d[:60]}",
    )
    return [tuple(map(float, xy)) for xy in re.findall(cmd, d)]


def attrs(e, *fields):
    vals = tuple(float(e.attrib[f]) for f in fields)
    require(all(map(math.isfinite, vals)), f"non-finite coordinates on {e.get('id')}")
    return vals


class Drawing:
    """A restricted reader for the editable master, not a general SVG engine."""

    def __init__(self, path):
        raw = Path(path).read_bytes()
        require(
            b"<!DOCTYPE" not in raw.upper() and b"<?xml-stylesheet" not in raw.lower(),
            "external style/DTD",
        )
        self.root = ET.fromstring(raw)
        require(self.root.tag == "{http://www.w3.org/2000/svg}svg", "expected SVG")
        self.parents = {c: p for p in self.root.iter() for c in p}
        self.ids = {}
        self.checked_text_ids = set()
        for e in self.root.iter():
            tag = e.tag.split("}")[-1]
            require(
                tag
                not in {
                    "style",
                    "image",
                    "foreignObject",
                    "script",
                    "use",
                    "animate",
                    "set",
                    "animateTransform",
                },
                f"unsupported element in editable master: {tag}",
            )
            key = e.get("id")
            if key is not None:
                require(key and key not in self.ids, f"duplicate or empty id {key}")
                self.ids[key] = e
        self.size = tuple(
            float(self.root.attrib[k].removesuffix("pt")) for k in ("width", "height")
        )
        require(
            all(self.root.get(k).endswith("pt") for k in ("width", "height"))
            and all(math.isfinite(v) and v > 0 for v in self.size)
            and list(map(float, self.root.get("viewBox", "").split())) == [0, 0, *self.size],
            "use pt and a zero-origin 1:1 viewBox",
        )

    def coverage(self, prefix, expected):
        target = list(expected)
        require(
            len(target) == len(set(target)) and target, f"empty/duplicate source keys: {prefix}"
        )
        actual = {key for key in self.ids if key.startswith(prefix)}
        require(
            actual == set(target),
            f"{prefix} keys differ: {sorted(actual.symmetric_difference(target))[:8]}",
        )

    def get(self, key, tag, **styles):
        require(key in self.ids, f"missing id {key}")
        e = self.ids[key]
        require(e.tag == "{http://www.w3.org/2000/svg}" + tag, f"{key} is not {tag}")
        p = e
        while p is not None:
            require(
                p in (e, self.root) or p.tag == "{http://www.w3.org/2000/svg}g",
                f"{key} is not a flat mark",
            )
            forbidden = {
                "style",
                "class",
                "transform",
                "clip-path",
                "filter",
                "mask",
                "display",
                "visibility",
            }
            require(
                not forbidden.intersection(p.attrib),
                f"{key} has styling/transform needing independent handling",
            )
            for attr in ("opacity", "fill-opacity", "stroke-opacity"):
                if p.get(attr) is not None:
                    a = float(p.get(attr))
                    require(0 < a <= 1, f"{key} invalid {attr}")
            p = self.parents.get(p)
        for k, v in styles.items():
            k = k.replace("_", "-")
            require(e.get(k) == v, f"{key}.{k}: {e.get(k)!r} != {v!r}")
        return e

    def text(self, key, expected, **styles):
        e = self.get(key, "text", **styles)
        require(len(e) == 0 and e.text == expected, f"{key}: {e.text!r} != {expected!r}")
        require(
            e.get("fill") not in (None, "none", "transparent")
            and float(e.get("font-size", "0")) > 0,
            f"{key} needs a visible explicit text style",
        )
        self.checked_text_ids.add(key)
        return attrs(e, "x", "y")

    def all_text_checked(self):
        extra = {e.get("id") for e in self.root.findall(".//{*}text")} - self.checked_text_ids
        require(not extra, f"unchecked or unkeyed labels: {extra}")

    def rect(self, key, **styles):
        e = self.get(key, "rect", **styles)
        x, y, w, h = attrs(e, "x", "y", "width", "height")
        require(
            min(w, h) >= 0 and e.get("fill") not in (None, "none", "transparent"),
            f"{key} invalid bar",
        )
        return x, y, x + w, y + h

    def curve(self, key, expected, x_axis, y_axis, *, dx, dy, **styles):
        e = self.get(key, "path", **styles)
        require(
            e.get("stroke") not in (None, "none", "transparent")
            and float(e.get("stroke-width", "0")) > 0,
            f"{key} missing visible line",
        )
        actual = points(e)
        rows = list(expected)
        require(len(actual) == len(rows) and rows, f"{key}: {len(actual)} points vs {len(rows)}")
        for i, ((x, y), (a, b)) in enumerate(zip(actual, rows, strict=True)):
            close(x_axis.read(x), a, dx, f"{key}[{i}].x")
            close(y_axis.read(y), b, dy, f"{key}[{i}].y")
        return actual


def check_legend_gap(doc, top, bottom, left=0, right=None):
    """Reject simple horizontal dividers inside a known whitespace strip.
    For custom paths and nested transforms also inspect the rendered plate.
    """
    right = doc.size[0] if right is None else right
    require(
        0 <= left < right <= doc.size[0] and 0 <= top < bottom <= doc.size[1], "invalid legend gap"
    )
    for e in doc.root.iter():
        tag = e.tag.split("}")[-1]
        if tag == "path" and (
            horizontal := re.fullmatch(rf"\s*M\s*{PAIR}\s*([Hh])\s*({NUMBER})\s*", e.get("d", ""))
        ):
            a, b = float(horizontal[1]), float(horizontal[2])
            c = float(horizontal[4]) + (a if horizontal[3] == "h" else 0)
            d = b
        elif tag == "line":
            a, b, c, d = attrs(e, "x1", "y1", "x2", "y2")
        elif tag == "rect":
            a, b, w, h = attrs(e, "x", "y", "width", "height")
            c, d = a + w, b + h
        elif tag == "path" and re.fullmatch(rf"\s*M\s*{PAIR}\s*L\s*{PAIR}\s*", e.get("d", "")):
            (a, b), (c, d) = points(e)
        else:
            continue
        if (
            top <= min(b, d)
            and max(b, d) <= bottom
            and min(max(a, c), right) - max(min(a, c), left) > 0.4 * (right - left)
        ):
            raise Mismatch(f"unexpected divider above legend at y={b:g}")
