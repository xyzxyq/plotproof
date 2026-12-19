"""Provided intervals, nested quantiles, empirical coverage and funnel limits."""

from geometry import require

from .ink import (
    AX,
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
    ordered,
)


def sample(k):
    categories = ["Core", "Shift", "Long", "Few", "Mixed"]
    if k in ("forest", "ratio"):
        if k == "ratio":
            return {
                "categories": categories,
                "unit": "Risk ratio",
                "interval": "95% CI",
                "ticks": [0.25, 0.5, 1, 2, 4],
                "rows": [
                    [0.64, 0.43, 0.93],
                    [0.55, 0.34, 0.83],
                    [1.25, 0.91, 1.8],
                    [0.84, 0.51, 1.41],
                    [1.63, 1.16, 2.34],
                ],
            }
        return {
            "categories": categories,
            "unit": "Difference (pp)",
            "interval": "95% CI",
            "ticks": [-6, -3, 0, 3, 6, 9],
            "rows": [
                [4.2, 2.4, 6.4],
                [5.3, 1.5, 8.1],
                [1, -1.3, 3.4],
                [-1.9, -4.8, 0.8],
                [2.7, 0.5, 5.6],
            ],
        }
    if k == "range":
        return {
            "categories": categories,
            "unit": "Temperature (°C)",
            "ticks": [0, 20, 40, 60, 80, 100],
            "ranges": [[9, 47], [17, 58], [31, 67], [16, 82], [56, 91]],
        }
    if k == "fan":
        return {
            "x": list(range(7)),
            "unit": "Response",
            "xlabel": "Forecast horizon",
            "ticks": [0, 20, 40, 60, 80, 100],
            "quantiles": [
                [22, 25, 28, 31, 35],
                [29, 36, 42, 45, 52],
                [38, 42, 51, 55, 65],
                [26, 38, 46, 54, 67],
                [36, 49, 56, 64, 79],
                [42, 54, 64, 77, 89],
                [38, 55, 68, 83, 97],
            ],
        }
    if k == "coverage":
        return {
            "unit": "Response",
            "interval": "90% prediction interval",
            "observations": [62, 47, 57, 65, 35, 76, 67, 55, 58, 79],
            "ranges": [
                [44, 69],
                [31, 62],
                [46, 72],
                [53, 72],
                [41, 65],
                [51, 77],
                [61, 85],
                [49, 74],
                [37, 52],
                [66, 92],
            ],
        }
    return {
        "center": 0,
        "estimates": [
            -0.1,
            0.13,
            -0.22,
            0.34,
            -0.52,
            0.08,
            0.45,
            0.89,
            0.23,
            -0.96,
            0.71,
            -0.41,
            0.29,
            0.33,
            -0.31,
            -0.8,
        ],
        "standard_errors": [
            0.1,
            0.15,
            0.19,
            0.23,
            0.35,
            0.31,
            0.29,
            0.4,
            0.19,
            0.56,
            0.51,
            0.23,
            0.45,
            0.54,
            0.38,
            0.49,
        ],
    }


