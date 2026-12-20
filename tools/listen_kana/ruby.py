#!/usr/bin/env python3
"""台本ページの英文（<div class="en">）の1語ずつに、もとの読みのカタカナ（<ruby>）を入れる。

使い方:  python3 tools/listen_kana/ruby.py listen/eiken3-2026-2.html [ほかのページ…]
  そのあと gen.py（音のつながりの下書き）→ apply.py（マーカー）をかける。まとめて行うのは run.sh。

読みの出どころ（この順）：
  1. kana_base.json（Gトレの入試リスニング台本で使っている読み。音が変わる前の形）
  2. FIX（よく出る短い語）／数字・時刻・金額は NUM のルール
  3. CMU 発音辞書（pip install cmudict）をカタカナにしたもの（Gトレ tools/eigo_drill/kana.py と同じルール）
  何度かけても同じ（前に付けた <ruby> は外してから付けなおす）。読みが作れない語は英語のまま（⚠ で出る）。
"""
import html, json, re, sys, pathlib

HERE = pathlib.Path(__file__).parent
BASE = json.load(open(HERE / "kana_base.json", encoding="utf-8"))
sys.path.insert(0, str(HERE))
from cmu_kana import cmu  # noqa: E402

FIX = {"a": "ア", "the": "ザ", "to": "トゥ", "of": "オヴ", "i": "アイ", "you": "ユー", "and": "アンド", "is": "イズ", "are": "アー",
       "was": "ワズ", "were": "ワー", "for": "フォー", "in": "イン", "on": "オン", "at": "アット", "it": "イット", "do": "ドゥー",
       "does": "ダズ", "did": "ディッド", "have": "ハヴ", "has": "ハズ", "can": "キャン", "will": "ウィル", "my": "マイ", "your": "ユア",
       "our": "アウア", "their": "ゼア", "there": "ゼア", "they": "ゼイ", "we": "ウィー", "he": "ヒー", "she": "シー", "them": "ゼム",
       "with": "ウィズ", "what": "ワット", "when": "ウェン", "where": "ウェア", "why": "ワイ", "how": "ハウ", "which": "ウィッチ",
       "who": "フー", "this": "ズィス", "that": "ザット", "these": "ズィーズ", "those": "ゾウズ", "not": "ナット", "an": "アン",
       "be": "ビー", "been": "ビン", "by": "バイ", "from": "フラム", "about": "アバウト", "so": "ソウ", "or": "オー", "but": "バット",
       "if": "イフ", "as": "アズ", "us": "アス", "me": "ミー", "him": "ヒム", "her": "ハー", "its": "イッツ", "want": "ワント",
       "going": "ゴウイング", "one": "ワン", "some": "サム", "any": "エニィ", "many": "メニィ", "much": "マッチ", "very": "ヴェリィ",
       "am": "アム", "a.m.": "エイエム", "p.m.": "ピーエム", "ok": "オウケイ", "mr.": "ミスター", "mrs.": "ミスィズ", "ms.": "ミズ", "dr.": "ダクター",
       "question": "クエスチョン", "riverton": "リヴァートン", "rockin": "ラッキン", "redville": "レッドヴィル", "silverton": "スィルヴァートン", "regift": "リギフト", "regifted": "リギフティド", "regifters": "リギフターズ", "regifting": "リギフティング", "3d": "スリーディー", "m3": "エムスリー", "super-short": "スーパーショート", "tetsuya": "テツヤ", "yamatetsu": "ヤマテツ", "haruka": "ハルカ", "haruki": "ハルキ", "junko": "ジュンコ", "midori": "ミドリ", "brightway": "ブライトウェイ", "coffeepot": "コーフィパット", "grandville": "グランドヴィル", "mapleton": "メイプルトン", "westmore": "ウェストモア", "no.": "ナンバー", "tv": "ティーヴィー", "cd": "スィーディー", "dvd": "ディーヴィーディー", "dvds": "ディーヴィーディーズ"}
ONES = ["ゼロ", "ワン", "トゥー", "スリー", "フォー", "ファイヴ", "スィックス", "セヴン", "エイト", "ナイン", "テン", "イレヴン", "トゥウェルヴ",
        "サーティーン", "フォーティーン", "フィフティーン", "スィクスティーン", "セヴンティーン", "エイティーン", "ナインティーン"]
