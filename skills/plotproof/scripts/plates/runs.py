"""Rank trajectories, parallel execution windows, replications and matched solver results."""

from fractions import Fraction as Q
from statistics import mean

from geometry import require

from .ink import (
    AX,
    GRID,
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
    seq,
)


def sample(k):
    if k == "gantt":
        return {
            "stages": ["Read", "Prepare", "Train", "Evaluate", "Export"],
            "ranges": [[0, 2], [1, 4], [4, 12], [10, 14], [14, 16]],
            "unit": "Time (min)",
        }
    if k == "profile":
        return {
            "methods": ["A", "B", "C"],
            "times": [
                [3, 7, 10],
                [8, 4, 7],
                [4, 7, 6],
                [5, 10, 14],
                [6, 6, 9],
                [7, 6, 9],
                [4, 5, 10],
                [7, 11, 6],
            ],
            "ticks": [1, 1.5, 2, 2.5, 3, 3.5],
        }
    if k == "win-loss":
        return {
            "methods": ["A", "B"],
            "direction": "max",
            "tasks": ["Core", "Shift", "Rare", "Long"],
            "pairs": [
                [[8, 6], [5, 5], [9, 5], [5, 7], [4, 3], [5, 2], [6, 4], [7, 6], [5, 8], [6, 5]],
                [[6, 7], [6, 5], [7, 8], [6, 6], [5, 3], [8, 9], [7, 5], [6, 4]],
                [[4, 3], [5, 6], [7, 5], [6, 6], [4, 8], [3, 3]],
                [
                    [8, 4],
                    [4, 7],
                    [2, 1],
                    [6, 6],
                    [3, 1],
                    [4, 2],
                    [7, 5],
                    [6, 3],
                    [4, 4],
                    [4, 7],
                    [3, 2],
                    [7, 6],
                ],
            ],
        }
    if k == "bump":
        return {
            "methods": ["A", "B", "C", "D"],
            "tasks": ["Core", "Shift", "Long", "Rare", "Mix"],
            "direction": "max",
            "scores": [
                [87, 76, 82, 75, 92],
                [79, 81, 76, 68, 85],
                [57, 68, 72, 84, 74],
                [66, 56, 55, 61, 76],
            ],
        }
    if k == "seeds":
        return {
            "runs": ["17", "42", "77"],
            "epochs": [0, 5, 10, 15, 20, 25, 30],
            "unit": "Score (%)",
            "values": [
                [28, 51, 56, 67, 78, 80, 87],
                [33, 39, 55, 58, 69, 75, 76],
                [24, 49, 63, 52, 72, 66, 78],
            ],
        }
    return {
        "tasks": ["Core", "Shift", "Rare"],
        "models": ["A", "B"],
        "epochs": [0, 5, 10, 15, 20],
        "unit": "Score (%)",
        "values": [
            [[34, 76, 77, 82, 93], [30, 53, 72, 63, 78]],
            [[26, 46, 63, 70, 87], [33, 51, 45, 49, 63]],
            [[22, 42, 54, 41, 59], [38, 46, 37, 50, 77]],
        ],
    }


