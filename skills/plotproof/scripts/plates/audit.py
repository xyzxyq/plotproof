"""Independent, scoped checks for the main data encoding in each component.
Only the identifier catalogue is shared. No coordinates are obtained from the renderer.
This does not replace matching the source and reviewing each caption and annotation.
"""

import json
import math
import statistics as stats
from collections import Counter
from fractions import Fraction as Q
from itertools import accumulate, pairwise
from statistics import mean

from geometry import Drawing, attrs, check_legend_gap, close, points, require

from .catalog import INDEX

PALETTE = ["#006D61", "#82588D", "#356BA2", "#AD680F", "#B74532", "#607788"]
BARS = ["#58BBA4", "#BA90C8", "#82B5E3", "#F0B967", "#E78C7A", "#B3C5D1"]


def near(a, b, key):
    close(a, b, 0.00003, key)


def pair(actual, want, key):
    for a, b in zip(actual, want, strict=True):
        near(a, b, key)


def read_number(s):
    return Q(s.replace("−", "-"))


def rounded(v, n):
    x = Q(str(v))
    r = math.floor(abs(x) * 10**n + Q(1, 2))
    return Q(r if x >= 0 else -r, 10**n)


def number(doc, key, v, n=1, suffix=""):
    s = doc.get(key, "text").text
    require(
        s.endswith(suffix) and read_number(s.removesuffix(suffix)) == rounded(v, n),
        f"{key}: wrong reading {s}",
    )


def tick_axis(doc, name, log=False, expected=None, vertical=None):
    if vertical is None:
        vertical = name == "y"
    prefix = name + "-tick-"
    pairs = []
    for i in range(sum(key.startswith(prefix) for key in doc.ids)):
        u, v = points(doc.get(prefix + str(i), "path"))[0]
        lab = doc.get(f"{name}-label-{i}", "text")
        x, y = attrs(lab, "x", "y")
        near(
            y - 0.345 * float(lab.get("font-size")) if vertical else x,
            v if vertical else u,
            "tick location",
        )
        pairs.append((v if vertical else u, float(read_number(lab.text))))
    require(len(pairs) >= 2, "need independent calibration points")
    a, v = pairs[0]
    b, w = pairs[-1]
    if expected is not None:
        require(len(expected) == len(pairs), "wrong tick count")
        for (_, t), z in zip(pairs, expected, strict=True):
            near(t, z, "tick value")
    require(b != a and w > v and (not log or v > 0), "axis calibration")
    require((b < a) == (vertical and "wedge" not in doc.ids), "wrong axis direction")

    def locate(t):
        z = float(t)
        amt = (
            (math.log(z) - math.log(v)) / (math.log(w) - math.log(v)) if log else (z - v) / (w - v)
        )
        require(-0.000001 <= amt <= 1.000001, "out of view")
        return a + (b - a) * amt

    for q, r in pairs:
        near(locate(r), q, "calibration")
    return locate


def dot(doc, key, j=None):
    tag = doc.ids[key].tag.split("}")[-1]
    style = {} if j is None else {"fill": PALETTE[j]}
    if tag == "circle":
        e = doc.get(key, "circle", **style)
        require(float(e.get("r")) > 0, "invisible marker")
        return attrs(e, "cx", "cy")
    if tag == "rect":
        a, b, c, d = doc.rect(key, **style)
        return (a + c) / 2, (b + d) / 2
    pts = points(doc.get(key, "path", **style))
    return tuple(map(mean, zip(*pts)))


def poly(doc, key, pts, closed=False, **style):
    e = doc.get(key, "path", **style)
    require(e.get("d").endswith("Z") == closed, f"{key} closure")
    polyline = points(e)
    pts = list(pts)
    require(len(pts) == len(polyline), f"wrong path length {key}")
    for p, q in zip(polyline, pts, strict=True):
        pair(p, q, key)


def endpoints(doc, key, start, stop, vertical=True):
    a, b, c, d = doc.rect(key)
    pair((b, d) if vertical else (a, c), sorted([start, stop]), key)
    return (a + c) / 2 if vertical else (b + d) / 2


