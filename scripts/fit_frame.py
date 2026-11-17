# -*- coding: utf-8 -*-
"""能力2：把图框外的 1:1 图纸内容等比缩放、平移进标准图框，并改写标题栏比例格。

用法: python fit_frame.py <src.dxf> <out.dxf> [--sheet A3] [--ratio 分母]
  --ratio 省略时自动选标准比例；给出数字则强制按该比例缩放。
图框判定：位于图框包围盒内的实体=图框/标题栏（原样），其余=内容（缩放）。
"""
import argparse
import json
import os

import ezdxf
from ezdxf import bbox
from ezdxf.math import Matrix44

from cad_common import (SHEETS, drawable_area, entity_bbox, pick_ratio,
                        union_bbox, u8stdout)

u8stdout()


def split_frame(doc, width, height):
    """按实体 bbox 是否落在图框范围内，分离图框与内容。"""
    msp = list(doc.modelspace())
    cache = bbox.Cache()
    frame, content = [], []
    for e in msp:
        b = bbox.extents([e], cache=cache)
        if b.has_data:
            if (b.extmin.x >= -1 and b.extmax.x <= width + 1 and
                    b.extmin.y >= -1 and b.extmax.y <= height + 1):
                frame.append(e)
            else:
                content.append(e)
        else:
            frame.append(e)
    return frame, content


def est_text_width(s, h):
    return sum(0.30 * h if ch in ":. " else 0.60 * h for ch in s)


def rewrite_ratio(doc, msp, ratio_d, sheet="A3"):
    """删掉标题栏比例格内原有笔画数字，按格宽居中写入 TEXT 比例标签。"""
    # 比例格默认位置（A3 基准）；大图幅按标题栏右下角平移
    w, h = SHEETS.get(sheet.upper(), (420.0, 297.0))
    dx = w - 420.0
    X0, X1 = 354.0 + dx, 368.0 + dx
    Y0, Y1 = 13.2, 18.8
    kill = []
    gx0 = gx1 = None
    for e in msp:
        if e.dxftype() != "POLYLINE":
            continue
        b = bbox.extents([e])
        if not b.has_data:
            continue
        if b.extmin.x >= X0 and b.extmax.x <= X1 and b.extmin.y >= Y0 and b.extmax.y <= Y1:
            if (b.extmax.y - b.extmin.y) < 5.5 and (b.extmax.x - b.extmin.x) < 3.0:
                kill.append(e)
                gx0 = b.extmin.x if gx0 is None else min(gx0, b.extmin.x)
                gx1 = b.extmax.x if gx1 is None else max(gx1, b.extmax.x)
    if gx0 is None:
        return None

    verts = set()
    for e in msp:
        if e.dxftype() != "LINE":
            continue
        p, q = e.dxf.start, e.dxf.end
        if abs(p.x - q.x) < 0.02 and min(p.y, q.y) <= 15.0 <= max(p.y, q.y):
            verts.add(round(p.x, 2))
    left = max([v for v in verts if v < gx0 - 0.05], default=None)
    right = min([v for v in verts if v > gx1 + 0.05], default=None)
    if left is None or right is None or right - left < 3.0 or right - left > 30.0:
        left, right = 356.0 + dx, 365.0 + dx

    for e in kill:
        msp.delete_entity(e)

    label = "1:%g" % ratio_d
    th = 4.0
    cell_w = right - left
    w_est = est_text_width(label, th)
    wf = min(1.0, 0.92 * cell_w / w_est) if w_est > 0 else 1.0
    if wf < 0.82:
        th = max(2.8, 4.0 * (0.92 * cell_w) / (0.90 * w_est))
        w_est = est_text_width(label, th)
        wf = min(1.0, 0.92 * cell_w / w_est)
    xc = (left + right) / 2

    if "GB" not in doc.styles:
        doc.styles.add("GB", font="gbenor.shx")
    t = msp.add_text(label, height=th,
                     dxfattribs={"style": "GB", "layer": "0", "width": wf})
    t.dxf.halign = 1
    t.dxf.valign = 0
    t.dxf.insert = (xc, 14.09, 0.0)
    t.dxf.align_point = (xc, 14.09, 0.0)
    return {"removed": len(kill), "text": label, "cell": [left, right],
            "h": round(th, 2), "wf": round(wf, 3)}


def fit(src, out, sheet="A3", force=None):
    width, height = SHEETS.get(sheet.upper(), (420.0, 297.0))
    area = drawable_area(width, height)
    doc = ezdxf.readfile(src)
    msp = doc.modelspace()
    frame, content = split_frame(doc, width, height)

    if not content:
        return {"file": os.path.basename(src), "status": "no_content"}

    cb = union_bbox(content)
    W, H = cb[2] - cb[0], cb[3] - cb[1]
    if W <= 0 or H <= 0:
        return {"file": os.path.basename(src), "status": "bad_bbox"}
    smax = min((area[2] - area[0]) / W, (area[3] - area[1]) / H)

    if force:
        ratio_d, s = force, 1.0 / force
    else:
        ratio_d, s = pick_ratio(smax)

    cx, cy = (area[0] + area[2]) / 2, (area[1] + area[3]) / 2
    dx = cx - (cb[0] + cb[2]) / 2 * s
    dy = cy - (cb[1] + cb[3]) / 2 * s
    m = Matrix44.chain(Matrix44.scale(s), Matrix44.translate(dx, dy, 0))
    for e in content:
        e.transform(m)

    try:
        lt = doc.header.get("$LTSCALE", 1.0) or 1.0
        doc.header["$LTSCALE"] = lt * s
    except Exception:
        pass

    info = rewrite_ratio(doc, msp, ratio_d, sheet)
    doc.header["$EXTMIN"] = (0.0, 0.0, 0.0)
    doc.header["$EXTMAX"] = (width, height, 0.0)
    doc.header["$LIMMIN"] = (0.0, 0.0)
    doc.header["$LIMMAX"] = (width, height)
    try:
        doc.set_modelspace_vport(height=height * 1.15, center=(width / 2, height / 2))
    except Exception:
        pass
    doc.saveas(out)
    return {"file": os.path.basename(src), "status": "ok", "sheet": sheet,
            "content": [round(v, 2) for v in cb], "size": [round(W, 1), round(H, 1)],
            "smax": round(smax, 4), "ratio": "1:%g" % ratio_d, "s": round(s, 4),
            "ratio_text": info, "ents": len(msp)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--sheet", default="A3")
    ap.add_argument("--ratio", type=float, default=None)
    a = ap.parse_args()
    print(json.dumps(fit(a.src, a.out, a.sheet, a.ratio), ensure_ascii=False))
