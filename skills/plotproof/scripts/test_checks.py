"""Exercise the shipped example and isolated faults using only the Python standard library."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from geometry import Axis, Drawing, Mismatch
from verify_example import check

ASSETS = Path(__file__).resolve().parents[1] / "assets"
CSV = ASSETS / "example.csv"


class TestPlots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = TemporaryDirectory()
        cls.addClassCleanup(d.cleanup)
        cls.work = Path(d.name)
        cls.src = cls.work / "master.svg"
        subprocess.run(
            [sys.executable, str(ASSETS / "draw_example.py"), str(CSV), str(cls.src)], check=True
        )

    def test_clean(self):
        check(Drawing(self.src), CSV)
        self.assertAlmostEqual(Axis(100, 1, 0, 100, True).read(50), 10, places=9)
        self.assertAlmostEqual(Axis(5, -4, 17, 20).read(7), 0, places=9)

    def test_invalid_calibration(self):
        for args in [(0, 1, 0, 2), (0, -1, 100, 2, True), (0, 1, 100, float("nan"))]:
            with self.subTest(args=args), self.assertRaises(Mismatch):
                Axis(*args)

    def test_wrong_source(self):
        csv = self.work / "changed.csv"
        csv.write_bytes(CSV.read_bytes().replace(b"61.58", b"62.58"))
        with self.assertRaisesRegex(Mismatch, "fingerprint"):
            check(Drawing(self.src), csv)

    def test_changed_svg(self):
        faults = [
            ("stale tick", "yt-b-75", "text", "70"),
            ("missing point", "point-New-16", "id", "point-New-17"),
            ("wrong group", "group-Dual", "text", "Mixed"),
            ("wrong denominator units", "title-b", "text", "(b)   Success by regime (pp)"),
            ("wrong uncertainty", "interval", "text", "SD"),
            ("wrong rounding", "gain-Dual", "text", "+14.8 pp"),
            ("percent vs pp", "gain-Single", "text", "+9.3%"),
            ("swapped series", "legend-New", "text", "Base"),
            ("legend color", "swatch-Base", "fill", "#52B49F"),
            ("shifted label", "value-Base-Dual", "x", "290"),
            ("wrong visible number", "value-New-Mixed", "text", "65.4"),
            ("wrong height", "bar-Base-Dual", "height", "79"),
            ("wrong cap", "cap-bar-New-Single", "d", "M1 88 L30 88"),
            ("collapsed whisker", "err-New-Dual", "stroke-width", "0"),
            ("wrong limit", "hi-New-Mixed", "d", "M335 34 L341 34"),
            ("wrong focus", "focus", "cx", "112"),
            ("hidden mark", "curve-New", "visibility", "hidden"),
            ("misplaced series", "curve-New", "transform", "translate(0 8)"),
            ("substituted path", "curve-New", "d", "M32 42 C1 1 8 8 10 50"),
            ("changed log coordinate", "curve-Base", "d", "M32 120 L100 45"),
            ("missing band closure", "band-New", "d", "M32 20 L35 27"),
            ("nonfinite", "point-New-2", "cy", "NaN"),
            ("duplicate key", "stat-Base", "id", "stat-New"),
        ]
        for case, key, prop, value in faults:
            with self.subTest(case=case):
                tree = ET.parse(self.src)
                node = tree.find(f".//*[@id='{key}']")
                self.assertIsNotNone(node)
                if prop == "text":
                    node.text = value
                else:
                    node.set(prop, value)
                target = self.work / "wrong.svg"
                tree.write(target, encoding="utf-8")
                with self.assertRaises(Mismatch):
                    check(Drawing(target), CSV)

    def test_separator(self):
        for tag, attrs in [
            ("path", {"d": "M5 174 L355 174"}),
            ("path", {"d": "M5,174h350"}),
            ("line", {"x1": "5", "x2": "350", "y1": "173", "y2": "173"}),
            ("rect", {"x": "6", "y": "174", "width": "338", "height": "0.4"}),
        ]:
            with self.subTest(tag=tag):
                tree = ET.parse(self.src)
                ET.SubElement(
                    tree.getroot(), "{http://www.w3.org/2000/svg}" + tag, attrs, stroke="#9FB1BE"
                )
                target = self.work / "separator.svg"
                tree.write(target, encoding="utf-8")
                with self.assertRaisesRegex(Mismatch, "divider"):
                    check(Drawing(target), CSV)


if __name__ == "__main__":
    unittest.main(verbosity=2)
