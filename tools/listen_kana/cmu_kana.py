# Gトレ tools/eigo_drill/kana.py の写し（CMU 発音辞書 → カタカナ）
"""英単語 → 発音カタカナ（チェッカーで答えを出したときに、選択肢の英語の1語ずつに読みを出すため）

1) まず教材のデータにある読み（tools/nyushi_eigo_r6 の words() と、drill/data の手作りの k）を使う。
2) ないものは CMU 発音辞書（pip install cmudict）から、ルールでカタカナにする。
使い方：python3 kana.py ../../public/drill/data/2025g.js [...]   → 各 .js の最後に window.DRILL[id].kana = {...} をつける
"""
import sys, os, re, json, glob, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
KANA = "ァ-ヿー"

# ---- 1) 教材の読み ----
def from_materials():
    d = {}
    def add(e, k):
        ew = re.findall(r"[A-Za-z][A-Za-z'’\-]*", e); kw = [x for x in re.split(r"[ 　・]+", k.strip()) if x]
        if ew and len(ew) == len(kw):
            for a, b in zip(ew, kw):
                if re.fullmatch(f"[{KANA}]+", b): d.setdefault(a.lower(), b)
    for f in glob.glob(os.path.join(HERE, "../nyushi_eigo_r6/y20*/d*.py")):
        for e, k in re.findall(r'\(\s*"([A-Za-z][^"]*)",\s*"([' + KANA + r' 　・]+)"', open(f, encoding="utf-8").read()):
            add(e, k)
    return d

# ---- 2) CMU → カタカナ ----
ROW = {  # a i u e o
 "": "アイウエオ", "B": "バビブベボ", "D": ["ダ", "ディ", "ドゥ", "デ", "ド"], "DH": ["ザ", "ズィ", "ズ", "ゼ", "ゾ"], "F": ["ファ", "フィ", "フ", "フェ", "フォ"],
 "G": "ガギグゲゴ", "HH": "ハヒフヘホ", "K": "カキクケコ", "L": "ラリルレロ", "M": "マミムメモ", "N": "ナニヌネノ",
 "P": "パピプペポ", "R": "ラリルレロ", "S": ["サ", "スィ", "ス", "セ", "ソ"], "T": ["タ", "ティ", "トゥ", "テ", "ト"],
 "TH": ["サ", "スィ", "ス", "セ", "ソ"], "V": ["ヴァ", "ヴィ", "ヴ", "ヴェ", "ヴォ"], "W": ["ワ", "ウィ", "ウ", "ウェ", "ウォ"],
 "Y": ["ヤ", "イ", "ユ", "イェ", "ヨ"], "Z": ["ザ", "ズィ", "ズ", "ゼ", "ゾ"],
 "CH": ["チャ", "チ", "チュ", "チェ", "チョ"], "JH": ["ヂャ", "ヂ", "ヂュ", "ヂェ", "ヂョ"], "SH": ["シャ", "シ", "シュ", "シェ", "ショ"],
 "ZH": ["ジャ", "ジ", "ジュ", "ジェ", "ジョ"], "NG": "ンギングンゲンゴ",
}
ROW["NG"] = ["ンガ", "ンギ", "ング", "ンゲ", "ンゴ"]
ALONE = {"B": "ブ", "CH": "チ", "D": "ド", "DH": "ズ", "F": "フ", "G": "グ", "HH": "フ", "JH": "ヂ", "K": "ク", "L": "ル", "M": "ム",
         "N": "ン", "NG": "ング", "P": "プ", "S": "ス", "SH": "シュ", "T": "ト", "TH": "ス", "V": "ヴ", "W": "ウ", "Y": "イ", "Z": "ズ", "ZH": "ジュ"}
# 母音 → (行の位置, あとにつける字, 強いときだけのばす)
VOW = {"AA": (0, "", False), "AE": (0, "", False), "AH": (0, "", False), "AO": (4, "ー", True), "AW": (0, "ウ", False),
       "AY": (0, "イ", False), "EH": (3, "", False), "ER": (0, "ー", True), "EY": (3, "イ", False), "IH": (1, "", False),
       "IY": (1, "ー", True), "OW": (4, "ウ", False), "OY": (4, "イ", False), "UH": (2, "", False), "UW": (2, "ー", True)}
SHORT = {"AA", "AE", "AH", "EH", "IH", "UH"}

SMALL = {0: "ャ", 2: "ュ", 4: "ョ"}
SPELL = {"a": 0, "e": 3, "i": 1, "o": 4, "u": 0, "y": 1}

