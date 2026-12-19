# 可运行工具与入稿检查

K 指当前技能目录，W 指独立的新工作目录。若安装在其他路径，按实际位置调整 K。使用 Python 3.11，数值核查只依赖标准库。矢量导出使用本机 Linux 的 libcairo.so.2、librsvg-2.so.2、Fontconfig、Liberation 字体及 PyMuPDF。已验证 PyMuPDF 2.3。可复用项目环境或用 uv run --no-project --python 3.11 --with pymupdf==2.3 python 代替需要 PyMuPDF 的 python3 命令。无需修改全局 Python 环境。

## 先运行高密度成稿示例

[双分面程序](../scripts/dense.py)读取[步数和逐次命中计数](../assets/dense.json)。[权衡图程序](../scripts/tradeoff.py)读取[任务、规模和延迟表](../assets/tradeoff.json)。两者均为固定版式的合成案例，用于说明如何把互补证据组织在同一画布内。改编时重新确认版面和统计定义。正式图的证据来源和核验脚本应随项目保存。

~~~bash
K="$HOME/.codex/skills/plotproof"
W="$(mktemp -d)"
for name in dense tradeoff
do
    python3 "$K/scripts/$name.py" "$K/assets/$name.json" "$W/$name.svg"
    python3 "$K/scripts/verify_composite.py" "$name" "$K/assets/$name.json" "$W/$name.svg"
done
python3 "$K/scripts/vector_io.py" "$W/dense.svg" --export "$W/first" --width-pt 368 --legend-gap 190 196
python3 "$K/scripts/vector_io.py" "$W/tradeoff.svg" --export "$W/second" --width-pt 432 --legend-gap 179 184
python3 "$K/scripts/test_presets.py"
~~~

[独立反查脚本](../scripts/verify_composite.py)固定模拟输入摘要，用不同算法复算两个分面的主要结论，读回数据图元并对照文字。显式处理这两张图的竖排标签，不允许任意变换绕过检查。使用自己的输入时要另建项目版本，重新定义证据和图注，按实际版面校准，避免仅修改摘要让脚本通过。

若只需基本组件，按[组件目录](presets.md)选择图型。可选的[图册构建程序](../scripts/specimens.py)以这两张成稿及各组件的真实 SVG 生成[审阅图册](atlas.pdf)。运行 python3 "$K/scripts/specimens.py" "$W/atlas.pdf" 需要 PyMuPDF、系统已安装的 Noto Sans CJK SC 常规和粗体字体。用第二个阅读器或 pdftoppm 回渲检查字形、表格、书签和跳转。对中文、数学字符和特殊字体，即使文本可提取也不能省略视觉检查。

## 最小实例

~~~bash
K="$HOME/.codex/skills/plotproof"
W="$(mktemp -d)"
python3 "$K/assets/draw_example.py" "$K/assets/example.csv" "$W/example.svg"
python3 "$K/scripts/verify_example.py" "$K/assets/example.csv" "$W/example.svg"
python3 "$K/scripts/vector_io.py" "$W/example.svg" --export "$W/art" --width-pt 336 --legend-gap 170 179
python3 "$K/scripts/vector_io.py" "$W/example.svg" --check "$W/art/figure.pdf"
python3 "$K/scripts/test_checks.py"
~~~

图中明确标有 Synthetic example。只用于样式和测试。真实数据、置信水平、取整和比较方式由独立证据确定。

## 用在实际论文

