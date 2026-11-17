# -*- coding: utf-8 -*-
"""为 ODA 转 DWG 准备 DXF：修正无效范围；对 LibreDWG 原始直出（无 $EXTMIN）做 ezdxf 往返重写。

用法: python dxf_prepare.py <src.dxf|src_dir> <out.dxf|out_dir>
"""
import glob
import os
import sys

import ezdxf

from cad_common import has_extents, patch_extents_file, u8stdout

u8stdout()


def prepare(src, dst, width=420.0, height=297.0):
    d = ezdxf.readfile(src)
    # 范围取实际内容，兜底用目标幅面
    from cad_common import union_bbox
    bb = union_bbox(list(d.modelspace()))
    if bb:
        xmax, ymax = max(width, bb[2] + 1), max(height, bb[3] + 1)
    else:
        xmax, ymax = width, height
    d.header["$EXTMIN"] = (0.0, 0.0, 0.0)
    d.header["$EXTMAX"] = (float(xmax), float(ymax), 0.0)
    d.header["$LIMMIN"] = (0.0, 0.0)
    d.header["$LIMMAX"] = (float(xmax), float(ymax))
    try:
        d.set_modelspace_vport(height=float(ymax) * 1.15, center=(xmax / 2, ymax / 2))
    except Exception:
        pass
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    d.saveas(dst)
    # 二次文本补丁，确保 ODA 读到有效三元组
    patch_extents_file(dst, (0.0, 0.0, 0.0), (float(xmax), float(ymax), 0.0))
    return dst


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    if os.path.isdir(src):
        os.makedirs(dst, exist_ok=True)
        n = 0
        for f in sorted(glob.glob(os.path.join(src, "*.dxf"))):
            prepare(f, os.path.join(dst, os.path.basename(f)))
            n += 1
        print("prepared", n)
    else:
        prepare(src, dst)
        print("prepared", os.path.basename(dst))
