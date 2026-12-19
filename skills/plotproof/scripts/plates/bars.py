"""Category, paired, additive and benchmark comparisons."""

from decimal import Decimal

from geometry import require

from .ink import (
    AX,
    GRID,
    PALE,
    WHITE,
    B,
    C,
    D,
    F,
    R,
    T,
    V,
    centers,
    fields,
    matrix,
    names,
    nice,
    num,
    nums,
    seq,
)


def sample(k):
    tasks = ["Core", "Shift", "Long", "Few"]
    if k in ("bar", "horizontal", "lollipop", "diverging"):
        cats = ["Base", "No reg.", "No aug.", "No mix", "Full"]
        values = [55, 62, 66, 73, 85]
        unit = "Accuracy (%)"
        if k == "horizontal":
            cats, values, unit = (
                ["System A", "System B", "System C", "System D", "System E"],
                [920, 765, 634, 411, 298],
                "Requests per second",
            )
        if k == "lollipop":
            cats, values, unit = (
                ["Shape", "Size", "Color", "Noise", "Other"],
                [32, 27, 20, 14, 7],
                "Share (%)",
            )
        if k == "diverging":
            cats, values, unit = (
                ["Noise", "Width", "Depth", "Skip", "Loss"],
                [-3.4, -1.5, 1.7, 4.2, 6.3],
                "Change (pp)",
            )
        return {"categories": cats, "values": values, "unit": unit}
    if k in ("grouped", "dumbbell", "slope", "bullet", "tornado"):
        cols = ["A", "B"]
        rows = [[78.4, 68.2], [86.1, 75.4], [67.9, 62.1], [74.3, 58.9]]
        unit = "Success rate (%)"
        if k == "slope":
            rows, cols = [[48, 73], [70, 55], [58, 64], [81, 90]], ["Before", "After"]
        elif k == "bullet":
            rows, cols = [[78, 70], [86, 90], [67, 64], [74, 83]], ["Observed", "Target"]
        elif k == "tornado":
            rows, cols, unit = (
                [[-8.7, 7.2], [-5.2, 6.9], [-4.3, 5.5], [-3.6, 2.5]],
                ["Low", "High"],
                "Change (pp)",
            )
        return {"categories": tasks, "series": cols, "rows": rows, "unit": unit}
    if k == "waterfall":
        return {
            "stages": ["Initial", "Prune", "Cache", "Verify", "Final"],
            "start": 92,
            "deltas": [-29, -12, 9],
            "unit": "Time (ms)",
        }
    return {
        "categories": tasks,
        "parts": ["Load", "Train", "Eval"],
        "rows": [[18, 44, 15], [20, 55, 16], [28, 23, 21], [19, 32, 11]],
        "unit": "Time (ms)" if k == "stack" else "Cases",
    }


def rank_bar(p, k, d):
    labels, vs, unit = fields(d, "categories", "values", "unit")
    n = len(names(labels, 1, 8))
    nums(vs, n)
    if k == "diverging":
        p.unit(unit)
        top = max(map(abs, vs))
        limit = nice(0, top, 2)[-1]
        y = p.yticks(seq(-limit, limit, 5), bottom=139, top=39)
        xs = centers(n)
        p.categories(labels, xs, 157)
        for i, (x, v) in enumerate(zip(xs, vs, strict=True)):
            j = T if v >= 0 else R
            p.bar(x - 10, min(y(0), y(v)), 20, abs(y(v) - y(0)), j, f"bar-{i}")
            p.text(
                x,
                y(v) + (-6 if v >= 0 else 6),
                num(v, 2, True),
                7.8,
                D[j],
                key=f"value-{i}",
                b=True,
            )
        p.line(32, y(0), 242, y(0), AX, 0.9, "reference")
        p.note("Signed difference from the reference")
        return
    require(min(vs) >= 0, "use signed bars for negative values")
    if k in ("horizontal", "lollipop"):
        x = p.xticks(nice(0, max(vs) * 1.19), left=55, top=24, bottom=150)
        ys = centers(n, 24, 149)
        p.note(unit)
        for i, (label, v, y) in enumerate(zip(labels, vs, ys, strict=True)):
            j = T if v == max(vs) else B
            p.text(50, y, label, 7.7, AX, "end", f"cat-{i}")
            if k == "horizontal":
                p.bar(55, y - 6, x(v) - 55, 12, j, f"bar-{i}")
            else:
                p.line(55, y, x(v), y, C[j], 1.25, f"stem-{i}")
                p.dot(x(v), y, j, f"point-{i}", 3.65)
            p.text(x(v) + 7, y, num(v, 2), 7.8, D[j], "start", f"value-{i}", True)
        p.line(55, 24, 55, 150)
        return
    xs = centers(n)
    p.unit(unit)
    y = p.yticks(nice(0, max(vs) * 1.065))
    p.categories(labels, xs)
    width = min(25, 122 / n)
    for i, (x, v) in enumerate(zip(xs, vs, strict=True)):
        j = T if v == max(vs) else B
        p.bar(x - width / 2, y(v), width, 144 - y(v), j, f"bar-{i}")
        p.text(x, y(v) - 6, num(v, 2), 8, D[j], key=f"value-{i}", b=True)
    p.note("Maximum highlighted" if max(vs) > min(vs) else "All values equal")


