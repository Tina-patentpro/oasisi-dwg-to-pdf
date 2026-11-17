#!/usr/bin/env bash
# Oasisi DWG->PDF 总控脚本。
# 模式:
#   direct  能力1 DWG 直接转 PDF（忠实原图，auto 幅面）
#   fit     能力2 图框外内容缩放到图框内（默认 A3）
#   enlarge 能力3 小图框转大图框（如 A3->A2/A1）
# 用法:
#   bash convert.sh <模式> <输入.dwg|目录> <输出目录> [选项]
#   选项: --sheet A3|A2|A1|A0   --to A2   --from A3   --ratio 4   --dwg(同时导出DWG)
set -u

DIR="$(cd "$(dirname "$0")" && pwd)"
MODE="$1"; SRC="$2"; OUT="$3"; shift 3

SHEET="A3"; TO=""; FROM=""; RATIO=""; WANT_DWG=0
while [ $# -gt 0 ]; do
  case "$1" in
    --sheet) SHEET="$2"; shift 2;;
    --to) TO="$2"; shift 2;;
    --from) FROM="$2"; shift 2;;
    --ratio) RATIO="$2"; shift 2;;
    --dwg) WANT_DWG=1; shift;;
    *) echo "unknown option: $1" >&2; shift;;
  esac
done

mkdir -p "$OUT"
WORK="$(mktemp -d /tmp/oasisi_conv.XXXXXX)"

if [ -d "$SRC" ]; then
  bash "$DIR/dwg2dxf.sh" "$SRC" "$WORK/dxf" || exit 1
  SRCDIR="$WORK/dxf"
  ONE=0
else
  bash "$DIR/dwg2dxf.sh" "$SRC" "$WORK/dxf/$(basename "${SRC%.*}").dxf" || exit 1
  SRCDIR="$WORK/dxf"
  ONE=1
fi

case "$MODE" in
  direct)
    for f in "$SRCDIR"/*.dxf; do
      [ -f "$f" ] || continue
      n=$(basename "$f" .dxf)
      python "$DIR/render_pdf.py" "$f" "$OUT/$n.pdf" --sheet auto || exit 1
    done
    ;;
  fit)
    for f in "$SRCDIR"/*.dxf; do
      [ -f "$f" ] || continue
      n=$(basename "$f" .dxf)
      args=""
      [ -n "$SHEET" ] && args="$args --sheet $SHEET"
      [ -n "$RATIO" ] && args="$args --ratio $RATIO"
      python "$DIR/fit_frame.py" "$f" "$WORK/fit_$n.dxf" $args || exit 1
      python "$DIR/render_pdf.py" "$WORK/fit_$n.dxf" "$OUT/$n.pdf" --sheet "$SHEET" || exit 1
      if [ $WANT_DWG -eq 1 ]; then
        bash "$DIR/dxf2dwg.sh" "$WORK/fit_$n.dxf" "$OUT/$n.dwg" || echo "WARN dwg fail $n" >&2
      fi
    done
    ;;
  enlarge)
    [ -n "$TO" ] || { echo "--to 必填（A2/A1/A0）" >&2; exit 1; }
    for f in "$SRCDIR"/*.dxf; do
      [ -f "$f" ] || continue
      n=$(basename "$f" .dxf)
      args="--to $TO"
      [ -n "$FROM" ] && args="$args --from $FROM"
      [ -n "$RATIO" ] && args="$args --ratio-den $RATIO"
      python "$DIR/enlarge_frame.py" "$f" "$WORK/en_$n.dxf" $args || exit 1
      python "$DIR/render_pdf.py" "$WORK/en_$n.dxf" "$OUT/$n.pdf" --sheet "$TO" || exit 1
      if [ $WANT_DWG -eq 1 ]; then
        bash "$DIR/dxf2dwg.sh" "$WORK/en_$n.dxf" "$OUT/$n.dwg" || echo "WARN dwg fail $n" >&2
      fi
    done
    ;;
  *)
    echo "未知模式: $MODE" >&2; exit 1;;
esac

echo "DONE mode=$MODE out=$OUT count=$(ls "$OUT"/*.pdf 2>/dev/null | wc -l)"
rm -rf "$WORK"