def objectives(doc, k, d):
    if k == "pareto":
        x = tick_axis(doc, "x", expected=d["xticks"])
        y = tick_axis(doc, "y", expected=d["yticks"])
        for axis, key, direction in zip(
            ("x", "y"), ("x-title", "unit"), d["direction"], strict=True
        ):
            doc.text(
                key, d[axis] + ("  (lower better)" if direction == "min" else "  (higher better)")
            )
        orient = [1 if t == "min" else -1 for t in d["direction"]]
        rows = [(a * orient[0], b * orient[1]) for a, b in d["points"]]
        front = [
            i
            for i, (a, b) in enumerate(rows)
            if not any(u <= a and v <= b and (a, b) != (u, v) for u, v in rows)
        ]
        front.sort(key=lambda i: d["points"][i][0])
        ids = [d["ids"][i] for i in front]
        require(json.loads(doc.ids["derived"].text) == ids, "wrong nondominated set")
        doc.text("total", f"{len(ids)} / {len(rows)} on front")
        doc.coverage("candidate-", [f"candidate-{i}" for i in range(len(rows))])
        doc.coverage("halo-", [f"halo-{i}" for i in front])
        pts = [(x(a), y(b)) for a, b in d["points"]]
        for i, p in enumerate(pts):
            pair(dot(doc, f"candidate-{i}", 0 if i in front else 1), p, "candidate")
            if i in front:
                pair(dot(doc, f"halo-{i}"), p, "halo")
        pts = list(dict.fromkeys(pts[i] for i in front))
        if len(pts) > 1:
            poly(doc, "front", pts)
        else:
            require("front" not in doc.ids, "one point cannot support a line")
        return
    if k in ("radar", "star", "parallel"):
        axes = d["axes"]
        doc.coverage("profile-", [f"profile-{j}" for j in range(len(d["methods"]))])
        for j, (name, vs) in enumerate(zip(d["methods"], d["values"], strict=True)):
            doc.text(f"legend-{j}", name)
            pts = []
            if k == "parallel":
                y = tick_axis(doc, "y")
            for i, (v, (lo, hi), direction) in enumerate(
                zip(vs, d["bounds"], d["direction"], strict=True)
            ):
                value = (v - lo) / (hi - lo)
                u = 1 - value if direction == "min" else value
                if k == "parallel":
                    doc.text(f"cat-{i}", axes[i])
                    a = points(doc.get(f"spine-{i}", "path"))[0][0]
                    expected = (a, y(u))
                else:
                    group = j if k == "star" else 0
                    doc.text(f"axis-{group}-{i}", axes[i])
                    center, tip = points(doc.get(f"spoke-{group}-{i}", "path"))
                    dx, dy = tip[0] - center[0], tip[1] - center[1]
                    ang = math.tau * i / len(axes)
                    pair(
                        (dx, dy),
                        [z * (39 if k == "star" else 61) for z in (math.sin(ang), -math.cos(ang))],
                        "spoke",
                    )
                    expected = (center[0] + dx * u, center[1] + dy * u)
                    if k == "star":
                        poly(doc, f"ray-{j}-{i}", [center, expected])
                pair(dot(doc, f"point-{j}-{i}", j), expected, "axis value")
                pts.append(expected)
            poly(doc, f"profile-{j}", pts, k != "parallel", stroke=PALETTE[j])
        return
    if k == "ternary":
        corners = points(doc.get("triangle", "path"))
        for j, rows in enumerate(d["compositions"]):
            for i, weights in enumerate(rows):
                pt = [
                    sum(u * v for u, v in zip(z, weights, strict=True)) / 100 for z in zip(*corners)
                ]
                pair(dot(doc, f"sample-{j}-{i}", j), pt, "barycentric position")
    else:
        for i, v in enumerate(d["values"]):
            pts = points(doc.get(f"wedge-{i}", "path"))
            pair(pts[0], (128, 94), "origin")
            for a, b in pts[1:]:
                near(math.hypot(a - 128, b - 94), 61 * v / d["limit"], "polar length")
            doc.text(f"angle-{i}", d["labels"][i])