def draw(p, k, d):
    if k == "gantt":
        labels, rows, unit = fields(d, "stages", "ranges", "unit")
        n = len(names(labels, 1, 6))
        matrix(rows, n, 2, lo=0)
        x = p.xticks(nice(0, max(map(max, rows))), left=48, top=22, bottom=149)
        for i, (name, (a, b), y) in enumerate(zip(labels, rows, centers(n, 22, 147), strict=True)):
            require(a < b, "expected start < end")
            p.text(43, y, name, 7.5, AX, "end", f"stage-{i}", True)
            p.bar(x(a), y - 5, x(b) - x(a), 10, i, f"bar-{i}")
            p.text((x(a) + x(b)) / 2, y - 9.6, num(b - a, 2), 7.35, D[i], key=f"value-{i}", b=True)
        p.note(unit + "   /   Numbers show duration")
    elif k == "bump":
        ms, tasks, direction, scores = fields(d, "methods", "tasks", "direction", "scores")
        n, m = len(names(ms, 2, 5)), len(names(tasks, 2, 7))
        matrix(scores, n, m)
        require(direction in ("min", "max"), "declare ranking direction")
        xs = seq(33, 229, m)
        rank_y = seq(36, 142, n)
        p.unit("Rank")
        for i, y in enumerate(rank_y):
            p.line(xs[0], y, xs[-1], y, GRID, 0.5, dash="3 2")
            p.text(24, y, str(i + 1), 7.7, AX, "end", f"rank-{i}")
        for j in range(n):
            places = [
                sum(other[t] > v if direction == "max" else other[t] < v for other in scores)
                for t, v in enumerate(scores[j])
            ]
            pts = [(x, rank_y[r]) for x, r in zip(xs, places, strict=True)]
            p.path(pts, C[j], 1.46, f"rank-line-{j}", "3 2" if j == V else None)
            for i, (a, b) in enumerate(pts):
                p.dot(a, b, j, f"rank-{j}-{i}", 3.5)
        p.categories(tasks, xs, 156)
        p.legend(ms, mode="line")
    elif k == "seeds":
        labels, epochs, unit, rows = fields(d, "runs", "epochs", "unit", "values")
        matrix(rows, len(names(labels, 2, 5)), len(ordered(nums(epochs))))
        x, y = p.axes(epochs, nice(min(map(min, rows)), max(map(max, rows))), "Epoch", unit)
        for j, row in enumerate(rows):
            p.path(
                [(x(a), y(v)) for a, v in zip(epochs, row, strict=True)],
                C[j + 1],
                0.94,
                f"run-{j}",
                ["3 2", "1 2", "5 2", "5 2 1 2", None][j],
            )
        pts = [(x(t), y(mean(v))) for t, v in zip(epochs, zip(*rows), strict=True)]
        p.path(pts, C[T], 1.63, "mean")
        for i, (a, b) in enumerate(pts):
            p.dot(a, b, 0, f"point-{i}")
        p.note(
            f"{len(rows)} runs  ({', '.join(labels)})   /   Solid green shows the equal-weight mean"
        )
    elif k == "facets":
        tasks, ms, epochs, unit, vals = fields(d, "tasks", "models", "epochs", "unit", "values")
        n, m = len(names(tasks, 2, 4)), len(names(ms, 1, 4))
        require(len(vals) == n, "missing facet")
        ordered(nums(epochs))
        for row in vals:
            matrix(row, m, len(epochs))
        p.unit(unit)
        lim = nice(min(min(map(min, row)) for row in vals), max(max(map(max, row)) for row in vals))
        from .ink import Scale

        y = Scale(lim, 141, 43)
        for i, t in enumerate(tasks):
            a, b = 29 + 222 * i / n, 17 + 222 * (i + 1) / n
            x = p.xticks([epochs[0], epochs[-1]], a, b, 141, 43, grid=False, prefix=f"x{i}")
            p.text((a + b) / 2, 33, t, 8, AX, key=f"facet-{i}", b=True)
            for v in lim:
                p.line(a, y(v), b, y(v), GRID, 0.39, dash="3 2")
                if i == 0:
                    p.text(a - 4, y(v), num(v, 2), 7.3, AX, "end")
            for j, row in enumerate(vals[i]):
                pts = [(x(u), y(v)) for u, v in zip(epochs, row, strict=True)]
                p.path(pts, C[j], 1.28, f"series-{i}-{j}", "3 2" if j == 1 else None)
                for t, (u, v) in enumerate(pts):
                    p.dot(u, v, j, f"point-{i}-{j}-{t}", 2.25)
        p.xlabel("Epoch")
        p.legend(ms, mode="line")
    elif k == "profile":
        ms, times, xt = fields(d, "methods", "times", "ticks")
        m = len(names(ms, 1, 4))
        matrix(times, m=m)
        require(
            min(map(min, times)) > 0 and xt[0] == 1,
            "positive complete times and a ratio axis starting at 1 required",
        )
        x, y = p.axes(
            nums(xt), [0, 25, 50, 75, 100], "Time / best time on the task", "Tasks solved (%)"
        )
        for j in range(m):
            ratios = [Q(str(row[j])) / Q(str(min(row))) for row in times]
            pts = [(x(1), y(0))]
            for v in sorted(set(ratios)):
                u = x(float(v))
                pts.extend(
                    [(u, pts[-1][1]), (u, y(100 * sum(r <= v for r in ratios) / len(ratios)))]
                )
            pts.append((x(xt[-1]), pts[-1][1]))
            p.path(pts, C[j], 1.34, f"series-{j}", "3 2" if j == 1 else None)
        p.legend(ms, mode="stroke")
    else:
        ms, direction, ts, rows = fields(d, "methods", "direction", "tasks", "pairs")
        names(ms, 2, 2)
        require(
            len(names(ts, 1, 6)) == len(rows) and direction in ("max", "min"),
            "declare task groups and direction",
        )
        p.unit(f"{ms[0]} vs. {ms[1]}   /   Paired counts")
        x = p.xticks([0, 25, 50, 75, 100], 48, 241, 146, 33)
        for j, (t, row, y) in enumerate(zip(ts, rows, centers(len(ts), 30, 143), strict=True)):
            matrix(row, m=2)
            counts = [
                sum(a > b for a, b in row),
                sum(a == b for a, b in row),
                sum(a < b for a, b in row),
            ]
            p.text(43, y, t, 7.6, AX, "end", f"cat-{j}", True)
            u = 0
            for i, count in enumerate(counts if direction == "max" else counts[::-1]):
                end = u + 100 * count / len(row)
                p.rect(x(u), y - 8, x(end) - x(u), 16, F[[T, 5, 4][i]], f"cell-{j}-{i}", 0.5, WHITE)
                if x(end) - x(u) > 10:
                    p.text((x(u) + x(end)) / 2, y, str(count), 7.7, key=f"value-{j}-{i}", b=True)
                u = end
        p.xlabel("Share of pairs (%)")
        p.legend(["Win", "Tie", "Loss"], [T, 5, 4], "swatch")
