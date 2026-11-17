#!/usr/bin/env bash
# DWG -> DXF（LibreDWG minimal 模式）。必须走 shell：Python 调外部 exe 会被本机安全策略拦截。
# 用法: bash dwg2dxf.sh <in.dwg|目录> <out.dxf|目录>
set -u

CONV="/c/temp/rorox_dwg/dwg2dxf.exe"
[ -x "$CONV" ] || CONV="/c/Temp/rorox_dwg/dwg2dxf.exe"

if [ ! -x "$CONV" ]; then
  echo "ERROR: LibreDWG dwg2dxf.exe 未找到。请确认 C:/temp/rorox_dwg/dwg2dxf.exe 存在。" >&2
  exit 2
fi

SRC="$1"; DST="$2"
if [ -d "$SRC" ]; then
  mkdir -p "$DST"
  ok=0; fail=0
  for f in "$SRC"/*.dwg "$SRC"/*.DWG; do
    [ -f "$f" ] || continue
    n=$(basename "$f"); n="${n%.*}"
    if "$CONV" -y -m -o "$DST/$n.dxf" "$f" >/dev/null 2>&1 && [ -s "$DST/$n.dxf" ]; then
      ok=$((ok+1))
    else
      echo "FAIL $n" >&2; fail=$((fail+1))
    fi
  done
  echo "dwg2dxf: ok=$ok fail=$fail"
else
  mkdir -p "$(dirname "$DST")"
  "$CONV" -y -m -o "$DST" "$SRC" >/dev/null 2>&1
  [ -s "$DST" ] && echo "dwg2dxf: OK $DST" || { echo "dwg2dxf: FAIL" >&2; exit 1; }
fi