def categories(doc, k, d):
    horizontal = k in ("tornado", "horizontal", "lollipop", "bullet", "dumbbell")
    axis = tick_axis(doc, "x" if horizontal else "y")
    for i, name in enumerate(d.get("categories", d.get("stages"))):
        cx, _ = doc.text(f"legend-{i}" if k == "slope" else f"cat-{i}", name)
        if k in ("bar", "horizontal", "diverging"):
            v = d["values"][i]
            u = endpoints(doc, f"bar-{i}", axis(0), axis(v), not horizontal)
            if not horizontal:
                near(u, cx, "category center")
            number(doc, f"value-{i}", v, 2)
        elif k == "lollipop":
            v = d["values"][i]
            near(dot(doc, f"point-{i}")[0], axis(v), "end")
            number(doc, f"value-{i}", v, 2)
        elif k == "waterfall":
            levels = [d["start"]] + list(accumulate(d["deltas"], initial=d["start"]))[1:]
            vs = [0] + levels + [0]
            near(endpoints(doc, f"bar-{i}", axis(vs[i]), axis(vs[i + 1])), cx, "stage")
            number(
                doc,
                f"value-{i}",
                vs[1] if i == 0 else vs[-2] if i == len(levels) else d["deltas"][i - 1],
                2,
            )
        else:
            row = d["rows"][i]
            if k in ("stack", "percent"):
                base = 0
                for j, val in enumerate(row):
                    z = val if k == "stack" else val * 100 / sum(row)
                    near(
                        endpoints(doc, f"segment-{i}-{j}", axis(base), axis(base + z)),
                        cx,
                        "segment",
                    )
                    base += z
                    if f"value-{i}-{j}" in doc.ids:
                        number(
                            doc,
                            f"value-{i}-{j}",
                            Q(str(val))
                            if k == "stack"
                            else Q(str(val)) * 100 / sum(Q(str(a)) for a in row),
                            1,
                        )
            elif k == "bullet":
                endpoints(doc, f"bar-{i}", axis(0), axis(row[0]), False)
                for x, _ in points(doc.get(f"target-{i}", "path")):
                    near(x, axis(row[1]), "target")
                number(doc, f"value-{i}", row[0])
                number(doc, f"goal-{i}", row[1])
            else:
                for j, v in enumerate(row):
                    if k == "grouped":
                        x = endpoints(doc, f"bar-{i}-{j}", axis(0), axis(v))
                        near(x, cx + 20 * j - 10, "group")
                    elif k == "tornado":
                        endpoints(doc, f"bar-{i}-{j}", axis(0), axis(v), False)
                    else:
                        near(dot(doc, f"point-{i}-{j}")[0 if horizontal else 1], axis(v), "point")
                    number(doc, f"value-{i}-{j}", v, 2 if k == "dumbbell" else 1)
                if k == "grouped":
                    number(
                        doc,
                        f"delta-{i}",
                        Q(str(row[0])) - Q(str(row[1])),
                        1,
                        " pp" if d["unit"].endswith("(%)") else "",
                    )


def trajectories(doc, k, d):
    x = tick_axis(doc, "x", k == "loglog", d["xticks"])
    y = tick_axis(doc, "y", k == "loglog", d["yticks"])

    def path(vs):
        return [(x(u), y(v)) for u, v in zip(d["x"], vs, strict=True)]

    for j, row in enumerate(d["values"]):
        doc.text(f"legend-{j}", d["series"][j])
        if k == "area":
            lo = [sum(col[:j]) for col in zip(*d["values"])]
            hi = [sum(col[: j + 1]) for col in zip(*d["values"])]
            poly(doc, f"layer-{j}", path(hi) + path(lo)[::-1], True)
            continue
        pts = path(row)
        line = (
            pts
            if k != "step"
            else [pts[0]]
            + [a for i, (u, v) in enumerate(pts[1:]) for a in ((u, pts[i][1]), (u, v))]
        )
        poly(doc, f"curve-{j}", line, stroke=PALETTE[j])
        if k == "band":
            poly(doc, f"band-{j}", path(d["high"][j]) + path(d["low"][j])[::-1], True)
        for i, pt in enumerate(pts):
            pair(dot(doc, f"point-{j}-{i}", j), pt, "trajectory point")
            if k == "errorbar":
                poly(doc, f"whisker-{j}-{i}", [(pt[0], y(d[t][j][i])) for t in ("low", "high")])
        if k != "errorbar":
            number(doc, f"end-{j}", row[-1], 4)


