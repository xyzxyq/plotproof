"""Regression checks, including corruption of one data mark in every preset."""

import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

import dense
import presets
import tradeoff
from geometry import Mismatch, points
from plates.audit import check
from plates.objectives import frontier
from verify_composite import verify

ASSETS = Path(__file__).resolve().parents[1] / "assets"
MARKS = [
    "profile-0",
    "ray-1-3",
    "candidate-0",
    "point-0-2",
    "sample-0-0",
    "wedge-4",
    "bar-0",
    "bar-1-0",
    "bar-0",
    "point-0",
    "point-0-0",
    "point-0-0",
    "segment-1-1",
    "segment-0-0",
    "bar-1",
    "bar-2",
    "bar-1-1",
    "target-1",
    "curve-0",
    "curve-1",
    "band-0",
    "whisker-0-0",
    "curve-0",
    "layer-2",
    "box-1",
    "density-1",
    "obs-0-1",
    "obs-1-3",
    "density-0",
    "density-0",
    "bar-0",
    "ecdf-0",
    "density-2",
    "survival-0",
    "sample-2",
    "cumulative",
    "point-0-1",
    "bubble-1",
    "fit",
    "point-0-4",
    "point-3",
    "top-1",
    "cell-1-0",
    "cell-2-1",
    "cell-0-1",
    "cell-2-0",
    "cell-0-1",
    "cell-0-1",
    "curve-1",
    "curve-0",
    "point-0-3",
    "bin-0",
    "curve-0",
    "curve-1",
    "span-0",
    "span-0",
    "span-0",
    "band-0",
    "obs-1",
    "point-0",
    "slice-0",
    "unit-4",
    "tile-0",
    "cell-0-0",
    "flow-0-0",
    "member-1-1",
    "rank-line-1",
    "bar-1",
    "mean",
    "series-0-1",
    "series-1",
    "cell-1-0",
]


def corrupt(xml, key):
    root = ET.fromstring(xml)
    mark = root.find(f".//*[@id='{key}']")
    if mark is None:
        raise RuntimeError(key)
    tag = mark.tag.split("}")[-1]
    if key.startswith(("unit-", "member-")):
        mark.set("fill", "#422852")
    elif tag == "path":
        pts = points(mark)
        pts[0] = (pts[0][0] + 0.3, pts[0][1] + 0.3)
        close = " Z" if mark.get("d").endswith("Z") else ""
        mark.set("d", "M" + " L".join(f"{a} {b}" for a, b in pts) + close)
    elif tag == "text":
        mark.text = "6.5%"
    else:
        for attr in ["width", "height"] if tag == "rect" else ["cx", "cy"]:
            mark.set(attr, str(float(mark.get(attr)) + 0.3))
    return ET.tostring(root)


class CheckPresets(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "test.svg"

    def test_presets(self):
        self.assertEqual(len(presets.INDEX), 72)
        for kind, key in zip(presets.INDEX, MARKS, strict=True):
            with self.subTest(kind=kind):
                s = presets.sample(kind)
                xml = presets.draw(s)
                self.path.write_bytes(xml)
                check(s, self.path)
                self.path.write_bytes(corrupt(xml, key))
                with self.assertRaises(Mismatch):
                    check(s, self.path)

    def test_composites(self):
        for k, keys in {
            "dense": "cdf-early cdf-late freq-8 bin-6 budget-0 share median p90 err-1-1 bracket-2 wide-3-4 narrow-0-0 strict-0-4 relaxed-1-2 diff-2 uncertainty",
            "tradeoff": "front candidate-5 point-0-1 polygon-1 halo-0 mean-gain gain-1 winner chosen-size-1 cost-2 val-1-1 bar-2-2 total key",
        }.items():
            source = ASSETS / (k + ".json")
            src = presets.load(source)
            xml = (dense if k == "dense" else tradeoff).draw(src)
            self.path.write_bytes(xml)
            verify(k, source, self.path)
            for key in keys.split():
                with self.subTest(k=k, key=key):
                    self.path.write_bytes(corrupt(xml, key))
                    with self.assertRaises(Mismatch):
                        verify(k, source, self.path)

    def test_pareto_ties(self):
        rows = [[1, 9], [1, 9], [2, 9], [1, 8], [3, 10], [4, 3], [4, 10]]
        for a, b in [("min", "max"), ("max", "min"), ("min", "min"), ("max", "max")]:
            raw = [[(u if a == "min" else -u), (v if b == "max" else -v)] for u, v in rows]
            self.assertEqual(set(frontier(raw, [a, b])), {0, 1, 4})
        spec = presets.sample("pareto")
        spec["data"].update(ids=["p", "q", "r"], points=[[20, 80], [20, 80], [30, 71]])
        self.path.write_bytes(presets.draw(spec))
        check(spec, self.path)

    def test_malformed(self):
        for key, field, val in [
            ("radar", "direction", ["max"] * 5),
            ("star", "bounds", [[0, 1]] * 6),
            ("pareto", "direction", ["max", "unknown"]),
            ("pareto", "ids", ["same"] * 13),
            ("loglog", "xticks", [0, 1, 32, 64]),
            ("band", "low", [[81] * 7, [10] * 7]),
            ("attention", "weights", [[0.2] * 4] * 4),
            ("violin", "bandwidth", 0),
            ("histogram", "edges", [0, 10, 25, 100]),
            ("histogram", "values", [0, 1, 900]),
            ("waffle", "amounts", [12, 38, 47, 1]),
            ("roc", "labels", [1] * 24),
            ("gantt", "ranges", [[10, 3]] * 5),
            ("ternary", "compositions", [[[40, 50, 20]], [[20, 70, 10]]]),
            ("profile", "times", [[0, 2, 1], [1, 2, 1]]),
        ]:
            with self.subTest(kind=key, field=field):
                spec = presets.sample(key)
                spec["data"][field] = val
                with self.assertRaises(Mismatch):
                    presets.draw(spec)

    def test_parser(self):
        for raw in ['{"a":1,"a":2}', "[NaN]", "[-Infinity]", "[1.00000000000000001]"]:
            self.path.write_text(raw)
            with self.assertRaises(Mismatch):
                presets.load(self.path)

    def test_bin_edges_and_ties(self):
        for key in ["histogram", "roc", "precision-recall", "selective", "gains"]:
            spec = presets.sample(key)
            if key == "histogram":
                spec["data"].update(values=[0, 1, 1, 2, 3, 3], edges=[0, 1, 2, 3])
            else:
                spec["data"].update(
                    labels=[0, 0, 1, 1], probabilities=[[0.4, 0.7, 0.7, 0.9]], models=["Model A"]
                )
            self.path.write_bytes(presets.draw(spec))
            check(spec, self.path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
