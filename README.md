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

# 从 A3 放大到 A2
bash scripts/convert.sh enlarge sample.dwg out/a2 --from A3 --to A2
```

如需强制比例分母，[总控脚本](scripts/convert.sh)接收 `--ratio`。放大时由它转换成 [Python 脚本](scripts/enlarge_frame.py)的 `--ratio-den`。`fit` 和 `enlarge` 另加 `--dwg` 才会尝试同时输出 DWG，需要 ODA 转换器。

## 出图后核对

- [ ] 原 DWG 与 PDF 一一对应，PDF 能正常打开。另选 DWG 输出时再查一次是否成功。
- [ ] 框内内容完整，标题栏比例与新图幅相符，没有线条压住文字。
- [ ] 放大看圆弧和线宽，再按预定纸张缩印查看图号与标注，特别留意小比例图。
- [ ] 如要复制交付，核对交付副本与转换结果的 SHA-256。

准备专利图件时，还需逐项对照交底文字与图中部件。可继续查看[专利附图工程预览](https://github.com/Tina-patentpro/oasis-patent-drawing-dify)。

---

[绿洲慧写主页](https://github.com/Tina-patentpro) · [发明人练习](https://github.com/Tina-patentpro/oasis-patent-skills/blob/main/docs/inventor-handoff.md) · [反馈问题](https://github.com/Tina-patentpro/oasisi-dwg-to-pdf/issues)

公开反馈请只用虚构材料。不要上传未公开发明、客户文件、凭据或含个人信息的日志。
