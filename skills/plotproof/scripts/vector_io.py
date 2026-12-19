"""Export trusted local SVG or verify an existing matching PDF. Linux + PyMuPDF.
This checks transport, not data accuracy or statistical meaning.
"""

import argparse
import ctypes as ct
import math
import os
import re
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

import pymupdf as pdf
from geometry import Drawing, close, digest, require


def render(svg, target, size):
    """Use librsvg directly, retaining live text and vector strokes."""
    cairo = ct.CDLL("libcairo.so.2")
    rsvg = ct.CDLL("librsvg-2.so.2")
    ptr, flt, string = ct.c_void_p, ct.c_double, ct.c_char_p

    def fn(lib, name, result, *args):
        f = getattr(lib, name)
        f.argtypes, f.restype = args, result
        return f

    handle = fn(rsvg, "rsvg_handle_new_from_file", ptr, string, ptr)(os.fsencode(svg), None)
    require(handle, "failed to load SVG")
    surface = fn(cairo, "cairo_pdf_surface_create", ptr, string, flt, flt)(
        os.fsencode(target), *size
    )
    ctx = fn(cairo, "cairo_create", ptr, ptr)(surface)
    viewport = (flt * 4)(0, 0, *size)
    ok = fn(rsvg, "rsvg_handle_render_document", ct.c_int, ptr, ptr, ptr, ptr)(
        handle, ctx, viewport, None
    )
    fn(cairo, "cairo_destroy", None, ptr)(ctx)
    fn(cairo, "cairo_surface_finish", None, ptr)(surface)
    status = fn(cairo, "cairo_surface_status", ct.c_int, ptr)(surface)
    fn(cairo, "cairo_surface_destroy", None, ptr)(surface)
    fn(rsvg, "g_object_unref", None, ptr)(handle)
    require(ok and not status, f"failed to export PDF, Cairo status {status}")


def compact(s):
    return "".join(unicodedata.normalize("NFC", s).split())


def validate(svg, doc):
    require(len(doc) == 1, "expect exactly one page")
    p = doc[0]
    for dim, want in zip((p.rect.width, p.rect.height), svg.size, strict=True):
        close(dim, want, 0.005, "page size in pt")
    require(not p.get_image_info(), "bitmap in vector PDF")
    require(p.get_drawings(), "no vector drawings")
    fonts = p.get_fonts()
    require(fonts and all(doc.extract_font(f[0])[3] for f in fonts), "missing or unembedded fonts")
    actual = {compact(f[3].split("+")[-1]).lower() for f in fonts}
    labels = svg.root.findall(".//{*}text")
    require(labels, "no live SVG labels")
    for family in {e.get("font-family", "") for e in labels}:
        require(
            family and any(name.startswith(compact(family).lower()) for name in actual),
            f"font family not found in PDF: {family!r}; found {sorted(actual)}",
        )
    expected = compact("".join("".join(e.itertext()) for e in labels))
    glyphs = [g for span in p.get_texttrace() for g in span["chars"]]
    require(all(g[1] and g[0] not in (0, 0xFFFD) for g in glyphs), "missing PDF glyph")
    got = compact("".join(chr(g[0]) for g in glyphs))
    require(
        got and got == expected,
        "PDF text differs from SVG in draw order. Check ligatures, shaping, clipping or stale files",
    )
    # MuPDF expands text ink boxes by ~1 point. Warn on marginal bounds.
    edge = [r for kind, r in p.get_bboxlog() if kind == "fill-text" and not p.rect.contains(r)]
    if edge:
        require(
            all((p.rect + (-1, -1, 1, 1)).contains(r) for r in edge),
            f"possible clipped text: {edge[:2]}",
        )
        print(f"REVIEW: {len(edge)} text run(s) near canvas edge: {edge[:2]}")
    return len(glyphs), min(span["size"] for span in p.get_texttrace())


def check_gap(page, band):
    if band is None:
        return
    top, bottom = band
    require(0 <= top < bottom <= page.rect.height, "legend gap outside page")
    for mark in page.get_drawings():
        box = mark["rect"]
        if box.y0 >= top and box.y1 <= bottom and box.width > 0.4 * page.rect.width:
            raise ValueError(f"unexpected horizontal divider or mark in legend gap: {box}")


def check_outline(page, outline):
    # Check the codepoints and origins exported by the native PDF outline writer.
    # Hinted text and paths need not rasterize identically at screen resolution.
    copies = ET.parse(outline).findall(".//{*}use")
    glyphs = [g for span in page.get_texttrace() for g in span["chars"]]
    require(len(glyphs) == len(copies), "outline format or glyph count differs")
    for (code, _, origin, _), copy in zip(glyphs, copies, strict=True):
        require(copy.get("data-text") == chr(code), "outline codepoint mismatch")
        matrix = copy.get("transform", "").removeprefix("matrix(").removesuffix(")").split(",")
        require(len(matrix) == 6, "unrecognized outline placement")
        for coordinate, want in zip(matrix[-2:], origin, strict=True):
            close(float(coordinate), want, 0.0002, "glyph origin")


