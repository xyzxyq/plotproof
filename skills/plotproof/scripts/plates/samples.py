"""Raw samples, inclusive linear quantiles, 1.5 IQR fences, and Gaussian kernels."""

import math
from statistics import median, quantiles

from geometry import require

from .ink import (
    AX,
    WHITE,
    C,
    D,
    F,
    centers,
    fields,
    matrix,
    names,
    num,
    nums,
    seq,
)

GROUPS = [
    [34, 37, 41, 41, 42, 44, 46, 48, 49, 49, 50, 52, 54, 55, 57, 57, 58, 59, 63, 65, 70, 86],
    [42, 44, 45, 48, 50, 54, 56, 57, 60, 60, 64, 67, 67, 68, 69, 70, 71, 72, 72, 74, 78, 81],
    [29, 32, 32, 35, 36, 37, 38, 38, 39, 41, 44, 48, 53, 55, 61, 62, 62, 64, 65, 66, 69, 70],
]


def sample(k):
    d = {
        "groups": ["Core", "Shift", "Long"],
        "samples": GROUPS,
        "ticks": [10, 30, 50, 70, 90, 110],
        "unit": "Latency (ms)",
    }
    if k in ("violin", "raincloud", "ridge", "density"):
        d.update(bandwidth=4.5)
    return d


def kde(vs, xs, h):
    nums([h], 1, 0)
    require(
        h > 0 and len(xs) > 1 and h >= xs[1] - xs[0],
        "use positive bandwidth and a sufficiently fine grid",
    )
    return [
        math.fsum(math.exp(-0.5 * ((x - v) / h) ** 2) for v in vs)
        / (len(vs) * math.sqrt(2 * math.pi) * h)
        for x in xs
    ]


def curves(rows, ticks, h):
    xs = seq(ticks[0], ticks[-1], 201)
    ds = [kde(row, xs, h) for row in rows]
    return xs, ds, max(map(max, ds))


def box(p, j, x, y, vs, w, small=False):
    require(len(vs) >= 2, "at least two observations for the box")
    q1, med, q3 = quantiles(vs, n=4, method="inclusive")
    iqr = q3 - q1
    inside = [v for v in vs if q1 - 1.5 * iqr <= v <= q3 + 1.5 * iqr]
    p.line(x, y(min(inside)), x, y(max(inside)), C[j], 0.97, f"span-{j}")
    for name, value in [("lower", min(inside)), ("upper", max(inside))]:
        p.line(x - w * 0.3, y(value), x + w * 0.3, y(value), C[j], 0.87, f"{name}-{j}")
    p.rect(x - w / 2, y(q3), w, y(q1) - y(q3), F[j], f"box-{j}", 0.76, C[j])
    p.line(x - w / 2, y(med), x + w / 2, y(med), D[j], 1.38, f"median-{j}")
    if not small:
        p.text(x + w / 2 + 4, y(med), num(med, 2), 7.5, D[j], "start", f"value-{j}", True)
        for i, v in enumerate(vs):
            if v not in inside:
                p.dot(x, y(v), j, f"outlier-{j}-{i}", 2.5, True)


def swarm(coords, r):
    """Exact y with the nearest feasible horizontal offset. No random jitter."""
    placed = {}
    dist = 2 * r + 0.27
    for i in sorted(range(len(coords)), key=coords.__getitem__):
        y = coords[i]
        near = [(x, v) for x, v in placed.values() if abs(v - y) < dist]
        candidates = [0]
        for x, v in near:
            dx = math.sqrt(dist**2 - (y - v) ** 2)
            candidates.extend([x - dx, x + dx])
        best = next(
            u
            for u in sorted(candidates, key=lambda a: (abs(a), a))
            if all(math.hypot(u - x, y - v) >= dist - 1e-8 for x, v in near)
        )
        placed[i] = best, y
    return [placed[i][0] for i in range(len(coords))]


