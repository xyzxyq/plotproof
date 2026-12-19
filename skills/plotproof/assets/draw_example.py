"""Native SVG worked example, synthetic paired observations only. Python 3.11+."""

import argparse
import csv
import math
import xml.etree.ElementTree as ET
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

INK, AXIS, GRID, PAPER = "#141F2B", "#415666", "#C3D0D8", "#FFFFFF"
# line, fill, label
COLORS = {"Base": ("#82588D", "#B487C1", "#60396F"), "New": ("#006D61", "#52B49F", "#00594F")}
METHODS = ("Base", "New")
REGIMES = ("Single", "Dual", "Mixed")
STEPS = (1, 2, 4, 8, 16, 32)
D = Decimal


def fixed(v):
    return str(v.quantize(D("0.1"), rounding=ROUND_HALF_UP))


def element(tag, **attrs):
    return ET.SubElement(
        root,
        tag,
        {
            k.replace("_", "-"): f"{v:.5f}" if isinstance(v, float) else str(v)
            for k, v in attrs.items()
            if v is not None
        },
    )


def text(x, y, s, sz=7.7, color=INK, align="middle", key=None, bold=False, heading=False):
    # Label y is the optical centre. SVG stores the baseline.
    e = element(
        "text",
        id=key,
        x=x,
        y=y + sz * 0.35,
        fill=color,
        text_anchor=align,
        font_family="Liberation Serif" if heading else "Liberation Sans",
        font_weight=700 if bold or heading else 400,
        font_size=sz,
    )
    e.text = s


def rect(x, y, w, h, c, key=None):
    element("rect", id=key, x=x, y=y, width=w, height=h, fill=c)


def path(pts, c, sw=0.65, key=None, dash=None, fill="none", closed=False, alpha=None):
    d = "M" + " L".join(f"{x:.5f} {y:.5f}" for x, y in pts) + (" Z" if closed else "")
    element(
        "path",
        id=key,
        d=d,
        stroke=c,
        stroke_width=sw,
        stroke_linejoin="round",
        stroke_dasharray=dash,
        fill=fill,
        fill_opacity=alpha,
    )


def line(x, y, x2, y2, c=AXIS, sw=0.65, key=None, dash=None):
    path([(x, y), (x2, y2)], c, sw, key, dash)


def marker(x, y, m, key):
    c = COLORS[m][0]
    if m == "New":
        element("circle", id=key, cx=x, cy=y, r=2.46, fill=c, stroke=PAPER, stroke_width=0.52)
    else:
        element(
            "rect",
            id=key,
            x=x - 2,
            y=y - 2,
            width=4,
            height=4,
            fill=c,
            stroke=PAPER,
            stroke_width=0.5,
        )


def textured(x, y, w, h, m, key):
    c, fill, _ = COLORS[m]
    rect(x, y, w, h, fill, key)
    # Short vector strokes end at the bar boundary. No bitmap tiles.
    for reverse in [True, False] if m == "New" else [True]:
        d = 3.15
        while d < w + h:
            lo, hi = max(0, d - h), min(w, d)
            x0, x1 = (w - lo, w - hi) if reverse else (lo, hi)
            line(x + x0, y + d - lo, x + x1, y + d - hi, c, 0.42)
            d += 6.3
    path([(x, y + h), (x, y), (x + w, y), (x + w, y + h)], c, 0.55)
    line(x, y, x + w, y, c, 0.87, key="cap-" + key)


def yy(v):
    return 146 - 1.2 * float(v)


def xx(k):
    return 32 + 26 * math.log2(k)


def axes(panel, left, right, title):
    text((left + right) / 2, 10, title, 10.65, heading=True, key="title-" + panel)
    for t in range(0, 101, 25):
        y = yy(t)
        if t:
            line(left, y, right, y, GRID, 0.42, dash="2.6 1.95")
        line(left, y, left + 1.65, y, key=f"tick-{panel}-{t}")
        text(left - 2.8, y, str(t), 7.3, AXIS, "end", f"yt-{panel}-{t}")
    line(left, 22, left, 146)
    line(left, 146, right, 146)


