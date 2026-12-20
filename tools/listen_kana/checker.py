"""英検の単語チェッカー（study/eikenN-data.js の EIKENNKANA）の熟語・連語の読みを、
実際に聞こえる音（つながる・消える・変わる）にする。変わった所は {…} で囲み、
study/eikenN.html では薄いブルーのマーカー＋太字（CSS 変数 --lk）で出す。
使い方: python3 tools/listen_kana/checker.py study/eiken2-data.js ...（何度かけても同じ結果）"""
import re, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from gen import gen_sentence

def link_value(en, val):
    if "{" in val or "（" in val or "(" in en:
        return val
    words = [w for w in en.split() if w not in ("～", "...", "～?", "～.")]
    segs = [s.strip() for s in re.split(r"／", val)]
    segs2 = []
    for s in segs:
        s = re.sub(r"\s*～.*$", "", s).strip()
        segs2.append(s)
    if len(words) != len(segs2) or len(words) < 2 or any(not s for s in segs2):
        return val
    base = [re.sub(r"[\[\]]", "", s) for s in segs2]
    out = gen_sentence(words, base)
    if "[" not in out:
        return val
    # gen の [a b] → {a b}。変わらない語は元の強勢つきの読みに戻す
    toks, i, res = re.findall(r"\[[^\]]+\]|\S+", out), 0, []
    for t in toks:
        if t.startswith("["):
            parts = t[1:-1].split()
            res.append("{" + "".join(parts) + "}"); i += len(parts)
        else:
            res.append(segs2[i]); i += 1
    new = "／".join(res)
    # 元の値の ～ 以降（「トゥ ～」など）を最後の語のあとにつけ直す
    tail = re.search(r"\s*～.*$", segs[-1])
    if tail and "～" not in new:
        new += tail.group(0)
    return new

for path in sys.argv[1:]:
    s = open(path, encoding="utf-8").read()
    m = re.search(r"(EIKEN\dKANA\s*=\s*)(\{.*?\})(;)", s, re.S)
    d = json.loads(m.group(2))
    n = 0
    for k, v in list(d.items()):
        if " " in k.strip():
            nv = link_value(k, v)
            if nv != v:
                d[k] = nv; n += 1; print(f"  {k} : {v} → {nv}")
    s = s[:m.start(2)] + json.dumps(d, ensure_ascii=False) + s[m.end(2):]
    open(path, "w", encoding="utf-8").write(s)
    print(path, "つながる読みに", n, "件")
