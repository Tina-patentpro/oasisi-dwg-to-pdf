# -*- coding: utf-8 -*-
"""能力3：把已套在小图框里的图纸整体等比放大到大图框（A3->A2/A1...）。

原理：A 系列长宽比恒为 √2，整体放大 s=目标宽/源宽 后正好填满目标图框；
图框、内容、标题栏同步放大，比例标注按 1:N -> 1:(N/s) 换算到标准档。

用法: python enlarge_frame.py <src.dxf> <out.dxf> --to A2 [--from A3] [--ratio-den N]
  --to   目标幅面 A2/A1/A0
  --from 源幅面；省略则自动检测图框外框尺寸
  --ratio-den 强制指定放大后的比例分母（覆盖自动换算）
"""
import argparse
import json
import os
import re

import ezdxf

from cad_common import SHEETS, pick_ratio, u8stdout

u8stdout()


def detect_sheet(doc):
    """按最长的图框外框线推断源幅面（A3/A2/A1/A0）。"""
    msp = list(doc.modelspace())
    lens = []
    for e in msp:
        if e.dxftype() != "LINE":
            continue
        p, q = e.dxf.start, e.dxf.end
        if abs(p.y - q.y) < 0.5:
            lens.append(("H", abs(p.x - q.x)))
        elif abs(p.x - q.x) < 0.5:
            lens.append(("V", abs(p.y - q.y)))
    if not lens:
        return None
    best = None
    for name, (w, h) in SHEETS.items():
        if name == "A4":
            continue
        score = 0.0
        for axis, target in (("H", w), ("V", h)):
            cand = [v for a, v in lens if a == axis and abs(v - target) <= 3.0]
            if cand:
                score += max(cand) / target
        if best is None or score > best[0]:
            best = (score, name)
    return best[1] if best and best[0] > 0 else None


def find_ratio_text(doc, sw, sh):
    """在标题栏比例格区域找 TEXT '1:N'，返回 (entity, N)。"""
    # 比例格：A3 基准 x 354..368, y 13..19；按幅面宽度右移
    dx = sw - 420.0
    for e in doc.modelspace():
        if e.dxftype() != "TEXT":
            continue
        s = e.dxf.text.strip()
        m = re.match(r"^1\s*:\s*([0-9.]+)$", s)
        if not m:
            continue
        p = e.dxf.insert
        if (354 + dx - 6) <= p.x <= (368 + dx + 6) and 10 <= p.y <= 22:
            return e, float(m.group(1))
    return None, None


def enlarge(src, out, to_sheet, from_sheet=None, force_den=None):
    tw, th = SHEETS.get(to_sheet.upper())
    doc = ezdxf.readfile(src)
    src_det = from_sheet or detect_sheet(doc)
    if not src_det:
        return {"file": os.path.basename(src), "status": "no_source_sheet",
                "hint": "用 --from 指定源幅面"}
    sw, sh = SHEETS.get(src_det.upper())
    s = tw / sw

    # 比例换算：必须在缩放前用源幅面坐标定位比例格 TEXT
    rt, old_den = find_ratio_text(doc, sw, sh)
    ratio_info = None
    if force_den is not None:
        new_den = force_den
        ratio_info = {"old": old_den, "new": new_den, "source": "forced"}
    elif old_den:
        target = old_den / s  # 放大后等效比例分母变小
        from cad_common import STEPS
        # 选 >= target 的最小标准分母（保守，不会夸大片面的可读性）
        cands = [d for d, v in STEPS if d >= target - 1e-9]
        new_den = cands[0] if cands else 50
        ratio_info = {"old": old_den, "new": new_den, "source": "auto"}

    from ezdxf.math import Matrix44
    m = Matrix44.scale(s)
    for e in doc.modelspace():
        e.transform(m)

    if rt and ratio_info and "new" in ratio_info:
        rt.dxf.text = "1:%g" % ratio_info["new"]
        ratio_info["text_updated"] = True
    elif ratio_info:
        ratio_info["text_updated"] = False
        ratio_info["hint"] = "比例格非 TEXT，需人工改写"

    doc.header["$EXTMIN"] = (0.0, 0.0, 0.0)
    doc.header["$EXTMAX"] = (tw, th, 0.0)
    doc.header["$LIMMIN"] = (0.0, 0.0)
    doc.header["$LIMMAX"] = (tw, th)
    try:
        doc.set_modelspace_vport(height=th * 1.15, center=(tw / 2, th / 2))
    except Exception:
        pass
    doc.saveas(out)
    return {"file": os.path.basename(src), "status": "ok",
            "from": src_det, "to": to_sheet, "scale": round(s, 4),
            "size": [tw, th], "ratio": ratio_info, "ents": len(list(doc.modelspace()))}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--to", required=True)
    ap.add_argument("--from", dest="from_sheet", default=None)
    ap.add_argument("--ratio-den", type=float, default=None)
    a = ap.parse_args()
    print(json.dumps(enlarge(a.src, a.out, a.to, a.from_sheet, a.ratio_den), ensure_ascii=False))