def paired(p, k, d):
    cats, cols, rows, unit = fields(d, "categories", "series", "rows", "unit")
    n = len(names(cats, 2, 6 if k != "grouped" else 4))
    names(cols, 2, 2)
    matrix(rows, n, 2)
    lo, hi = min(map(min, rows)), max(map(max, rows))
    if k == "grouped":
        require(lo >= 0, "grouped bars expect nonnegative values")
        y = p.yticks(nice(0, hi * 1.19))
        xs = centers(n, 32, 243)
        p.unit(unit)
        p.categories(cats, xs)
        for i, (u, row) in enumerate(zip(xs, rows, strict=True)):
            for j, (v, x) in enumerate(zip(row, (u - 10, u + 10), strict=True)):
                p.bar(x - 7.7, y(v), 15.4, 144 - y(v), j, f"bar-{i}-{j}")
                p.text(x, y(v) - 5.8, num(v, 1), 7.4, D[j], key=f"value-{i}-{j}", b=True)
            top = y(max(row)) - 12.4
            diff = Decimal(str(row[0])) - Decimal(str(row[1]))
            p.path(
                [(u - 10, top + 2), (u - 10, top), (u + 10, top), (u + 10, top + 2)],
                C[T],
                0.66,
                f"bracket-{i}",
            )
            p.text(
                u,
                top - 5.2,
                num(diff, 1, True) + (" pp" if unit.endswith("(%)") else ""),
                7.8,
                D[T],
                key=f"delta-{i}",
                b=True,
            )
        p.legend(cols, mode="bar")
        return
    if k == "slope":
        left, right = 72, 184
        p.unit(unit)
        y = p.yticks(nice(lo, hi), left=32, right=224, top=37, bottom=139, grid=False)
        for j, x in enumerate((left, right)):
            p.line(x, 35, x, 140, GRID)
            p.text(x, 154, cols[j], 8, AX, key=f"cat-{j}", b=True)
        for i, (a, b) in enumerate(rows):
            p.line(left, y(a), right, y(b), C[i], 1.35, f"link-{i}")
            for j, (u, v) in enumerate([(left, a), (right, b)]):
                p.dot(u, y(v), i, f"point-{i}-{j}", 3)
                p.text(
                    u + (-6 if not j else 6),
                    y(v),
                    num(v),
                    7.8,
                    D[i],
                    "start" if j else "end",
                    f"value-{i}-{j}",
                    True,
                )
        p.legend(cats)
        return
    ys = centers(n, 26, 145)
    if k == "tornado":
        require(
            all(a <= 0 <= b for a, b in rows),
            "tornado expects signed effects on opposite sides of zero",
        )
        v = nice(0, max(-lo, hi) * 1.16, 2)[-1]
        ticks = seq(-v, v, 5)
    elif k == "bullet":
        require(lo >= 0, "bullet values must be nonnegative")
        ticks = nice(0, hi * 1.06)
    else:
        pad = max((hi - lo) * 0.24, 1)
        ticks = nice(lo - pad, hi + pad)
    x = p.xticks(ticks, 45, 240, 145, 26)
    p.xlabel(unit)
    for i, (a, b) in enumerate(rows):
        y = ys[i]
        p.text(39, y, cats[i], 7.9, AX, "end", f"cat-{i}")
        if k == "tornado":
            for j, v in enumerate([a, b]):
                w = abs(x(v) - x(0))
                p.bar(min(x(v), x(0)), y - 6.5, w, 13, [V, T][j], f"bar-{i}-{j}")
                p.text(
                    x(v) + (-4 if not j else 4),
                    y,
                    num(v, 1, True),
                    7.3,
                    D[[V, T][j]],
                    "start" if j else "end",
                    f"value-{i}-{j}",
                    True,
                )
        elif k == "bullet":
            p.rect(45, y - 6.7, 195, 13.4, PALE)
            p.bar(45, y - 4, x(a) - 45, 8, T, f"bar-{i}")
            p.line(x(b), y - 7, x(b), y + 7, C[V], 1.9, f"target-{i}")
            p.text(x(a), y - 9.6, num(a), 7.3, D[T], "end", f"value-{i}", True)
            p.text(x(b) + 2, y + 10, num(b), 7.2, D[V], "start", f"goal-{i}", True)
        else:
            p.line(x(a), y, x(b), y, GRID, 2.15, f"link-{i}")
            for j, v in enumerate([a, b]):
                right = (j == 0) == (a >= b)
                p.dot(x(v), y, j, f"point-{i}-{j}", 3.4)
                p.text(
                    x(v) + (6 if right else -6),
                    y,
                    num(v, 2),
                    7.45,
                    D[j],
                    "start" if right else "end",
                    f"value-{i}-{j}",
                    True,
                )
    if k == "tornado":
        p.line(x(0), 26, x(0), 145, AX, 0.8, "reference")
        p.legend(cols, [V, T], "bar")
    elif k == "bullet":
        p.bar(68, 180, 13, 8, 0, "key-0")
        p.text(86, 184, cols[0], 7.8, D[T], "start", "legend-0", True)
        p.line(143, 178, 143, 190, C[V], 1.9, "key-1")
        p.text(150, 184, cols[1], 7.8, D[V], "start", "legend-1", True)
    else:
        p.legend(cols)


