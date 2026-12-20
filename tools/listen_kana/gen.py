#!/usr/bin/env python3
"""リスニング台本ページから、音のつながりの読みデータ（data_XXXX.py）の「下書き」を自動で作る。

使い方:  python3 tools/listen_kana/gen.py data_2025 public/listen/nyushi-2025-eigo.html [ほかのページ…]
  → tools/listen_kana/data_2025.py ができる。中身を目で見て直してから apply.py でページに入れる。

自動で入れる変化（いまのカタカナをもとに作る）:
  1. つながる：子音で終わる語＋母音で始まる語（like it → ライ キッ、in English → イ ニングリッシュ）
     弱い he/him/his/her は h が消えてつながる（Does he → ダ ズィー）
  2. 消える：t・d で終わる語の次が子音（want to → ワン トゥ、last week → ラス ウィーク）
     -ing の g（going to → ゴウイン トゥ）
  3. 変わる：t・d・s・z ＋ you/your（What's your → ワッ チュア、did you → ディ ジュー）
     母音にはさまれた t（what are → ワ ラー、get up → ゲ ラップ）、よく出る語の t（little → リル）
"""
import html, re, sys, pathlib

HERE = pathlib.Path(__file__).parent

# 語のなかで t がラ行になる・音が消える、よく出る語（アメリカ英語）
WORD = {
    "little": "リル", "bitter": "ビラァ", "better": "ベラァ", "water": "ワーラァ", "saturday": "サラデイ",
    "beautiful": "ビューリフル", "letter": "レラァ", "letters": "レラァズ", "matter": "マラァ", "city": "スィリィ",
    "pretty": "プリリィ", "party": "パーリィ", "parties": "パーリィズ", "computer": "コンピューラァ", "computers": "コンピューラァズ",
    "later": "レイラァ", "meeting": "ミーリング", "writing": "ライリング", "sitting": "スィリング", "getting": "ゲリング",
    "waiting": "ウェイリング", "eating": "イーリング", "visiting": "ヴィズィリング", "exciting": "イクサイリング",
    "interesting": "インタレスティング", "twenty": "トゥウェニィ", "plenty": "プレニィ", "important": "インポータン(ト)",
    "grandparents": "グランペアレンツ", "grandfather": "グランファーザァ", "grandmother": "グランマザァ",
    "probably": "プラバブリィ", "listen": "リスン", "often": "オーフン", "kind of": None,
}
VOWEL_START_EXC = {"one", "once", "use", "used", "uses", "using", "usually", "usual", "university", "unique", "europe",
                   "european", "uniform", "uniforms", "useful", "user", "unit", "united", "ukulele", "euro"}
NO_ING = {"string", "spring", "strings", "springs"}
H_WEAK = {"he", "him", "his", "her"}
ROWS = {  # 子音の行：あ い う え お
    "ク": "カキクケコ", "グ": "ガギグゲゴ", "ス": ["サ", "スィ", "ス", "セ", "ソ"], "ズ": ["ザ", "ズィ", "ズ", "ゼ", "ゾ"],
    "ト": ["タ", "ティ", "トゥ", "テ", "ト"], "ド": ["ダ", "ディ", "ドゥ", "デ", "ド"], "プ": "パピプペポ", "ブ": "バビブベボ",
    "フ": ["ファ", "フィ", "フ", "フェ", "フォ"], "ヴ": ["ヴァ", "ヴィ", "ヴ", "ヴェ", "ヴォ"], "ム": "マミムメモ",
    "ル": "ラリルレロ", "ン": "ナニヌネノ", "ツ": ["ツァ", "ツィ", "ツ", "ツェ", "ツォ"], "ジ": ["ジャ", "ジ", "ジュ", "ジェ", "ジョ"],
    "チ": ["チャ", "チ", "チュ", "チェ", "チョ"], "シュ": ["シャ", "シ", "シュ", "シェ", "ショ"], "ッジ": ["ジャ", "ジ", "ジュ", "ジェ", "ジョ"],
    "ッチ": ["チャ", "チ", "チュ", "チェ", "チョ"], "ッシュ": ["シャ", "シ", "シュ", "シェ", "ショ"], "ズ_": None,
}
FLAP = ["ラ", "リ", "ル", "レ", "ロ"]
VIDX = {"ア": 0, "イ": 1, "ウ": 2, "エ": 3, "オ": 4}


def clean(w):
    return html.unescape(re.sub(r"<[^>]+>", "", w)).replace("’", "'")


def key(w):
    return re.sub(r"[^a-z0-9']", "", clean(w).lower())


def ends_pause(w):
    return bool(re.search(r"[.,!?;:]$", clean(w)))


def split_tail(k):
    """カタカナの最後の子音だけの音（ク・ト・ッジ など）を切り出す。"""
    for t in ("ッシュ", "ッジ", "ッチ", "シュ"):
        if k.endswith(t) and len(k) > len(t):
            return k[:-len(t)], t
    if len(k) >= 2 and k[-1] in "クグスズトドプブフヴムルンツジチ":
        return k[:-1], k[-1]
    return None


def vowel_start(w, k):
    kw = key(w)
    if not kw or kw in VOWEL_START_EXC or kw[0] not in "aeiou":
        return False
    return k[:1] in VIDX


