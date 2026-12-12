"""didx.tsv（DidX 系の分解）と didx_ja.tsv（述語の訳）から、メッセージのパターン（正規表現<TAB>訳）を作る。
プレイヤー版「You 動詞 …」と、他者版「（主語）動詞の三人称 …」の 2 行ずつ。"""
import re, sys

IRREG = {"are": "is", "have": "has", "do": "does", "go": "goes", "can": "can", "cannot": "cannot"}
ART = r"(?:[Tt]he |[Aa]n? |[Ss]ome )?"
OBJ = r"(?:(?:[Tt]he|[Aa]n?|[Ss]ome|your|its|his|her|their|hir) )?(.+?)"
REFL = {"yourself", "itself", "himself", "herself", "themselves", "themself", "hirself"}

def third(w):
    if w in IRREG:
        return IRREG[w]
    if re.search(r"(s|sh|ch|x|z|o)$", w):
        return w + "es"
    if re.search(r"[^aeiou]y$", w):
        return w[:-1] + "ies"
    return w + "s"

def verb_re(v, player):
    words = v.split(" ")
    if player:
        return esc(v)
    # 先頭の語を三人称に（「accidentally prick」のような副詞＋動詞は両方の語を許す）
    out = []
    for i, w in enumerate(words):
        out.append("(?:" + esc(w) + "|" + esc(third(w)) + ")")
    return " ".join(out)

def esc(s):
    return re.escape(s).replace("\\ ", " ")

def lit_re(s, slots, kind, cons=None):
    """リテラル＋{e} を正規表現に。{e} は捕捉し slots に記録"""
    parts = s.split("{e}")
    r = ""
    for i, p in enumerate(parts):
        r += esc(p)
        if i < len(parts) - 1:
            n = sum(1 for k in slots if k == "e") + 1
            r += "(" + ((cons or {}).get(n) or ".+?") + ")"
            slots.append(kind)
    return r

def build(row, player, cons=None):
    _, kind, verb, prep, obj, prep2, obj2, extra, end = row[:9]
    slots = []  # 捕捉の並び: "S" "O" "O2" "e"
    if player:
        r = "^You " + verb_re(verb, True)
    else:
        # 主語が You の文は「You …」版が受け持つ（arm など名詞にもなる動詞が「You rip a … arm out of …」を横取りしないように）
        r = "^(?!You )" + ART + "(.+?) " + verb_re(verb, False)
        slots.append("S")
    if prep:
        r += " " + lit_re(prep, slots, "e", cons)
    if obj == "O":
        r += " " + (OBJ.replace("(.+?)", "(" + cons["O"] + ")") if "O" in (cons or {}) else OBJ)
        slots.append("O")
    if prep2:
        r += " " + lit_re(prep2, slots, "e", cons)
    if obj2 == "O":
        r += " " + OBJ
        slots.append("O2")
    if extra:
        if not extra.startswith((",", ";", ".")):
            r += " "
        r += lit_re(extra, slots, "e", cons)
    r += esc(end or ".") + "$"
    return r, slots

def template(ja, slots, player):
    idx, e = {}, 0
    for i, k in enumerate(slots):
        if k == "e":
            e += 1
            idx["{%d}" % e] = "{%d}" % i
        else:
            idx["{" + k + "}"] = "{%d}" % i
    t = re.sub(r"\{(O2|O|\d+)\}", lambda m: idx.get(m.group(0), m.group(0)), ja)
    if not player:
        t = idx["{S}"] + "は" + t
    # 文末に記号がなければ「。」（自作パターンの書き方にそろえる）
    if not re.search(r"[。！？!?…」』）)]$", t):
        t += "。"
    return t

rows = {}
for line in open(sys.argv[1], encoding="utf-8"):
    p = line.rstrip("\n").split("\t")
    rows[p[0]] = p
out = ["# DidX・XDidY などで組み立てられる英文のパターン（自動生成: 動詞・前置詞・続きの文句ごと）。訳は述語だけを書いた didx の訳から"]
n = 0
for line in open(sys.argv[2], encoding="utf-8"):
    line = line.rstrip("\n")
    if not line or line.startswith("#"):
        continue
    f = line.split("\t")
    did, ja = f[0], f[1]
    cons = {}
    for c in f[2:]:
        k, v = c.split("=", 1)
        cons[int(k) if k.isdigit() else k] = v
    row = rows[did]
    for player in (True, False):
        r, slots = build(row, player, cons)
        t = template(ja, slots, player)
        if re.search(r"\{(O2|O|S|\d+)\}", t.replace("{0}", "").replace("{1}", "").replace("{2}", "").replace("{3}", "").replace("{4}", "").replace("{5}", "")):
            print("置き換え残り:", did, t)
        re.compile(r)
        out.append(r + "\t" + t)
        n += 1
open(sys.argv[3], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print(n, "行")
