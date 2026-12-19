"""Independent checks of the two fixed synthetic publication figures. No renderer imports."""

import argparse
import json
import math
from fractions import Fraction as Q
from pathlib import Path

from geometry import (
    Axis,
    Drawing,
    attrs,
    check_legend_gap,
    close,
    digest,
    points,
    require,
)

PINS = {
    "dense": "154a788ea5808e1b932df54c46fa5b3d537c7c624a3026b249937a51957f23e5",
    "tradeoff": "965ab7ff39fef3e3e8ab08d8427d24467670249c8a7a6ef144955ec6479bb274",
}
COLORS = ["#006D61", "#82588D", "#356BA2", "#AD680F", "#B74532"]
FILLS = ["#58BBA4", "#BA90C8", "#82B5E3", "#F0B967", "#E78C7A"]


def label(value, sign=False):
    n = math.floor(abs(Q(value)) * 10 + Q(1, 2))
    prefix = "−" if value < 0 and n else ("+" if sign and value > 0 else "")
    return f"{prefix}{n // 10}.{n % 10}"


def xy(got, target, key, tol=0.00002):
    for a, b in zip(got, target, strict=True):
        close(a, b, tol, key)


def stroke(doc, key, want, **style):
    element = doc.get(key, "path", **style)
    require(float(element.get("stroke-width", 0)) > 0, f"{key} missing stroke")
    for pair, expected in zip(points(element), want, strict=True):
        xy(pair, expected, key)


def rotated(doc, key, expected, align="start"):
    e = doc.ids[key]
    raw = e.attrib.pop("transform")
    try:
        x, y = doc.text(key, expected, text_anchor=align)
        v = y - 0.345 * float(e.get("font-size"))
        angle, u, w = map(float, raw.removeprefix("rotate(").removesuffix(")").split())
        require(
            raw.startswith("rotate(") and raw.endswith(")") and angle == -90,
            "unexpected label rotation",
        )
        xy((x, v), (u, w), key)
        return x, v
    finally:
        e.set("transform", raw)


def calibrated(doc, prefix, ticks, horizontal, first, last, step_key=False):
    pairs = []
    for i, val in enumerate(ticks):
        tid = f"{prefix}-tick-{val if step_key else i}"
        key = f"{prefix}-value-{val}" if step_key else f"{prefix}-label-{i}"
        p = points(doc.get(tid, "path"))[0][0 if horizontal else 1]
        x, y = doc.text(key, str(val))
        close(
            x if horizontal else y - 0.345 * float(doc.ids[key].get("font-size")), p, 0.00002, key
        )
        pairs.append((p, val))
    scale = Axis(*pairs[0], *pairs[-1])
    close(scale.p0, first, 0.00002, "axis start")
    close(scale.p1, last, 0.00002, "axis end")
    for p, val in pairs:
        close(scale.read(p), val, 0.00002, "intermediate tick")
    return scale


