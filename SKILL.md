---
name: oasisi-dwg-to-pdf
description: 把 DWG 图纸转为矢量 PDF，保留原始实体（圆弧、线宽）且无评估水印。提供三种能力：1) DWG 直接转 PDF（忠实原图）；2) 把图框外的 1:1 图纸内容等比缩放进标准图框；3) 小图框转大图框（A3→A2/A1）。当用户要求 DWG 转 PDF、图纸套框、缩放到图框内、放大图幅、或处理 CATIA/工程图纸批量出图时使用。禁止用 Aspose.CAD（会退化成位图描线并带水印）。
agent_created: true
---

# Oasisi DWG → PDF

## 核心约束（必读）

**禁止使用 Aspose.CAD 读取 DWG。** 历史实战确认它会把图纸退化成位图描线：圆弧变折线、线宽丢失、部分实体丢失、并叠加评估水印。正确链路是：

```
DWG --LibreDWG(-m)--> DXF(原始实体) --ezdxf 处理--> DXF --matplotlib--> 矢量 PDF
```

所有外部 exe 调用必须走 `scripts/*.sh` 包装；**Python 脚本不得启动子进程**（本机安全策略会拦截）。遇到 DWG/PDF 转换问题，先读 `references/toolchain_and_pitfalls.md`（含 8 个已踩过的坑与幅面参数）。

## 依赖自检

执行前确认三项可用，缺失则停下告知用户：

```bash
ls /c/temp/rorox_dwg/dwg2dxf.exe                                    # LibreDWG
python -c "import ezdxf,matplotlib,pymupdf; print(ezdxf.__version__)"  # Python 库
```

## 三种能力

### 能力1：DWG 直接转 PDF

忠实渲染原图，不套框、不缩放，页面按内容 bbox 自适应。

```bash
bash scripts/convert.sh direct <输入.dwg|目录> <输出目录>
```

### 能力2：图框外内容缩放到图框内

适用于 1:1 零件图散落在图框外的场景。自动分离图框与内容，按标准比例档等比缩放居中放进可绘图区（避开标题栏），并尝试更新标题栏比例格。这是 59 张图纸批量转换验证过的流程。

```bash
bash scripts/convert.sh fit <输入.dwg|目录> <输出目录> [--sheet A3] [--ratio 3] [--dwg]
```

- `--sheet` 目标图框，默认 A3；可选 A2/A1/A0。
- `--ratio` 强制比例分母（如 `3` = 1:3）；省略则自动选最合适的标准比例。
- `--dwg` 同时导出套框后的 DWG（走 ODA）。
- **核对图形和比例文字。** `fit` 会缩放框外图形，但只在识别到指定位置的 `POLYLINE` 比例笔画时更新比例格。原来就写着 `TEXT` 文字的图纸可能保留旧标注。若返回 `ratio_text: null`，请按已知长度和实际比例人工复核、订正后再交付。

### 能力3：小图框转大图框

把已套在 A3 图框里的图纸整体等比放大到 A2/A1/A0，图框、内容、标题栏同步放大；比例标注按 1:N → 1:(N/s) 换算。源幅面自动检测，检测不准时用 `--from` 指定。

```bash
bash scripts/convert.sh enlarge sample.dwg out/a2 --from A3 --to A2 --ratio 7
```

- `--to` 必填，目标幅面 A2/A1/A0。
- `--ratio 7` 把可识别的标题栏比例文字改成 `1:7`。省略此项时按图幅自动换算。只有直接运行 `enlarge_frame.py` 才用 `--ratio-den`。
- 图形放大倍数由目标幅面宽度除以源幅面宽度决定。指定分母不会改变这个倍数。请用已知尺寸核对图形与标注，尤其是标题栏比例并非普通 TEXT 时。
- 需要同时导出 DWG 时加 `--dwg`。未知选项、缺值、无效幅面及非正或非有限分母会在转换前报错。

## 输出与校验

- 输入为目录时批量处理，每个 DWG 出一个同名 PDF；用 `--dwg` 时一并出 DWG。
- 批量完成后做三项校验：PDF 数量与源 DWG 数量一致、pymupdf 打开无异常、目标目录与工作副本 sha256 一致。
- 对 1:10 及更小比例，提示用户标注字高偏小（约 0.35mm），打印可读性差属出图规格问题，非转换错误。

## 脚本说明

- `convert.sh`：总控，三种模式编排。
- `dwg2dxf.sh` / `dxf2dwg.sh`：外部转换器 shell 包装。
- `dxf_prepare.py`：ODA 转换前修正 DXF 范围。
- `fit_frame.py`：能力2 核心（图框分离 + 标准比例缩放 + 比例格改写）。
- `enlarge_frame.py`：能力3 核心（幅面放大 + 比例换算）。
- `render_pdf.py`：矢量 PDF 渲染器（解析曲线 + 线宽分级 + TEXT 描边）。
- `cad_common.py`：共享幅面表、比例档、bbox、范围补丁。