def spell_vowels(w, ph):
    """綴りの母音のかたまりと発音の母音が同じ数なら、弱い母音（AH0・IH0）を綴りの字で読む"""
    w = w.lower()
    g = re.findall(r"[aeiouy]+", re.sub(r"(?<=[^aeiouy])e$|(?<=[^aeiouy])es$|(?<=[^aeiouy])ed$", "", w))
    v = [p for p in ph if re.sub(r"\d", "", p) in VOW]
    return [SPELL.get(x) for x in g] if len(g) == len(v) else None

def arpa2kana(ph, word=""):
    ph2 = []
    for j, p in enumerate(ph):  # 母音の前の ER0 → AH0 ＋ R（camera → カメラ）
        if p == "ER0" and j + 1 < len(ph) and re.sub(r"\d", "", ph[j + 1]) in VOW: ph2 += ["AH0", "R"]
        else: ph2.append(p)
    ph = ph2
    sv = spell_vowels(word, ph) if word else None
    out = []; i = 0; n = len(ph); vi = 0; si = None
    def vcol(p, col):
        nonlocal vi
        base = re.sub(r"\d", "", p); st = p[-1]
        c = col
        if sv and base == "AH" and st == "0" and sv[vi] is not None: c = sv[vi]
        vi += 1
        return c
    while i < n:
        p = ph[i]; base = re.sub(r"\d", "", p)
        if base in VOW:
            col, tail, longonly = VOW[base]; st = p[-1]
            col = vcol(p, col)
            if st == "1": si = len(out)
            out.append(ROW[""][col] + _tail(base, tail, longonly, st, i, n)); i += 1; continue
        nxt = ph[i + 1] if i + 1 < n else None; nb = re.sub(r"\d", "", nxt) if nxt else None
        if base == "R" and (nb is None or nb not in VOW):
            pv = re.sub(r"\d", "", ph[i - 1]) if i else ""
            if pv in ("IH", "EH", "IY", "UH") and out: out[-1] = out[-1].rstrip("ー") + "ア"
            elif out and not out[-1].endswith("ー"): out[-1] += "ー"
            i += 1; continue
        if base == "T" and nb == "S" and i + 2 >= n:
            out.append("ツ"); i += 2; continue
        if base == "D" and nb == "Z" and i + 2 >= n:
            out.append("ズ"); i += 2; continue
        if base == "M" and nb in ("B", "P"):
            out.append("ン"); i += 1; continue
        # 子音 ＋ Y ＋ 母音（ミュ・ビュ）
        if base not in ("Y", "") and nb == "Y" and i + 2 < n and re.sub(r"\d", "", ph[i + 2]) in VOW:
            v = ph[i + 2]; vb = re.sub(r"\d", "", v); col, tail, longonly = VOW[vb]; col = vcol(v, col)
            row = ROW.get(base, ROW[""]); k = (row[1] if isinstance(row, list) else row[1]) + SMALL.get(col, "")
            if v[-1] == "1": si = len(out)
            out.append(k + _tail(vb, tail, longonly, v[-1], i + 2, n)); i += 3; continue
        if nb in VOW:
            col, tail, longonly = VOW[nb]; st = nxt[-1]
            col = vcol(nxt, col)
            if base in ("SH", "ZH", "CH", "JH") and nb == "AH" and st == "0" and i + 2 < n and ph[i + 2] == "N": col = 4
            row = ROW.get(base, ROW[""]); k = row[col]
            if nb == "ER" and st == "0": k = row[0] + ("ー" if row[0][-1] in "ァィゥェォャュョ" else "ァ"); tail = ""
            if nb == "IY" and st == "0" and i + 1 == n - 1: k = k + "ィ" if not k.endswith("ィ") else k; tail = ""
            if st == "1": si = len(out)
            out.append(k + _tail(nb, tail, longonly, st, i + 1, n)); i += 2; continue
        if base in ("K", "P", "T", "CH", "JH") and out and i == n - 1:
            prev = re.sub(r"\d", "", ph[i - 1])
            if prev in SHORT: out[-1] += "ッ"
        out.append(ALONE.get(base, ""))
        i += 1
    # 強く読むところを *…* でかこむ（アプリで太字）。1音節の語はかこまない
    nv = sum(1 for p in ph if re.sub(r"\d", "", p) in VOW)
    if si is not None and nv > 1: out[si] = "*" + out[si] + "*"
    return "".join(out)

def _tail(v, tail, longonly, st, idx, n):
    if not longonly: return tail
    if st in "12": return tail if (idx < n - 1 or v in ("ER", "UW", "AO", "IY")) else ""
    return ""

_cmu = None
def cmu(w):
    global _cmu
    if _cmu is None:
        try:
            import cmudict; _cmu = cmudict.dict()
        except Exception: _cmu = {}
    p = _cmu.get(w.lower())
    if p: return arpa2kana(p[0], w)
    m = re.fullmatch(r"(.+?)(es|s)", w.lower())
    if m and _cmu.get(m.group(1)):
        k = arpa2kana(_cmu[m.group(1)][0], m.group(1)); return k + ("ツ" if k.endswith("ト") and False else "ズ" if m.group(1)[-1] not in "ptkf" else "ス")
    return None

