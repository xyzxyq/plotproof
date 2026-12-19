"""Binary operating curves from probability–label pairs. Keep tied thresholds together."""

from collections import defaultdict
from fractions import Fraction as Q

from geometry import require

from .frequency import bin_ids
from .ink import AX, C, D, T, V, fields, matrix, names, num, nums

TICKS = [0, 0.25, 0.5, 0.75, 1]


def sample(k):
    y = [1, 1, 0, 1, 1, 1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0]
    a = [
        0.98,
        0.96,
        0.89,
        0.89,
        0.88,
        0.86,
        0.75,
        0.73,
        0.72,
        0.66,
        0.64,
        0.56,
        0.54,
        0.52,
        0.43,
        0.39,
        0.35,
        0.30,
        0.28,
        0.21,
        0.16,
        0.15,
        0.12,
        0.08,
    ]
    b = [
        0.81,
        0.9,
        0.77,
        0.74,
        0.46,
        0.65,
        0.83,
        0.58,
        0.5,
        0.71,
        0.51,
        0.79,
        0.48,
        0.67,
        0.29,
        0.31,
        0.22,
        0.43,
        0.52,
        0.11,
        0.37,
        0.17,
        0.08,
        0.23,
    ]
    d = {"labels": y, "models": ["Model A", "Model B"], "probabilities": [a, b]}
    if k in ("threshold", "reliability"):
        d.update(models=["Model A"], probabilities=[a])
    if k == "threshold":
        d["thresholds"] = [i / 10 for i in range(10)]
    if k == "reliability":
        d["edges"] = [0, 0.2, 0.4, 0.6, 0.8, 1]
    return d


def groups(ys, ps, selective=False):
    bins = defaultdict(list)
    for a, t in zip(ys, ps, strict=True):
        prob = Q(str(t))
        key = max(prob, 1 - prob) if selective else prob
        bins[key].append(int((t >= 0.5) != a) if selective else a)
    return [bins[t] for t in sorted(bins, reverse=True)]


def operating(k, ys, ps):
    n = len(ys)
    positives = sum(ys)
    tp, total = 0, 0
    pts = {"roc": [(0, 0)], "precision-recall": [(0, 1)], "gains": [(0, 0)], "selective": []}[k]
    score = 0
    for col in groups(ys, ps, k == "selective"):
        tp += sum(col)
        total += len(col)
        if k == "roc":
            pt = (Q(total - tp, n - positives), Q(tp, positives))
            score += (pt[0] - pts[-1][0]) * (pt[1] + pts[-1][1]) / 2
        elif k == "precision-recall":
            pt = (Q(tp, positives), Q(tp, total))
            pts.append((pts[-1][0], pt[1]))
            score += Q(sum(col), positives) * pt[1]
        elif k == "gains":
            pt = (Q(total, n), Q(tp, positives))
        else:
            pt = (Q(total, n), Q(tp, total))
        pts.append(pt)
    return pts, score


def draw(p, k, d):
    extra = {"threshold": ["thresholds"], "reliability": ["edges"]}
    ys, ms, rows, *args = fields(d, "labels", "models", "probabilities", *extra.get(k, []))
    n = len(nums(ys, lo=0, hi=1, integer=True))
    require(0 < sum(ys) < n, "binary operating curves need both classes")
    m = len(names(ms, 1, 1 if args else 3))
    matrix(rows, m, n, lo=0, hi=1)
    xl, yl = {
        "roc": ("False positive rate", "True positive rate"),
        "precision-recall": ("Recall", "Precision"),
        "threshold": ("Decision threshold", "Score"),
        "reliability": ("Mean predicted probability", "Observed frequency"),
        "gains": ("Fraction examined", "Fraction of positives found"),
        "selective": ("Coverage", "Error on retained cases"),
    }[k]
    x, y = p.axes(TICKS, TICKS, xl, yl)
    if k in ("roc", "gains", "reliability"):
        p.line(32, 144, 242, 35, AX, 0.78, "reference", "3 2")
    if k == "precision-recall":
        p.line(32, y(sum(ys) / n), 242, y(sum(ys) / n), AX, 0.78, "prevalence", "3 2")
    if k == "threshold":
        ps = rows[0]
        th = nums(args[0], lo=0, hi=1)
        from .ink import ordered

        ordered(th)
        require(max(th) <= max(ps), "precision undefined with no predicted positives")
        pts = [[], [], []]
        for t in th:
            pred = [a for a, s in zip(ys, ps, strict=True) if s >= t]
            tp = sum(pred)
            for j, v in enumerate([tp / len(pred), tp / sum(ys), 2 * tp / (len(pred) + sum(ys))]):
                pts[j].append((x(t), y(v)))
        for j, row in enumerate(pts):
            p.path(row, C[j], 1.2, f"metric-{j}", "3 2" if j == 1 else None)
            for i, (u, v) in enumerate(row):
                p.dot(u, v, j, f"point-{j}-{i}", 2.25)
        p.text(244, 24, ms[0] + "   /   p ≥ threshold", 7.35, AX, "end", "rule")
        p.legend(["Precision", "Recall", "F1"], mode="line")
        return
    if k == "reliability":
        ps = rows[0]
        edges = nums(args[0], lo=0, hi=1)
        require(edges[0] == 0 and edges[-1] == 1, "cover probabilities [0,1]")
        ids = bin_ids(ps, edges)
        err = Q(0)
        for i in range(len(edges) - 1):
            take = [j for j, t in enumerate(ids) if t == i]
            if not take:
                continue
            weight = len(take)
            est = sum(Q(str(ps[t])) for t in take) / weight
            freq = Q(sum(ys[t] for t in take), weight)
            err += abs(est - freq) * weight / n
            u, v = x(float(est)), y(float(freq))
            c = T if freq >= est else V
            p.line(u, y(float(est)), u, v, C[c], 1.24, f"error-{i}")
            p.dot(u, v, c, f"bin-{i}", 3.1)
            p.text(
                u + (13 if u < 219 else -13),
                v + (5 if 0.2 < freq < 0.95 else -5),
                f"n={weight}",
                7,
                D[c],
                key=f"count-{i}",
                b=True,
            )
        p.text(243, 24, ms[0] + "   /   ECE " + num(float(err), 3), 7.5, D[T], "end", "ece", True)
        p.note("Nonempty bins    /    Dashed line shows perfect calibration")
        return
    badges = []
    for j, ps in enumerate(rows):
        pts, score = operating(k, ys, ps)
        values = [(x(float(u)), y(float(v))) for u, v in pts]
        require(len(values) >= 2, "need multiple distinct confidence levels")
        p.path(values, C[j], 1.44, f"curve-{j}", "3 2" if j == V else None)
        if k == "selective":
            for i, (a, b) in enumerate(values):
                p.dot(a, b, j, f"point-{j}-{i}", 1.65)
        if k in ("roc", "precision-recall"):
            badges.append(("AUC" if k == "roc" else "AP") + " " + num(float(score), 3))
    if badges:
        for j, txt in enumerate(badges):
            p.text(243 - (m - j - 1) * 50, 24, txt, 7.4, D[j], "end", f"summary-{j}", True)
    else:
        p.text(243, 24, f"n = {n}", 7.45, AX, "end", "n")
    p.legend(ms, mode="line" if k == "selective" else "stroke")