def samples(doc, k, d):
    if k in ("density", "ridge", "violin", "raincloud"):
        a, b = d["ticks"][0], d["ticks"][-1]
        grid = [a + (b - a) * i / 200 for i in range(201)]
        pdfs = []
        for vs in d["samples"]:
            pdfs.append(
                [mean(stats.NormalDist(v, d["bandwidth"]).pdf(u) for v in vs) for u in grid]
            )
        peak = max(map(max, pdfs))
    if k in ("density", "ridge"):
        x = tick_axis(doc, "x", expected=d["ticks"])
        if k == "density":
            y = tick_axis(doc, "y")
        for j, ds in enumerate(pdfs):
            if k == "ridge":
                z = points(doc.get(f"base-{j}", "path"))[0][1]

                def y(v, z=z):
                    return z - 1.03 * 112 * v / peak / len(pdfs)

            poly(doc, f"density-{j}", [(x(t), y(s)) for t, s in zip(grid, ds, strict=True)])
        return
    y = tick_axis(doc, "y", expected=d["ticks"])
    for j, row in enumerate(d["samples"]):
        x, _ = doc.text(f"cat-{j}", d["groups"][j])
        doc.text(f"n-{j}", f"n = {len(row)}")
        if k in ("strip", "swarm", "raincloud"):
            for i, v in enumerate(row):
                u, z = dot(doc, f"obs-{j}-{i}", j)
                near(z, y(v), "sample")
                require(abs(u - x) < 106 / len(d["samples"]), "point outside category")
        if k in ("violin", "raincloud"):
            base = x - (5 if k == "raincloud" else 0)
            shape = [min(22, 84 / len(pdfs)) * v / peak for v in pdfs[j]]
            pts = [(base - w, y(t)) for t, w in zip(grid, shape, strict=True)]
            pts += [
                (base if k == "raincloud" else base + w, y(t))
                for t, w in zip(grid, shape, strict=True)
            ][::-1]
            poly(doc, f"density-{j}", pts, True)
        if k in ("box", "violin", "raincloud"):

            def q(s, row=row):
                t = s * (len(row) - 1)
                lo, hi = math.floor(t), math.ceil(t)
                v = sorted(row)
                return v[lo] + (v[hi] - v[lo]) * (t - lo)

            a, b = q(0.25), q(0.75)
            near(endpoints(doc, f"box-{j}", y(b), y(a)), x, "box center")
            keep = [v for v in row if a - 1.5 * (b - a) <= v <= b + 1.5 * (b - a)]
            poly(doc, f"span-{j}", [(x, y(min(keep))), (x, y(max(keep)))])
        if (key := f"median-{j}") in doc.ids:
            for _, v in points(doc.get(key, "path")):
                near(v, y(stats.median(row)), "median")


def counts(vs, edges):
    return [sum(a <= v < b or (b == edges[-1] and v == b) for v in vs) for a, b in pairwise(edges)]


def frequency(doc, k, d):
    if k == "density":
        return samples(doc, k, d)
    y = tick_axis(doc, "y")
    if k == "pareto-count":
        total = 0
        pts = []
        for j in sorted(range(len(d["counts"])), key=lambda i: -d["counts"][i]):
            v = d["counts"][j]
            total += v
            u = endpoints(doc, f"bar-{j}", y(0), y(v))
            number(doc, f"value-{j}", v)
            pts.append((u, 144 - 109 * total / sum(d["counts"])))
        poly(doc, "cumulative", pts)
        return
    x = tick_axis(doc, "x")
    if k == "histogram":
        bins = counts(d["values"], d["edges"])
        require(sum(bins) == len(d["values"]), "out-of-range samples")
        for i, v in enumerate(bins):
            pair(
                doc.rect(f"bar-{i}"),
                (x(d["edges"][i]), y(v), x(d["edges"][i + 1]), y(0)),
                "histogram",
            )
            number(doc, f"value-{i}", v)
    elif k == "ecdf":
        for j, row in enumerate(d["samples"]):
            pts = [(x(d["ticks"][0]), y(0))]
            for v in sorted(set(row)):
                pts.extend(
                    [
                        (x(v), y(100 * sum(t < v for t in row) / len(row))),
                        (x(v), y(100 * sum(t <= v for t in row) / len(row))),
                    ]
                )
            pts.append((x(d["ticks"][-1]), y(100)))
            poly(doc, f"ecdf-{j}", pts)
    elif k == "qq":
        vs = sorted(d["values"])
        for i, v in enumerate(vs):
            z = stats.NormalDist().inv_cdf((2 * i + 1) / (2 * len(vs)))
            pair(dot(doc, f"sample-{i}"), (x(z), y(v)), "quantile")
    elif k == "survival":
        for j, row in enumerate(d["observations"]):
            s = Q(1)
            pts = [(x(0), y(100))]
            for i, t in enumerate(sorted({v for v, _ in row})):
                n = sum(v >= t for v, _ in row)
                events = sum(v == t and a == 1 for v, a in row)
                pts.append((x(t), y(100 * s)))
                s *= Q(n - events, n)
                pts.append((x(t), y(100 * s)))
                if [t, 0] in row:
                    poly(
                        doc, f"censor-{j}-{i}", [(x(t), y(100 * s) - 2.9), (x(t), y(100 * s) + 2.9)]
                    )
            poly(doc, f"survival-{j}", pts)