def proof(doc, out, width):
    p = doc[0]
    w, h = p.rect.width, p.rect.height
    ratio = width / w
    require(
        math.isfinite(width) and width > 0 and width <= 540 and h * ratio <= 680,
        "width or height exceeds proof area; use a suitable larger proof page",
    )
    for name, colorspace in [("preview", pdf.csRGB), ("gray", pdf.csGRAY)]:
        scale = min(2400 / w, 3600 / h)
        p.get_pixmap(matrix=pdf.Matrix(scale, scale), colorspace=colorspace).save(
            out / (name + ".png")
        )
    outlined = p.get_svg_image(text_as_path=True)
    require("<image" not in outlined and "<text" not in outlined, "outline contains text or raster")
    outlined = re.sub(
        r'width="[^"]+" height="[^"]+"', f'width="{w:g}pt" height="{h:g}pt"', outlined, count=1
    )
    (out / "outlined.svg").write_text(outlined, encoding="utf-8")
    check_outline(p, out / "outlined.svg")
    with pdf.open() as book:
        page = book.new_page(width=612, height=792)
        x = (612 - width) / 2
        page.insert_text(
            (36, 38),
            f"Print at 100%   /   {width:g} pt   /   {width * 25.4 / 72:.2f} mm",
            fontsize=10,
        )
        page.show_pdf_page(pdf.Rect(x, 60, x + width, 60 + h * ratio), doc, 0)
        page.draw_line((36, 760), (108, 760))
        for x in (36, 108):
            page.draw_line((x, 757), (x, 763))
        page.insert_text((116, 763), "1 inch", fontsize=9)
        book.save(out / "print.pdf", garbage=4, deflate=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--export", type=Path, metavar="NEW_DIR")
    mode.add_argument("--check", type=Path, metavar="EXISTING_PDF")
    parser.add_argument("--width-pt", type=float, help="actual placed width in PDF points")
    parser.add_argument(
        "--font-dir", type=Path, action="append", default=[], help="extra local font directory"
    )
    parser.add_argument(
        "--legend-gap",
        nargs=2,
        type=float,
        metavar=("TOP", "BOTTOM"),
        help="known blank Y range in master pt above a shared legend",
    )
    args = parser.parse_args()
    svg = Drawing(args.svg)
    require(not args.export or args.width_pt is not None, "supply --width-pt from the manuscript")
    with TemporaryDirectory() as tmp:
        if args.font_dir:
            require(all(d.is_dir() for d in args.font_dir), "missing font folder")
            dirs = "".join(f"<dir>{escape(str(d.resolve()))}</dir>" for d in args.font_dir)
            cfg = Path(tmp) / "fonts.conf"
            cfg.write_text(
                f"<fontconfig>{dirs}<include>/etc/fonts/fonts.conf</include><cachedir>{escape(tmp)}</cachedir></fontconfig>"
            )
            os.environ["FONTCONFIG_FILE"] = str(cfg)
        stage = Path(tmp) / "figure.pdf"
        render(args.svg, stage, svg.size)
        with pdf.open(stage) as doc:
            count, small = validate(svg, doc)
            check_gap(doc[0], args.legend_gap)
            if args.check:
                with pdf.open(args.check) as saved:
                    validate(svg, saved)
                    # The same renderer and fonts must reproduce the approved plate.
                    require(
                        saved[0].read_contents() == doc[0].read_contents(),
                        "drawing streams differ; review renderer, fonts or stale PDF",
                    )
                    for zoom in (2, 4):
                        m = pdf.Matrix(zoom, zoom)
                        require(
                            saved[0].get_pixmap(matrix=m).samples
                            == doc[0].get_pixmap(matrix=m).samples,
                            "PDF raster differs from fresh render",
                        )
                target = args.check
            else:
                args.export.mkdir(parents=True, exist_ok=False)
                target = args.export / "figure.pdf"
                proof(doc, args.export, args.width_pt)
                target.write_bytes(stage.read_bytes())
            if args.width_pt is not None:
                print(
                    f"Smallest placed text: {small * args.width_pt / svg.size[0]:.2f} pt. Inspect at 100%."
                )
            print(
                f"{args.svg.name}: PDF vector checks only, {count} glyphs; SHA256 {digest(target)}"
            )


if __name__ == "__main__":
    main()