def dense(doc, d):
    require(doc.size == (368, 219), "canvas")
    check_legend_gap(doc, 190, 196)
    text = {
        "title-a": "(a)  Adaptive Search Depth",
        "title-b": "(b)  Accuracy Across Regimes",
        "median-caption": "Median",
        "cutoff": "in <48 steps",
        "x-label": "Search step",
        "bin-scale": "Bin % × " + d["bar_multiplier"],
        "cdf-unit": "CDF (%)",
        "strict-label": "Strict accuracy",
        "first": d["models"][0],
        "second": d["models"][1],
        "minus": "−",
        "uncertainty": "Strict whiskers show ±1 SD over 3 runs",
        "limit-0": "Strict (±" + d["tolerances"]["strict"] + ")",
        "limit-1": "Relaxed (±" + d["tolerances"]["relaxed"] + ")",
        "notice": "Synthetic example",
    }
    for k, s in text.items():
        doc.text(k, s)
    axes = []
    for prefix, name, end in (
        ("a", "Cumulative share (%)", 152 - 130 * 100 / 105),
        ("b", "Accuracy (%)", 152 - 103 * 100 / 109),
    ):
        rotated(doc, "unit-" + prefix, name, "middle")
        scale = Axis(152, 0, end, 100)
        for t in (0, 25, 50, 75, 100):
            y = points(doc.get(f"tick-{prefix}-{t}", "path"))[0][1]
            close(scale.read(y), t, 0.00002, "axis calibration")
            close(doc.text(f"label-{prefix}-{t}", str(t))[1] - 0.345 * 8, y, 0.00002, "tick label")
        axes.append(scale)
    left, right = axes
    cells = d["counts_at_steps_0_to_127"]
    # Expand the synthetic frequency table into its 1,000 individual observations.
    raw = [v for v, n in enumerate(cells) for _ in range(n)]
    pct = lambda count: Q(100 * count, len(raw))
    fraction = lambda v: pct(sum(s <= v for s in raw))
    median = raw[math.ceil(len(raw) / 2) - 1]
    p90 = raw[math.ceil(len(raw) * 0.9) - 1]
    cutoff = d["threshold"]
    doc.text("share", label(pct(sum(s < cutoff for s in raw))) + "%")
    doc.text("median", f"{median} steps")
    doc.text("p90", f"90% by step {p90}")
    x = calibrated(
        doc, "x", [0, cutoff, p90, 127], True, 27 + 141 * 3 / 134, 27 + 141 * 130 / 134, True
    )
    for u, v in points(doc.get("threshold", "path")):
        close(x.read(u), cutoff, 0.00001, "threshold")
    doc.coverage("bin-", ["bin-scale"] + [f"bin-{j}" for j in range(16)])
    for j in range(16):
        pct_bin = pct(sum(s // 8 == j for s in raw))
        a, b, c, e = doc.rect(f"bin-{j}", fill="#A8B6F1" if j < 6 else "#D1D5F7")
        xy(
            (x.read((a + c) / 2), left.read(e), left.read(b) / float(d["bar_multiplier"])),
            (8 * j + 3.5, 0, pct_bin),
            f"bin-{j}",
        )
        ux, uy = rotated(doc, f"freq-{j}", label(pct_bin))
        xy((ux, uy), ((a + c) / 2, b + ([15.7, 30.7][j] if j < 2 else -1.65)), "bin reading")
    for key, indices in (("early", range(96)), ("late", range(95, 256))):
        path = points(
            doc.get("cdf-" + key, "path", stroke="#2C3D88" if key == "early" else "#545AB2")
        )
        for (a, b), t in zip(path, indices, strict=True):
            xy((x.read(a), left.read(b)), (t // 2, fraction((t - 1) // 2)), f"cdf[{t}]")
    for t in [median, cutoff - 1, p90, 127]:
        a, b = attrs(doc.get(f"mark-{t}", "circle"), "cx", "cy")
        xy((x.read(a), left.read(b)), (t, fraction(t)), f"mark-{t}")
    doc.text("saving", f"Budget used  ({label(Q(d['budget_pct'][0]) - 100)}%)")
    for j, cost in enumerate(map(Q, d["budget_pct"])):
        doc.text(f"budget-name-{j}", d["models"][j])
        doc.text(f"budget-value-{j}", label(cost) + "%")
        a, b, c, e = doc.rect(f"budget-{j}", fill=FILLS[j])
        xy((a, (b + e) / 2, (c - a) * 5), (121, 81.4 + 10.3 * j, cost), "budget bar")
    for j, m in enumerate(d["models"]):
        doc.text(f"legend-{j}", m)
        doc.rect(f"method-{j}", fill=FILLS[j])
    for i, g in enumerate(d["groups"]):
        center = doc.text(f"group-{i}", g)[0]
        close(center, 220.75 + 40.45 * i, 0.00001, "group")
        pair = []
        xs = []
        for j, m in enumerate(d["models"]):
            (row,) = [r for r in d["results"] if r["model"] == m and r["group"] == g]
            rates = [Q(100 * h, d["per_run"]) for h in row["strict"]]
            mu = sum(rates) / len(rates)
            wide = Q(100 * sum(row["relaxed"]), len(row["relaxed"]) * d["per_run"])
            sd = math.sqrt(sum((v - mu) ** 2 for v in rates) / (len(rates) - 1))
            key = f"{i}-{j}"
            u = center + (j - 2) * 6.96
            pair.append(mu)
            xs.append(u)
            for part, s, value in [("relaxed", "wide", wide), ("strict", "narrow", mu)]:
                a, b, c, e = doc.rect(
                    part + "-" + key, **({"fill": FILLS[j]} if part == "strict" else {})
                )
                xy(
                    ((a + c) / 2, c - a, right.read(e), right.read(b)),
                    (u, 5.92, 0, value),
                    part + "-" + key,
                )
                xy(
                    rotated(doc, s + "-" + key, label(value)),
                    (u, b - 1.75 if part == "relaxed" else e - 1.66),
                    s + "-" + key,
                )
                line = ("dash-" if part == "relaxed" else "cap-strict-") + key
                stroke(doc, line, [(a, b), (c, b)], stroke=COLORS[j])
                require(
                    (doc.ids[line].get("stroke-dasharray") is not None) == (part == "relaxed"),
                    "wrong cap",
                )
            for end, (a, b), expect in zip(
                ["lo", "hi"],
                points(doc.get("err-" + key, "path")),
                [float(mu) - sd, float(mu) + sd],
                strict=True,
            ):
                xy((a, right.read(b)), (u, expect), "whisker " + key)
                stroke(doc, end + "-" + key, [(a - 1.72, b), (a + 1.72, b)])
        stroke(doc, f"bracket-{i}", [(xs[0], 44), (xs[0], 42), (xs[1], 42), (xs[1], 44)])
        close(
            doc.text(f"diff-{i}", label(pair[0] - pair[1], True) + " pp")[0],
            sum(xs[:2]) / 2,
            0.00001,
            "bracket",
        )
    doc.all_text_checked()
    return "Verified 128 steps, 16 bins, 4 CDF anchors, 4 budgets, 20 pairs, 40 error endpoints and 4 differences."


def marker(doc, key, j):
    if j == 0:
        return attrs(doc.get(key, "circle", fill=COLORS[j]), "cx", "cy")
    if j == 1:
        a, b, c, d = doc.rect(key, fill=COLORS[j])
        return (a + c) / 2, (b + d) / 2
    pts = points(doc.get(key, "path", fill=COLORS[j]))
    require(len(pts) == {2: 3, 3: 5, 4: 4}[j], "wrong marker type")
    return tuple(sum(axis) / len(pts) for axis in zip(*pts))


def tradeoff(doc, d):
    require(doc.size == (432, 293), "canvas")
    check_legend_gap(doc, 179, 184)
    cap = d["budget_ms"]
    ms = d["methods"]
    text = {
        "title-a": f"(a)  Accuracy at ≤{cap} ms",
        "title-b": "(b)  Latency–Accuracy Frontier",
        "mean": "Mean",
        "minus": "−",
        "gap": "Gap (pp)",
        "x-title": "Latency (ms)",
        "cap-label": f"{cap} ms cap",
        "sizes": "S / M / L",
        "selected": "Best within cap",
        "notice": "Synthetic example",
        "key": f"Best mean per method at ≤{cap} ms    /    Radar 0–100% in steps of 25    /    Bold marks the maximum",
    }
    for k, v in text.items():
        doc.text(k, v)
    rotated(doc, "y-title", "Mean accuracy (%)", "middle")
    x = calibrated(doc, "x", list(range(0, 71, 10)), True, 233, 419)
    y = calibrated(doc, "y", list(range(50, 91, 10)), False, 148, 34)
    for u, v in points(doc.get("threshold", "path")):
        close(x.read(u), cap, 0.00001, "cap")
    all_rows = d["records"]
    n = d["trials_per_task"]
    measures = [[Q(100 * h, n) for h in row["hits"]] for row in all_rows]
    idx = [sum(row) / len(row) for row in measures]
    times = [r["latency_ms"] for r in all_rows]
    front = []
    doc.coverage("candidate-", [f"candidate-{i}" for i in range(len(all_rows))])
    for i, r in enumerate(all_rows):
        a, b = marker(doc, f"candidate-{i}", ms.index(r["method"]))
        xy((x.read(a), y.read(b)), (times[i], idx[i]), "candidate")
        doc.text(f"size-{i}", r["size"])
        if not any(
            t <= times[i] and v >= idx[i] and (t < times[i] or v > idx[i])
            for t, v in zip(times, idx, strict=True)
        ):
            front.append(i)
            xy(attrs(doc.get(f"halo-{i}", "circle"), "cx", "cy"), (a, b), "front halo")
    doc.coverage("halo-", [f"halo-{i}" for i in front])
    doc.text("total", f"Front  {len(front)}/{len(idx)}")
    for (a, b), i in zip(
        points(doc.get("front", "path")), sorted(front, key=times.__getitem__), strict=True
    ):
        xy((x.read(a), y.read(b)), (times[i], idx[i]), "front point")
    best = []
    for m in ms:
        permitted = [i for i, r in enumerate(all_rows) if times[i] <= cap and r["method"] == m]
        best.append(
            min(permitted, key=lambda i: (-idx[i], times[i], d["sizes"].index(all_rows[i]["size"])))
        )
    choice = max(best, key=lambda i: (idx[i], -times[i]))
    doc.text(
        "winner",
        f"{all_rows[choice]['method'][-1]} · {all_rows[choice]['size']}    {label(idx[choice])}%",
    )
    anchor = marker(doc, f"candidate-{choice}", ms.index(all_rows[choice]["method"]))
    xy(points(doc.get("leader", "path"))[-1], (anchor[0] - 5, anchor[1]), "leader")
    for j in [0, 1]:
        doc.text(f"legend-{j}", ms[j])
        marker(doc, f"legend-dot-{j}", j)
        pts = points(doc.get(f"polygon-{j}", "path", stroke=COLORS[j]))
        for i, ((a, b), v) in enumerate(zip(pts, measures[best[j]], strict=True)):
            center, tip = points(doc.get(f"spoke-{i}", "path"))
            xy(center, (99, 94), "center")
            dx, dy = tip[0] - center[0], tip[1] - center[1]
            xy(
                (math.hypot(dx, dy), math.atan2(dx, -dy)),
                (58.5, math.pi * (i if i <= 3 else i - 6) / 3),
                "axis direction",
            )
            xy((a, b), marker(doc, f"point-{j}-{i}", j), "radar marker")
            xy(
                (a - center[0], b - center[1]),
                (dx * float(v) / 100, dy * float(v) / 100),
                "radar value",
            )
    for i, axis in enumerate(d["tasks"]):
        doc.text(f"axis-{i}", axis)
        doc.text(f"gain-{i}", label(measures[best[0]][i] - measures[best[1]][i], True))
    doc.text("mean-gain", label(idx[best[0]] - idx[best[1]], True))
    xs = [
        doc.text(f"header-{i}", h)[0]
        for i, h in enumerate(["Method", "Size", "ms", *d["tasks"], "Mean"])
    ]
    table = [measures[i] + [idx[i]] for i in best]
    for j, i in enumerate(best):
        doc.text(f"row-{j}", ms[j])
        marker(doc, f"row-key-{j}", j)
        doc.text(f"chosen-size-{j}", all_rows[i]["size"])
        doc.text(f"cost-{j}", str(times[i]))
        for k, v in enumerate(table[j]):
            high = v == max(r[k] for r in table)
            u, z = doc.text(f"val-{j}-{k}", label(v), font_weight="700" if high else "400")
            a, b, c, e = doc.rect(f"bar-{j}-{k}")
            xy(
                (a + 18.6, u, (b + e) / 2, z - 8 * 0.345, 100 * (c - a) / 37.2),
                (xs[k + 3], xs[k + 3], 204 + 14.25 * j, 204 + 14.25 * j, v),
                "table",
            )
    doc.all_text_checked()
    return "Verified 15 candidates, nondominance, 5 budget selections, 12 radial coordinates, 7 gaps and 35 table values."


def verify(kind, source, path):
    require(digest(source) == PINS[kind], "source changed; review all derived claims")
    return {"dense": dense, "tradeoff": tradeoff}[kind](
        Drawing(path), json.loads(Path(source).read_text())
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind", choices=PINS)
    ap.add_argument("source", type=Path)
    ap.add_argument("svg", type=Path)
    args = ap.parse_args()
    print(verify(args.kind, args.source, args.svg))