def relations(doc, k, d):
    x, y = tick_axis(doc, "x"), tick_axis(doc, "y")
    rows = d["pairs"]
    if k == "agreement":
        vs = [a - b for a, b in rows]
        for i, (a, b) in enumerate(rows):
            pair(dot(doc, f"point-{i}"), (x((a + b) / 2), y(a - b)), "pair")
        for i in range(3):
            v = mean(vs) + (i - 1) * 1.96 * stats.stdev(vs)
            number(doc, f"value-{i}", v, 2)
            for _, b in points(doc.get(f"limit-{i}", "path")):
                near(b, y(v), "limit")
        return
    if k in ("regression", "residual"):
        slope, intercept = stats.linear_regression(*zip(*rows))
        if k == "regression":
            limits = [min(a for a, _ in rows), max(a for a, _ in rows)]
            poly(doc, "fit", [(x(t), y(slope * t + intercept)) for t in limits])
        else:
            rows = [(a * slope + intercept, b - a * slope - intercept) for a, b in rows]
    if k == "marginal":
        a, b = zip(*rows)
        nc = [counts(a, d["xedges"]), counts(b, d["yedges"])]
        peak = max(map(max, nc))
        for j, vs in enumerate(nc):
            for i, v in enumerate(vs):
                x0, y0, x1, y1 = doc.rect(("side-" if j else "top-") + str(i))
                near(x1 - x0 if j else y1 - y0, 21 * v / peak, "marginal")
    for j, group in enumerate(rows if k == "scatter" else [rows]):
        for i, (a, b) in enumerate(group):
            key = f"bubble-{i}" if k == "bubble" else f"point-{j}-{i}"
            pair(dot(doc, key), (x(a), y(b)), "scatter")
            if k == "bubble":
                radius = float(doc.ids[key].get("r"))
                near((radius / 7.75) ** 2, d["area"][i] / max(d["area"]), "area")


def grids(doc, k, d):
    if k == "bin2d":
        x, y = tick_axis(doc, "x"), tick_axis(doc, "y")
        ex, ey = d["xedges"], d["yedges"]
        for i, (a, b) in enumerate(pairwise(ex)):
            vx = [v for u, v in d["pairs"] if a <= u < b or (u == b == ex[-1])]
            for j, v in enumerate(counts(vx, ey)):
                doc.text(f"value-{i}-{j}", str(v))
                pair(doc.rect(f"cell-{i}-{j}"), (x(a), y(ey[j + 1]), x(b), y(ey[j])), "cell")
        return
    if k == "correlation":

        def coefficient(a, b):
            u = [z - mean(a) for z in a]
            v = [z - mean(b) for z in b]
            return sum(c * e for c, e in zip(u, v, strict=True)) / math.sqrt(
                sum(z * z for z in u) * sum(z * z for z in v)
            )

        rows = [
            [coefficient(a, b) for b in d["samples"][: i + 1]] for i, a in enumerate(d["samples"])
        ]
        lo, hi = -1, 1
    elif k == "attention":
        rows = d["weights"]
        lo, hi = 0, 1
    elif k == "confusion":
        rows = d["counts"]
        lo, hi = 0, max(map(max, rows))
    else:
        rows = d["values"]
        lo, hi = d["domain"]
    n = len(rows)
    h, w = 113 / n, 185 / len(rows[-1])
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            key = f"cell-{i}-{j}"
            number(doc, f"value-{i}-{j}", v, 1 if k == "dot-matrix" else 2)
            if k == "dot-matrix":
                if v == 0:
                    require(key not in doc.ids, "zero should have no area")
                else:
                    a, b, r = attrs(doc.get(key, "circle"), "cx", "cy", "r")
                    pair(
                        (a, b, r),
                        (
                            55 + w * (j + 0.5),
                            33 + h * (i + 0.5),
                            min(w, h) * 0.46 * math.sqrt(v / hi),
                        ),
                        key,
                    )
            else:
                pair(
                    doc.rect(key), (55 + w * j, 33 + h * i, 55 + w * (j + 1), 33 + h * (i + 1)), key
                )
                value = abs(v) if k == "correlation" else (v - lo) / (hi - lo)
                start = (245, 248, 250) if k == "correlation" else (239, 246, 247)
                stop = (130, 88, 141) if k == "correlation" and v < 0 else (0, 109, 97)
                rgb = bytes.fromhex(doc.ids[key].get("fill")[1:])
                require(
                    all(
                        abs(t - (a * (1 - value) + b * value)) < 0.501
                        for t, a, b in zip(rgb, start, stop, strict=True)
                    ),
                    "cell colour",
                )


