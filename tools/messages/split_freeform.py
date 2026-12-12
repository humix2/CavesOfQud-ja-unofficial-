"""英文のまま出るメッセージ（extract_raw_messages.py の出力）のうち、AddPlayerMessage・EmitMessage の
自由な英文を「リテラル＋式」に分け、正規表現の素案を作る。
出力: id<TAB>正規表現<TAB>式の一覧（| 区切り）<TAB>場所
使い方: python -I split_freeform.py <raw.tsv> <出力.tsv>"""
import re, sys
from split_didx import split_args, split_plus, positional

def esc(s):
    return re.escape(s).replace("\\ ", " ")

def to_regex(expr):
    parts = split_plus(expr)
    r, exprs, lit = "", [], 0
    for p in parts:
        m = re.fullmatch(r'"((?:[^"\\]|\\.)*)"', p)
        if m:
            s = m.group(1).replace('\\"', '"').replace("\\n", "\n")
            # 先頭の色指定 &X は照合側で外れる
            r += esc(s)
            lit += len(re.sub(r"[^A-Za-z]", "", s))
        elif re.fullmatch(r"'(.)'", p):
            r += esc(p[1])
        else:
            r += "(.+?)"
            exprs.append(p)
    r = re.sub(r"(\(\.\+\?\)){2,}", "(.+?)", r)
    return r, exprs, lit

rows, seen = [], {}
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.rstrip("\n")
    if not line:
        continue
    loc, kind, call = line.split("\t", 2)
    if kind not in ("AddPlayerMessage", "EmitMessage"):
        continue
    a = positional(split_args(call[call.index("(") + 1:-1]))
    if not a:
        continue
    msg = a[0]
    if kind == "EmitMessage" and len(a) > 1 and '"' not in a[0] and '"' in a[1]:
        msg = a[1]
    if '"' not in msg:
        continue
    r, exprs, lit = to_regex(msg)
    if lit < 4 or "\n" in r:
        continue
    r = r.lstrip()
    # 先頭の &X（色指定）は外す
    r = re.sub(r"^\\&[A-Za-z]", "", r)
    key = r
    if key in seen:
        seen[key][3] += ";" + loc
        continue
    row = [None, "^" + r + "$", " | ".join(exprs), loc]
    seen[key] = row
    rows.append(row)
with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
    for i, row in enumerate(rows, 1):
        row[0] = f"F{i}"
        f.write("\t".join(row) + "\n")
print(len(rows), "通り")
