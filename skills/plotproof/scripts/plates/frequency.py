"""Counts and univariate cumulative functions. Bin convention shared by other panels."""

import functools
import math
import operator
from bisect import bisect_right
from collections import Counter
from itertools import accumulate, pairwise
from statistics import NormalDist, mean, stdev

from geometry import require

from .ink import (
    AX,
    WHITE,
    C,
    D,
    F,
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
from .samples import GROUPS, curves
from .samples import sample as groups_sample


def sample(k):
    if k in ("density", "ecdf"):
        return groups_sample(k)
    if k == "survival":
        return {
            "unit": "Time (days)",
            "ticks": [0, 5, 10, 15, 20, 25, 30],
            "groups": ["Arm A", "Arm B"],
            "observations": [
                [
                    [2, 1],
                    [5, 0],
                    [8, 1],
                    [9, 1],
                    [12, 0],
                    [16, 1],
                    [19, 1],
                    [23, 1],
                    [27, 0],
                    [29, 0],
                ],
                [
                    [2, 1],
                    [3, 1],
                    [4, 1],
                    [8, 0],
                    [9, 1],
                    [10, 1],
                    [12, 1],
                    [17, 0],
                    [18, 1],
                    [23, 1],
                ],
            ],
        }
    if k == "pareto-count":
        return {
            "categories": ["Input", "Index", "Match", "Parse", "Other"],
            "counts": [47, 25, 16, 8, 4],
        }
    if k == "qq":
        return {"values": GROUPS[0], "unit": "Latency (ms)"}
    return {
        "values": functools.reduce(operator.iadd, GROUPS, []),
        "edges": [20, 30, 40, 50, 60, 70, 80, 90],
        "unit": "Latency (ms)",
    }


def bin_ids(vs, edges):
    ordered(nums(edges))
    nums(vs, lo=edges[0], hi=edges[-1])
    return [min(bisect_right(edges, v) - 1, len(edges) - 2) for v in vs]


def draw(p, k, d):
    if k == "histogram":
        vs, edges, unit = fields(d, "values", "edges", "unit")
        freq = Counter(bin_ids(vs, edges))
        require(
            all(
                math.isclose(b - a, edges[1] - edges[0], rel_tol=1e-10) for a, b in pairwise(edges)
            ),
            "count histogram requires equal widths; use densities for unequal bins",
        )
        x, y = p.axes(edges, nice(0, max(freq.values()) * 1.13), unit, "Count")
        for i, (a, b) in enumerate(pairwise(edges)):
            n = freq[i]
            p.bar(
                x(a), y(n), x(b) - x(a), 144 - y(n), T if n == max(freq.values()) else 2, f"bar-{i}"
            )
            p.text((x(a) + x(b)) / 2, y(n) - 6, str(n), 8, D[T], key=f"value-{i}", b=True)
        p.note(f"n = {len(vs)}   /   Left closed, last bin includes both ends")
    elif k == "pareto-count":
        cats, counts = fields(d, "categories", "counts")
        nums(counts, len(names(cats, 2, 7)), lo=0, integer=True)
        require(sum(counts) > 0, "empty total")
        ix = sorted(range(len(counts)), key=lambda i: -counts[i])
        y = p.yticks(nice(0, max(counts) * 1.2), right=224)
        p.unit("Count")
        p.text(246, 24, "Cumulative (%)", 7.7, D[V], "end", "right-unit", True)
        xs = centers(len(ix), 32, 224)
        p.categories([cats[i] for i in ix], xs)
        for i in range(0, 101, 25):
            p.text(230, 144 - i * 1.09, str(i), 7.25, D[V], "start", f"right-{i}")
        p.line(224, 35, 224, 144, C[V])
        for x, i in zip(xs, ix, strict=True):
            p.bar(x - 10, y(counts[i]), 20, 144 - y(counts[i]), 0, f"bar-{i}")
            p.text(x, y(counts[i]) - 6, str(counts[i]), 7.8, D[0], key=f"value-{i}", b=True)
        sums = accumulate(counts[i] for i in ix)
        pts = [(u, 144 - 109 * total / sum(counts)) for u, total in zip(xs, sums, strict=True)]
        p.path(pts, WHITE, 2.6)
        p.path(pts, C[V], 1.33, "cumulative")
        for i, (u, v) in enumerate(pts):
            p.dot(u, v, V, f"point-{i}")
        p.note("Descending counts   /   Cumulative share on right")
    elif k == "qq":
        vs, unit = fields(d, "values", "unit")
        n = len(nums(vs))
        require(n >= 3 and max(vs) > min(vs), "normal reference requires nonconstant samples")
        z = [NormalDist().inv_cdf((i + 0.5) / n) for i in range(n)]
        mu, sd = mean(vs), stdev(vs)
        a, b = z[0], z[-1]
        x, y = p.axes(
            nice(a, b),
            nice(min(mu + sd * a, min(vs)), max(mu + sd * b, max(vs))),
            "Normal quantile",
            unit,
        )
        p.line(x(a), y(mu + a * sd), x(b), y(mu + b * sd), C[V], 1.1, "reference", "3 2")
        for i, (t, v) in enumerate(zip(z, sorted(vs), strict=True)):
            p.dot(x(t), y(v), T, f"sample-{i}", 2.45)
        p.note(f"Reference from sample mean and SD   /   n = {n}")
    elif k == "survival":
        unit, xt, gs, rows = fields(d, "unit", "ticks", "groups", "observations")
        n = len(names(gs, 1, 4))
        require(len(rows) == n and xt[0] == 0, "follow-up must start at zero")
        x, y = p.axes(nums(xt), [0, 25, 50, 75, 100], unit, "Survival (%)")
        p.text(245, 24, "+  Censored", 7.6, AX, "end", "censor")
        for j, obs in enumerate(rows):
            matrix(obs, m=2)
            require(all(t >= 0 and e in (0, 1) for t, e in obs), "expected [time,event] records")
            risk = len(obs)
            s = 1
            pts = [(x(0), y(100))]
            for i, t in enumerate(sorted({t for t, _ in obs})):
                events = [e for u, e in obs if u == t]
                pts.append((x(t), y(100 * s)))
                s *= (risk - sum(events)) / risk
                risk -= len(events)
                z = y(100 * s)
                pts.append((x(t), z))
                if 0 in events:
                    p.line(x(t), z - 2.9, x(t), z + 2.9, C[j], 0.95, f"censor-{j}-{i}")
                    p.line(x(t) - 2.9, z, x(t) + 2.9, z, C[j], 0.95)
            p.path(pts, C[j], 1.35, f"survival-{j}", "3 2" if j == V else None)
        p.legend(gs, mode="stroke")
    else:
        gs, rows, ticks, unit, *ext = fields(
            d, "groups", "samples", "ticks", "unit", *(("bandwidth",) if k == "density" else ())
        )
        matrix(rows, len(names(gs, 1, 4)), lo=ticks[0], hi=ticks[-1])
        if k == "ecdf":
            x, y = p.axes(nums(ticks), [0, 25, 50, 75, 100], unit, "Cumulative share (%)")
            for j, row in enumerate(rows):
                pts = [(x(ticks[0]), y(0))]
                total = 0
                for v, count in sorted(Counter(row).items()):
                    total += count
                    pts.extend([(x(v), pts[-1][1]), (x(v), y(100 * total / len(row)))])
                pts.append((x(ticks[-1]), y(100)))
                p.path(pts, C[j], 1.3, f"ecdf-{j}", "3 2" if j == 1 else None)
        else:
            xs, ds, peak = curves(rows, nums(ticks), ext[0])
            x, y = p.axes(ticks, nice(0, peak), unit, "Probability density")
            p.text(246, 24, "Gaussian  /  h = " + num(ext[0], 5), 7.4, AX, "end", "bandwidth")
            for j, series in enumerate(ds):
                pts = [(x(a), y(v)) for a, v in zip(xs, series, strict=True)]
                p.path(
                    [(x(ticks[0]), 144)] + pts + [(x(ticks[-1]), 144)],
                    "none",
                    0,
                    f"area-{j}",
                    fill=F[j],
                    closed=True,
                    alpha=0.25,
                )
                p.path(pts, C[j], 1.42, f"density-{j}", "3 2" if j == 1 else None)
        p.legend(gs, mode="stroke")