def binary(doc, k, d):
    x, y = tick_axis(doc, "x"), tick_axis(doc, "y")
    ys = d["labels"]
    pos, n = sum(ys), len(ys)
    for j, ps in enumerate(d["probabilities"]):
        if k == "reliability":
            err = Q(0)
            edges = d["edges"]
            for i, (a, b) in enumerate(pairwise(edges)):
                ix = [i for i, t in enumerate(ps) if a <= t < b or b == t == 1]
                if ix:
                    actual = sum(ys[t] for t in ix)
                    predicted = sum(Q(str(ps[t])) for t in ix)
                    err += abs(actual - predicted) / n
                    pair(
                        dot(doc, f"bin-{i}"),
                        (x(predicted / len(ix)), y(actual / len(ix))),
                        "reliability",
                    )
                    doc.text(f"count-{i}", f"n={len(ix)}")
            require(read_number(doc.ids["ece"].text.split()[-1]) == rounded(err, 3), "ECE")
            return
        if k == "threshold":
            for i, t in enumerate(d["thresholds"]):
                yes = {a for a, s in enumerate(ps) if s >= t}
                tp = sum(ys[a] for a in yes)
                for m, z in enumerate([tp / len(yes), tp / pos, 2 * tp / (len(yes) + pos)]):
                    pair(dot(doc, f"point-{m}-{i}"), (x(t), y(z)), "threshold")
            return
        scores = [abs(Q(str(v)) - Q(1, 2)) for v in ps] if k == "selective" else ps
        pts = [] if k == "selective" else [(x(0), y(int(k == "precision-recall")))]
        ap = Q(0)
        for t in sorted(set(scores), reverse=True):
            keep = [i for i, r in enumerate(scores) if r >= t]
            tp = sum(ys[i] for i in keep)
            total = len(keep)
            if k == "roc":
                pts.append((x((total - tp) / (n - pos)), y(tp / pos)))
            elif k == "precision-recall":
                v = y(tp / total)
                pts.extend([(pts[-1][0], v), (x(tp / pos), v)])
                ap += Q(tp, total * pos) * sum(ys[i] for i in keep if ps[i] == t)
            elif k == "gains":
                pts.append((x(total / n), y(tp / pos)))
            else:
                pts.append((x(total / n), y(sum((ps[i] >= 0.5) != ys[i] for i in keep) / total)))
        poly(doc, f"curve-{j}", pts)
        if k in ("roc", "precision-recall"):
            if k == "roc":
                # Rank statistic, including half credit for each cross-class tie.
                below = Counter(s for s, t in zip(ps, ys) if t == 0)
                m = 0
                ranks = {}
                for v in sorted(set(ps)):
                    ranks[v] = 2 * m + below[v]
                    m += below[v]
                score = Q(sum(ranks[s] for s, t in zip(ps, ys) if t), 2 * pos * (n - pos))
            else:
                score = ap
            require(
                read_number(doc.ids[f"summary-{j}"].text.split()[-1]) == rounded(score, 3),
                "summary statistic",
            )


