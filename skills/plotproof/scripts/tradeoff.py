"""A second evidence-rich figure. Every panel and the table share the same task counts."""

import argparse
from decimal import Decimal
from pathlib import Path

from dense import Plate, f1
from geometry import require
from plates.ink import (
    AX,
    GRID,
    INK,
    WHITE,
    C,
    D,
    F,
    blend,
    fields,
    names,
    nums,
    pos,
)
from plates.objectives import frontier
from presets import load

GAP = (179, 184)


def prepare(d):
    note, methods, tasks, sizes, cap, n, rows = fields(
        d, "name", "methods", "tasks", "sizes", "budget_ms", "trials_per_task", "records"
    )
    require(note == "Synthetic demonstration only", "adapt this specimen to use real records")
    names(methods, 5, 5)
    names(tasks, 6, 6)
    names(sizes, 3, 3)
    nums([n], 1, lo=1, integer=True)
    nums([cap], 1, lo=0)
    require(len(rows) == 15, "expected all candidates")
    by_key = {}
    for row in rows:
        method, size, cost, hits = fields(row, "method", "size", "latency_ms", "hits")
        nums(hits, 6, 0, n, integer=True)
        nums([cost], 1, 0, 70)
        vals = [Decimal(100) * h / n for h in hits]
        value = 100 * sum(hits) / (n * 6)
        require(50 <= value <= 90, "adjust vertical limits")
        by_key[method, size] = (size, cost, vals, Decimal(100) * sum(hits) / (6 * n))
    data = [by_key[m, s] for m in methods for s in sizes]
    best = []
    for m in methods:
        valid = [by_key[m, s] for s in sizes if by_key[m, s][1] <= cap]
        require(valid, f"no eligible point for {m}")
        best.append(max(valid, key=lambda r: (r[3], -r[1])))
    front = frontier([(a, b) for _, a, _, b in data], ["min", "max"])
    return data, best, front


def profile(p, d, best):
    cx, cy, r = 99, 94, 58.5
    p.text(
        cx,
        11,
        "(a)  Accuracy at ≤" + str(d["budget_ms"]) + " ms",
        11.5,
        INK,
        key="title-a",
        b=True,
        serif=True,
    )

    def xy(i, u):
        return pos(cx, cy, float(u) * r / 100, i, 6)

    for level in (100, 75, 50, 25):
        p.path(
            [xy(i, level) for i in range(6)],
            GRID,
            0.65,
            f"ring-{level}",
            fill="#F4F8FA" if level in (100, 50) else WHITE,
            closed=True,
        )
    for i in range(6):
        p.line(cx, cy, *xy(i, 100), GRID, 0.55, f"spoke-{i}")
    for j in (1, 0):
        pts = [xy(i, v) for i, v in enumerate(best[j][2])]
        p.path(pts, C[j], 1.52, f"polygon-{j}", "3 2" if j else None, C[j], True, 0.108)
        for i, (x, y) in enumerate(pts):
            p.dot(x, y, j, f"point-{j}-{i}", 3.55 if j == 1 else 2.35)
    for i, task in enumerate(d["tasks"]):
        diff = best[0][2][i] - best[1][2][i]
        s = ("+" if diff > 0 else "") + f1(diff)
        col = D[0] if diff >= 0 else D[1]
        if i in (0, 3):
            y = 26.3 if i == 0 else 160
            p.text(cx - 1.6, y, task, 8.5, INK, "end", f"axis-{i}", True)
            p.text(cx + 1.6, y, s, 8.5, col, "start", f"gain-{i}", True)
        else:
            x = 172 if i < 3 else 26
            y = cy + (-30 if i in (1, 5) else 30)
            p.text(x, y - 5, task, 8.5, INK, key=f"axis-{i}", b=True)
            p.text(x, y + 5, s, 8.5, col, key=f"gain-{i}", b=True)
    p.path([xy(i, 25) for i in range(6)], GRID, 0.5, "mean-field", fill=WHITE, closed=True)
    p.text(cx, 89.4, "Mean", 7.25, AX, key="mean")
    diff = best[0][3] - best[1][3]
    p.text(
        cx,
        98.4,
        ("+" if diff > 0 else "") + f1(diff),
        9.9,
        D[0] if diff > 0 else D[1],
        key="mean-gain",
        b=True,
    )
    for j, x in enumerate((14, 76)):
        p.line(x, 174, x + 12, 174, C[j], 1.4, dash="3 2" if j else None)
        p.dot(x + 6, 174, j, f"legend-dot-{j}")
        p.text(x + 15, 174, d["methods"][j], 7.5, D[j], "start", f"legend-{j}", True)
    p.text(70, 174, "−", 8, INK, key="minus")
    p.text(161, 174, "Gap (pp)", 7.55, AX, key="gap", b=True)


