"""Numerical audit for the worked example. Adapt alongside a new figure's specification.
Deliberately independent of the producer. No import from the drawing code.
"""

import argparse
import csv
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from geometry import (
    Axis,
    Drawing,
    attrs,
    check_legend_gap,
    close,
    digest,
    points,
    require,
)

SOURCE = "18a968b56ddc9cba672addca1c58b2a73429e0b09e8c3bf26a56e842a8748fdf"
STYLE = {"New": ("#006D61", "#52B49F", "#00594F"), "Base": ("#82588D", "#B487C1", "#60396F")}
X = [1, 2, 4, 8, 16, 32]
GROUPS = ["Single", "Dual", "Mixed"]


def reference(source):
    require(
        digest(source) == SOURCE,
        "example source fingerprint changed; review the evidence before changing this pin",
    )
    with source.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    result = {
        (r["method"], r["x"]): tuple(Decimal(r[name]) for name in ("value", "low", "high"))
        for r in rows
    }
    require(len(result) == len(rows) == 18, "record identity mismatch")
    return result


def decimal_label(num):
    return format(num.quantize(Decimal(".1"), rounding=ROUND_HALF_UP), "f")


def check_line(doc, key, expected, ink):
    e = doc.get(key, "path", stroke=ink)
    require(float(e.get("stroke-width", "0")) > 0, key + " stroke missing")
    for pair, want in zip(points(e), expected, strict=True):
        for got, v in zip(pair, want, strict=True):
            close(got, v, 0.0001, key)