def uncertainty(doc, k, d):
    if k in ("forest", "ratio", "range"):
        x = tick_axis(doc, "x", k == "ratio", d["ticks"])
        if k != "range":
            for a, _ in points(doc.get("reference", "path")):
                near(a, x(1 if k == "ratio" else 0), "null effect")
        for i, row in enumerate(d["ranges" if k == "range" else "rows"]):
            pts = points(doc.get(f"span-{i}", "path"))
            pair([a for a, _ in pts], list(map(x, row[-2:])), "interval")
            if k != "range":
                pair(dot(doc, f"mid-{i}"), (x(row[0]), pts[0][1]), "estimate")
        return
    y = tick_axis(doc, "y")
    if k == "coverage":
        hit = 0
        for i, ((a, b), v) in enumerate(zip(d["ranges"], d["observations"], strict=True)):
            u = endpoints(doc, f"span-{i}", y(a), y(b))
            pair(dot(doc, f"obs-{i}", 0 if a <= v <= b else 4), (u, y(v)), "observed")
            hit += int(a <= v <= b)
        doc.text("coverage", f"{hit}/{len(d['observations'])} covered")
        return
    x = tick_axis(doc, "x")
    if k == "fan":
        lines = [
            [(x(a), y(q)) for a, q in zip(d["x"], vs, strict=True)] for vs in zip(*d["quantiles"])
        ]
        for j in (0, 1):
            poly(doc, f"band-{j}", lines[j] + lines[-j - 1][::-1], True)
        poly(doc, "median", lines[2])
    else:
        for i, (u, v) in enumerate(zip(d["estimates"], d["standard_errors"], strict=True)):
            pair(dot(doc, f"point-{i}"), (x(u), y(v)), "funnel")
        for j, (a, b) in enumerate(points(doc.get("wedge", "path"))):
            se = (b - y(0)) / (y(1e-8) - y(0)) * 1e-8
            near(a, x(d["center"] + (j - 1) * 1.96 * se), "funnel boundary")