def scaling(rows):
    axes("a", 24, 170, "(a)   Success rate (%)")
    for k in STEPS:
        x = xx(k)
        line(x, 146, x, 147.8, key=f"xtick-{k}")
        text(x, 153, str(k), key=f"step-{k}")
    text(97, 165, "Sample budget (k)", 8.1, key="x-axis")

    def points_for(m, col):
        return [(xx(k), yy(rows["scale", m, str(k)][col])) for k in STEPS]

    for m in METHODS:
        path(
            points_for(m, 2) + points_for(m, 1)[::-1],
            "none",
            0,
            "band-" + m,
            fill=COLORS[m][0],
            closed=True,
            alpha=0.14,
        )
    threshold = rows["scale", "Base", "32"][0]
    val = rows["scale", "New", "16"][0]
    line(
        xx(1), yy(threshold), xx(32), yy(threshold), COLORS["Base"][0], 0.78, "reference", "3.4 2.1"
    )
    for m in METHODS:
        pts = points_for(m, 0)
        path(pts, COLORS[m][0], 1.54 if m == "New" else 1.14, "curve-" + m)
        for k, (x, y) in zip(STEPS, pts, strict=True):
            if k == 16 and m == "New":
                element(
                    "circle",
                    id="focus",
                    cx=x,
                    cy=y,
                    r=4,
                    fill=PAPER,
                    stroke=COLORS[m][0],
                    stroke_width=0.75,
                )
            marker(x, y, m, f"point-{m}-{k}")
    rect(31, 29, 80, 25, PAPER)
    path([(31, 29), (31, 54), (111, 54), (111, 29)], "#A8BBC6", 0.6)
    line(31, 29, 111, 29, COLORS["New"][0], 1.2)
    for m, k, y, v in [("New", 16, 36, val), ("Base", 32, 47, threshold)]:
        marker(36, y, m, "inset-" + m)
        text(41, y, f"{m} @ {k}", 7.6, COLORS[m][2], "start", "name-" + m, True)
        text(107, y, fixed(v) + "%", 8, COLORS[m][2], "end", "stat-" + m, True)
    path([(113, 36), (117, 36), (xx(16) - 3, yy(val) - 5)], COLORS["New"][0], 0.6)
    end = rows["scale", "New", "32"]
    text(
        xx(32) - 4,
        yy(end[2]) - 6.1,
        fixed(end[0]) + "%",
        8.3,
        COLORS["New"][2],
        key="end",
        bold=True,
    )


def regimes(rows):
    axes("b", 208, 354, "(b)   Success by regime (%)")
    for i, r in enumerate(REGIMES):
        center = 233 + 48 * i
        text(center, 154, r, 8, key="group-" + r)
        for m, delta in zip(METHODS, (-9, 9), strict=True):
            v, lo, hi = rows["regime", m, r]
            x = center + delta
            key = m + "-" + r
            textured(x - 7.15, yy(v), 14.3, 146 - yy(v), m, "bar-" + key)
            for c, sw in [(PAPER, 1.44), (INK, 0.75)]:
                line(x, yy(hi), x, yy(lo), c, sw, "err-" + key if c == INK else None)
                for name, z in [("lo", lo), ("hi", hi)]:
                    line(
                        x - 2.72,
                        yy(z),
                        x + 2.72,
                        yy(z),
                        c,
                        sw,
                        name + "-" + key if c == INK else None,
                    )
            rect(x - 8, yy(hi) - 9.5, 16, 7.52, PAPER)
            text(x, yy(hi) - 5.74, fixed(v), 7.6, COLORS[m][2], key="value-" + key, bold=True)
        gain = rows["regime", "New", r][0] - rows["regime", "Base", r][0]
        y = min(yy(rows["regime", m, r][2]) for m in METHODS) - 12.8
        path(
            [(center - 9, y + 1.7), (center - 9, y), (center + 9, y), (center + 9, y + 1.7)],
            COLORS["New"][0],
            0.76,
            "bracket-" + r,
        )
        rect(center - 18, y - 10, 36, 8.65, PAPER)
        label = f"{'+' if gain > 0 else ''}{fixed(gain)} pp".replace("-", "−")
        text(center, y - 5.65, label, 7.95, COLORS["New"][2], key="gain-" + r, bold=True)
    line(208, 146, 354, 146)
    text(281, 165, "New − Base (percentage points)", 7.45, key="diff-title")


def draw(source, target):
    global root
    rows = {}
    with source.open(newline="", encoding="utf-8") as handle:
        for r in csv.DictReader(handle):
            key = (r["panel"], r["method"], r["x"])
            v, lo, hi = [D(r[f]) for f in ("value", "low", "high")]
            if key in rows or not 0 <= lo <= v <= hi <= 100:
                raise ValueError(key)
            rows[key] = (v, lo, hi)
    if len(rows) != 18:
        raise ValueError(
            "This worked example has a fixed design. Adapt the data and layout together."
        )
    root = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        width="360pt",
        height="194pt",
        viewBox="0 0 360 194",
    )
    element("title").text = "Synthetic example for layout and verification"
    rect(0, 0, 360, 194, PAPER)
    scaling(rows)
    regimes(rows)
    for x, m in [(12, "Base"), (75, "New")]:
        textured(x, 180, 10, 6, m, "swatch-" + m)
        marker(x + 16, 183, m, "legend-point-" + m)
        text(x + 22, 183, m, 8.15, COLORS[m][2], "start", "legend-" + m, True)
    text(153, 183, "Bands and whiskers", 7.4, AXIS, "start", "interval-intro")
    text(225, 183, "95% CI", 7.4, INK, "start", "interval", True)
    text(350, 183, "Synthetic example", 7.4, AXIS, "end", "notice")
    ET.indent(root)
    with target.open("xb") as f:
        ET.ElementTree(root).write(f, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("svg", type=Path)
    a = ap.parse_args()
    draw(a.input, a.svg)
