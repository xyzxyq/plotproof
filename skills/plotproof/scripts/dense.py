"""Complete figure, not six independent tiles. Fixed synthetic layout; adapt its evidence and audit together."""

import argparse
from decimal import ROUND_HALF_UP, Decimal
from itertools import accumulate
from pathlib import Path
from statistics import stdev

from geometry import require
from plates.ink import AX, GRID, INK, PALE, WHITE, C, D, F, Page, blend, names, nums
from presets import load

E, L = "#2C3D88", "#545AB2"
WIDTH, HEIGHT = 368, 219
GAP = (190, 196)
BASE = 152


def f1(v):
    return format(Decimal(str(v)).quantize(Decimal(".1"), rounding=ROUND_HALF_UP), "f").replace(
        "-", "−"
    )


class Plate(Page):
    def __init__(self, width=WIDTH, height=HEIGHT):
        super().__init__(None, False, width, height)

    def vtext(self, x, y, label, sz, ink, align, key, bold=False):
        self.text(x, y, label, sz, ink, align, key, bold)
        self.root[-1].set("transform", f"rotate(-90 {x:.6f} {y:.6f})")

    def axis(self, k, l, r, top, limit, label, lx):
        def y(v):
            return BASE - (BASE - top) * float(v) / limit

        for v in [0, 25, 50, 75, 100]:
            t = y(v)
            if v:
                self.line(l, t, r, t, GRID, 0.46, dash="2.9 2.3")
            self.line(l, t, l + 1.85, t, AX, 0.64, f"tick-{k}-{v}")
            self.text(l - 2.5, t, str(v), 8, AX, "end", f"label-{k}-{v}")
        self.line(l, top, l, BASE, AX, 0.71)
        self.line(l, BASE, r, BASE, AX, 0.71)
        self.vtext(lx, (top + BASE) / 2, label, 8.9, INK, "middle", f"unit-{k}")
        return y

    def textured(self, key, x, y, w, h, j, foot=0):
        # Hatch ends are computed on the bounds. The foot is reserved for exact readings.
        fill, stroke = ("#A8B6F1", E) if j == 5 else (F[j], C[j])
        self.rect(x, y, w, h, fill, key)
        hi = h - foot
        require(hi >= 0, "change label placement for short bars")
        if j in [0, 1, 2, 5]:
            for inverse in [True, False] if j == 0 else [j == 1]:
                d = 2.2
                while d < hi + w:
                    a, b = max(d - hi, 0), min(w, d)
                    if b > a:
                        self.line(
                            x + (w - a if inverse else a),
                            y + d - a,
                            x + (w - b if inverse else b),
                            y + d - b,
                            stroke,
                            0.42,
                        )
                    d += 5.35
        elif j == 3:
            for n in range(max(0, int((hi - 1.5) // 3) + 1)):
                z = y + 1 + n * 3
                for i in range(1 + int(w / 2.42)):
                    dx = 1.05 + 2.42 * i + 0.95 * (n % 2)
                    if dx < w - 0.5:
                        self.circle(x + dx, z, 0.415, D[j], edge="none", sw=0)
        else:
            for n in range(int((hi - 1.85) / 3.8) + 1):
                z = y + 1.65 + 3.8 * n
                self.line(x, z, x + w, z, stroke, 0.48)
        if foot:
            self.rect(x, y + h - foot, w, foot, blend(WHITE, fill, 0.64))
        self.rect(x, y, w, h, "none", sw=0.42, stroke=stroke)
        self.line(x, y, x + w, y, stroke, 0.72, f"cap-{key}")


def distribution(p, d):
    p.text(96, 11, "(a)  Adaptive Search Depth", 11.1, INK, key="title-a", b=True, serif=True)
    counts = nums(d["counts_at_steps_0_to_127"], 128, lo=0, integer=True)
    n = sum(counts)
    require(
        n > 0 and d["bin_width"] == 8 and d["threshold"] == 48,
        "layout expects 16 bins and cutoff 48",
    )
    mult = float(d["bar_multiplier"])
    require(0 < mult <= 2, "invalid display multiplier")
    x = lambda v: 27 + (v + 3) * 141 / 134
    y = p.axis("a", 27, 168, 22, 105, "Cumulative share (%)", 7.6)
    cum = list(accumulate(counts))
    med = next(i for i, v in enumerate(cum) if 2 * v >= n)
    p90 = next(i for i, v in enumerate(cum) if 10 * v >= 9 * n)
    pct = lambda v: Decimal(100) * v / n
    require(7 < med < 22 and 76 <= p90 < 100, "reposition quantile labels for this distribution")
    for i in range(16):
        share = pct(sum(counts[8 * i : 8 * i + 8]))
        a = x(i * 8 + 3.5)
        z = y(float(share) * mult)
        require(z > 22, "bin exceeds display domain")
        if i < 6:
            p.textured(f"bin-{i}", a - 3.24, z, 6.48, BASE - z, 5)
        else:
            p.rect(a - 3.24, z, 6.48, BASE - z, "#D1D5F7", f"bin-{i}", 0.57, L)
        if i < 2:
            p.rect(a - 2.92, z + (0.65 if i == 0 else 15.65), 5.84, 16.1, "#D9DFF9")
        p.vtext(
            a,
            z + ([15.7, 30.7][i] if i < 2 else -1.65),
            f1(share),
            6.72,
            E if i < 6 else L,
            "start",
            f"freq-{i}",
            True,
        )
    p.line(27, BASE, 168, BASE, AX, 0.71)
    for step in (0, 48, p90, 127):
        u = x(step)
        p.line(u, BASE, u, BASE + 1.7, AX, 0.58, f"x-tick-{step}")
        p.text(u, 159, str(step), 8, AX, key=f"x-value-{step}")
    p.line(x(48), 22, x(48), BASE, "#6A73A9", 0.79, "threshold", "3.6 2.1")
    # Right-continuous empirical CDF, including all exact step coordinates.
    pts = [(x(0), BASE)]
    for i, v in enumerate(cum):
        if i:
            pts.append((x(i), pts[-1][1]))
        pts.append((x(i), y(pct(v))))
    for k, a, b, c, dash in [("early", 0, 96, E, None), ("late", 95, len(pts), L, "4.8 2.3")]:
        p.path(pts[a:b], WHITE, 2.32, dash=dash)
        p.path(pts[a:b], c, 1.27, f"cdf-{k}", dash)
    for i in (med, 47, p90, 127):
        c = E if i <= 47 else L
        p.circle(
            x(i),
            y(pct(cum[i])),
            2.45,
            WHITE if i == p90 else c,
            f"mark-{i}",
            c if i == p90 else WHITE,
            0.72,
        )
    p.rect(36, 25.6, 35, 14, WHITE)
    p.text(53.5, 33.1, f1(pct(cum[47])) + "%", 11.35, E, key="share", b=True)
    p.text(53.5, 44.1, "in <48 steps", 7.8, E, key="cutoff")
    z = y(pct(cum[med]))
    p.line(x(med) + 3, z, 52, z, E, 0.7, "leader")
    p.rect(52, z - 8.6, 25, 16.7, WHITE)
    p.text(64, z - 4, "Median", 7.2, E, key="median-caption")
    p.text(64, z + 3.9, f"{med} steps", 7.65, E, key="median", b=True)
    p.text(x(p90), y(pct(cum[p90])) - 7.75, f"90% by step {p90}", 7.55, L, key="p90", b=True)
    p.text(97.5, 171, "Search step", 9, INK, key="x-label")
    p.textured("key-before", 33, 180, 6, 6, 5)
    p.rect(40.8, 180, 6, 6, "#D1D5F7", "key-after", 0.59, L)
    p.text(50, 183, "Bin % × " + d["bar_multiplier"], 7.9, INK, "start", "bin-scale")
    p.line(103, 183, 113, 183, E, 1.37)
    p.line(113, 183, 124, 183, L, 1.37, dash="3 2")
    p.circle(113, 183, 2.35, E)
    p.text(127, 183, "CDF (%)", 7.9, INK, "start", "cdf-unit")
    require(
        d["budget_models"] == d["models"][:4] and Decimal(d["budget_reference_pct"]) == 100,
        "budget references differ",
    )
    budgets = [Decimal(q) for q in d["budget_pct"]]
    require(
        len(budgets) == 4 and all(0 <= v <= 100 for v in budgets), "budget percentages required"
    )
    p.rect(84, 62, 83.8, 56.4, WHITE, "inset", 0.51, "#ABBEC9")
    p.line(84, 62, 167.8, 62, E, 1.28)
    p.text(
        125.9, 69.3, "Budget used  (" + f1(budgets[0] - 100) + "%)", 7, INK, key="saving", b=True
    )
    p.line(87, 75.5, 164.8, 75.5, GRID, 0.45)
    for i, v in enumerate(budgets):
        z = 81.4 + 10.3 * i
        p.text(
            118.3, z, d["models"][i], 7.1, D[0] if not i else INK, "end", f"budget-name-{i}", i == 0
        )
        p.rect(121, z - 2.75, 20, 5.5, PALE)
        p.textured(f"budget-{i}", 121, z - 2.75, float(v) / 5, 5.5, i)
        p.text(165.2, z, f1(v) + "%", 7.1, D[i], "end", f"budget-value-{i}", i == 0)


def comparison(p, d):
    p.text(280, 11, "(b)  Accuracy Across Regimes", 11.1, INK, key="title-b", b=True, serif=True)
    models = names(d["models"], 5, 5)
    gs = names(d["groups"], 4, 4)
    per = nums([d["per_run"]], 1, lo=1, integer=True)[0]
    rows = {(r["group"], r["model"]): r for r in d["results"]}
    require(len(rows) == len(d["results"]) == 20, "expected the full Cartesian product")
    p.text(242, 25, "Strict accuracy", 7.7, AX, key="strict-label", b=True)
    p.text(293, 25, models[0], 7.7, D[0], key="first", b=True)
    p.text(315.5, 25, "−", 7.7, INK, key="minus", b=True)
    p.text(338, 25, models[1], 7.7, D[1], key="second", b=True)
    y = p.axis("b", 200, 363, 49, 109, "Accuracy (%)", 177.8)
    for i, g in enumerate(gs):
        center = 220.75 + 40.45 * i
        group = []
        for j, m in enumerate(models):
            row = rows[g, m]
            a, b = [nums(row[col], 3, 0, per, integer=True) for col in ("strict", "relaxed")]
            require(all(lo <= hi for lo, hi in zip(a, b, strict=True)), "strict must imply relaxed")
            v, w = [Decimal(sum(col)) * 100 / (3 * per) for col in (a, b)]
            sd = stdev(a) * 100 / per
            require(
                float(v) + sd <= float(w) and float(v) - sd >= 0,
                "move labels if whiskers cross another layer",
            )
            group.append(v)
            x = center + (j - 2) * 6.96
            z = y(w)
            key = f"{i}-{j}"
            p.rect(
                x - 2.96,
                z,
                5.92,
                BASE - z,
                blend(WHITE, F[j], 0.34),
                "relaxed-" + key,
                0.35,
                blend(WHITE, C[j], 0.65),
            )
            p.line(x - 2.96, z, x + 2.96, z, C[j], 0.83, "dash-" + key, "2.36 1.2")
            p.rect(x - 3.05, z - 15.8, 6.1, 15.05, WHITE)
            p.vtext(x, z - 1.75, f1(w), 6.6, D[j], "start", "wide-" + key)
            p.textured("strict-" + key, x - 2.96, y(v), 5.92, BASE - y(v), j, 15.8)
            p.vtext(x, BASE - 1.66, f1(v), 6.77, INK, "start", "narrow-" + key, True)
            yl, yh = y(float(v) - sd), y(float(v) + sd)
            for ink, sw in [(WHITE, 1.25), (INK, 0.64)]:
                p.line(x, yl, x, yh, ink, sw, "err-" + key if ink == INK else None)
                for lbl, yy in [("lo", yl), ("hi", yh)]:
                    p.line(
                        x - 1.72, yy, x + 1.72, yy, ink, sw, lbl + "-" + key if ink == INK else None
                    )
        a, b = center - 13.92, center - 6.96
        p.path([(a, 44), (a, 42), (b, 42), (b, 44)], C[0], 0.82, f"bracket-{i}")
        diff = group[0] - group[1]
        p.text(
            (a + b) / 2,
            36.8,
            ("+" if diff > 0 else "") + f1(diff) + " pp",
            7.45,
            D[0],
            key=f"diff-{i}",
            b=True,
        )
        p.text(center, 160, g, 8.15, INK, key=f"group-{i}")
    p.line(200, BASE, 363, BASE, AX, 0.71)
    require(
        d["uncertainty"]
        == {"series": "strict", "statistic": "sample standard deviation", "ddof": 1, "runs": 3},
        "review uncertainty definition",
    )
    p.text(281.5, 171, "Strict whiskers show ±1 SD over 3 runs", 7.1, AX, key="uncertainty")
    tolerances = d["tolerances"]
    require(
        0 < Decimal(tolerances["strict"]) < Decimal(tolerances["relaxed"]),
        "inconsistent tolerances",
    )
    for i, (x, label) in enumerate(
        [
            (208, "Strict (±" + tolerances["strict"] + ")"),
            (283, "Relaxed (±" + tolerances["relaxed"] + ")"),
        ]
    ):
        p.rect(x, 180.1, 9, 5.8, ("#8B9DAB", "#DEE5EA")[i], f"limit-key-{i}", 0.38, AX)
        p.line(x, 180.1, x + 9, 180.1, AX, 0.84, f"limit-top-{i}", "3.2 2.6" if i else None)
        p.text(x + 12.4, 183, label, 7.75, INK, "start", f"limit-{i}")
    for j, m in enumerate(models):
        x = 10 + j * 72.6
        p.textured(f"method-{j}", x, 199, 9.4, 6.9, j)
        p.text(x + 12.5, 202.5, m, 8.35, D[0] if j == 0 else INK, "start", f"legend-{j}", j == 0)


def draw(d):
    require(
        d["name"] == "Synthetic demonstration only", "adapt the evidence contract before real use"
    )
    p = Plate()
    p.add(
        "title", "description"
    ).text = "Synthetic demonstration. Search counts, budget, strict and relaxed hit rates."
    distribution(p, d)
    comparison(p, d)
    p.text(184, 212, "Synthetic example", 6.4, AX, key="notice")
    return p.xml()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("svg", type=Path)
    a = ap.parse_args()
    xml = draw(load(a.source))
    with a.svg.open("xb") as f:
        f.write(xml)
