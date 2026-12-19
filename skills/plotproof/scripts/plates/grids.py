"""Count, probability and signed matrices. Values are not silently rescaled."""

import itertools
import math
import statistics
from collections import Counter

from geometry import require

from .frequency import bin_ids
from .ink import (
    AX,
    INK,
    WHITE,
    C,
    F,
    blend,
    fields,
    matrix,
    names,
    num,
    nums,
    text_color,
)
from .relations import PAIRS


def sample(k):
    if k == "bin2d":
        return {
            "xedges": [0, 20, 40, 60, 80, 100],
            "yedges": [0, 20, 40, 60, 80, 100],
            "pairs": PAIRS,
            "xlabel": "Input",
            "ylabel": "Output",
        }
    if k == "correlation":
        return {
            "features": ["P", "Q", "R", "S", "T"],
            "samples": [
                [2, 3, 3, 5, 7, 8, 9, 9],
                [2, 4, 6, 3, 8, 7, 6, 9],
                [6, 9, 7, 6, 6, 4, 5, 3],
                [2, 1, 4, 5, 8, 6, 2, 9],
                [4, 7, 5, 2, 1, 6, 8, 9],
            ],
        }
    labels = list("ABCD")
    if k == "confusion":
        return {
            "classes": labels,
            "counts": [[47, 1, 6, 2], [3, 38, 7, 1], [1, 4, 36, 3], [0, 4, 2, 51]],
        }
    if k == "attention":
        return {
            "queries": labels,
            "keys": labels,
            "weights": [
                [0.62, 0.12, 0.08, 0.18],
                [0.08, 0.67, 0.14, 0.11],
                [0.07, 0.19, 0.48, 0.26],
                [0.23, 0.12, 0.1, 0.55],
            ],
        }
    return {
        "rows": ["Model A", "Model B", "Model C", "Model D"],
        "columns": ["Core", "Shift", "Rare", "Noise", "Mix"],
        "values": [
            [82, 75, 72, 65, 79],
            [75, 80, 50, 38, 69],
            [71, 46, 54, 41, 62],
            [58, 59, 37, 28, 53],
        ],
        "unit": "Score (%)",
        "domain": [0, 100] if k == "dot-matrix" else [20, 90],
    }


def color(c, lo, hi, signed):
    if signed:
        return blend("#F5F8FA", C[0] if c >= 0 else C[1], abs(c))
    return blend("#EFF6F7", C[0], (c - lo) / (hi - lo))


def draw(p, k, d):
    signed = k == "correlation"
    if k == "bin2d":
        ex, ey, rows, xl, yl = fields(d, "xedges", "yedges", "pairs", "xlabel", "ylabel")
        matrix(rows, m=2)
        bx, by = [bin_ids(list(v), edges) for v, edges in zip(zip(*rows), [ex, ey], strict=True)]
        for edges in [ex, ey]:
            require(
                all(
                    math.isclose(v - u, edges[1] - edges[0], rel_tol=1e-9)
                    for u, v in itertools.pairwise(edges)
                ),
                "use equal-width bins",
            )
        counts = Counter(zip(bx, by, strict=True))
        x, y = p.axes(ex, ey, xl, yl)
        for i, (a, b) in enumerate(itertools.pairwise(ex)):
            for j, (u, v) in enumerate(itertools.pairwise(ey)):
                z = counts[i, j]
                c = color(z, 0, max(counts.values()), False)
                p.rect(x(a), y(v), x(b) - x(a), y(u) - y(v), c, f"cell-{i}-{j}", 0.6, WHITE)
                p.text(
                    (x(a) + x(b)) / 2,
                    (y(u) + y(v)) / 2,
                    str(z),
                    8,
                    text_color(c),
                    key=f"value-{i}-{j}",
                    b=True,
                )
        p.note(f"Counts   /   n = {len(rows)}   /   Outer edge included")
        return
    if signed:
        rs, raw = fields(d, "features", "samples")
        cs = rs
        matrix(raw, len(names(rs, 2, 7)), len(raw[0]))
        require(
            min(map(len, raw)) > 1 and all(max(row) > min(row) for row in raw),
            "paired, nonconstant columns required",
        )
        vs = [[statistics.correlation(a, b) for b in raw] for a in raw]
        lo, hi = -1, 1
        unit = "Pearson r"
    elif k == "confusion":
        rs, vs = fields(d, "classes", "counts")
        cs = rs
        matrix(vs, len(rs), len(cs), lo=0, integer=True)
        lo, hi = 0, max(map(max, vs))
        unit = "Row = actual   /   Column = predicted"
    elif k == "attention":
        rs, cs, vs = fields(d, "queries", "keys", "weights")
        matrix(vs, len(rs), len(cs), lo=0, hi=1)
        require(all(abs(math.fsum(row) - 1) < 1e-9 for row in vs), "each query must sum to 1")
        lo, hi = 0, 1
        unit = "Row = query   /   Column = key"
    else:
        rs, cs, vs, unit, limits = fields(d, "rows", "columns", "values", "unit", "domain")
        lo, hi = nums(limits, 2)
        matrix(vs, len(rs), len(cs), lo=lo, hi=hi)
    require(lo < hi, "empty colour range")
    n, m = len(names(rs, 1, 8)), len(names(cs, 1, 8))
    dot = k == "dot-matrix"
    require(not dot or lo == 0, "bubble area scale starts at zero")
    w, h = 185 / m, 113 / n
    p.unit(unit)
    for j, label in enumerate(cs):
        p.text(55 + (j + 0.5) * w, 156, label, 7.7, AX, key=f"col-{j}", b=True)
    for i, (label, row) in enumerate(zip(rs, vs, strict=True)):
        y = 33 + (i + 0.5) * h
        p.text(49, y, label, 7.65, AX, "end", f"row-{i}", True)
        for j, v in enumerate(row):
            if signed and i < j:
                continue
            x = 55 + (j + 0.5) * w
            if dot:
                r = min(h, w) * 0.46 * math.sqrt(v / hi)
                if v:
                    p.circle(x, y, r, F[i % 5], f"cell-{i}-{j}", C[i % 5], 0.62, 0.75)
                p.text(x, y, num(v), 7.35, INK, key=f"value-{i}-{j}", b=True)
            else:
                c = color(v, lo, hi, signed)
                p.rect(x - w / 2, y - h / 2, w, h, c, f"cell-{i}-{j}", 0.8, WHITE)
                p.text(x, y, num(v, 2), 7.8, text_color(c), key=f"value-{i}-{j}", b=True)
    if dot:
        p.note(f"Area proportional to score   /   Scale 0–{num(hi)}")
        return
    for i in range(80):
        p.rect(
            62 + 1.65 * i,
            181,
            2.4 if i < 79 else 1.65,
            6,
            color(lo + (hi - lo) * i / 79, lo, hi, signed),
        )
    for x, s, a in [(57, num(lo), "end"), (199, num(hi), "start")]:
        p.text(x, 184, s, 7.7, AX, a)
    if signed:
        p.text(128, 184, "0", 7.4, INK, key="midpoint", b=True)
