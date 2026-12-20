# listen_kana（Gトレ高校）— 英文のカタカナを実際に聞こえる音に

2026-12-20 先生の指示：英検2〜4級・共通テストのリスニング台本と、英検の単語チェッカーの読みを、実際に聞こえる音（つながる・消える・変わる）にし、変わる所に薄いブルーのマーカー（CSS 変数 `--lk`）を引く。黄色は「答えの根拠」なので使わない。

## リスニング台本（listen/eiken*.html・kyotsu*.html）
```
sh tools/listen_kana/run.sh                 # 全ページ
sh tools/listen_kana/run.sh eiken3-2026-2   # 1ページだけ
```
1. `ruby.py`：`<div class="en">` の英文の1語ずつに読みのルビをつける（読み：OVR → kana_base.json → FIX → 数字 → CMU 発音辞書）。
2. `gen.py`：`data_<ページ>.py`（英文と、[ ] でつながる語をまとめた読み）を作る。**data がすでにあるときは作らない**（手で直した読みを守る）。作り直すときは data を消してから。
3. `apply.py`：data の [ ] の語を `<span class="lk">` で囲み、カタカナを太字に。CSS と使い方の1行を入れる。何度かけても同じ結果。

**build/gen_listen.py などでリスニングページを作り直したら、最後に必ず run.sh をかける**（作り直したページにはマーカーがない）。読みなし（⚠）の語は ruby.py の FIX に足す。

## 英検の単語チェッカー（study/eikenN-data.js の EIKENNKANA）
```
python3 tools/listen_kana/checker.py study/eiken2-data.js study/eiken3-data.js study/eiken4-data.js
```
熟語・連語の読みを、つながる所だけ `{…}` に書きかえる（`[ ]` は今までどおり強く読む所）。study/eikenN.html の `kanaH` が `{…}` を青いマーカー＋太字にする。手で直したもの（composed of・glass of water など）は `{` があるのでもう書きかえない。

読みは標準的なアメリカ英語の規則で作ったもので、音声と1文ずつ照らしてはいない。ずれていたら data_*.py（台本）や EIKENNKANA（チェッカー）を直接直す。
