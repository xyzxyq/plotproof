"""Proportions, binary partitions, count-preserving flows and exact set intersections."""

from geometry import require

from .ink import (
    AX,
    INK,
    PALE,
    WHITE,
    C,
    D,
    F,
    centers,
    fields,
    matrix,
    names,
    nice,
    num,
    nums,
    pos,
    seq,
)


def sample(k):
    if k == "upset":
        return {
            "sets": ["Core", "Shift", "Long"],
            "masks": ["100", "110", "010", "101", "011", "001", "111"],
            "counts": [28, 20, 18, 15, 12, 8, 4],
        }
    if k in ("flow", "mosaic"):
        return {
            "groups": ["Base", "Wide", "Deep"],
            "outcomes": ["Pass", "Partial", "Fail"],
            "counts": [[17, 13, 9], [24, 8, 3], [16, 8, 2]],
        }
    return {
        "parts": ["Core", "Extra", "Cache", "Log"],
        "amounts": [43, 27, 19, 11],
        "unit": "GiB" if k == "treemap" else "%",
    }


def partition(values, x, y, w, h, offset=0):
    if len(values) == 1:
        yield offset, x, y, w, h
        return
    total = sum(values)
    mid = min(range(1, len(values)), key=lambda i: abs(total / 2 - sum(values[:i])))
    frac = sum(values[:mid]) / total
    if w > h:
        yield from partition(values[:mid], x, y, w * frac, h, offset)
        yield from partition(values[mid:], x + w * frac, y, w * (1 - frac), h, offset + mid)
    else:
        yield from partition(values[:mid], x, y, w, h * frac, offset)
        yield from partition(values[mid:], x, y + h * frac, w, h * (1 - frac), offset + mid)


def flow(p, a, b, rows, total):
    # Constant-width horizontal ribbons, with matched source and destination totals.
    top = 34
    scale = 106 / total

    def nodes(names, amounts, left):
        start = top
        out = []
        for j, (amount, label) in enumerate(zip(amounts, names, strict=True)):
            height = amount * scale
            edge = "left" if left else "right"
            p.rect(
                49 if left else 199, start, 7, height, C[j] if left else "#70859B", f"{edge}-{j}"
            )
            p.text(
                44 if left else 211,
                start + height / 2 - 4,
                label,
                7.55,
                D[j] if left else AX,
                "end" if left else "start",
                f"{edge}-name-{j}",
                True,
            )
            p.text(
                44 if left else 211,
                start + height / 2 + 5,
                str(amount),
                7.35,
                AX,
                "end" if left else "start",
                f"{edge}-value-{j}",
            )
            out.append(start)
            start += height + 8
        return out

    src = nodes(a, map(sum, rows), True)
    dest = nodes(b, map(sum, zip(*rows)), False)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            h = v * scale
            if h:
                pts = [
                    (56 + 143 * t, src[i] + (dest[j] - src[i]) * t * t * (3 - 2 * t))
                    for t in seq(0, 1, 61)
                ]
                p.path(
                    pts + [(x, y + h) for x, y in pts[::-1]],
                    "none",
                    0,
                    f"flow-{i}-{j}",
                    fill=C[i],
                    closed=True,
                    alpha=0.51,
                )
            src[i] += h
            dest[j] += h
    p.note(f"Ribbon thickness represents counts   /   n = {total}")


