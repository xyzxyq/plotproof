"""Small-multiple stars, common radial scales and discrete multi-objective fronts."""

import math
from decimal import Decimal

from geometry import require

from .ink import (
    AX,
    GRID,
    WHITE,
    B,
    C,
    D,
    T,
    V,
    fields,
    matrix,
    names,
    num,
    nums,
    pos,
    seq,
)


def sample(kind):
    if kind in ("radar", "star", "parallel"):
        return {
            "axes": ["Recall", "F1", "Speed", "Stability", "Cost", "RAM"],
            "bounds": [[0, 100]] * 6,
            "direction": ["max"] * 4 + ["min"] * 2,
            "methods": ["Model A", "Model B"],
            "values": [[92, 83, 69, 88, 23, 38], [62, 66, 88, 54, 43, 17]],
        }
    if kind == "pareto":
        return {
            "x": "Latency (ms)",
            "y": "Accuracy (%)",
            "direction": ["min", "max"],
            "xticks": [0, 20, 40, 60, 80],
            "yticks": [60, 70, 80, 90, 100],
            "ids": list("ABCDEFGHIJKLM"),
            "points": [
                [8, 68],
                [15, 78],
                [35, 88],
                [21, 76],
                [68, 95],
                [6, 62],
                [50, 92],
                [25, 84],
                [72, 82],
                [43, 73],
                [56, 88],
                [62, 78],
                [30, 69],
            ],
        }
    if kind == "ternary":
        return {
            "parts": ["Solute", "Solvent A", "Solvent B"],
            "groups": ["Family A", "Family B"],
            "compositions": [
                [[32, 50, 18], [18, 64, 18], [49, 26, 25], [27, 41, 32], [40, 46, 14]],
                [[14, 24, 62], [30, 16, 54], [38, 22, 40], [22, 10, 68], [16, 40, 44]],
            ],
        }
    return {
        "labels": [f"{i}°" for i in range(0, 360, 30)],
        "values": [85, 56, 28, 38, 71, 93, 66, 40, 23, 46, 65, 72],
        "unit": "Response (%)",
        "limit": 100,
    }


def profiles(p, kind, d):
    axes, bounds, dirs, ms, vs = fields(d, "axes", "bounds", "direction", "methods", "values")
    n = len(names(axes, 3, 9))
    m = len(names(ms, 1, 2 if kind == "star" else 4))
    matrix(bounds, n, 2)
    matrix(vs, m, n)
    require(len(dirs) == n and set(dirs) <= {"min", "max"}, "specify min/max per axis")
    norms = []
    for i, (lo, hi) in enumerate(bounds):
        require(
            lo < hi and all(lo <= row[i] <= hi for row in vs), "outside the declared axis domain"
        )
    for row in vs:
        norms.append(
            [
                ((v - a) / (b - a) if direction == "max" else (b - v) / (b - a))
                for v, (a, b), direction in zip(row, bounds, dirs, strict=True)
            ]
        )
    if kind == "parallel":
        p.unit("Normalized utility  (0–1)")
        xs = seq(29, 227, n)
        y = p.yticks([0, 0.25, 0.5, 0.75, 1], 29, 227)
        for i, x in enumerate(xs):
            p.line(x, 35, x, 144, AX, 0.55, f"spine-{i}")
        for j in reversed(range(m)):
            pts = [(x, y(v)) for x, v in zip(xs, norms[j], strict=True)]
            p.path(pts, C[j], 1.45, f"profile-{j}", "3 2" if j == V else None)
            for i, (x, z) in enumerate(pts):
                p.dot(x, z, j, f"point-{j}-{i}")
        p.categories(axes, xs)
        p.text(128, 165, "Higher is better after scaling", 7.1, AX, key="scale")
        p.legend(ms, mode="line")
        return
    star = kind == "star"
    centers = [128] if not star or m == 1 else [65, 191]
    for k, cx in enumerate(centers):
        cy, r = (91, 39) if star else (94, 61)

        def xy(i, t, cx=cx, cy=cy, r=r):
            return pos(cx, cy, r * t, i, n)

        for s in range(4, 0, -1):
            if star:
                p.circle(
                    cx, cy, r * s / 4, WHITE if s % 2 else "#F4F8FA", f"ring-{k}-{s}", GRID, 0.44
                )
            else:
                p.path(
                    [xy(i, s / 4) for i in range(n)],
                    GRID,
                    0.52,
                    f"ring-{k}-{s}",
                    fill=WHITE if s % 2 else "#F4F8FA",
                    closed=True,
                )
        for i, axis in enumerate(axes):
            p.line(cx, cy, *xy(i, 1), GRID, 0.5, f"spoke-{k}-{i}")
            x, y = xy(i, 1 + (11 if star else 10) / r)
            align = "middle" if star or abs(x - cx) < 1 else ("end" if x < cx else "start")
            p.text(x, y, axis, 7.1 if star else 8.15, AX, align, f"axis-{k}-{i}", True)
        if not star:
            for s in [1, 0.5]:
                x1, y1 = xy(n - 0.5, s * math.cos(math.pi / n))
                p.text(x1 - 2, y1 - 2.5, num(s), 6.8, AX, "end", f"radial-{s}")
        for j in [k] if star else reversed(range(m)):
            pts = [xy(i, v) for i, v in enumerate(norms[j])]
            p.path(
                pts,
                C[j],
                0.9 if star else 1.55,
                f"profile-{j}",
                None if star or j != V else "3 2",
                C[j],
                True,
                0.12,
            )
            for i, (x, y) in enumerate(pts):
                if star:
                    p.line(cx, cy, x, y, C[j], 2.15, f"ray-{j}-{i}")
                p.dot(x, y, j, f"point-{j}-{i}", 2.55 if star else 2.9)
            if star:
                p.circle(cx, cy, 1.65, C[j])
                p.text(cx, 158, ms[j], 9, D[j], key=f"legend-{j}", b=True)
    if star:
        p.note("Normalized utility from center to rim   /   0 to 1")
    else:
        p.legend(ms, mode="line")
        p.text(247, 25, "Utility  0–1", 7.25, AX, "end", "scale")


