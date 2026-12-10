#!/bin/bash
# usage: build_style.sh FAMILYNAME "STYLE" OUTDIR [suelta]
FAM="$1"; STY="$2"; OUT="$3"; SUELTA="$4"
L=${LORA_DIR:-./Lora}
case "$STY" in
  "Regular") REF=$L/Lora-Regular.ttf; KL=88; KU=108 ;;
  "Bold") REF=$L/Lora-Bold.ttf; KL=88; KU=108 ;;
  "Italic") REF=$L/Lora-Italic.ttf; KL=96; KU=110 ;;
  "Bold Italic") REF=$L/Lora-BoldItalic.ttf; KL=96; KU=110 ;;
esac
PS="$(echo $FAM | tr -d ' ')-$(echo $STY | tr -d ' ')"
HP='{}'
if [ "$SUELTA" = "suelta" ]; then HP='{"skel_amp":11,"stroke_jit":7,"rot":1.4,"slant":2.2,"dy":10,"scale":0.025,"ang_jit":5,"w_jit":0.06,"p_jit":0.13,"trem_amp":1.4,"bleed_amp":0.8,"fit_err":3.8}'; fi
cd "$(dirname "$0")"
LORA=$REF K_LC=$KL K_UC=$KU K_FIG=102 STYLE="$STY" FAMILY="$FAM" HANDP="$HP" python3 build_hand.py "$OUT/$PS.ttf" 4 > "$OUT/$PS.log" 2>&1 || { echo "FAIL $PS"; tail -5 "$OUT/$PS.log"; exit 1; }
python3 -c "
import ttfautohint
ttfautohint.ttfautohint(in_file='$OUT/$PS.ttf', out_file='$OUT/$PS.h.ttf', no_info=True, windows_compatibility=True, hinting_range_max=60)
" && mv "$OUT/$PS.h.ttf" "$OUT/$PS.ttf"
python3 -m ots "$OUT/$PS.ttf" /tmp/ots_$PS.ttf > /dev/null && echo "OTS ok $PS" || echo "OTS FAIL $PS"
python3 -c "
from fontTools.ttLib import TTFont
f=TTFont('$OUT/$PS.ttf'); f.flavor='woff2'; f.save('$OUT/$PS.woff2')"
STYLE="$STY" python3 audit.py "$OUT/$PS.ttf" > "$OUT/$PS.audit.txt" 2>&1
echo "done $PS $(du -k "$OUT/$PS.ttf" | cut -f1)KB ttf, $(du -k "$OUT/$PS.woff2" | cut -f1)KB woff2, $(tail -1 "$OUT/$PS.audit.txt")"
