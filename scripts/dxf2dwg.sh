#!/usr/bin/env bash
# DXF -> DWG（ODA File Converter）。可选产物。
# 历史坑：ezdxf 存盘的 ±1e20 无效范围、LibreDWG 原始直出无 $EXTMIN，ODA 都拒转。
# 本脚本先调用 python dxf_prepare.py 修正，再转换。
# 用法: bash dxf2dwg.sh <in.dxf|目录> <out.dwg|目录>
set -u

ODA="/c/Users/TinaD/.workbuddy/tools/ODAFileConverter/ODAFileConverter.exe"
PY="python"
DIR="$(cd "$(dirname "$0")" && pwd)"

if [ ! -f "$ODA" ]; then
  echo "ERROR: ODA File Converter 未找到: $ODA" >&2
  exit 2
fi

SRC="$1"; DST="$2"
WORK="$(mktemp -d /tmp/oasisi_dwg.XXXXXX)"

if [ -d "$SRC" ]; then
  mkdir -p "$DST" "$WORK/in"
  "$PY" "$DIR/dxf_prepare.py" "$SRC" "$WORK/in" || exit 1
  "$ODA" "$(cygpath -w "$WORK/in")" "$(cygpath -w "$DST")" ACAD2018 DWG 0 1 "*.dxf" >/dev/null 2>&1
  echo "dxf2dwg: $(ls "$DST"/*.dwg 2>/dev/null | wc -l) files"
else
  mkdir -p "$WORK/in" "$(dirname "$DST")"
  "$PY" "$DIR/dxf_prepare.py" "$SRC" "$WORK/in/$(basename "$SRC")" || exit 1
  "$ODA" "$(cygpath -w "$WORK/in")" "$(cygpath -w "$(dirname "$DST")")" ACAD2018 DWG 0 1 "*.dxf" >/dev/null 2>&1
  OUTBASE="$(basename "$SRC" .dxf).dwg"
  if [ -f "$(dirname "$DST")/$OUTBASE" ] && [ "$OUTBASE" != "$(basename "$DST")" ]; then
    mv -f "$(dirname "$DST")/$OUTBASE" "$DST"
  fi
  [ -s "$DST" ] && echo "dxf2dwg: OK $DST" || { echo "dxf2dwg: FAIL" >&2; exit 1; }
fi
rm -rf "$WORK"