FIX = {"a": "ア", "the": "ザ", "to": "トゥ", "of": "オヴ", "i": "アイ", "you": "ユー", "and": "アンド", "is": "イズ", "are": "アー",
       "was": "ワズ", "were": "ワー", "for": "フォー", "in": "イン", "on": "オン", "at": "アット", "it": "イット", "do": "ドゥー",
       "does": "ダズ", "did": "ディッド", "have": "ハヴ", "has": "ハズ", "can": "キャン", "will": "ウィル", "my": "マイ", "your": "ユア",
       "our": "アウア", "their": "ゼア", "there": "ゼア", "they": "ゼイ", "we": "ウィー", "he": "ヒー", "she": "シー", "them": "ゼム",
       "with": "ウィズ", "what": "ワット", "when": "ウェン", "where": "ウェア", "why": "ワイ", "how": "ハウ", "which": "ウィッチ",
       "who": "フー", "this": "ズィス", "that": "ザット", "these": "ズィーズ", "those": "ゾウズ", "not": "ナット", "an": "アン",
       "be": "ビー", "been": "ビン", "by": "バイ", "from": "フラム", "about": "アバウト", "so": "ソウ", "or": "オー", "but": "バット",
       "if": "イフ", "as": "アズ", "us": "アス", "me": "ミー", "him": "ヒム", "her": "ハー", "its": "イッツ", "want": "ワント",
       "going": "ゴウイング", "one": "ワン", "some": "サム", "any": "エニィ", "many": "メニィ", "much": "マッチ", "very": "ヴェリィ"}

def build(words, base):
    out = {}
    for w in sorted(words):
        lw = w.lower().replace("’", "'")
        k = FIX.get(lw) or base.get(lw)
        c = cmu(lw)
        if k and c and "*" in c and "*" not in k:
            hit = c.split("*")[1]
            for h in (hit, hit.rstrip("ーッ"), hit[:2], hit[:1]):
                if h and h in k: k = k.replace(h, "*" + h + "*", 1); break
        k = k or c
        if not k and lw.endswith("'s"): k = (base.get(lw[:-2]) or FIX.get(lw[:-2]) or cmu(lw[:-2]) or "") + "ズ" if (base.get(lw[:-2]) or FIX.get(lw[:-2]) or cmu(lw[:-2])) else None
        if k: out[lw] = k
    return out

def words_in(D):
    s = []
    for w in D["words"]:
        if w.get("t") == "文法":
            s += w["ch"]; s.append(w["q"])
        else:
            s.append(w.get("e", ""))
    toks = set()
    for x in s:
        for t in re.findall(r"[A-Za-z][A-Za-z'’]*", re.sub(r"<[^>]+>", "", x)): toks.add(t)
    return toks

MARK = "\n/* 発音カタカナ（kana.py） */\n"
def main(files):
    base = from_materials()
    # 手作りの 2026g の読みも使う
    for f in files:
        src = open(f, encoding="utf-8").read().split(MARK)[0]
        D = json.loads(subprocess.check_output(["node", "-e", "global.window={};eval(require('fs').readFileSync(process.argv[1],'utf8'));const k=Object.keys(window.DRILL)[0];console.log(JSON.stringify(window.DRILL[k]))", f]))
        for w in D["words"]:
            if w.get("e") and w.get("k"):
                ew = re.findall(r"[A-Za-z][A-Za-z'’\-]*", w["e"]); kw = [x for x in re.split(r"[ 　・]+", w["k"].strip()) if x]
                if len(ew) == len(kw):
                    for a, b in zip(ew, kw): base.setdefault(a.lower(), b)
    for f in files:
        src = open(f, encoding="utf-8").read().split(MARK)[0]
        sid = re.search(r'window\.DRILL\[\s*"([^"]+)"', src).group(1)
        D = json.loads(subprocess.check_output(["node", "-e", "global.window={};eval(require('fs').readFileSync(process.argv[1],'utf8'));const k=Object.keys(window.DRILL)[0];console.log(JSON.stringify(window.DRILL[k]))", f]))
        toks = words_in(D); km = build(toks, base)
        miss = sorted(t for t in toks if t.lower().replace("’", "'") not in km)
        open(f, "w", encoding="utf-8").write(src.rstrip() + MARK + f'window.DRILL["{sid}"].kana = ' + json.dumps(km, ensure_ascii=False) + ";\n")
        print(os.path.basename(f), "語", len(toks), "読みなし", len(miss), miss[:12])

if __name__ == "__main__":
    main(sys.argv[1:])
