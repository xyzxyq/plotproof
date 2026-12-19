"""Native, editable SVG presets. Start with 'list' or 'sample radar data.json'."""

import argparse
import importlib
import json
import math
from decimal import Decimal
from pathlib import Path

from geometry import Drawing, check_legend_gap, digest, require
from plates.catalog import INDEX
from plates.ink import GAP, Page, fields


def module(kind):
    group = INDEX[kind][0]
    name = (
        "objectives",
        "bars",
        "bars",
        "curves",
        "samples",
        "frequency",
        "relations",
        "grids",
        "binary",
        "uncertainty",
        "composition",
        "runs",
    )[group]
    return importlib.import_module("plates." + name)


def sample(kind):
    return {
        "kind": kind,
        "title": INDEX[kind][2],
        "synthetic": True,
        "data": module(kind).sample(kind),
    }


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "duplicate JSON key")
    return dict(pairs)


def real(x):
    v = float(x)
    require(
        math.isfinite(v) and Decimal(str(v)) == Decimal(x),
        f"value {x} needs explicit decimal handling",
    )
    return v


def load(source):
    return json.loads(
        source.read_text(encoding="utf-8"),
        parse_float=real,
        parse_constant=real,
        object_pairs_hook=unique,
    )


def draw(spec):
    kind, title, synthetic, data = fields(spec, "kind", "title", "synthetic", "data")
    require(kind in INDEX and type(synthetic) is bool, "unknown chart or missing synthetic flag")
    p = Page(title, synthetic)
    result = module(kind).draw(p, kind, data)
    if result is not None:
        p.add("desc", "derived").text = json.dumps(result, ensure_ascii=False, allow_nan=False)
    return p.xml()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    cmds.add_parser("list")
    ex = cmds.add_parser("sample", help="write a synthetic, editable JSON example")
    ex.add_argument("kind", choices=INDEX)
    ex.add_argument("output", type=Path)
    for op in ("draw", "verify"):
        sub = cmds.add_parser(op)
        sub.add_argument("source", type=Path)
        sub.add_argument("svg", type=Path)
    args = parser.parse_args()
    if args.action == "list":
        for i, (key, (page, label, _, hint)) in enumerate(INDEX.items()):
            print(f"{i + 1:02}  p.{page + 3:02}  {key:18}  {label}    {hint}")
        return
    if args.action == "sample":
        with args.output.open("x", encoding="utf-8") as f:
            print(json.dumps(sample(args.kind), ensure_ascii=False, indent=2), file=f)
        return
    data = load(args.source)
    if args.action == "draw":
        xml = draw(data)
        with args.svg.open("xb") as f:
            f.write(xml)
        doc = Drawing(args.svg)
        check_legend_gap(doc, *GAP)
        print("Source", digest(args.source), "SVG", digest(args.svg))
        if "derived" in doc.ids:
            print("Derived", doc.ids["derived"].text)
    else:
        from plates.audit import check

        print(check(data, args.svg))


if __name__ == "__main__":
    main()
