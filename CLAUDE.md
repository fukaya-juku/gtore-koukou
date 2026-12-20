# Gトレ高校（学習空間 深谷上柴教室の高校生用 過去問アプリ）

公開URL: https://fukaya-juku.github.io/gtore-koukou/ （GitHub Pages、main のルートを公開。ビルドなし）

- 中身はすべて data.json に書く（区分 sections → 項目 items → グループ groups → ボタン links）。app.js は表示だけ。
- 方針：PDFはコピーせず、大学・東進・英検協会など公式のURLへリンクする（著作権のため、先生が選択）。
- デザインは Gトレ教材アプリと同じ（紺・丸ゴシック・教科色のカード）。
- 修正したら main に push してよい。リンクを足したら公開URLで開けるか確認する。

## 英文のカタカナ（2026-12-20 先生の指示）
- リスニング台本（listen/eiken*・kyotsu*）とチェッカー（study/eiken*）の読みは、実際に聞こえる音。つながる・消える・変わる所は薄いブルーのマーカー（`--lk`）。作り方・作り直し方は `tools/listen_kana/README.md`。
- リスニングページを生成ツールで作り直したら、最後に `sh tools/listen_kana/run.sh` をかける。
