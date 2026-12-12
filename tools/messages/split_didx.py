"""rawmsg.tsv の DidX 系の呼び出しを、動詞・前置詞・目的語の有無・続き・文末記号に分解する。
出力: id<TAB>種類<TAB>動詞<TAB>前置詞<TAB>目的語(O/-)<TAB>前置詞2<TAB>目的語2<TAB>続き<TAB>文末<TAB>場所
続きの中のコードの式は {e} にする。"""
import re, sys

def split_args(s):
    args, depth, cur, instr, i = [], 0, "", False, 0
    while i < len(s):
        c = s[i]
        if instr:
            cur += c
            if c == "\\":
                cur += s[i + 1]; i += 1
            elif c == '"':
                instr = False
        elif c == '"':
            instr = True; cur += c
        elif c in "([{":
            depth += 1; cur += c
        elif c in ")]}":
            depth -= 1; cur += c
        elif c == "," and depth == 0:
            args.append(cur.strip()); cur = ""
        else:
            cur += c
        i += 1
    if cur.strip():
        args.append(cur.strip())
    return args

def split_plus(s):
    parts, depth, cur, instr, i = [], 0, "", False, 0
    while i < len(s):
        c = s[i]
        if instr:
            cur += c
            if c == "\\":
                cur += s[i + 1]; i += 1
            elif c == '"':
                instr = False
        elif c == '"':
            instr = True; cur += c
        elif c in "([{":
            depth += 1; cur += c
        elif c in ")]}":
            depth -= 1; cur += c
        elif c == "+" and depth == 0:
            parts.append(cur.strip()); cur = ""
        else:
            cur += c
        i += 1
    parts.append(cur.strip())
    return parts

def strval(a):
    """文字列引数を「リテラル＋{e}」に。名前付き引数・null は空"""
    if a is None:
        return ""
    a = re.sub(r"^\w+:\s*", "", a) if re.match(r"^\w+:\s", a) else a
    if a in ("null", '""'):
        return ""
    out = ""
    for p in split_plus(a):
        m = re.fullmatch(r'"((?:[^"\\]|\\.)*)"', p)
        if m:
            out += m.group(1).replace('\\"', '"')
        elif re.fullmatch(r"'(.)'", p):
            out += p[1]
        else:
            out += "{e}"
    return out

def positional(args):
    return [a for a in args if not re.match(r"^[A-Za-z_]\w*:\s", a)]

def main():
    rows = []
    for line in open(sys.argv[1], encoding="utf-8"):
        line = line.rstrip("\n")
        if not line:
            continue
        loc, kind, call = line.split("\t", 2)
        if kind not in ("DidX", "XDidY", "XDidYToZ", "DidXToY", "WDidXToYWithZ", "DidXToYWithZ"):
            continue
        inner = call[call.index("(") + 1:-1]
        a = positional(split_args(inner))
        verb = prep = obj = prep2 = obj2 = extra = end = ""
        def g(i):
            return a[i] if i < len(a) else None
        if kind == "DidX":
            verb, extra, end = strval(g(0)), strval(g(1)), strval(g(2))
        elif kind == "XDidY":
            verb, extra, end = strval(g(1)), strval(g(2)), strval(g(3))
        elif kind == "XDidYToZ":
            if g(2) is not None and (g(2).startswith('"') or g(2) == "null" or "?" in g(2) or "+" in g(2)):
                verb, prep, obj, extra, end = strval(g(1)), strval(g(2)), "O", strval(g(4)), strval(g(5))
            else:  # XDidYToZ(Actor, Verb, Object, Extra, EndMark, ...)
                verb, obj, extra, end = strval(g(1)), "O", strval(g(3)), strval(g(4))
        elif kind == "DidXToY":
            # DidXToY(verb, prep, obj, ...) と DidXToY(verb, obj, ...) がある
            if g(1) is not None and g(1).startswith('"') or g(1) == "null":
                verb, prep, obj, extra, end = strval(g(0)), strval(g(1)), "O", strval(g(3)), strval(g(4))
            else:
                verb, obj, extra, end = strval(g(0)), "O", strval(g(2)), strval(g(3))
        elif kind == "WDidXToYWithZ":
            if g(2) is not None and (g(2).startswith('"') or g(2) == "null"):
                verb, prep, obj, prep2, obj2, extra, end = strval(g(1)), strval(g(2)), "O", strval(g(4)), "O", strval(g(6)), strval(g(7))
            else:
                verb, obj, prep2, obj2, extra, end = strval(g(1)), "O", strval(g(3)), "O", strval(g(5)), strval(g(6))
        elif kind == "DidXToYWithZ":
            if g(1) is not None and (g(1).startswith('"') or g(1) == "null"):
                verb, prep, obj, prep2, obj2, extra, end = strval(g(0)), strval(g(1)), "O", strval(g(3)), "O", strval(g(5)), strval(g(6))
            else:
                verb, obj, prep2, obj2, extra, end = strval(g(0)), "O", strval(g(2)), "O", strval(g(4)), strval(g(5))
        rows.append([kind, verb, prep, obj or "-", prep2, obj2 or "-", extra, end, loc])

    # 同じ形はまとめる
    seen = {}
    for r in rows:
        k = tuple(r[:8])
        seen.setdefault(k, []).append(r[8])
    out = open(sys.argv[2], "w", encoding="utf-8", newline="\n")
    n = 0
    for k, locs in seen.items():
        n += 1
        out.write("\t".join([f"D{n}"] + list(k) + [";".join(locs)]) + "\n")
    print(len(rows), "件 →", n, "通り")


if __name__ == "__main__":
    main()