def frontier(rows, dirs):
    """Exact comparisons of the input decimals. Equal points retain every ID."""
    require(
        dirs in (["min", "min"], ["max", "min"], ["min", "max"], ["max", "max"]),
        "specify two objective directions",
    )
    a, b = [1 if s == "max" else -1 for s in dirs]
    groups = {}
    for i, (x, y) in enumerate(rows):
        groups.setdefault((a * Decimal(str(x)), b * Decimal(str(y))), []).append(i)
    best = None
    front = []
    for (x, y), ids in sorted(groups.items(), reverse=True):
        if best is None or y > best:
            front.extend(ids)
            best = y
    return sorted(front, key=lambda i: rows[i][0])


def pareto(p, d):
    xl, yl, dirs, xt, yt, ids, rows = fields(
        d, "x", "y", "direction", "xticks", "yticks", "ids", "points"
    )
    names(ids, 1, 10000)
    matrix(rows, len(ids), 2)
    idx = frontier(rows, dirs)
    suffix = lambda direction: "  (lower better)" if direction == "min" else "  (higher better)"
    x, y = p.axes(nums(xt), nums(yt), xl + suffix(dirs[0]), yl + suffix(dirs[1]))
    pts = [(x(a), y(b)) for a, b in rows]
    unique = list(dict.fromkeys(pts[i] for i in idx))
    if len(unique) > 1:
        p.path(unique, C[T], 1.25, "front", "3.2 2.1")
    for i in sorted(range(len(pts)), key=lambda i: i in idx):
        a, b = pts[i]
        if i in idx:
            p.circle(a, b, 4.3, WHITE, f"halo-{i}", C[T], 0.6)
        p.dot(a, b, T if i in idx else V, f"candidate-{i}", 2.85)
    p.text(246, 24, f"{len(idx)} / {len(ids)} on front", 7.5, D[T], "end", "total", True)
    p.legend(["Non-dominated", "Dominated"])
    return [ids[i] for i in idx]


def draw(p, kind, d):
    if kind in ("radar", "star", "parallel"):
        return profiles(p, kind, d)
    if kind == "pareto":
        return pareto(p, d)
    if kind == "ternary":
        labels, gs, comps = fields(d, "parts", "groups", "compositions")
        names(labels, 3, 3)
        require(len(names(gs, 1, 4)) == len(comps), "missing composition group")
        vertices = [(128, 36), (56, 160.707658), (200, 160.707658)]

        def place(v):
            return tuple(
                sum(a * b for a, b in zip(v, coords, strict=True)) / 100
                for coords in zip(*vertices)
            )

        p.path(vertices, AX, 0.75, "triangle", fill="#F7FAFC", closed=True)
        for i in range(3):
            for level in [20, 40, 60, 80]:
                one = [level, 100 - level, 0]
                two = [level, 0, 100 - level]
                p.line(*place(one[-i:] + one[:-i]), *place(two[-i:] + two[:-i]), GRID, 0.46)
        for i, (u, v) in enumerate([(128, 26), (30, 161), (226, 161)]):
            p.text(u, v, labels[i], 8, AX, key=f"part-{i}", b=True)
        for level in [20, 40, 60, 80]:
            a, b = place([level, 100 - level, 0])
            p.text(a - 5, b, num(level), 7, AX, "end", f"level-{level}")
        p.text(242, 27, "Parts (%)", 7.3, AX, "end", "unit")
        for j, rows in enumerate(comps):
            for i, row in enumerate(matrix(rows, m=3, lo=0)):
                require(sum(Decimal(str(v)) for v in row) == 100, "expect parts summing to 100")
                p.dot(*place(row), j, f"sample-{j}-{i}", 3.25)
        p.legend(gs)
        return
    labels, vs, unit, limit = fields(d, "labels", "values", "unit", "limit")
    nums([limit], 1, 0)
    require(limit > 0, "positive radius domain required")
    n = len(names(labels, 4, 20))
    nums(vs, n, 0, limit)
    cx, cy, r = 128, 94, 61
    for s in range(1, 5):
        p.circle(cx, cy, r * s / 4, "none", f"ring-{s}", GRID, 0.48)
    for i, (v, label) in enumerate(zip(vs, labels, strict=True)):

        def xy(a, f):
            return pos(cx, cy, r * f, a, n)

        verts = [(cx, cy)] + [xy(a, v / limit) for a in seq(i - 0.455, i + 0.455, 24)]
        k = T if i % 2 == 0 else B
        p.path(verts, C[k], 0.65, f"wedge-{i}", fill=C[k], closed=True, alpha=0.73)
        p.text(*xy(i, 1.19), label, 7.35, AX, key=f"angle-{i}")
        if v >= limit * 0.52:
            p.text(*xy(i, v / limit - 0.13), num(v), 7.1, WHITE, key=f"value-{i}", b=True)
    p.circle(cx, cy, 1.35, WHITE)
    p.note(unit + "    /    Radius  0–" + num(limit) + "    /    Four equal steps")
