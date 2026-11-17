# -*- coding: utf-8 -*-
"""Oasisi DWG->PDF 工具集共享模块（纯数据处理，不启动外部进程）。

幅面表依据 GB/T 14689；标准比例档与标题栏比例格坐标来自历史套框经验。
"""
import os
import sys
import io


def u8stdout():
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass


# 幅面尺寸（mm，横向）
SHEETS = {
    "A0": (1189.0, 841.0),
    "A1": (841.0, 594.0),
    "A2": (594.0, 420.0),
    "A3": (420.0, 297.0),
    "A4": (297.0, 210.0),
}

# 标准缩小比例档（分母, 缩放系数）
STEPS = [
    (1, 1.0), (1.5, 1 / 1.5), (2, 0.5), (2.5, 0.4), (3, 1 / 3), (4, 0.25),
    (5, 0.2), (6, 1 / 6), (10, 0.1), (15, 1 / 15), (20, 0.05), (25, 0.04),
    (30, 1 / 30), (40, 0.025), (50, 0.02),
]


def sheet_size(name, fallback=(420.0, 297.0)):
    return SHEETS.get(str(name).upper(), fallback)


def pick_ratio(smax):
    """选择不超过 smax 的最大标准比例。"""
    for d, v in STEPS:
        if v <= smax + 1e-9:
            return d, v
    return STEPS[-1]


def drawable_area(width, height, bind=25.0, edge=5.0, title_h=50.0):
    """保守可绘图区：避开左侧装订边与底部标题栏带。"""
    return (bind, title_h, width - edge, height - edge)


def entity_points(entity):
    """返回实体的 (x,y) 顶点列表，供 bbox 与分类使用；不支持的类型返回 []。"""
    import ezdxf
    t = entity.dxftype()
    try:
        if t == "LINE":
            s, e = entity.dxf.start, entity.dxf.end
            return [(s.x, s.y), (e.x, e.y)]
        if t == "POLYLINE":
            return [(v.dxf.location.x, v.dxf.location.y) for v in entity.vertices]
        if t == "LWPOLYLINE":
            return [(p[0], p[1]) for p in entity.get_points("xy")]
        if t in ("ARC", "CIRCLE"):
            c = entity.dxf.center
            return [(c.x, c.y)]
        if t == "ELLIPSE":
            c = entity.dxf.center
            return [(c.x, c.y)]
        if t == "SOLID":
            pts = []
            for name in ("vtx0", "vtx1", "vtx2", "vtx3"):
                v = entity.dxf.get(name, None)
                if v is not None:
                    pts.append((v.x, v.y))
            return pts
        if t in ("TEXT", "MTEXT"):
            p = entity.dxf.get("align_point", None)
            if p is None:
                p = entity.dxf.insert
            return [(p.x, p.y)]
    except Exception:
        return []
    return []


def entity_bbox(entity):
    pts = entity_points(entity)
    if not pts:
        return None
    return (min(p[0] for p in pts), min(p[1] for p in pts),
            max(p[0] for p in pts), max(p[1] for p in pts))


def union_bbox(entities):
    import ezdxf
    from ezdxf import bbox
    cache = bbox.Cache()
    b = bbox.extents(entities, cache=cache)
    if b.has_data:
        return (b.extmin.x, b.extmin.y, b.extmax.x, b.extmax.y)
    boxes = [entity_bbox(e) for e in entities]
    boxes = [x for x in boxes if x]
    if not boxes:
        return None
    return (min(x[0] for x in boxes), min(x[1] for x in boxes),
            max(x[2] for x in boxes), max(x[3] for x in boxes))


def patch_extents_file(path, emin, emax):
    """把 DXF 头 $EXTMIN/$EXTMAX 修正为有效值（ezdxf 存盘常写 ±1e20）。"""
    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        lines = f.read().splitlines()
    i = 0
    while i < len(lines):
        key = lines[i].strip()
        if key in ("$EXTMIN", "$EXTMAX"):
            vals = emin if key == "$EXTMIN" else emax
            j = i + 1
            got = []
            while j + 1 < len(lines) and len(got) < 3:
                if lines[j].strip() in ("10", "20", "30"):
                    lines[j + 1] = "%g" % vals[len(got)]
                    got.append(1)
                j += 2
        i += 1
    with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def has_extents(path):
    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        return "$EXTMIN" in f.read(6000)
