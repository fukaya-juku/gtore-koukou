#!/bin/sh
# 高校生Gトレのリスニング台本：1語ずつの読み → 音のつながりの下書き → 薄いブルーのマーカー
# 使い方: sh tools/listen_kana/run.sh            （listen/ の英検・共通テスト全部）
#         sh tools/listen_kana/run.sh eiken3-2026-2  （1ページだけ）
# 注意: gen.py は data を上書きする。data を手で直したら、そのページは ruby.py と apply.py だけをかける。
cd "$(dirname "$0")/../.."
pages="$*"; [ -z "$pages" ] && pages=$(cd listen && ls eiken*.html kyotsu*.html | sed 's/\.html$//')
for p in $pages; do
  d=data_$(echo $p | tr '-' '_')
  python3 tools/listen_kana/ruby.py listen/$p.html
  [ -f tools/listen_kana/$d.py ] || python3 tools/listen_kana/gen.py $d listen/$p.html
  python3 tools/listen_kana/apply.py $d listen/$p.html
done