def frontier_panel(p, d, data, front):
    p.text(317, 11, "(b)  Latency–Accuracy Frontier", 11.5, INK, key="title-b", b=True, serif=True)
    xt = [0, 10, 20, 30, 40, 50, 60, 70]
    yt = [50, 60, 70, 80, 90]
    x = p.xticks(xt, 233, 419, 148, 34, grid=False)
    y = p.yticks(yt, 233, 419, 148, 34)
    p.vtext(208, 91, "Mean accuracy (%)", 8.6, INK, "middle", "y-title")
    p.text(326, 173.6, "Latency (ms)", 8.85, INK, key="x-title")
    u = x(d["budget_ms"])
    p.line(u, 34, u, 148, C[2], 0.76, "threshold", "3 2")
    p.text(u, 25, str(d["budget_ms"]) + " ms cap", 7.55, D[2], key="cap-label", b=True)
    p.line(235, 25, 252, 25, AX, 0.89, dash="3 2")
    p.text(256, 25, f"Front  {len(front)}/15", 7.5, AX, "start", "total", True)
    p.text(421, 25, "S / M / L", 7.55, AX, "end", "sizes", True)
    pts = [(x(cost), y(float(v))) for _, cost, _, v in data]
    p.path([pts[i] for i in front], AX, 1.07, "front", "3 2")
    for i, (a, b) in enumerate(pts):
        j = i // 3
        if i in front:
            p.circle(a, b, 4.25, WHITE, f"halo-{i}", C[j], 0.68)
        p.dot(a, b, j, f"candidate-{i}", 3.1)
        dx, dy = {
            0: (-8, -4),
            1: (-7, -6),
            2: (8, 0),
            3: (-8, -4),
            4: (-8, -4),
            5: (7, 0),
            6: (-8, -4),
            7: (-8, -4),
            8: (7, 2),
            9: (0, 8),
            10: (-7, 0),
            11: (-7, 4),
            12: (7, 1),
            13: (7, 0),
            14: (7, -2),
        }[i]
        p.text(a + dx, b + dy, data[i][0], 6.95, D[j], key=f"size-{i}", b=True)
    p.text(240, 45, "Best within cap", 7.1, AX, "start", "selected")
    chosen = max(
        (i for i, r in enumerate(data) if r[1] <= d["budget_ms"]),
        key=lambda i: (data[i][3], -data[i][1]),
    )
    lab, _cost, _, score = data[chosen]
    p.text(
        240,
        55,
        f"{d['methods'][chosen // 3][-1]} · {lab}    {f1(score)}%",
        9.2,
        D[chosen // 3],
        "start",
        "winner",
        True,
    )
    a, b = pts[chosen]
    p.path([(294, 54), (a - 11, 54), (a - 5, b)], C[chosen // 3], 0.65, "leader")


def reading_table(p, d, best):
    xs = [37, 81, 115] + [154 + 41 * i for i in range(7)]
    headings = ["Method", "Size", "ms", *d["tasks"], "Mean"]
    for i, (x, s) in enumerate(zip(xs, headings, strict=True)):
        p.text(x, 190, s, 8, AX, key=f"header-{i}", b=True)
    for j, (size, ms, vals, avg) in enumerate(best):
        y = 204 + j * 14.25
        p.dot(14, y, j, f"row-key-{j}", 3.12)
        p.text(22, y, d["methods"][j], 8.15, D[j], "start", f"row-{j}", True)
        p.text(xs[1], y, size, 7.85, INK, key=f"chosen-size-{j}")
        p.text(xs[2], y, str(ms), 7.85, INK, key=f"cost-{j}")
        for i, v in enumerate([*vals, avg]):
            x = xs[3 + i]
            p.rect(x - 18.6, y - 5.7, 37.2, 11.4, "#F0F4F6")
            p.rect(
                x - 18.6,
                y - 5.7,
                37.2 * float(v) / 100,
                11.4,
                blend(WHITE, F[j], 0.41 if i != 6 else 0.74),
                f"bar-{j}-{i}",
            )
            high = v == max(r[2][i] if i < 6 else r[3] for r in best)
            p.text(x, y, f1(v), 8, D[j] if high else INK, key=f"val-{j}-{i}", b=high)
    p.text(
        216,
        275,
        "Best mean per method at ≤"
        + str(d["budget_ms"])
        + " ms    /    Radar 0–100% in steps of 25    /    Bold marks the maximum",
        7.55,
        AX,
        key="key",
    )
    p.text(216, 286, "Synthetic example", 6.7, AX, key="notice")


def draw(d):
    data, best, front = prepare(d)
    p = Plate(432, 293)
    profile(p, d, best)
    frontier_panel(p, d, data, front)
    reading_table(p, d, best)
    return p.xml()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("svg", type=Path)
    a = ap.parse_args()
    xml = draw(load(a.source))
    with a.svg.open("xb") as f:
        f.write(xml)
