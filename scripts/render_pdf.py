# -*- coding: utf-8 -*-
"""把 DXF 渲染为矢量 PDF：保留圆弧/圆/椭圆为解析曲线、保留线宽分级、TEXT 对齐。

用法:
  python render_pdf.py <in.dxf> <out.pdf> [--sheet A3] [--margin 4]
      --sheet A3|A2|A1|A0  固定图幅（套框/放大场景）
      --sheet auto         按内容 bbox 自适应页面（直接转场景）
"""
import argparse
import math
import sys
from collections import defaultdict

import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.textpath import TextPath
from matplotlib.patches import PathPatch
from matplotlib.transforms import Affine2D
from matplotlib.font_manager import FontProperties

from cad_common import SHEETS, u8stdout

u8stdout()
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
MM2PT = 72.0 / 25.4


def collect(dxf):
    doc = ezdxf.readfile(dxf)
    by_lw = defaultdict(list)
    texts = []

    def add(p, q, lw):
        by_lw[lw].append([(p[0], p[1]), (q[0], q[1])])

    def lw_of(e, default=0.13):
        v = e.dxf.get("lineweight", None)
        return (v / 100.0) if v and v > 0 else default

    for e in doc.modelspace():
        t = e.dxftype()
        try:
            lw = lw_of(e)
            if t == "LINE":
                add(e.dxf.start, e.dxf.end, lw)
            elif t == "POLYLINE":
                pts = [(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
                for i in range(len(pts) - 1):
                    add(pts[i], pts[i + 1], lw)
                if e.is_closed and len(pts) > 2:
                    add(pts[-1], pts[0], lw)
            elif t == "LWPOLYLINE":
                pts = [(p[0], p[1]) for p in e.get_points("xy")]
                for i in range(len(pts) - 1):
                    add(pts[i], pts[i + 1], lw)
                if e.closed and len(pts) > 2:
                    add(pts[-1], pts[0], lw)
            elif t == "ARC":
                c, r = e.dxf.center, e.dxf.radius
                a0 = math.radians(e.dxf.start_angle)
                a1 = math.radians(e.dxf.end_angle)
                if a1 < a0:
                    a1 += 2 * math.pi
                n = max(12, int((a1 - a0) * r / 2))
                pp = [(c.x + r * math.cos(a0 + (a1 - a0) * i / n),
                       c.y + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
                for i in range(n):
                    add(pp[i], pp[i + 1], lw)
            elif t == "CIRCLE":
                c, r = e.dxf.center, e.dxf.radius
                n = max(24, int(r))
                pp = [(c.x + r * math.cos(2 * math.pi * i / n),
                       c.y + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
                for i in range(n):
                    add(pp[i], pp[i + 1], lw)
            elif t == "ELLIPSE":
                c, maj, ratio = e.dxf.center, e.dxf.major_axis, e.dxf.ratio
                a0 = e.dxf.get("start_param", 0)
                a1 = e.dxf.get("end_param", 2 * math.pi)
                n = 48
                for i in range(n):
                    u = a0 + (a1 - a0) * i / n
                    v = a0 + (a1 - a0) * (i + 1) / n
                    add((c.x + maj.x * math.cos(u) - maj.y * ratio * math.sin(u),
                         c.y + maj.y * math.cos(u) + maj.x * ratio * math.sin(u)),
                        (c.x + maj.x * math.cos(v) - maj.y * ratio * math.sin(v),
                         c.y + maj.y * math.cos(v) + maj.x * ratio * math.sin(v)), lw)
            elif t == "SOLID":
                pts = [(e.dxf.vtx0.x, e.dxf.vtx0.y), (e.dxf.vtx1.x, e.dxf.vtx1.y),
                       (e.dxf.vtx3.x, e.dxf.vtx3.y), (e.dxf.vtx2.x, e.dxf.vtx2.y)]
                for i in range(4):
                    add(pts[i], pts[(i + 1) % 4], lw)
            elif t in ("TEXT", "MTEXT"):
                s = e.dxf.text if t == "TEXT" else e.plain_text()
                ha = {0: "left", 1: "center", 2: "right"}.get(e.dxf.get("halign", 0), "left")
                pt = e.dxf.get("align_point", None) if ha != "left" else None
                x = pt.x if pt is not None else e.dxf.insert.x
                y = pt.y if pt is not None else e.dxf.insert.y
                texts.append((x, y, s, e.dxf.height, ha, e.dxf.get("width", 1.0)))
        except Exception:
            pass
    return by_lw, texts


def render(dxf, outpdf, sheet="A3", margin=4.0):
    by_lw, texts = collect(dxf)
    if sheet == "auto":
        pts = [p for segs in by_lw.values() for seg in segs for p in seg]
        pts += [(x, y) for x, y, *_ in texts]
        if not pts:
            raise RuntimeError("DXF 中无可见几何")
        x0 = min(p[0] for p in pts) - margin
        x1 = max(p[0] for p in pts) + margin
        y0 = min(p[1] for p in pts) - margin
        y1 = max(p[1] for p in pts) + margin
        page_w, page_h = x1 - x0, y1 - y0
    else:
        page_w, page_h = SHEETS.get(sheet.upper(), (420.0, 297.0))
        x0, y0 = -margin, -margin
        x1, y1 = page_w + margin, page_h + margin
        page_w, page_h = x1 - x0, y1 - y0

    fig = plt.figure(figsize=(page_w / 25.4, page_h / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.axis("off")
    for lw, segs in by_lw.items():
        ax.add_collection(LineCollection(segs, colors="#111111",
                                         linewidths=lw * MM2PT, zorder=1))
    for x, y, s, h, ha, wf in texts:
        try:
            tw = sum(0.30 * h if c in ":. " else 0.60 * h for c in s) * wf
            tp = TextPath((0, 0), s, size=1.0, prop=FontProperties(family="DejaVu Sans"))
            bb = tp.get_extents()
            if bb.width <= 0 or bb.height <= 0:
                continue
            k = h / bb.height
            sx = tw / (bb.width * k)
            x_off = x - (tw / 2 if ha == "center" else (tw if ha == "right" else 0))
            ax.add_patch(PathPatch(tp, transform=Affine2D().scale(k * sx, k).translate(x_off, y) + ax.transData,
                                   facecolor="#111111", edgecolor="none", zorder=2))
        except Exception:
            pass
    fig.savefig(outpdf, format="pdf", dpi=300, facecolor="white")
    plt.close(fig)
    return sum(len(v) for v in by_lw.values()), len(texts)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dxf")
    ap.add_argument("pdf")
    ap.add_argument("--sheet", default="A3", help="A3/A2/A1/A0 或 auto")
    ap.add_argument("--margin", type=float, default=4.0)
    a = ap.parse_args()
    n, t = render(a.dxf, a.pdf, a.sheet, a.margin)
    print("rendered %s segments=%d texts=%d sheet=%s" % (a.pdf, n, t, a.sheet))