def draw(p, k, d):
    if k == "upset":
        labels, masks, vs = fields(d, "sets", "masks", "counts")
        n = len(names(labels, 2, 4))
        nums(vs, len(names(masks, 1, 9)), lo=0, integer=True)
        require(
            all(len(q) == n and set(q) <= set("01") and "1" in q for q in masks),
            "expected nonempty intersection masks",
        )
        base = 155 - 14 * n
        y = p.yticks(nice(0, max(vs) * 1.12), left=45, bottom=base, top=32)
        p.unit("Exclusive counts")
        xs = centers(len(masks), 45, 242)
        for i, label in enumerate(labels):
            p.text(40, base + 13 + 14 * i, label, 7.6, AX, "end", f"row-{i}", True)
        for j, (x, v, q) in enumerate(zip(xs, vs, masks, strict=True)):
            p.bar(x - 8, y(v), 16, base - y(v), 0, f"bar-{j}")
            p.text(x, y(v) - 6, str(v), 7.5, D[0], key=f"value-{j}", b=True)
            p.line(
                x,
                base + 13 + 14 * q.index("1"),
                x,
                base + 13 + 14 * q.rindex("1"),
                C[1],
                1.4,
                f"link-{j}",
            )
            for i, bit in enumerate(q):
                p.circle(
                    x, base + 13 + 14 * i, 3.3, C[1] if bit == "1" else PALE, f"member-{j}-{i}"
                )
        p.note("Filled dots mark exact membership")
        return
    if k in ("mosaic", "flow"):
        a, b, rows = fields(d, "groups", "outcomes", "counts")
        matrix(rows, len(names(a, 2, 4)), len(names(b, 2, 4)), lo=0, integer=True)
        require(all(map(sum, rows)) and all(map(sum, zip(*rows))), "empty margins")
        total = sum(map(sum, rows))
        if k == "flow":
            return flow(p, a, b, rows, total)
        left = 13
        for i, row in enumerate(rows):
            w = 230 * sum(row) / total
            top = 30
            p.text(left + w / 2, 157, a[i], 7.9, key=f"group-{i}", b=True)
            p.text(left + w / 2, 166, "n = " + str(sum(row)), 7.05, AX, key=f"n-{i}")
            for j, v in enumerate(row):
                h = 118 * v / sum(row)
                p.rect(left, top, w, h, F[j], f"cell-{i}-{j}", 0.69, WHITE)
                if h > 8.5:
                    p.text(left + w / 2, top + h / 2, str(v), 7.8, key=f"count-{i}-{j}", b=True)
                top += h
            left += w
        p.legend(b, mode="swatch")
        return
    labels, values, unit = fields(d, "parts", "amounts", "unit")
    n = len(names(labels, 2, 5))
    nums(values, n, lo=0, integer=k == "waffle")
    total = sum(values)
    require(
        total > 0 and (unit != "%" or total == 100),
        "need positive total, percentages must sum to 100",
    )
    if k == "treemap":
        require(min(values) > 0, "empty regions")
        for i, a, b, w, h in partition(values, 11, 27, 234, 134):
            p.rect(a, b, w, h, F[i], f"tile-{i}", 0.9, WHITE)
            p.text(a + w / 2, b + h / 2 - 6, labels[i], 8.6, INK, key=f"part-{i}", b=True)
            p.text(
                a + w / 2, b + h / 2 + 6, num(values[i], 2) + " " + unit, 7.7, INK, key=f"value-{i}"
            )
        p.note("Total   " + num(total, 2) + " " + unit)
        return
    if k == "waffle":
        require(unit == "%" and total == 100, "integer percentages only")
        ids = [j for j, v in enumerate(values) for _ in range(v)]
        for i, j in enumerate(ids):
            p.rect(15 + 12 * (i % 10), 36 + 12 * (9 - i // 10), 10.7, 10.7, F[j], f"unit-{i}")
        p.note("Each square represents one percentage point")
    else:
        start = 0
        for j, v in enumerate(values):
            stop = start + v
            if v > 0:
                angles = seq(start, stop, max(4, int(360 * v / total) + 1))
                pts = [pos(75, 96, 59, i, total) for i in angles] + [
                    pos(75, 96, 37, i, total) for i in angles[::-1]
                ]
                p.path(pts, WHITE, 0.78, f"slice-{j}", fill=F[j], closed=True)
            start = stop
        p.text(75, 89, "Total", 7.7, AX, key="total-key")
        p.text(75, 102, num(total, 2) + unit, 11.3, INK, key="total", b=True, serif=True)
        p.note("Shares of the total")
    for j, y in enumerate(centers(n, 45, 147)):
        p.rect(148, y - 4, 9, 8, F[j], f"key-{j}")
        p.text(162, y, labels[j], 8.2, D[j], "start", f"name-{j}", True)
        p.text(242, y, num(values[j] * 100 / total, 1) + "%", 8.2, INK, "end", f"value-{j}", True)
