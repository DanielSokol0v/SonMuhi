#!/bin/bash
# Новым листам персонажей ставит те же настройки сжатия, что у остальных. Запуск из корня игры перед --import.
cd "$(dirname "$0")/../art"; for f in a_*.png an_*.png as_*.png; do [ -f $f.import ] && grep -q 'compress/mode=1' $f.import && continue; { printf '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://art/%s"\n\n' $f; sed -n '/^\[params\]/,$p' a_wasp.png.import; } > $f.import; done