def draw(p, k, d):
    if k in ("forest", "ratio", "range"):
        cats, unit, ticks, rows, *extra = fields(
            d,
            "categories",
            "unit",
            "ticks",
            "ranges" if k == "range" else "rows",
            *(("interval",) if k != "range" else ()),
        )
        n = len(names(cats, 1, 7))
        matrix(rows, n, 2 if k == "range" else 3)
        x = p.xticks(nums(ticks), 45, 229 if k == "range" else 173, 146, 30, k == "ratio")
        p.xlabel(unit)
        p.unit("Group")
        if k != "range":
            ref = 1 if k == "ratio" else 0
            p.line(x(ref), 30, x(ref), 146, AX, 0.87, "reference", "3 2")
            p.text(212, 24, extra[0], 7.7, AX, key="interval", b=True)
        for i, (name, coords, y) in enumerate(zip(cats, rows, centers(n, 30, 145), strict=True)):
            p.text(40, y, name, 7.55, AX, "end", f"cat-{i}")
            lo, hi = coords[-2:]
            require(lo <= hi, "reversed endpoints")
            if k == "range":
                j = i % 3
                p.line(x(lo), y, x(hi), y, F[j], 4.25, f"span-{i}")
                for z, tag, dx, alignment in [(lo, "start", -5, "end"), (hi, "end", 5, "start")]:
                    p.dot(x(z), y, 0, f"{tag}-{i}", 2.55)
                    p.text(x(z) + dx, y, num(z), 7.45, D[j], alignment, f"{tag}-val-{i}", True)
            else:
                mid = coords[0]
                require(lo <= mid <= hi, "estimate outside limits")
                p.line(x(lo), y, x(hi), y, C[T], 1.1, f"span-{i}")
                for side, z in enumerate([lo, hi]):
                    p.line(x(z), y - 2.2, x(z), y + 2.2, C[T], 0.8, f"cap-{i}-{side}")
                p.dot(x(mid), y, T, f"mid-{i}", 3.25)
                p.text(
                    212,
                    y,
                    f"{num(mid, 2)}  [{num(lo, 2)}, {num(hi, 2)}]",
                    7.3,
                    D[T],
                    key=f"value-{i}",
                )
        p.note(
            "Lower and upper limits"
            if k == "range"
            else "Estimates with " + extra[0] + "    /    Reference = " + str(ref)
        )
    elif k == "fan":
        xs, unit, xl, ticks, qs = fields(d, "x", "unit", "xlabel", "ticks", "quantiles")
        matrix(qs, len(ordered(nums(xs))), 5)
        require(all(row == sorted(row) for row in qs), "crossing quantiles")
        x, y = p.axes(xs, nums(ticks), xl, unit)

        def curve(j):
            return [(x(a), y(row[j])) for a, row in zip(xs, qs, strict=True)]

        for j, c in [(0, "#D5EDE6"), (1, "#85CAB9")]:
            p.path(curve(j) + curve(4 - j)[::-1], "none", 0, f"band-{j}", fill=c, closed=True)
            p.rect(27 + 77 * j, 180.5, 11, 7, c, f"key-{j}")
            p.text(42 + 77 * j, 184, ["5–95%", "25–75%"][j], 7.8, AX, "start", f"legend-{j}")
        p.path(curve(2), C[T], 1.46, "median")
        for i, (a, b) in enumerate(curve(2)):
            p.dot(a, b, T, f"point-{i}")
        p.line(178, 184, 190, 184, C[0], 1.5)
        p.text(194, 184, "Median", 7.8, D[0], "start", "legend-2", True)
    elif k == "coverage":
        unit, label, vs, rows = fields(d, "unit", "interval", "observations", "ranges")
        n = len(nums(vs))
        matrix(rows, n, 2)
        require(n <= 15, "split into more panels for this many cases")
        y = p.yticks(nice(min(min(vs), min(map(min, rows))), max(max(vs), max(map(max, rows)))))
        p.unit(unit)
        xs = centers(n)
        p.categories([str(i + 1) for i in range(n)], xs)
        hits = 0
        for i, (x, v, (lo, hi)) in enumerate(zip(xs, vs, rows, strict=True)):
            require(lo <= hi, "bad interval")
            inside = lo <= v <= hi
            hits += int(inside)
            j = T if inside else R
            p.rect(x - 3.8, y(hi), 7.6, y(lo) - y(hi), F[j], f"span-{i}")
            p.dot(x, y(v), j, f"obs-{i}", 3)
        p.text(243, 24, f"{hits}/{n} covered", 7.85, D[T], "end", "coverage", True)
        p.xlabel("Case")
        p.note(label + "   /   Markers show observations")
    else:
        center, est, se = fields(d, "center", "estimates", "standard_errors")
        nums([center])
        nums(se, len(nums(est)), 0)
        require(min(se) > 0, "SE must be positive")
        ma = nice(0, max(se))[-1]
        delta = 1.96 * ma
        p.unit("Standard error")
        p.xlabel("Estimate")
        x = p.xticks(nice(min(min(est), center - delta), max(max(est), center + delta)), grid=False)
        y = p.yticks(nice(0, ma), top=144, bottom=35)
        p.path(
            [(x(center - delta), y(ma)), (x(center), y(0)), (x(center + delta), y(ma))],
            C[V],
            0.89,
            "wedge",
            "3 2",
            "#F4EFF8",
        )
        p.line(x(center), 35, x(center), 144, AX, 0.73, "reference", "2 2")
        for i, (v, e) in enumerate(zip(est, se, strict=True)):
            p.dot(x(v), y(e), T, f"point-{i}", 2.85)
        p.note("Reference " + num(center, 3) + " ± 1.96 SE    /    SE increases downward")