def parts(doc, k, d):
    if k == "upset":
        y = tick_axis(doc, "y")
        for i, (mask, count) in enumerate(zip(d["masks"], d["counts"], strict=True)):
            endpoints(doc, f"bar-{i}", y(0), y(count))
            for j, bit in enumerate(mask):
                doc.get(f"member-{i}-{j}", "circle", fill=PALETTE[1] if bit == "1" else "#E7EFF3")
        return
    if k in ("mosaic", "flow"):
        rows = d["counts"]
        total = sum(map(sum, rows))
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                if k == "mosaic":
                    a, b, c, e = doc.rect(f"cell-{i}-{j}")
                    pair(((c - a) / 230, (e - b) / 118), (sum(row) / total, v / sum(row)), "mosaic")
                elif v:
                    pts = points(doc.get(f"flow-{i}-{j}", "path"))
                    for a, b in zip(pts[: len(pts) // 2], pts[::-1][: len(pts) // 2], strict=True):
                        pair((b[0] - a[0], b[1] - a[1]), (0, v * 106 / total), "ribbon")
        if k == "flow":
            for name, table in [("left", rows), ("right", zip(*rows))]:
                for i, row in enumerate(table):
                    _, a, _, b = doc.rect(f"{name}-{i}")
                    near(b - a, sum(row) * 106 / total, "node")
                    number(doc, f"{name}-value-{i}", sum(row))
        return
    values = d["amounts"]
    total = sum(values)
    if k == "waffle":
        doc.coverage("unit-", [f"unit-{i}" for i in range(100)])
        colors = [BARS[j] for j, n in enumerate(values) for i in range(n)]
        for i, c in enumerate(colors):
            doc.rect(f"unit-{i}", fill=c)
        return
    for i, v in enumerate(values):
        if k == "treemap":
            a, b, c, e = doc.rect(f"tile-{i}")
            near((c - a) * (e - b) / (234 * 134), v / total, "treemap area")
        elif v:
            pts = points(doc.get(f"slice-{i}", "path"))
            half = len(pts) // 2
            for j, (a, b) in enumerate(pts):
                fraction = j / (half - 1) if j < half else (len(pts) - j - 1) / (half - 1)
                t = math.tau * (sum(values[:i]) + v * fraction) / total
                r = 59 if j < half else 37
                pair((a, b), (75 + math.sin(t) * r, 96 - math.cos(t) * r), "donut")


def runs(doc, k, d):
    if k == "bump":
        rows = d["scores"]
        for j, row in enumerate(rows):
            pts = points(doc.get(f"rank-line-{j}", "path"))
            for i, s in enumerate(row):
                r = sorted([values[i] for values in rows], reverse=d["direction"] == "max").index(s)
                near(pts[i][1], 36 + 106 * r / (len(rows) - 1), "rank")
                pair(dot(doc, f"rank-{j}-{i}", j), pts[i], "rank symbol")
        return
    if k == "facets":
        # This layout prints one set of y labels for all facets.
        ticks = [
            (float(e.get("y")) - float(e.get("font-size")) * 0.345, float(read_number(e.text)))
            for key, e in doc.ids.items()
            if key.startswith("ink-") and e.tag.endswith("}text") and float(e.get("x")) < 29
        ]
        a, b = ticks[0]
        c, z = ticks[-1]
        for i, rows in enumerate(d["values"]):
            x = tick_axis(doc, f"x{i}")
            for j, row in enumerate(rows):
                pts = [
                    (x(u), a + (v - b) * (c - a) / (z - b))
                    for u, v in zip(d["epochs"], row, strict=True)
                ]
                poly(doc, f"series-{i}-{j}", pts)
        return
    x = tick_axis(doc, "x")
    if k == "gantt":
        for i, (u, v) in enumerate(d["ranges"]):
            endpoints(doc, f"bar-{i}", x(u), x(v), False)
            number(doc, f"value-{i}", v - u, 2)
        return
    if k == "win-loss":
        for j, row in enumerate(d["pairs"]):
            vs = [(a - b) * (1 if d["direction"] == "max" else -1) for a, b in row]
            win = sum(v > 0 for v in vs)
            tie = vs.count(0)
            limits = [0, win, win + tie, len(row)]
            for i in range(3):
                endpoints(
                    doc,
                    f"cell-{j}-{i}",
                    x(100 * limits[i] / len(row)),
                    x(100 * limits[i + 1] / len(row)),
                    False,
                )
        return
    y = tick_axis(doc, "y")
    if k == "seeds":
        epochs = d["epochs"]
        for j, row in enumerate(d["values"]):
            poly(doc, f"run-{j}", [(x(u), y(v)) for u, v in zip(epochs, row, strict=True)])
        poly(
            doc,
            "mean",
            [
                (x(u), y(sum(col) / len(col)))
                for u, col in zip(epochs, zip(*d["values"]), strict=True)
            ],
        )
    if k == "profile":
        n = len(d["times"])
        for j in range(len(d["methods"])):
            thresholds = [Q(str(row[j])) / Q(str(min(row))) for row in d["times"]]
            pts = [(x(1), y(0))]
            for v in sorted(set(thresholds)):
                for qty in [sum(a < v for a in thresholds), sum(a <= v for a in thresholds)]:
                    pts.append((x(v), y(qty * 100 / n)))
            pts.append((x(d["ticks"][-1]), y(100)))
            poly(doc, f"series-{j}", pts)


def check(spec, path):
    kind = spec["kind"]
    doc = Drawing(path)
    require(doc.size == (256, 194), "expected the preset canvas")
    check_legend_gap(doc, 171, 177)
    doc.text("title", spec["title"])
    require(
        type(spec["synthetic"]) is bool and ("example" in doc.ids) == spec["synthetic"],
        "example marking",
    )
    if spec["synthetic"]:
        doc.text("example", "Synthetic")
    for key, e in doc.ids.items():
        tag = e.tag.split("}")[-1]
        doc.get(key, tag)
        if tag == "text":
            require(e.text and float(e.get("font-size")) > 0, "invalid label")
        if tag == "path":
            coords = points(e)
        elif tag == "rect":
            a, b, c, z = attrs(e, "x", "y", "width", "height")
            coords = [(a, b), (a + c, b + z)]
        elif tag == "circle":
            a, b, r = attrs(e, "cx", "cy", "r")
            coords = [(a - r, b - r), (a + r, b + r)]
        else:
            continue
        require(
            all(-0.00001 <= a <= 256.00001 and -0.00001 <= b <= 194.00001 for a, b in coords),
            f"off canvas: {key}",
        )
    tests = (
        objectives,
        categories,
        categories,
        trajectories,
        samples,
        frequency,
        relations,
        grids,
        binary,
        uncertainty,
        parts,
        runs,
    )
    tests[INDEX[kind][0]](doc, kind, spec["data"])
    return f"{kind}: core encoding checked. Verify untested marks, labels, layout and provenance separately."
