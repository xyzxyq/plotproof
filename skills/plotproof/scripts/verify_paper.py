"""Read-only checks for direct, single-use pdfLaTeX figure forms. Inputs are a paper
and an independently approved CSV. --before additionally checks a same-layout swap.
"""

import argparse
import csv
import re
from pathlib import Path

import pymupdf as pdf
from geometry import digest, require


def form(doc, page, name):
    p = doc[page - 1]
    matches = [r for r in p.get_xobjects() if not r[2] and r[1] == name]
    require(len(matches) == 1, f"p.{page} expected one direct /{name}")
    uses = re.findall(rb"/" + re.escape(name.encode()) + rb"\s+Do\b", p.read_contents())
    require(len(uses) == 1, f"p.{page} /{name} expected one placement")
    return matches[0]


def verify(paper, manifest, before=None):
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        require(
            reader.fieldnames == ["label", "page", "object", "pdf", "sha256"],
            "unexpected approval ledger columns",
        )
        rows = list(reader)
    require(rows, "empty ledger")
    with pdf.open(paper) as doc:
        labels = set()
        placements = set()
        forms = set()
        for row in rows:
            label = row["label"].strip()
            page = int(row["page"])
            name = row["object"]
            require(
                1 <= page <= len(doc) and label and re.fullmatch(r"[\w.-]+", name), "bad placement"
            )
            require(
                label not in labels and (page, name) not in placements,
                f"duplicate placement or label {label}",
            )
            labels.add(label)
            placements.add((page, name))
            plate = manifest.parent / row["pdf"]
            require(digest(plate) == row["sha256"], f"{label}: approval hash changed")
            ref, _, _, box = form(doc, page, name)
            require(ref not in forms, "reused Form needs a separate occurrence check")
            forms.add(ref)
            with pdf.open(plate) as approved:
                require(
                    len(approved) == 1 and approved[0].rect == pdf.Rect(box),
                    f"{label}: unexpected plate size",
                )
                require(
                    doc.xref_stream(ref) == approved[0].read_contents(),
                    f"{label}: wrong or recoded stream",
                )
            print(
                f"{label}  p.{page}  /{name}   approved PDF hash, native size and content stream match"
            )
        if before:
            with pdf.open(before) as old:
                require(
                    len(old) == len(doc) and old.get_toc() == doc.get_toc(),
                    "pages or bookmarks changed",
                )
                other = set()
                for page, name in placements:
                    a = form(old, page, name)
                    b = form(doc, page, name)
                    require(a[3] == b[3], f"p.{page} /{name} native canvas changed")
                    other.add(a[0])
                for book, refs in ((doc, forms), (old, other)):
                    for p in book:
                        for ref, name, parent, _ in p.get_xobjects():
                            if ref in refs:
                                require(
                                    not parent and (p.number + 1, name) in placements,
                                    "shared or repeated form requires dedicated validation",
                                )
                    # Blank only the declared forms in memory. Never write either document.
                    for ref in refs:
                        book.update_stream(ref, b"q Q\n")
                zoom = pdf.Matrix(2, 2)
                for i, (a, b) in enumerate(zip(old, doc, strict=True), 1):
                    require(
                        a.rect == b.rect and a.read_contents() == b.read_contents(),
                        f"p.{i} page instructions differ",
                    )
                    require(
                        a.get_pixmap(matrix=zoom).samples == b.get_pixmap(matrix=zoom).samples,
                        f"p.{i} difference outside replaced forms",
                    )
                print(
                    f"{len(doc)} page streams and 144 dpi renders agree with the specified forms blanked."
                )
        print(
            f"Checked {len(rows)} listed placements. Review captions, figure resources and final appearance separately."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paper", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--before", type=Path)
    a = parser.parse_args()
    verify(a.paper, a.manifest, a.before)