TENS = ["", "", "トゥウェニィ", "サーティ", "フォーティ", "フィフティ", "スィクスティ", "セヴンティ", "エイティ", "ナインティ"]


def num(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + (ONES[n % 10] if n % 10 else "")
    if n < 1000: return ONES[n // 100] + "ハンドレッド" + (num(n % 100) if n % 100 else "")
    if 1100 <= n < 2000 or 2010 <= n < 2100:  # 年（1974 → nineteen seventy-four, 2026 → twenty twenty-six）
        return num(n // 100) + (num(n % 100) if n % 100 >= 10 else ("オウ" + ONES[n % 100] if n % 100 else "ハンドレッド"))
    if n < 1000000: return num(n // 1000) + "サウザンド" + (num(n % 1000) if n % 1000 else "")
    return None


def numkana(t):
    m = re.fullmatch(r"\$(\d[\d,]*)", t)
    if m:
        v = int(m.group(1).replace(",", "")); return num(v) + ("ダラー" if v == 1 else "ダラーズ")
    m = re.fullmatch(r"¥(\d[\d,]*)", t)
    if m: return num(int(m.group(1).replace(",", ""))) + "イェン"
    m = re.fullmatch(r"(\d+)%", t)
    if m: return num(int(m.group(1))) + "パーセント"
    m = re.fullmatch(r"(\d{1,2}):(\d\d)", t)
    if m:
        h, mi = int(m.group(1)), int(m.group(2))
        return num(h) + ("" if mi == 0 else ("オウ" + ONES[mi] if mi < 10 else num(mi)))
    m = re.fullmatch(r"(\d+)(st|nd|rd|th)", t)
    if m:
        v = int(m.group(1)); ORD = {1: "ファースト", 2: "セカンド", 3: "サード", 5: "フィフス", 8: "エイス", 9: "ナインス", 12: "トゥウェルフス"}
        if v in ORD: return ORD[v]
        if v < 20: return ONES[v] + "ス"
        if v % 10 == 0: return TENS[v // 10][:-1] + "ィエス"
        return TENS[v // 10] + (ORD.get(v % 10) or ONES[v % 10] + "ス")
    m = re.fullmatch(r"\d[\d,]*", t)
    if m:
        return num(int(t.replace(",", "")))
    return None


def key(w):
    return re.sub(r"[^a-z0-9'$:.,]", "", html.unescape(w).lower().replace("’", "'"))


def kana_of(word, nxt):
    raw = html.unescape(word).replace("’", "'")
    core = re.sub(r"^[\"'(\[]+|[\"'),.!?;:\]]+$", "", raw)
    lw = core.lower()
    if lw in ("no.", "no") and nxt and re.match(r"\d", nxt): return "ナンバー"
    if lw in FIX: return FIX[lw]
    if re.search(r"\d", lw) and lw not in FIX: return numkana(lw)
    k2 = re.sub(r"[^a-z']", "", lw)
    if not k2: return None
    if k2 in OVR: return OVR[k2]
    if k2 in BASE: return BASE[k2]
    if k2 in FIX: return FIX[k2]
    if "-" in lw:  # T-shirt, twenty-one など
        parts = [kana_of(p, None) for p in lw.split("-") if p]
        if parts and all(parts): return "".join(parts)
    c = cmu(k2)
    if not c and k2.endswith("'s"):
        b = BASE.get(k2[:-2]) or FIX.get(k2[:-2]) or cmu(k2[:-2])
        if b: c = b + ("ス" if k2[-3] in "ptkf" else "ズ")
    if not c and k2.endswith("'ll"):
        b = FIX.get(k2[:-3]) or BASE.get(k2[:-3]) or cmu(k2[:-3])
        if b: c = b + "ル"
    return polish(c.replace("*", "")) if c else None


OVR = {"bought": "ボート", "caught": "コート", "taught": "トート", "thought": "ソート", "cause": "コーズ", "because": "ビコーズ", "boss": "ボス",
       "poor": "プア", "listening": "リスニング", "wanted": "ワンティド", "hawaii": "ハワイ", "nobody": "ノウバディ", "europe": "ユアラップ",
       "kitchen": "キッチン", "imagine": "イマジン", "daniel": "ダニエル", "chicken": "チキン", "college": "カレッジ", "colleges": "カレッジズ",
       "apple": "アップル", "apples": "アップルズ", "people's": "ピープルズ", "dog's": "ドッグズ", "dog": "ドッグ", "dogs": "ドッグズ",
       "read": "リード", "lost": "ロスト", "long": "ローング", "song": "ソング", "wrong": "ローング", "coffee": "コーフィ", "office": "オフィス",
       "often": "オーフン", "talk": "トーク", "walk": "ウォーク", "saw": "ソー", "draw": "ドロー", "law": "ロー", "all": "オール", "ball": "ボール",
       "hot": "ハット", "got": "ガット", "not": "ナット", "box": "バックス", "shop": "シャップ", "stop": "スタップ", "doctor": "ダクター",
       "tomato": "トメイトウ", "potato": "ポテイトウ", "radio": "レイディオウ", "video": "ヴィディオウ", "photo": "フォウトウ",
       "andrew": "アンドルー", "metre": "ミーター", "mmm": "ンー", "hmm": "フーム", "ah": "アー", "oh": "オウ", "ok": "オウケイ"}


def polish(k):
    import re as _re
    k = _re.sub(r"ング([カキクケコガギグゲゴ])", r"ン\1", k).replace("ヂ", "ジ")
    k = _re.sub(r"([バパ])ル(ズ?)$", lambda m: {"バ": "ブル", "パ": "プル"}[m.group(1)] + m.group(2), k)
    k = _re.sub(r"タル(ズ?)$", r"トゥル\1", k)
    k = _re.sub(r"ァ$", "ー", k) if k.endswith("ァ") else k
    return k


TOK = re.compile(r"<ruby>(.*?)<rt>.*?</rt></ruby>|<span class=\"lk\">|</span><!--lk-->|<[^>]+>|[^<]+", re.S)


def redo(inner, miss):
    # いったん元の英文にもどす
    inner = inner.replace('<span class="lk">', "").replace("</span><!--lk-->", "")
    inner = re.sub(r"<ruby>(.*?)<rt>.*?</rt></ruby>", r"\1", inner, flags=re.S)
    parts = re.findall(r"<[^>]+>|[^<]+", inner)
    # 語（空白・タグで区切る）の並びを作る
    words = []  # (part_index, start, end, text)
    for pi, p in enumerate(parts):
        if p.startswith("<"): continue
        for m in re.finditer(r"(?:&nbsp;|\s|—|–)+|(?:[^\s&—–]|&(?!nbsp;)[#\w]+;)+", p):
            t = m.group(0)
            if re.fullmatch(r"\d", t) and p[m.end():].startswith("&nbsp;"):
                continue  # 第1部の選択肢の番号（1&nbsp; …）
            if t.strip() and not t.startswith("&nbsp;") and re.search(r"[A-Za-z0-9]", t) and not re.search(r"[ぁ-んァ-ヶ一-龥]", t):
                words.append((pi, m.start(), m.end(), t))
    out_parts = list(parts)
    # 後ろから置きかえ
    for idx in range(len(words) - 1, -1, -1):
        pi, a, b, t = words[idx]
        nxt = html.unescape(words[idx + 1][3]) if idx + 1 < len(words) else None
        k = kana_of(t, nxt)
        if not k:
            miss.add(t); continue
        p = out_parts[pi]
        out_parts[pi] = p[:a] + f"<ruby>{t}<rt>{k}</rt></ruby>" + p[b:]
    return "".join(out_parts)


def main(files):
    for f in files:
        s = open(f, encoding="utf-8").read()
        miss = set()
        s = re.sub(r'(<div class="en">)(.*?)(</div>)', lambda m: m.group(1) + redo(m.group(2), miss) + m.group(3), s, flags=re.S)
        if "/* ruby（listen_kana） */" not in s:
            s = s.replace("</style>", "/* ruby（listen_kana） */\n.en ruby{ruby-position:over}.en rt{font-size:.55em;color:#555;letter-spacing:0}\n</style>", 1)
        open(f, "w", encoding="utf-8").write(s)
        print(f"{f}: ruby {s.count('<ruby>')}" + (f"  ⚠ 読みなし: {' '.join(sorted(miss))}" if miss else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