def gen_sentence(words, kanas):
    n = len(words)
    ks = list(kanas)
    ch = [False] * n
    link = [False] * n  # i と i+1 がつながる
    for i, w in enumerate(words):
        kw = key(w)
        if kw == "no" and ks[i] == "ナンバー" and i + 1 < n and not ( re.match(r"\d", key(words[i + 1]))):
            ks[i] = "ノウ"  # 「No.」が番号でないとき
        if kw in WORD and WORD[kw]:
            if ks[i] != WORD[kw]:
                ks[i] = WORD[kw]; ch[i] = True
    for i in range(n - 1):
        if ends_pause(words[i]):
            continue
        w1, w2 = key(words[i]), key(words[i + 1])
        k1, k2 = ks[i], ks[i + 1]
        if w1 in ("can't", "cant") or not k1 or not k2:
            continue
        nxt_h = w2 in H_WEAK and i + 1 > 0
        if nxt_h and k2[:1] in "ヒハ":
            k2v = {"ヒ": "イ", "ハ": "ア"}[k2[0]] + k2[1:]
        else:
            k2v = k2
        # y の同化：t/d/s/z ＋ you/your
        if w2 in ("you", "your", "you're", "you'll", "you've"):
            for tail, rep in (("ッツ", "ッチュ"), ("ツ", "チュ"), ("ット", "ッチュ"), ("ト", "チュ"), ("ド", "ジュ"), ("ズ", "ジュ")):
                if k1.endswith(tail) and len(k1) > len(tail):
                    ks[i] = k1[:-len(tail)] + ("ッ" if tail.startswith("ッ") else "")
                    ks[i + 1] = rep.lstrip("ッ") + re.sub(r"^ユ", "", k2)
                    ch[i] = ch[i + 1] = link[i] = True
                    break
            continue
        if (vowel_start(words[i + 1], k2) or (nxt_h and k2v[:1] in VIDX)) and not w2 in ("a",) or (w2 == "a" and k2 == "ア"):
            st = split_tail(k1)
            if not st:
                continue
            head, tail = st
            v = VIDX.get(k2v[0])
            if v is None:
                continue
            if tail == "ト" and (head.endswith("ッ") or head[-1:] in "アイウエオァィゥェォー" or head[-1:] not in "ンスクプフ"):
                head = head[:-1] if head.endswith("ッ") else head
                new2 = FLAP[v] + k2v[1:]
            elif tail == "グ" and head.endswith("ン"):  # -ing + 母音
                new2 = ROWS["グ"][v] + k2v[1:]
            else:
                row = ROWS.get(tail)
                if not row:
                    continue
                new2 = row[v] + k2v[1:]
                if tail in ("ッジ", "ッチ", "ッシュ"):
                    head = head + "ッ" if False else head
            if head.endswith("ッ") and len(head) > 1:
                head = head[:-1]
            if not head:
                continue
            ks[i], ks[i + 1] = head, new2
            ch[i] = ch[i + 1] = link[i] = True
            continue
        # 消える：t/d の次が子音
        k1 = ks[i]
        if k1.endswith("ング") and len(k1) > 3 and w1.endswith("ing") and len(w1) > 5 and w1 not in NO_ING:
            ks[i] = k1[:-1]; ch[i] = True; link[i] = True
            continue
        if k1.endswith(("ト", "ド")) and not vowel_start(words[i + 1], k2) and len(k1) >= 2:
            if w1 in ("not", "don't", "won't", "isn't", "aren't", "didn't", "doesn't", "wasn't", "weren't", "can't"):
                if w1 == "don't":
                    ks[i] = k1.replace("ドウント", "ドウン"); ch[i] = ks[i] != k1; link[i] = ch[i]
                continue
            nk = k1[:-1]
            if nk.endswith("ッ") or nk[-1:] in "ンスクプフルィ" or len(nk) >= 2:
                if k1.endswith("ト") and nk[-1:] in "アイウエオーァィゥェォ" and not nk.endswith("ッ"):
                    nk = nk + "ッ"  # 母音のあとの t は「ッ」で止まる（get → ゲッ）
                ks[i] = nk; ch[i] = True; link[i] = True
    # グループ（つながった語のまとまり）
    out, i = [], 0
    while i < n:
        if not ch[i]:
            out.append(ks[i]); i += 1; continue
        j = i
        while j < n - 1 and link[j] and ch[j + 1]:
            j += 1
        out.append("[" + " ".join(ks[i:j + 1]) + "]")
        i = j + 1
    return " ".join(out)


def sentences(path):
    s = open(path, encoding="utf-8").read()
    res = []
    for e in re.findall(r'<div class="en">(.*?)</div>', s, re.S):
        e = e.replace('<span class="lk">', "").replace("</span><!--lk-->", "")
        # ルビのあとにタグをはさんで句読点があるとき（<mark>…us</mark>.）も、文の切れ目として語につける
        ws = []
        for m in re.finditer(r"<ruby>(.*?)<rt>(.*?)</rt></ruby>((?:\s*<(?!ruby)[^>]+>)*)([.,!?;:]?)", e, re.S):
            ws.append((clean(m.group(1)) + (m.group(4) if not re.search(r"[.,!?;:]$", clean(m.group(1))) else ""), m.group(2)))
        if ws:
            res.append(([w for w, _ in ws], [k for _, k in ws]))
    return res


def main():
    name, pages = sys.argv[1], sys.argv[2:]
    seen = []  # 語のキーの列
    lines = []
    for p in pages:
        for words, kanas in sentences(p):
            kk = [key(w) for w in words]
            joined = " " + " ".join(seen) + " "
            if " " + " ".join(kk) + " " in joined:
                continue
            seen.extend(kk)
            lines.append((" ".join(words), gen_sentence(words, kanas)))
    with open(HERE / f"{name}.py", "w", encoding="utf-8") as f:
        f.write(f"# {name}：gen.py で作った下書きを目で見て直したもの。[ ] の語に薄いブルーのマーカー。\nLINES = [\n")
        for en, k in lines:
            f.write(f"    ({en!r}, {k!r}),\n")
        f.write("]\n")
    print(f"{name}.py: {len(lines)} 文")


if __name__ == "__main__":
    main()
