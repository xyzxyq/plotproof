"""Build the Chinese visual reference from the actual editable examples, with live PDF text."""

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

import dense
import presets
import pymupdf as pdf
import tradeoff
from geometry import Drawing, require
from plates.audit import check
from plates.catalog import GROUPS
from vector_io import check_gap, render, validate
from verify_composite import verify

ROOT = Path(__file__).resolve().parents[1]
INK = (0.078, 0.122, 0.169)
MUTED = (0.235, 0.322, 0.396)
TEAL = (0, 0.42, 0.37)
VIOLET = (0.42, 0.28, 0.46)
HEADS = [
    (
        "dense",
        "分布、预算与多条件对照",
        "同一幅图中，读者能否看到分布形状、关键阈值和两种口径下的具体差异？",
    ),
    ("tradeoff", "多指标比较与帕累托前沿", "预算限制了哪些选择？平均优势是否在每个任务上都成立？"),
]
NOTES = [
    [
        (
            "01",
            "先看关键位置",
            "第 14 步达到中位数，75.7% 的样本少于 48 步。柱高放大 1.8 倍，标签保留原始占比。",
        ),
        (
            "02",
            "再看同条件对照",
            "四组各含五种方法。严格与宽松口径共用零基线，柱底和柱顶分开读数，误差棒只属于严格口径。",
        ),
        (
            "03",
            "最后核对差值",
            "括号指向同组前两根柱。用原始命中计数计算成功率和差值，再舍入到一位小数。",
        ),
    ],
    [
        (
            "01",
            "固定预算和候选集",
            "右图保留全部 15 个配置，空心环标出 7 个非支配点。虚线只连接已测点，不能据此推断中间配置可用。",
        ),
        (
            "02",
            "把反例放在优势旁边",
            "方法 A 相对 B 的平均差为 +8.9 个百分点。在 Shift 上差值是 −3.8 个百分点，保留方向和负号。",
        ),
        (
            "03",
            "回到原始读数",
            "表中列出每种方法在 40 ms 以内平均分最高的配置。颜色、形状、规模和每个任务的分数与上图对应。",
        ),
    ],
]


def caption(page, fonts, x, y, txt, size=9, color=INK, bold=False, end=False, limit=548):
    obj = fonts[bold]
    width = obj.text_length(txt, fontsize=size)
    require(
        width <= limit + 0.05
        and x + (0 if end else width) <= 602
        and all(obj.has_glyph(ord(c)) for c in txt),
        f"Caption needs review: {txt}",
    )
    ink = "#" + "".join(f"{round(v * 255):02X}" for v in color)
    ET.SubElement(
        page,
        "text",
        x=str(x),
        y=str(y),
        fill=ink,
        **{
            "font-family": "Noto Sans CJK SC",
            "font-size": str(size),
            "font-weight": "700" if bold else "400",
            "text-anchor": "end" if end else "start",
        },
    ).text = txt


def picture(page, box, key, work):
    master = work / (key + ".svg")
    target = work / (key + ".pdf")
    if key in ("dense", "tradeoff"):
        module = dense if key == "dense" else tradeoff
        source = ROOT / "assets" / (key + ".json")
        master.write_bytes(module.draw(presets.load(source)))
        verify(key, source, master)
        gap = module.GAP
    else:
        spec = presets.sample(key)
        source = work / (key + ".json")
        source.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        master.write_bytes(presets.draw(presets.load(source)))
        check(spec, master)
        gap = (171, 177)
    svg = Drawing(master)
    render(master, target, svg.size)
    with pdf.open(target) as plate:
        validate(svg, plate)
        check_gap(plate[0], gap)
        page.show_pdf_page(pdf.Rect(*box), plate, 0)