def draw(p, k, d):
    smooth = k in ("violin", "raincloud", "ridge", "density")
    gs, rows, ticks, unit, *ext = fields(
        d, "groups", "samples", "ticks", "unit", *(("bandwidth",) if smooth else ())
    )
    n = len(names(gs, 1, 4))
    nums(ticks)
    matrix(rows, n, lo=ticks[0], hi=ticks[-1])
    if smooth:
        h = ext[0]
        xs, ds, peak = curves(rows, ticks, h)
        p.text(246, 24, "Gaussian  /  h = " + num(h, 5), 7.4, AX, "end", "bandwidth")
    if k == "ridge":
        x = p.xticks(ticks, left=41, right=241, bottom=148, top=28)
        p.xlabel(unit)
        unit_h = 112 / n
        for j, row in enumerate(ds):
            y = 140 - (n - j - 1) * unit_h
            pts = [(x(a), y - v / peak * unit_h * 1.03) for a, v in zip(xs, row, strict=True)]
            p.text(36, y - 6, gs[j], 7.7, D[j], "end", f"cat-{j}", True)
            p.path(
                [(x(xs[0]), y)] + pts + [(x(xs[-1]), y)],
                "none",
                0,
                f"area-{j}",
                fill=F[j],
                closed=True,
                alpha=0.68,
            )
            p.line(41, y, 241, y, C[j], 0.55, f"base-{j}")
            p.path(pts, C[j], 1.12, f"density-{j}")
            u = x(median(rows[j]))
            p.line(u, y, u, y - 6, C[j], 1.7, f"median-{j}")
        p.note("Shared density scale   /   Ticks mark medians")
        return
    p.unit(unit)
    y = p.yticks(ticks, top=33, bottom=146)
    cs = centers(n)
    p.categories(gs, cs, 155)
    for j, (x, vs) in enumerate(zip(cs, rows, strict=True)):
        p.text(x, 165, f"n = {len(vs)}", 7.1, AX, key=f"n-{j}")
        coords = [y(v) for v in vs]
        if k == "box":
            box(p, j, x, y, vs, 24)
        if k in ("violin", "raincloud"):
            w = min(22, 84 / n)
            left = x if k == "violin" else x - 5
            pts = [(left - w * v / peak, y(a)) for a, v in zip(xs, ds[j], strict=True)]
            pts += [
                (left + (w * v / peak if k == "violin" else 0), y(a))
                for a, v in reversed(list(zip(xs, ds[j], strict=True)))
            ]
            p.path(pts, "none", 0, f"density-{j}", fill=C[j], closed=True, alpha=0.47)
            box(p, j, x, y, vs, 6, True)
        if k in ("swarm", "strip", "raincloud"):
            r = 1.83 if k == "raincloud" else 2.05
            offsets = (
                swarm(coords, r)
                if k == "swarm"
                else [
                    ((i * 0.61803398875 + 0.5) % 1 - 0.5) * (13 if k == "raincloud" else 27)
                    for i in range(len(vs))
                ]
            )
            require(max(map(abs, offsets)) + r < 102 / n, "swarm too wide for these groups")
            if k != "raincloud":
                z = y(median(vs))
                p.line(x - 19, z, x + 19, z, D[j], 1.25, f"median-{j}")
            for i, (v, dx) in enumerate(zip(coords, offsets, strict=True)):
                p.circle(
                    x + (13 if k == "raincloud" else 0) + dx,
                    v,
                    r,
                    C[j],
                    f"obs-{j}-{i}",
                    WHITE,
                    0.47,
                    0.84,
                )

    p.note(
        {
            "box": "Median, quartiles and 1.5 IQR whiskers",
            "violin": "Shared density scale   /   Inner boxes show IQR",
            "raincloud": "Half-density, quartiles and observations",
            "strip": "One point per observation   /   Lines show medians",
            "swarm": "One point per observation   /   Lines show medians",
        }[k]
    )
