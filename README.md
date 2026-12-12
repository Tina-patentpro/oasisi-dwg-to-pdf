# DWG 工程图转矢量 PDF

先看图框和内容的位置，再选转换方式。可以处理单张图，也可以处理目录。建议先用一张副本转换并核对线宽、比例和标注。

**[查看 Skill 说明](SKILL.md)** · [工具链与常见问题](references/toolchain_and_pitfalls.md) · [转换入口](scripts/convert.sh)

## 选择出图方式

| 你的图纸 | 操作 |
| --- | --- |
| 内容已排好，只想转 PDF | `direct` 保持原布局，页面按内容范围适配 |
| 零件散在图框外 | `fit` 按比例缩放并放入可绘图区，默认 A3 |
| 内容已在 A3 内，想用更大纸张 | `enlarge` 放大图框与内容，指定 A2、A1 或 A0 |

## 用一张副本试出图

脚本按 Windows 上的 Bash 环境和 LibreDWG 路径编写。先核对 [DWG 转换器路径](scripts/dwg2dxf.sh)，准备 Python、`ezdxf`、`matplotlib` 和 `pymupdf`。外部转换器经 Shell 包装脚本调用。项目使用 LibreDWG 读取图纸，请勿替换为 Aspose.CAD。

以下命令在仓库根目录执行。将 `sample.dwg` 换成自己有权处理的图纸副本，选一条符合需要的命令，使用新的输出目录。

```bash
# 直接转换
bash scripts/convert.sh direct sample.dwg out/direct

# 缩放到 A3 图框
bash scripts/convert.sh fit sample.dwg out/fit --sheet A3

# 从 A3 放大到 A2，手动指定比例文字
bash scripts/convert.sh enlarge sample.dwg out/a2 --from A3 --to A2 --ratio 7
```

省略 `--ratio 7` 可自动换算比例。手动指定分母时，`enlarge` 只会按指定值更新可识别的标题栏比例文字。图形始终按幅面宽度比放大，请用已知尺寸核对标注。`fit` 则会按分母缩放图形。

**套框后请检查原比例文字。** `fit` 只重写指定区域内可识别的 `POLYLINE` 笔画。原比例格若是 `TEXT`，图形缩放后文字可能仍为旧值。请对照输出中的 `ratio` 与 `ratio_text`，用一处已知长度复核，必要时先订正标注。

如需强制比例分母，[总控脚本](scripts/convert.sh)接收 `--ratio`。放大时由它转换成 [Python 脚本](scripts/enlarge_frame.py)的 `--ratio-den`。`fit` 和 `enlarge` 另加 `--dwg` 才会尝试同时输出 DWG，需要 ODA 转换器。

参数错误会在转换前停止。如提示 `--ratio-den` 用错位置，请换成 `--ratio 7` 这样的写法。不要把转换完成提示当成尺寸合格的依据。

## 出图后核对

**图幅和 PDF 页尺寸要分开核对。** [渲染脚本](scripts/render_pdf.py)默认四边各留 4 mm。选 A2 时，图幅为 594 × 420 mm，PDF 页面为 602 × 428 mm。按原比例打印时要留意打印机的“适合页面”选项，这会改变尺寸。如果手里已有放大后的 DXF，可直接用下面的命令生成无外边距版本，再检查边线有无裁切。

```bash
python scripts/render_pdf.py enlarged.dxf out/a2-exact.pdf --sheet A2 --margin 0
```

- [ ] 原 DWG 与 PDF 一一对应，PDF 能正常打开。另选 DWG 输出时再查一次是否成功。
- [ ] 框内内容完整，标题栏比例与新图幅相符，没有线条压住文字。
- [ ] 放大看圆弧和线宽，再按预定纸张缩印查看图号与标注，特别留意小比例图。
- [ ] 如要复制交付，核对交付副本与转换结果的 SHA-256。

**复用范围**　仓库根目录尚未提供项目许可正文。请先向维护者确认脚本的复制和分发范围。LibreDWG、ODA 转换器等各有自己的使用条款。

准备专利图件时，还需逐项对照交底文字与图中部件。可继续查看[专利附图工程预览](https://github.com/Tina-patentpro/oasis-patent-drawing-dify)。

---

[绿洲慧写主页](https://github.com/Tina-patentpro) · [发明人练习](https://github.com/Tina-patentpro/oasis-patent-skills/blob/main/docs/inventor-handoff.md) · [反馈问题](https://github.com/Tina-patentpro/oasisi-dwg-to-pdf/issues)

公开反馈请只用虚构材料。不要上传未公开发明、客户文件、凭据或含个人信息的日志。
