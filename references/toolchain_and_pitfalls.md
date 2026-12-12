# 工具链与历史坑（来自 2026-11-02 / 11-17 实战）

## 转换器与依赖

- LibreDWG：`C:/temp/rorox_dwg/dwg2dxf.exe`（`-m` minimal 模式关键）
- ODA File Converter（示例路径，请按本机安装位置核对）　`%USERPROFILE%\.workbuddy\tools\ODAFileConverter\ODAFileConverter.exe`
- Python 依赖：ezdxf / matplotlib / pymupdf / numpy / lxml（pypi.org 直连可装，清华镜像被拦）

## 核心原则

1. **禁用 Aspose.CAD**。读 DWG 会退化成位图描线：圆弧变折线、线宽丢失、丢实体、带评估水印。
   历史记录原话「Aspose.CAD 不可用」。改走 LibreDWG 读原始实体（LINE/POLYLINE/ARC/CIRCLE/ELLIPSE/SOLID + 线宽）。
2. **Python 不启动子进程**。本机安全策略会拦截 Python 调外部 exe。所有 exe 调用集中在 `.sh` 包装。
3. **dwg2dxf 必须带 `-m`**。默认模式产出的 DXF 有无效句柄，ezdxf 读不了；`-m` 可读且保留实体类型。
4. **ezdxf 存盘把 $EXTMIN/$EXTMAX 写成 ±1e20**。ODA 拒转。需 patch 为有效值。
5. **LibreDWG 原始直出 DXF 没有 $EXTMIN**，ODA 也拒转；必须先 ezdxf 往返重写一遍。
6. **套框避开标题栏**：A3 内框 25,5–415,292，可绘图区 25,50–415,292（标题栏上方）。
7. **标准比例档**：1:1 / 1:1.5 / 1:2 / 1:2.5 / 1:3 / 1:4 / 1:5 / 1:6 / 1:10 / 1:15 / 1:20 / 1:25 / 1:30 / 1:40 / 1:50。
   缩放后线型比例 `$LTSCALE` 要乘以 s，否则虚线变密。
8. **小图框转大图框的杠杆**：换幅面才是提升可读性的有效手段，单纯调字号不够。
   A 系列等比 √2：A3→A2 ×1.414，A3→A1 ×2.0。比例从 1:N 变为约 1:(N/s)。

## 幅面参数（mm）

| 幅面 | 外框 | 内框可绘图区 |
| --- | --- | --- |
| A3 | 420×297 | 25,50–415,292 |
| A2 | 594×420 | 25,50–589,410 |
| A1 | 841×594 | 25,50–816,584 |
| A0 | 1189×841 | 25,50–1184,836 |

## 渲染要点（render_pdf.py）

- ARC/CIRCLE/ELLIPSE 用解析曲线离散（不是折线近似），放大不失真。
- 线宽按 DXF `lineweight/100` 转 mm，保留 0.13/0.35 分级。
- TEXT 按 halign 定位，用 TextPath 描边，避免字体缺失。
- 固定幅面时四周留 4mm 白边，防止打印裁掉图框外框线。

## 校验建议

- PDF：pymupdf 检查单页、尺寸、墨迹量、无水印、内容不压标题栏。
- DWG：LibreDWG 读回，比对实体类型/数量与源一致（允许 ≤2% 多段线合并误差）。
- 批量产物：sha256 源/目标全量比对。
