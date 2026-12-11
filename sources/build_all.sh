#!/bin/bash
# Build both families (8 fonts) and finish them.
# usage: LORA_DIR=/path/to/lora/fonts/ttf ./build_all.sh [OUTDIR]
# LORA_DIR must hold Lora-Regular.ttf, Lora-Italic.ttf, Lora-Bold.ttf and Lora-BoldItalic.ttf.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(mkdir -p "${1:-$HERE/../build}" && cd "${1:-$HERE/../build}" && pwd)"
: "${LORA_DIR:?Set LORA_DIR to the folder with the Lora TTF files}"
export LORA_DIR="$(cd "$LORA_DIR" && pwd)"
VERSION="${VERSION:-2.300}"

mkdir -p "$OUT/TintaManuscrita" "$OUT/TintaManuscritaSuelta"
for STY in "Regular" "Italic" "Bold" "Bold Italic"; do
  "$HERE/build_style.sh" "Tinta Manuscrita" "$STY" "$OUT/TintaManuscrita"
  "$HERE/build_style.sh" "Tinta Manuscrita Suelta" "$STY" "$OUT/TintaManuscritaSuelta" suelta
done
cd "$HERE"
VERSION=$VERSION python3 finalize_family.py "$OUT"/TintaManuscrita/TintaManuscrita-*.ttf
VERSION=$VERSION python3 finalize_family.py "$OUT"/TintaManuscritaSuelta/TintaManuscritaSuelta-*.ttf
echo "Done: $OUT"