def book(target, font_dir):
    fonts = [
        pdf.Font(fontfile=str(font_dir / ("NotoSansCJK-" + weight + ".ttc")))
        for weight in ("Regular", "Bold")
    ]
    with TemporaryDirectory() as tmp, pdf.open() as doc:
        work = Path(tmp)
        toc = []
        links = []
        for q in range(len(GROUPS) + 2):
            page = doc.new_page(width=612, height=810)
            layer = ET.Element(
                "svg",
                xmlns="http://www.w3.org/2000/svg",
                width="612pt",
                height="810pt",
                viewBox="0 0 612 810",
            )
            ET.SubElement(
                layer,
                "rect",
                x="20",
                y="42" if q < 2 else "20",
                width="3",
                height="19" if q < 2 else "16",
                fill="#006D61",
            )

            def tx(x, y, s, *a, pg=layer, **kw):
                caption(pg, fonts, x, y, s, *a, **kw)

            tx(580, 28, f"{q + 1:02}   /   14", 9, MUTED, True, True)
            if q < 2:
                key, title, desc = HEADS[q]
                toc.append([1, "成稿示范  ·  " + title, q + 1])
                tx(32, 28, f"成稿示范    0{q + 1}      /      论文实验结果图", 9.2, TEAL, True)
                tx(32, 60, title, 21, INK, True)
                tx(32, 81, desc, 10, MUTED)
                h = 548 * (219 / 368 if q == 0 else 293 / 432)
                picture(page, (32, 104, 580, 104 + h), key, work)
                y = 104 + h + 32
                for i, (no, head, body) in enumerate(NOTES[q]):
                    u = y + 51 * i
                    tx(32, u, no, 9.8, TEAL, True)
                    tx(55, u, head, 10.8, INK, True)
                    tx(55, u + 17, body, 9.35, MUTED, limit=525)
                bottom = y + 151
                tx(32, bottom, "组件索引", 10.5, TEAL, True)
                tx(102, bottom, "点击类别跳转到对应页面", 8.35, MUTED)
                for j, (heading, _, _) in enumerate(GROUPS):
                    x = 32 + (j % 4) * 140
                    z = bottom + 22 + 19 * (j // 4)
                    tx(x, z, f"{j + 3:02}", 8.65, TEAL, True)
                    tx(x + 19, z, heading, 9.1, INK)
                    links.append((q, (x, z - 12, x + 125, z + 3), j + 2))
                other = 1 - q
                tx(32, 786, "另一种成稿示范    /    " + HEADS[other][1], 8.9, VIOLET, True)
                links.append((q, (32, 771, 340, 795), other))
                tx(580, 786, "全部示例均使用模拟数据", 8.9, MUTED, end=True)
            else:
                title, en, entries = GROUPS[q - 2]
                toc.append([1, f"{title}  ·  {en}", q + 1])
                tx(32, 35, title, 17.2, INK, True)
                tx(223, 34, en, 10.3, TEAL, True)
                for i, (key, name, _, advice) in enumerate(entries):
                    x = 33 + 286 * (i % 2)
                    y = 66 + 242 * (i // 2)
                    idx = (q - 2) * 6 + i + 1
                    tx(x, y, f"{idx:02}", 9.7, TEAL, True)
                    tx(x + 20, y, name, 10.3, INK, True, limit=135)
                    tx(x + 255, y, key, 8.25, VIOLET, True, True, limit=96)
                    tx(x, y + 15, advice, 8.4, MUTED, limit=258)
                    picture(page, (x, y + 23, x + 256, y + 217), key, work)
                tx(32, 793, "返回成稿示范与索引", 8.5, TEAL, True)
                links.append((q, (32, 779, 180, 802), 0))
                tx(
                    580,
                    793,
                    "组件仅供选型    /    正式绘图请结合研究问题组织证据",
                    8.35,
                    MUTED,
                    end=True,
                )
            ET.ElementTree(layer).write(
                work / "caption.svg", encoding="utf-8", xml_declaration=True
            )
            render(work / "caption.svg", work / "caption.pdf", (612, 810))
            with pdf.open(work / "caption.pdf") as headers:
                validate(Drawing(work / "caption.svg"), headers)
                page.show_pdf_page(page.rect, headers, 0)
        doc.set_toc(toc)
        for q, rect, dest in links:
            doc[q].insert_link(
                {
                    "kind": pdf.LINK_GOTO,
                    "from": pdf.Rect(*rect),
                    "page": dest,
                    "to": pdf.Point(0, 0),
                }
            )
        doc.set_metadata(
            {"title": "论文实验结果图 · 两套成稿与 72 种组件", "subject": "所有样例均为模拟数据"}
        )
        payload = doc.tobytes(garbage=4, deflate=True)
        with pdf.open(stream=payload, filetype="pdf") as saved:
            require(len(saved) == len(toc) == 14 and len(saved.get_toc()) == 14, "bookmarks")
            require(sum(len(pg.get_links()) for pg in saved) == 38, "links")
            for i, pg in enumerate(saved):
                title = HEADS[i][1] if i < 2 else GROUPS[i - 2][0]
                require(
                    title in pg.get_text()
                    and min(
                        pg.get_pixmap(
                            clip=pdf.Rect(32, 42 if i < 2 else 18, 150, 68 if i < 2 else 38)
                        ).samples
                    )
                    < 100,
                    "missing Chinese heading",
                )
                require(not pg.get_image_info(), "unexpected raster")
                require(
                    len(pg.get_fonts()) > 2 and "Synthetic" in pg.get_text(), "missing figure text"
                )
                require(
                    all(saved.extract_font(f[0])[3] for f in pg.get_fonts()), "fonts not embedded"
                )
                require(
                    all(
                        g[1] and g[0] not in (0, 65533)
                        for run in pg.get_texttrace()
                        for g in run["chars"]
                    ),
                    "missing glyph",
                )
            with target.open("xb") as dst:
                dst.write(payload)
            print("14 pages, 38 links, 74 diagrams, all vector and embedded fonts.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--font-dir", type=Path, default=Path("/usr/share/fonts/opentype/noto"))
    a = ap.parse_args()
    book(a.output, a.font_dir)
