"""Time, budget, scale and interval trajectories."""

import itertools

from geometry import require

from .ink import AX, WHITE, C, D, F, T, V, fields, matrix, names, num, nums, ordered


def sample(k):
    d = {
        "series": ["Model A", "Model B"],
        "x": [0, 10, 20, 30, 40, 50, 60],
        "values": [[32, 58, 65, 72, 69, 81, 87], [28, 39, 53, 56, 62, 59, 69]],
        "xlabel": "Epoch",
        "ylabel": "Score (%)",
        "xticks": [0, 10, 20, 30, 40, 50, 60],
        "yticks": [20, 40, 60, 80, 100],
    }
    if k == "step":
        d.update(
            x=[0, 7, 12, 22, 35, 53, 60],
            values=[[32, 50, 60, 72, 78, 87, 87], [28, 43, 48, 56, 63, 69, 69]],
        )
    if k in ("band", "errorbar"):
        d.update(
            interval="95% CI",
            low=[[26, 50, 59, 65, 63, 77, 82], [23, 33, 48, 50, 58, 54, 63]],
            high=[[40, 64, 70, 76, 75, 87, 91], [35, 46, 57, 64, 65, 65, 74]],
            xlabel="Budget (k)",
        )
    if k == "area":
        d.update(
            series=["Weights", "Activations", "Other"],
            values=[[9, 9, 9, 9, 9, 9, 9], [7, 13, 17, 9, 14, 21, 12], [3, 5, 8, 6, 9, 8, 5]],
            yticks=[0, 10, 20, 30, 40],
            ylabel="Memory (GiB)",
            xlabel="Step",
        )
    if k == "loglog":
        d.update(
            x=[1, 2, 4, 8, 16, 32, 64],
            xticks=[1, 2, 4, 8, 16, 32, 64],
            yticks=[0.01, 0.03, 0.1, 0.3, 1],
            values=[
                [0.7, 0.49, 0.21, 0.135, 0.058, 0.03, 0.015],
                [0.87, 0.61, 0.41, 0.23, 0.13, 0.09, 0.065],
            ],
            xlabel="Sample count (k)",
            ylabel="Mean error",
        )
    return d


def steps(pts):
    out = [pts[0]]
    for (x, y), (u, v) in itertools.pairwise(pts):
        out.extend([(u, y), (u, v)])
    return out


def draw(p, k, d):
    bands = k in ("band", "errorbar")
    ms, xs, rows, xl, yl, xt, yt, *ext = fields(
        d,
        "series",
        "x",
        "values",
        "xlabel",
        "ylabel",
        "xticks",
        "yticks",
        *(("interval", "low", "high") if bands else ()),
    )
    n, m = len(ordered(nums(xs))), len(names(ms, 1, 4))
    matrix(rows, m, n)
    if k == "area":
        require(
            min(map(min, rows)) >= 0 and yt[0] == 0,
            "area requires nonnegative components and a zero baseline",
        )
    x, y = p.axes(
        nums(xt), nums(yt), xl, yl, log=k == "loglog", right=215 if k == "loglog" else 242
    )
    xx = [x(v) for v in xs]

    def path(row):
        return [(u, y(v)) for u, v in zip(xx, row, strict=True)]

    if k == "area":
        start = [0] * n
        for j, row in enumerate(rows):
            stop = [a + b for a, b in zip(start, row, strict=True)]
            pts = path(stop) + path(start)[::-1]
            p.path(pts, WHITE, 0.64, f"layer-{j}", fill=F[j], closed=True)
            p.path(path(stop), C[j], 0.7, f"edge-{j}")
            start = stop
        p.legend(ms, mode="swatch")
        return
    if bands:
        definition, lows, highs = ext
        matrix(lows, m, n)
        matrix(highs, m, n)
        p.text(245, 24, definition, 7.65, AX, "end", "interval", True)
        for j, (lo, row, hi) in enumerate(zip(lows, rows, highs, strict=True)):
            require(
                all(a <= v <= b for a, v, b in zip(lo, row, hi, strict=True)), "unordered limits"
            )
            if k == "band":
                p.path(
                    path(hi) + path(lo)[::-1],
                    "none",
                    0,
                    f"band-{j}",
                    fill=C[j],
                    closed=True,
                    alpha=0.14,
                )
    for j in reversed(range(m)):
        pts = path(rows[j])
        p.path(
            steps(pts) if k == "step" else pts,
            C[j],
            1.6 if j == T else 1.25,
            f"curve-{j}",
            "3 2" if j == V else None,
        )
        for i, (a, b) in enumerate(pts):
            if k == "errorbar":
                low, high = y(lows[j][i]), y(highs[j][i])
                p.line(a, low, a, high, C[j], 0.87, f"whisker-{j}-{i}")
                for name, z in [("low", low), ("high", high)]:
                    p.line(a - 2.65, z, a + 2.65, z, C[j], 0.89, f"{name}-{j}-{i}")
            p.dot(a, b, j, f"point-{j}-{i}", 2.6)
        if k == "loglog":
            p.text(
                pts[-1][0] + 6,
                pts[-1][1],
                num(rows[j][-1], 4),
                7.5,
                D[j],
                "start",
                f"end-{j}",
                True,
            )
        elif k != "errorbar":
            p.text(
                pts[-1][0] - 5,
                pts[-1][1] - 8,
                num(rows[j][-1], 4),
                7.5,
                D[j],
                "end",
                f"end-{j}",
                True,
            )
    p.legend(ms, mode="line")
