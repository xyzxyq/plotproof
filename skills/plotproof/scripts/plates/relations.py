"""Paired observations, area calibration, OLS and marginal counts."""

import itertools
from collections import Counter
from math import sqrt
from statistics import mean, stdev

from geometry import require

from .frequency import bin_ids
from .ink import (
    AX,
    WHITE,
    B,
    C,
    D,
    F,
    T,
    V,
    fields,
    matrix,
    names,
    nice,
    num,
    nums,
)

PAIRS = [
    [11, 19],
    [14, 12],
    [19, 31],
    [22, 27],
    [24, 35],
    [28, 25],
    [32, 48],
    [34, 31],
    [37, 45],
    [44, 38],
    [47, 66],
    [48, 54],
    [51, 41],
    [55, 65],
    [58, 51],
    [62, 74],
    [71, 77],
    [75, 62],
    [77, 87],
    [83, 72],
    [85, 90],
    [89, 76],
    [92, 87],
]


def sample(k):
    if k == "agreement":
        return {"pairs": PAIRS, "unit": "ms", "methods": ["A", "B"]}
    d = {"xlabel": "Observed value", "ylabel": "Measured value", "pairs": PAIRS}
    if k == "scatter":
        return {
            "xlabel": "Clean accuracy (%)",
            "ylabel": "Shift accuracy (%)",
            "groups": ["A", "B", "C"],
            "pairs": [PAIRS[i::3] for i in range(3)],
        }
    if k == "bubble":
        d.update(
            xlabel="Latency (ms)",
            ylabel="Score (%)",
            pairs=PAIRS[::2],
            area=[2, 6, 3, 12, 8, 14, 4, 16, 9, 7, 14, 11],
            area_unit="Size (M)",
        )
    if k == "marginal":
        d.update(xedges=list(range(0, 101, 10)), yedges=list(range(0, 101, 10)))
    return d


def draw(p, k, d):
    if k == "agreement":
        rows, unit, ms = fields(d, "pairs", "unit", "methods")
        names(ms, 2, 2)
        matrix(rows, m=2)
        require(len(rows) > 1, "two observations required")
        means = [(a + b) / 2 for a, b in rows]
        diffs = [a - b for a, b in rows]
        center = mean(diffs)
        half = 1.96 * stdev(diffs)
        levels = [center - half, center, center + half]
        x, y = p.axes(
            nice(min(means), max(means)),
            nice(min(diffs + levels), max(diffs + levels)),
            f"Pair mean ({unit})",
            f"{ms[0]} − {ms[1]} ({unit})",
            right=209,
        )
        for j, v in enumerate(levels):
            col = T if j == 1 else V
            p.line(32, y(v), 209, y(v), C[col], 0.97, f"limit-{j}", None if j == 1 else "3 2")
            p.text(215, y(v), num(v, 2), 7.5, D[col], "start", f"value-{j}", True)
        for i, (u, v) in enumerate(zip(means, diffs, strict=True)):
            p.dot(x(u), y(v), B, f"point-{i}")
        p.note(f"Mean difference ± 1.96 sample SD   /   n = {len(rows)}")
        return
    extras = {
        "bubble": ["area", "area_unit"],
        "marginal": ["xedges", "yedges"],
        "scatter": ["groups"],
    }
    xl, yl, rows, *args = fields(d, "xlabel", "ylabel", "pairs", *extras.get(k, []))
    groups = [matrix(g, m=2) for g in rows] if k == "scatter" else [matrix(rows, m=2)]
    xs, ys = zip(*(pt for group in groups for pt in group))
    if k in ("regression", "residual"):
        require(len(xs) > 1 and max(xs) > min(xs), "OLS requires nonconstant predictor")
        a, b = mean(xs), mean(ys)
        slope = sum((u - a) * (v - b) for u, v in rows) / sum((u - a) ** 2 for u in xs)
        intercept = b - a * slope
        pred = [slope * u + intercept for u in xs]
        errors = [v - w for v, w in zip(ys, pred, strict=True)]
        if k == "regression":
            x, y = p.axes(
                nice(min(xs), max(xs)), nice(min([*ys, *pred]), max([*ys, *pred])), xl, yl
            )
            ends = [min(xs), max(xs)]
            p.path([(x(u), y(intercept + slope * u)) for u in ends], C[V], 1.25, "fit")
            p.note(f"OLS with intercept    /    Slope {num(slope, 3)}    /    n = {len(rows)}")
        else:
            t = max(map(abs, errors))
            x, y = p.axes(
                nice(min(pred), max(pred)), nice(-t, t), "Fitted value", "Observed − fitted"
            )
            p.line(32, y(0), 242, y(0), C[V], 1, "zero", "3 2")
            groups = [list(zip(pred, errors, strict=True))]
            p.note(f"OLS with intercept   /   n = {len(rows)}")
    elif k == "marginal":
        ex, ey = args
        bx, by = [Counter(bin_ids(v, e)) for v, e in zip([list(xs), list(ys)], args, strict=True)]
        for es in (ex, ey):
            require(
                len(es) <= 15
                and all(abs(v - u - (es[1] - es[0])) < 1e-9 for u, v in itertools.pairwise(es)),
                "use equal widths",
            )
        x, y = p.axes(ex, ey, xl, yl, right=211, top=54)
        a = max(max(bx.values()), max(by.values()))
        for i, (u, v) in enumerate(itertools.pairwise(ex)):
            p.rect(
                x(u), 49 - 21 * bx[i] / a, x(v) - x(u), 21 * bx[i] / a, F[T], f"top-{i}", 0.5, WHITE
            )
        for i, (u, v) in enumerate(itertools.pairwise(ey)):
            p.rect(216, y(v), 21 * by[i] / a, y(u) - y(v), F[V], f"side-{i}", 0.5, WHITE)
        p.note(f"Marginal counts  0–{a}   /   n = {len(rows)}")
    else:

        def padded(values):
            w = max((max(values) - min(values)) * 0.085, 1)
            return nice(min(values) - w, max(values) + w)

        x, y = p.axes(padded(xs), padded(ys), xl, yl)
        if k == "bubble":
            sizes, unit = args
            nums(sizes, len(xs), lo=0)
            top = max(sizes)
            require(min(sizes) > 0, "positive areas required")

            def radius(v):
                return 7.75 * sqrt(v / top)

            for i in sorted(range(len(xs)), key=lambda i: -sizes[i]):
                p.circle(
                    x(xs[i]), y(ys[i]), radius(sizes[i]), F[0], f"bubble-{i}", C[0], 0.56, 0.67
                )
            p.text(20, 184, unit, 7.8, AX, "start", "area-label", True)
            for i, f in enumerate([0.25, 0.5, 1]):
                p.circle(94 + 48 * i, 184, radius(top * f), F[0], f"key-{i}", C[0], 0.56, 0.67)
                p.text(106 + i * 48, 184, num(top * f, 3), 7.4, D[0], "start", f"scale-{i}")
            return
        require(len(names(args[0], 1, 5)) == len(groups), "missing groups")
        p.legend(args[0])
    for j, group in enumerate(groups):
        for i, (u, v) in enumerate(group):
            p.dot(x(u), y(v), j, f"point-{j}-{i}", 2.85)