1. 把适用的图元和核查部分改写到项目绘图目录。绘图程序从核准的输入中按记录键读取。保存输入、绘图脚本、独立核验和交付物的身份，单独记录当前稿和历史稿的映射。不要让验收程序导入绘图程序计算期望坐标。
2. [geometry.py](../scripts/geometry.py)提供标准库工具。从实际刻度点构造 Axis，可用于横轴、纵轴、对数和反向。Drawing.coverage 比对完整预期键集。Drawing.rect 返回 x0、y0、x1、y1。Drawing.curve 逐点检查一条绝对 M/L 路径。Drawing.text 检查文本并返回定位点。用 Drawing.all_text_checked() 查遗漏的标签。属性匹配必须显式传入预期颜色、线型等。组合示例见 [verify_example.py](../scripts/verify_example.py)。
3. 按图型另核验基线、误差端点、带状边界、标注内容和位置。被测图元须为明确样式、pt 与同值 viewBox、无复杂变换。工具无法识别所有遮挡、额外无 ID 图元、视觉误导或错误实验定义。遇到 transform、CSS、曲线命令、嵌套坐标或特殊文字，按原格式扩展或独立解析，不能直接跳过。示例固定输入哈希仅保护该模拟样本。真实项目要从已核对的证据固定自己的期望值。
4. [vector_io.py](../scripts/vector_io.py)只处理可信、本地生成、自包含、保留文字的原生 SVG。不要直接执行外来绘图脚本或向渲染器传入未经检查的外部文件。用 --legend-gap 指定共享图例上方的空白区间（SVG 画布从上往下的两个 y 值），检查跨越图宽 40% 以上的横线。其他分隔线仍需看图检查。可重复传 --font-dir 指定已有字体目录。--export 需要不存在的新目录和实际 --width-pt。输出 figure.pdf、outlined.svg、preview.png、gray.png、print.pdf，另保留输入的可编辑 SVG。print.pdf 是 US Letter 实际尺寸校样，打印选择 100%，标尺应为 1 英寸。宽度参数以 PDF 点为单位。
5. --check 通过相同渲染器重新导出，逐一对照 PDF 绘图流和两种缩放下的像素。仅适用于同一渲染环境。工具核对画布、矢量性、嵌字、字体族、字形缺失和按绘制顺序去空白后的文本。边缘警告须放大复核。导出时还会对照转曲 SVG 的字符及原点。另检回渲，留意文字提示与路径抗锯齿差异。其他渲染器、复杂排字、公式或超大画布应采用等价的专用检查。无法复核的部分要说明。
6. 审阅时准备同宽新旧对照和全文图集。按实际版芯宽度看每张成图。多次编辑时指出当前有效目录，避免历史稿误入论文。

## 已授权入稿时

- 查当前 tex 和 PDF，核对图号、图注、文件名、尺寸和图框。保护尚未提交的修改。优先保留现有引用和版面，只替换授权目标。发布、推送或重训须有各自授权。用项目已有的编译命令，检查退出码、引用、缺字、版面警告及编译稳定性。
- 入稿前留存核准的单图路径、SHA256 和预期位置。编译后逐项核对。直接使用 pdfLaTeX Form 的论文可用 [verify_paper.py](../scripts/verify_paper.py)。CSV 按下面的表头排列，每一行保存图号、从 1 起算的 PDF 页码、顶层 Form 名（不含斜线）、相对于 CSV 的单页 PDF 路径和已确认的 64 位十六进制摘要。

~~~text
label,page,object,pdf,sha256
~~~

~~~bash
python3 "$K/scripts/verify_paper.py" paper.pdf placements.csv --before previous.pdf
~~~

- 从已核准图和旧版布局确定期望，不凭文件名猜测。可用 PyMuPDF 的 page.get_xobjects() 检查直接对象，page.read_contents() 核对变换及实际调用。若本次排版改变，另核对新页码，省略 --before。没有旧版时也可以只检查当前文件。
- 工具只核对清单列出的图。比对目标哈希、指定页中的直接 Form、原始画布和解压内容流。--before 额外对照页数、目录、页面指令，并在内存中将目标 Form 置空，比对 144 dpi 页面。工具不覆盖嵌套或复用对象、资源字典、所有书签与批注、视觉遮挡、重编码或图注语义。另核对清单完整性、插图缩放、实际可见内容与图注。其他编译器可按放置矩阵渲染叠对。严格流比较失败时调查原因，不能径直宣布通过。
- 记录每次更换的输入和输出摘要。若已冻结清单引用旧目标，保留历史值并追加新路径或版本映射。
