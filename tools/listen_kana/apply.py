#!/usr/bin/env python3
"""リスニング台本のカタカナを「実際に聞こえる音」に近づけ、音がつながる・消える・変わる所に
薄いブルーのマーカー（span.lk）を引く。

使い方:  python3 tools/listen_kana/apply.py data_2026 public/listen/nyushi-2026-eigo.html [ほかのページ…]

- 読みのデータは data_YYYY.py（下書きは gen.py で自動）（1文＝英語と、1語ずつのカタカナ。[ ] でくくった語がマーカー）。
- 同じ英文が別のページ（学校選択のリスニング）にあれば、同じ読みが入る（語の並びで照らし合わせる）。
- 何度かけても同じ結果になる（前に付けた span.lk は外してから付けなおす）。
- マーカーの色は各ページの CSS 変数 --lk（ここで1か所）。
"""
import html, re, sys, importlib.util, pathlib

HERE = pathlib.Path(__file__).parent
CSS = """
/* 音のつながり（tools/listen_kana） */
:root { --lk:#a6d4fa; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --lk:#2f5f86; } }
:root[data-theme="dark"] { --lk:#2f5f86; }
.en .lk { background:linear-gradient(transparent 38%, var(--lk) 38%); border-radius:2px; }
.en .lk rt { color:#0b5394; font-weight:700; }
.lk-legend { display:inline; background:linear-gradient(transparent 38%, var(--lk) 38%); }
"""
CSS_MARK = "/* 音のつながり（tools/listen_kana） */"
HOWTO = ('<p class="lk-note"><b>4</b> カタカナは<strong>実際に聞こえる音</strong>に近づけてあります。'
         '<span class="lk-legend">青いマーカー</span>の所は、音が<strong>つながる・消える・変わる</strong>所'
         '（例 like it →「ライ キッ」＝ライキッ）。音声をよく聞いてまねしよう。</p>')


def norm(w):
    w = html.unescape(re.sub(r"<[^>]+>", "", w)).lower().replace("’", "'")
    return re.sub(r"[^a-z0-9'.]", "", w).strip(".")


def load_data(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    stream = []  # (語, カタカナ, マーカー番号)
    gid = 0
    for en, kana in m.LINES:
        words = en.split()
        toks = re.findall(r"\[[^\]]*\]|\S+", kana)
        ks = []
        for t in toks:
            if t.startswith("["):
                gid += 1
                for k in t[1:-1].split():
                    ks.append((k, gid))
            else:
                ks.append((t, 0))
        if len(ks) != len(words):
            sys.exit(f"語の数が合わない: {en!r} ({len(words)}語) / {kana!r} ({len(ks)})")
        for w, (k, g) in zip(words, ks):
            stream.append((norm(w), k, g))
    return stream


TOK = re.compile(r"<ruby>(.*?)<rt>(.*?)</rt></ruby>|<span class=\"lk\">|</span><!--lk-->|<[^>]+>|[^<]+", re.S)


def redo_en(inner, stream, stats):
    # 前に付けたマーカーを外す
    inner = inner.replace('<span class="lk">', "").replace("</span><!--lk-->", "")
    toks = []
    for m in TOK.finditer(inner):
        if m.group(1) is not None:
            toks.append(["ruby", m.group(1), m.group(2)])
        else:
            toks.append(["raw", m.group(0)])
    words = [norm(t[1]) for t in toks if t[0] == "ruby"]
    if not words:
        return inner
    n = len(words)
    sw = [s[0] for s in stream]
    pos = -1
    for i in range(len(sw) - n + 1):
        if sw[i:i + n] == words:
            pos = i; break
    if pos < 0:
        stats["miss"].append(" ".join(words))
        return inner
    seg = stream[pos:pos + n]
    # 先頭・末尾でマーカーがとぎれないよう、文の中だけで番号を使う
    out, open_g, wi = [], 0, 0
    for t in toks:
        if t[0] == "ruby":
            _, k, g = seg[wi]; wi += 1
            if open_g and g != open_g:
                out.append("</span><!--lk-->"); open_g = 0
            if g and not open_g:
                out.append('<span class="lk">'); open_g = g
            out.append(f"<ruby>{t[1]}<rt>{k}</rt></ruby>")
            if g: stats["lk"] += 1
        else:
            raw = t[1]
            nxt = seg[wi][2] if wi < n else 0
            # 同じまとまりの語のあいだの空白だけマーカーの中に入れる。タグ（根拠・スラッシュ訳）の前では閉じ、次の語の前で開きなおす
            if open_g and (raw.startswith("<") or nxt != open_g or raw.strip()):
                out.append("</span><!--lk-->"); open_g = 0
            out.append(raw)
    if open_g:
        out.append("</span><!--lk-->")
    stats["ok"] += 1
    return "".join(out)


def main():
    args = sys.argv[1:]
    name = args.pop(0) if args and not args[0].endswith(".html") else "data_2026"
    stream = load_data(name)
    for f in args:
        s = open(f, encoding="utf-8").read()
        stats = {"ok": 0, "lk": 0, "miss": []}
        s = re.sub(r'(<div class="en">)(.*?)(</div>)',
                   lambda m: m.group(1) + redo_en(m.group(2), stream, stats) + m.group(3), s, flags=re.S)
        if CSS_MARK not in s:
            s = s.replace("</style>", CSS + "</style>", 1)
        if 'class="lk-note"' not in s:
            s = re.sub(r'(<div class="howto">.*?)(\s*</div>)', lambda m: m.group(1) + "\n    " + HOWTO + m.group(2), s, count=1, flags=re.S)
        open(f, "w", encoding="utf-8").write(s)
        print(f"{f}: 英文 {stats['ok']} 文を書きかえ・マーカー {stats['lk']} 語")
        for x in stats["miss"]:
            print("  ⚠ 読みのデータなし:", x)


if __name__ == "__main__":
    main()
