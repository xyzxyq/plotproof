# PlotProof

**从实验数表到可核验的论文矢量图。** PlotProof 是一个 Codex 技能，用代码直接绘制可编辑 SVG，按论文栏宽导出 PDF，并从成图反查数据点、区间与标注。

A Codex skill for drawing and checking scientific figures. Includes 72 SVG presets, two worked examples and a printable atlas. All examples use synthetic data.

[浏览 14 页图册](skills/plotproof/references/atlas.pdf) · [查找 72 种图型](skills/plotproof/references/presets.md) · [准确性核验](skills/plotproof/references/accuracy.md) · [运行与导出](skills/plotproof/references/tools.md)

![合成示例，步数分布与累计曲线、不同条件下的分组柱和差值](skills/plotproof/references/dense.png)

左图同时回答“多数样本需要多少步”和“到指定预算时完成了多少”。右图把两种条件下的读数、组间差值和误差放在同一视野，便于逐项核对。两幅图共用方法配色与纹理。

## 安装到 Codex

在 Codex 中发送下面这句话。

```text
请用 $skill-installer 从 https://github.com/xyzxyq/plotproof/tree/main/skills/plotproof 安装 PlotProof。
```

安装完成后，在下一轮对话中输入 `$plotproof`。把文件名、比较对象和栏宽换成自己的要求。

```text
用 $plotproof 根据 results.csv 和原绘图脚本重绘图 3。保留原图型和方法顺序，
逐柱标值，用未舍入的原值复算差值。按双栏宽度导出 SVG、PDF 和灰度校样。
列出无法验证的数值或误差定义，先给我审阅，暂时不要替换论文文件。
```

## 让读者看清权衡

![合成示例，雷达图、帕累托前沿与精确读数表](skills/plotproof/references/tradeoff.png)

雷达图适合看各任务的强弱，帕累托前沿用来比较性能与代价，读数表则保留精确值。选择能回答研究问题的组合，给例外和不确定性留出位置。详见[成稿设计](skills/plotproof/references/composition.md)。

## 试画一张帕累托前沿图

使用 Python 3.11。下面的命令只依赖标准库，在临时目录生成模拟数据、绘制 SVG 并独立核验主要图元。若在仓库根目录运行，把第一行改为 `K="$PWD/skills/plotproof"`。

```bash
K="$HOME/.codex/skills/plotproof"
W="$(mktemp -d)"
python3 "$K/scripts/presets.py" sample pareto "$W/spec.json"
python3 "$K/scripts/presets.py" draw "$W/spec.json" "$W/pareto.svg"
python3 "$K/scripts/presets.py" verify "$W/spec.json" "$W/pareto.svg"
echo "$W/pareto.svg"
```

PDF 导出在 Linux 上使用 Cairo、librsvg、Fontconfig、Liberation 字体和 PyMuPDF。安装这些系统库和字体后，可用 uv 运行下列命令。图例上方的留白坐标仅适用于这个示例。

```bash
uv run --no-project --python 3.11 --with pymupdf==2.3 python \
  "$K/scripts/vector_io.py" "$W/pareto.svg" --export "$W/art" \
  --width-pt 256 --legend-gap 171 177
```

## 核验范围

- **来源**　核对版本、记录键、单位、分母和误差定义。从原始精度计算派生值，最后才舍入。只有截图时，标明估读精度和无法确认的量。
- **图形**　独立读取 SVG，按刻度反算坐标、柱高或区间。随附检查器覆盖预设的主要编码。改编到真实项目时，要按原始证据和新版布局调整检查，保留反例与缺失值。
- **交付**　查看实际栏宽下的彩色和灰度校样，检查文字、遮挡与图注。通过脚本检查仍需人工确认实验定义和视觉表达。获得授权后再替换论文文件。

在仓库根目录运行以下回归测试。测试会故意修改图元，验证核验器能发现相应偏差。

```bash
python3 skills/plotproof/scripts/test_checks.py
python3 skills/plotproof/scripts/test_presets.py
```
