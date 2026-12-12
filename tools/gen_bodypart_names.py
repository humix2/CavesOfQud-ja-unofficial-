"""左右・上下などの付いた体の部位名（"Left Leaf"・"Lower Left Manipulator" など）の訳を作る。

ゲームは Bodies.xml の部位の説明（Description、無ければ Type）の前に Laterality の語を付けて表示する。
装備画面などは先頭大文字の形で辞書を引くので、大文字・小文字の両方を書き出す。
部位の基本名の訳は UI 辞書（tools/report/noqudjp の ui-dictionary.tsv、自作だけで作ったもの）から引き、
ui-overrides.tsv に手で書いた形（"left stem → 左の茎" など）があればそれを使う。

使い方: python -I tools/gen_bodypart_names.py <ゲームの Base フォルダ> tools/ui-dict-bodyparts.tsv
"""
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))

SIDE = {"Left": "左", "Right": "右"}
VERT = {"Upper": "上", "Lower": "下", "Mid": "中"}
FB = {"Fore": "前", "Hind": "後"}
IO = {"Inner": "内側", "Outer": "外側", "Inside": "内側", "Outside": "外側"}
# 前に直接付けて一語にする部位（左腕・前脚・左足など）
DIRECT = {"腕", "手", "足", "脚", "耳", "目"}
# 複数形の部位は、向きが付くと「両」を外す（Fore Legs → 前脚）
PLURAL_BASE = {"Legs": "脚", "Feet": "足"}


def load_tsv(path):
    d = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.rstrip("\n")
            if line and not line.startswith("#") and "\t" in line:
                k, v = line.split("\t", 1)
                d.setdefault(k, v)
    return d


def main():
    base, out = sys.argv[1], sys.argv[2]
    dic = load_tsv(os.path.join(HERE, "report", "noqudjp", "Mods", "QudJPLang", "Data", "ui-dictionary.tsv"))
    over = load_tsv(os.path.join(HERE, "ui-overrides.tsv"))
    root = ET.parse(os.path.join(base, "Bodies.xml")).getroot()
    desc = {}
    for t in list(root.iter("bodyparttype")) + list(root.iter("bodyparttypevariant")):
        desc[t.get("Type")] = t.get("Description") or t.get("Type")
    names = {}
    missing = set()
    for p in root.iter("part"):
        lat = p.get("Laterality")
        if not lat:
            continue
        d = desc.get(p.get("Type"), p.get("Type"))
        words = lat.replace(",", " ").split()
        en = " ".join(words) + " " + d
        if en.lower() in over:
            names[en] = over[en.lower()]
            continue
        ja_base = PLURAL_BASE.get(d) or dic.get(d) or dic.get(d.lower())
        if not ja_base:
            missing.add(d)
            continue
        side = "".join(SIDE[w] for w in words if w in SIDE)
        vert = "".join(VERT[w] for w in words if w in VERT)
        fb = "".join(FB[w] for w in words if w in FB)
        io = "".join(IO[w] for w in words if w in IO)
        unknown = [w for w in words if w not in SIDE and w not in VERT and w not in FB and w not in IO]
        if unknown:
            missing.add(" ".join(unknown))
            continue
        pre = side + vert + fb
        if ja_base in DIRECT and not io:
            ja = pre + ja_base
        else:
            ja = "".join(x + "の" for x in (pre, io) if x) + ja_base
        names[en] = ja
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("# 左右・上下などの付いた体の部位名（gen_bodypart_names.py で Bodies.xml から生成）\n")
        for en in sorted(names):
            f.write(f"{en}\t{names[en]}\n")
            if en.lower() != en:
                f.write(f"{en.lower()}\t{names[en]}\n")
    print(len(names), "件", "／訳の無い部位:", ", ".join(sorted(missing)) or "なし")


if __name__ == "__main__":
    main()
