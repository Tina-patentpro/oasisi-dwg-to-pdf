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
die() {
  printf '参数错误：%s\n' "$1" >&2
  exit 2
}

[ "$#" -ge 3 ] || die "用法：convert.sh direct|fit|enlarge 输入 输出目录 [选项]"
MODE="$1"; SRC="$2"; OUT="$3"; shift 3
case "$MODE" in
  direct|fit|enlarge) ;;
  *) die "未知模式 $MODE" ;;
esac
[[ -n "$SRC" && -n "$OUT" && "$SRC" != --* && "$OUT" != --* ]] || die "请指定输入和输出目录"

SHEET=""; TO=""; FROM=""; RATIO=""; WANT_DWG=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --ratio-den) die "总控脚本请用 --ratio，例如 --ratio 7。--ratio-den 只用于 enlarge_frame.py" ;;
    --dwg)
      [ "$MODE" != direct ] || die "direct 不支持 --dwg"
      [ "$WANT_DWG" -eq 0 ] || die "重复指定 --dwg"
      WANT_DWG=1; shift; continue ;;
    --sheet|--from|--to|--ratio)
      [ "$#" -ge 2 ] && [[ -n "$2" && "$2" != --* ]] || die "$1 缺少参数值" ;;
    *) die "未知选项 $1" ;;
  esac
  case "$MODE:$1" in
    fit:--sheet) [ -z "$SHEET" ] || die "重复指定 $1"; SHEET="$2" ;;
    enlarge:--from) [ -z "$FROM" ] || die "重复指定 $1"; FROM="$2" ;;
    enlarge:--to) [ -z "$TO" ] || die "重复指定 $1"; TO="$2" ;;
    fit:--ratio|enlarge:--ratio)
      [ -z "$RATIO" ] || die "重复指定 $1"
      RATIO="$2" ;;
    *) die "$MODE 不支持 $1" ;;
  esac
  shift 2
done

# 在启动转换器、创建输出目录前拦截错误，避免误用自动比例。
SHEET="${SHEET:-A3}"
for sheet in "$SHEET" "$FROM" "$TO"; do
  [[ -z "$sheet" || "$sheet" =~ ^[Aa][0-4]$ ]] || die "未知幅面 $sheet"
done
if [ "$MODE" = enlarge ]; then
  [[ "$TO" =~ ^[Aa][0-3]$ ]] || die "enlarge 需要 --to 和目标幅面，例如 --to A2"
  if [ -n "$FROM" ]; then
    [[ "${FROM:1}" -gt "${TO:1}" ]] || die "--to 指定的幅面应大于 --from"
  fi
fi
if [ -n "$RATIO" ]; then
  # 与下游的 float 解析一致，同时排除零、无穷大和无法表示的缩放系数。
  python - "$RATIO" <<'PY' || die "--ratio 必须是有限正数，例如 7 或 2.5"
import math
import re
import sys

s = sys.argv[1]
if not re.fullmatch(r"\+?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", s):
    sys.exit(1)
n = float(s)
sys.exit(0 if n > 0 and math.isfinite(n) and math.isfinite(1 / n) else 1)
PY
fi

mkdir -p -- "$OUT" || exit 1
WORK="$(mktemp -d /tmp/oasisi_conv.XXXXXX)" || exit 1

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
      args=(--sheet "$SHEET")
      [ -n "$RATIO" ] && args+=(--ratio "$RATIO")
      python "$DIR/fit_frame.py" "$f" "$WORK/fit_$n.dxf" "${args[@]}" || exit 1
      python "$DIR/render_pdf.py" "$WORK/fit_$n.dxf" "$OUT/$n.pdf" --sheet "$SHEET" || exit 1
      if [ $WANT_DWG -eq 1 ]; then
        bash "$DIR/dxf2dwg.sh" "$WORK/fit_$n.dxf" "$OUT/$n.dwg" || echo "WARN dwg fail $n" >&2
      fi
    done
    ;;
  enlarge)
    for f in "$SRCDIR"/*.dxf; do
      [ -f "$f" ] || continue
      n=$(basename "$f" .dxf)
      args=(--to "$TO")
      [ -n "$FROM" ] && args+=(--from "$FROM")
      [ -n "$RATIO" ] && args+=(--ratio-den "$RATIO")
      python "$DIR/enlarge_frame.py" "$f" "$WORK/en_$n.dxf" "${args[@]}" || exit 1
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
