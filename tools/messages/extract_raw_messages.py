"""逆コンパイルしたソースから、英文のままログに出るメッセージの呼び出しを抜き出す。
対象: AddPlayerMessage / EmitMessage / XDidY / XDidYToZ / WDidXToYWithZ / DidX / DidXToY
除外: ExpectMessage を渡しているもの、_T( / _S( / AssertLocalizationMatch を含むもの、文字列リテラルが無いもの
"""
import os, re, sys
root = sys.argv[1]
out = sys.argv[2]
# 文字列テーブルの文脈名。呼び出しにこれと同じ文字列があれば ExpectMessage（訳は文字列テーブルから出る）
import glob, html as _h
CTX = set()
for f in glob.glob(os.path.join(sys.argv[3], "Strings*.example.xml")):
    for m in re.finditer(r'Context="([^"]*)"', open(f, encoding="utf-8").read()):
        CTX.add(_h.unescape(m.group(1)))
NAMES = r"(?:AddPlayerMessage|EmitMessage|XDidY|XDidYToZ|WDidXToYWithZ|DidX|DidXToY|DidXToYWithZ)"
call_re = re.compile(r"\b(" + NAMES + r")\s*\(")
rows = []
for dp, dn, fn in os.walk(root):
    for f in fn:
        if not f.endswith(".cs"):
            continue
        p = os.path.join(dp, f)
        src = open(p, encoding="utf-8", errors="replace").read()
        for m in call_re.finditer(src):
            # 定義そのもの（public void XDidY(...)）は飛ばす
            line_start = src.rfind("\n", 0, m.start()) + 1
            head = src[line_start:m.start()]
            if re.search(r"\b(void|bool|static|public|private|protected)\b[^=(]*$", head):
                continue
            # 対応する ) まで
            i, depth, instr = m.end(), 1, False
            while i < len(src) and depth:
                c = src[i]
                if instr:
                    if c == "\\":
                        i += 1
                    elif c == '"':
                        instr = False
                else:
                    if c == '"':
                        instr = True
                    elif c == "(":
                        depth += 1
                    elif c == ")":
                        depth -= 1
                i += 1
            call = src[m.start():i]
            if "ExpectMessage" in call or re.search(r"_T\(|_S\(|AssertLocalizationMatch|InlineLocalizationMatch", call):
                continue
            # 文脈名を位置引数で渡し、直後の文で _T(...) の訳を出すもの（英文は捨てられる）
            nxt = src[i:i + 600]
            semi = nxt.find(";")
            after = nxt[semi + 1:] if semi >= 0 else ""
            if re.match(r"\s*(?:\w+\s+\w+\s*=\s*)?(?:[\w.<>]+\.)?_T\(", after) or re.match(r"\s*(?:ReplaceBuilder\s+\w+\s*=\s*)?(?:XRL\.Language\.)?Strings\._T\(", after):
                continue
            if '"' not in call:
                continue
            lits = re.findall(r'"((?:[^"\\]|\\.)*)"', call)
            if any(s in CTX for s in lits):
                continue
            if not any(re.search(r"[A-Za-z]{3}", s) for s in lits):
                continue
            ln = src.count("\n", 0, m.start()) + 1
            rel = os.path.relpath(p, root)
            rows.append(f"{rel}:{ln}\t{m.group(1)}\t" + re.sub(r"\s+", " ", call))
rows.sort()
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
print(len(rows))