def draw(p, k, d):
    if k in ("bar", "horizontal", "lollipop", "diverging"):
        return rank_bar(p, k, d)
    if k in ("grouped", "dumbbell", "slope", "bullet", "tornado"):
        return paired(p, k, d)
    if k == "waterfall":
        stages, start, changes, unit = fields(d, "stages", "start", "deltas", "unit")
        n = len(names(stages, 3, 8))
        nums([start], lo=0)
        nums(changes, n - 2)
        accum = [Decimal(str(start))]
        for v in changes:
            accum.append(accum[-1] + Decimal(str(v)))
        require(min(accum) >= 0, "nonnegative cumulative levels required")
        y = p.yticks(nice(0, float(max(accum)) * 1.13))
        xs = centers(n)
        p.unit(unit)
        p.categories(stages, xs)
        for i, x in enumerate(xs):
            start = 0 if i in (0, n - 1) else float(accum[i - 1])
            stop = float(accum[min(i, n - 2)])
            a, b = sorted([y(start), y(stop)])
            if i < n - 1:
                p.line(x + 10, y(stop), xs[i + 1] - 10, y(stop), AX, 0.56, f"bridge-{i}", "2.3 1.9")
            total = i in (0, n - 1)
            j = B if total else (T if stop > start else R)
            p.bar(x - 10, a, 20, b - a, j, f"bar-{i}")
            p.text(
                x,
                a - 6,
                num(stop if total else changes[i - 1], 2, not total),
                7.9,
                D[j],
                key=f"value-{i}",
                b=True,
            )
        p.legend(["Level", "Added", "Removed"], [B, T, R], "bar")
        return
    cats, ms, rows, unit = fields(d, "categories", "parts", "rows", "unit")
    n = len(names(cats, 1, 6))
    matrix(rows, n, len(names(ms, 2, 4)), lo=0)
    require(min(map(sum, rows)) > 0, "positive totals required")
    frac = k == "percent"
    p.unit("Share of " + unit.lower() + " (%)" if frac else unit)
    y = p.yticks([0, 25, 50, 75, 100] if frac else nice(0, max(map(sum, rows)) * 1.11))
    xs = centers(n)
    p.categories(cats, xs)
    for i, (x, row) in enumerate(zip(xs, rows, strict=True)):
        start = 0
        for j, v in enumerate(row):
            stop = start + (100 * v / sum(row) if frac else v)
            a, b = y(stop), y(start)
            p.rect(x - 14, a, 28, b - a, F[j], f"segment-{i}-{j}", 0.55, WHITE)
            if b - a >= 9:
                p.text(x, (a + b) / 2, num(stop - start, 1), 7.2, key=f"value-{i}-{j}", b=True)
            start = stop
        if not frac:
            p.text(x, y(start) - 6, num(start, 2), 7.9, D[T], key=f"sum-{i}", b=True)
    p.legend(ms, mode="swatch")