def check(doc, source):
    data = reference(source)
    check_legend_gap(doc, 170, 179)
    require(doc.size == (360, 194), "wrong canvas")
    doc.text("title-a", "(a)   Success rate (%)")
    doc.text("title-b", "(b)   Success by regime (%)")
    doc.text("interval-intro", "Bands and whiskers")
    doc.text("interval", "95% CI")
    doc.text("x-axis", "Sample budget (k)")
    doc.text("notice", "Synthetic example")
    doc.text("diff-title", "New − Base (percentage points)")
    # Independent tick positions from the layout plan. Check what was printed.
    yr = Axis(146, 0, 26, 100)
    xr = Axis(32, 1, 162, 32, log=True)
    for panel, left in [("a", 24), ("b", 208)]:
        for t in (0, 25, 50, 75, 100):
            key = f"tick-{panel}-{t}"
            x, y = points(doc.get(key, "path"))[0]
            close(x, left, 0.0001, key)
            close(yr.read(y), t, 0.0001, key)
            _, base = doc.text(f"yt-{panel}-{t}", str(t))
            close(base - 2.555, y, 0.0001, key)
    for k in X:
        x, y = points(doc.get(f"xtick-{k}", "path"))[0]
        close(xr.read(x), k, 0.0001, "sample count")
        close(y, 146, 0.0001, "tick baseline")
        close(doc.text(f"step-{k}", str(k))[0], x, 0.0001, "tick label")

    doc.coverage("curve-", ["curve-" + m for m in STYLE])
    doc.coverage("point-", [f"point-{m}-{k}" for m in STYLE for k in X])
    for m, (ink, fill, label) in STYLE.items():
        doc.text("legend-" + m, m, fill=label)
        doc.rect("swatch-" + m, fill=fill)
        doc.get("legend-point-" + m, "circle" if m == "New" else "rect", fill=ink)
        rows = [data[m, str(k)] for k in X]
        coords = doc.curve(
            "curve-" + m,
            zip(X, (r[0] for r in rows), strict=True),
            xr,
            yr,
            dx=0.0001,
            dy=0.0001,
            stroke=ink,
        )
        for k, (x, y) in zip(X, coords, strict=True):
            key = f"point-{m}-{k}"
            if m == "New":
                e = doc.get(key, "circle", fill=ink)
                a, b, r = attrs(e, "cx", "cy", "r")
                require(r > 0, key + " marker missing")
            else:
                x1, y1, x2, y2 = doc.rect(key, fill=ink)
                require(x2 > x1 and y2 > y1, key + " marker missing")
                a, b = (x1 + x2) / 2, (y1 + y2) / 2
            close(a, x, 0.0001, key)
            close(b, y, 0.0001, key)
        band = doc.get("band-" + m, "path", fill=ink)
        require(band.get("d").endswith("Z"), "open band")
        for (x, y), k, field in zip(points(band), X + X[::-1], [2] * 6 + [1] * 6, strict=True):
            close(xr.read(x), k, 0.0001, "band x")
            close(yr.read(y), data[m, str(k)][field], 0.0001, "band bound")
    for m, k in [("Base", 32), ("New", 16)]:
        doc.text("name-" + m, f"{m} @ {k}")
        doc.text("stat-" + m, decimal_label(data[m, str(k)][0]) + "%")
    doc.text("end", decimal_label(data["New", "32"][0]) + "%")
    focus = attrs(doc.get("focus", "circle"), "cx", "cy")
    close(xr.read(focus[0]), 16, 0.0001, "highlight x")
    close(yr.read(focus[1]), data["New", "16"][0], 0.0001, "highlight y")
    doc.curve(
        "reference",
        [(k, data["Base", "32"][0]) for k in (1, 32)],
        xr,
        yr,
        dx=0.0001,
        dy=0.0001,
        stroke=STYLE["Base"][0],
        stroke_dasharray="3.4 2.1",
    )

    for prefix in ["bar-", "err-", "lo-", "hi-", "value-"]:
        doc.coverage(prefix, [prefix + m + "-" + g for m in STYLE for g in GROUPS])
    doc.coverage("gain-", ["gain-" + g for g in GROUPS])
    for g, mid in zip(GROUPS, [233, 281, 329], strict=True):
        close(doc.text("group-" + g, g)[0], mid, 0.0001, g)
        tops = []
        for m, cx in [("Base", mid - 9), ("New", mid + 9)]:
            key = m + "-" + g
            v, lo, hi = data[m, g]
            ink, fill, label = STYLE[m]
            a, b, c, d = doc.rect("bar-" + key, fill=fill)
            close((a + c) / 2, cx, 0.0001, key + " category")
            close(c - a, 14.3, 0.0001, key + " width")
            close(yr.read(d), 0, 0.0001, key + " baseline")
            close(yr.read(b), v, 0.0001, key + " height")
            check_line(doc, "cap-bar-" + key, [(a, b), (c, b)], ink)
            stem = doc.get("err-" + key, "path", stroke="#141F2B")
            require(float(stem.get("stroke-width", "0")) > 0, key + " missing whisker")
            ends = points(stem)
            for (x, y), side, val in zip(ends, ["hi", "lo"], [hi, lo], strict=True):
                close(x, cx, 0.0001, key)
                close(yr.read(y), val, 0.0001, key + " " + side)
                check_line(doc, side + "-" + key, [(x - 2.72, y), (x + 2.72, y)], "#141F2B")
            x, baseline = doc.text(
                "value-" + key, decimal_label(v), fill=label, text_anchor="middle"
            )
            close(x, cx, 0.0001, key + " label association")
            require(1 < ends[0][1] - baseline < 5, key + " label above upper error cap")
            tops.append(ends[0][1])
        delta = data["New", g][0] - data["Base", g][0]
        gain = ("+" if delta > 0 else "") + decimal_label(delta).replace("-", "−") + " pp"
        x, y = doc.text("gain-" + g, gain)
        close(x, mid, 0.0001, "bracket group")
        bracket = points(doc.get("bracket-" + g, "path"))
        require(
            len(bracket) == 4
            and y < min(p[1] for p in bracket)
            and max(p[1] for p in bracket) < min(tops) - 8,
            "bracket vertical association",
        )
        for pt, target in zip(bracket, [mid - 9, mid - 9, mid + 9, mid + 9], strict=True):
            close(pt[0], target, 0.0001, "bracket endpoint")

    doc.all_text_checked()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("svg", type=Path)
    a = parser.parse_args()
    check(Drawing(a.svg), a.source)
    print(
        "Synthetic fixture only: 12 points, 24 band bounds, 6 bars, 12 error bounds and 3 differences agree."
    )
