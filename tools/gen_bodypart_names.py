"""左右・上下などの付いた体の部位名（"Left Leaf"・"Lower Left Manipulator" など）の訳を作る。

ゲームは Bodies.xml の部位の説明（Description、無ければ Type）の前に Laterality の語を付けて表示する。
装備画面などは先頭大文字の形で辞書を引くので、大文字・小文字の両方を書き出す。
部位の基本名の訳は UI 辞書（ゲームの Mods フォルダに配置した ui-dictionary.tsv）から引き、
ui-overrides.tsv に手で書いた形（"left stem → 左の茎" など）があればそれを使う。

使い方: python -I tools/gen_bodypart_names.py <ゲームの Base フォルダ> tools/ui-dict-bodyparts.tsv
"""
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))

SIDE = {"Left": "左", "Right": "右"}
VERT = {"Upper": "上", "Lower": "下"}
FB = {"Fore": "前", "Hind": "後"}
IO = {"Inner": "内側", "Outer": "外側", "Inside": "内側", "Outside": "外側"}
# 前に直接付けて一語にする部位（左腕・前脚・左足など）
DIRECT = {"腕", "手", "足", "脚", "耳", "目"}
# 複数形の部位は、向きが付くと「両」を外す（Fore Legs → 前脚）
PLURAL_BASE = {"Legs": "脚", "Feet": "足", "Hands": "手",
               # 辞書の訳が部位の意味でないもの（Back は画面の「戻る」）
               "Back": "背中", "Robo-Hands": "ロボハンド"}


def english_name(words, base):
    """ゲームの Laterality.WithLateralityAdjective と同じ順・つなぎ方で英語名を作り、日本語の前置きも返す。
    前後（Fore・Hind・Mid）は一語の基本名に空白なしでつなぐ（Left Fore + Foot → Left Forefoot）"""
    en, ja = [], ""
    io = ""
    for w in ("Inner", "Outer"):
        if w in words:
            en.append(w)
            io = IO[w]
    for w in ("Upper", "Lower"):
        if w in words:
            en.append(w)
    for w in ("Right", "Left"):
        if w in words:
            en.append(w)
            ja += SIDE[w]
    ja += "".join(VERT[w] for w in ("Upper", "Lower") if w in words)
    for w in ("Inside", "Outside"):
        if w in words:
            en.append(w)
            io = IO[w]
    conjoin = False
    if "Mid" in words:
        if "Fore" in words:
            en.append("Mid-Fore"); ja += "中前"
        elif "Hind" in words:
            en.append("Mid-Hind"); ja += "中後"
        else:
            en.append("Mid"); ja += "中"
        conjoin = True
    elif "Fore" in words:
        en.append("Fore"); ja += "前"; conjoin = True
    elif "Hind" in words:
        en.append("Hind"); ja += "後"; conjoin = True
    if conjoin and (" " in base or "-" in base):
        conjoin = False
    s = " ".join(en)
    s = s + base.lower() if conjoin else s + " " + base
    return s, ja, io, conjoin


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
    dic = load_tsv(os.path.join(os.path.expanduser("~"), "AppData", "LocalLow", "Freehold Games", "CavesOfQud", "Mods", "QudJPLang", "Data", "ui-dictionary.tsv"))
    over = load_tsv(os.path.join(HERE, "ui-overrides.tsv"))
    root = ET.parse(os.path.join(base, "Bodies.xml")).getroot()
    desc = {}
    for t in list(root.iter("bodyparttype")) + list(root.iter("bodyparttypevariant")):
        desc[t.get("Type")] = t.get("Description") or t.get("Type")
    # 装備欄の前置き（"Worn on" など）。変種は元の型のものを継ぐ（"" なら無し）
    prefix = {t.get("Type"): t.get("DescriptionPrefix") or "" for t in root.iter("bodyparttype")}
    for t in root.iter("bodyparttypevariant"):
        p = t.get("DescriptionPrefix")
        prefix[t.get("Type")] = p if p is not None else prefix.get(t.get("VariantOf"), "")
    names = {}
    missing = set()

    def add(en, ja, pre):
        names.setdefault(en, ja)
        if pre:
            names.setdefault(pre + " " + en, ja + "装備")

    for typ, d in desc.items():
        ja_base = PLURAL_BASE.get(d) or dic.get(d) or dic.get(d.lower())
        if ja_base and prefix.get(typ):
            add(d, ja_base, prefix[typ])
    for p in root.iter("part"):
        lat = p.get("Laterality")
        if not lat:
            continue
        typ = p.get("Type")
        d = desc.get(typ, typ)
        words = set(lat.replace(",", " ").split())
        unknown = words - set(SIDE) - set(VERT) - set(FB) - set(IO) - {"Mid"}
        if unknown:
            missing.add(" ".join(sorted(unknown)))
            continue
        en, ja_pre, io, conjoin = english_name(words, d)
        if en.lower() in over:
            add(en, over[en.lower()], prefix.get(typ))
            continue
        ja_base = PLURAL_BASE.get(d) or dic.get(d) or dic.get(d.lower())
        if not ja_base:
            missing.add(d)
            continue
        if ja_base in DIRECT and not io:
            ja = ja_pre + ja_base
        else:
            ja = "".join(x + "の" for x in (ja_pre, io) if x) + ja_base
        add(en, ja, prefix.get(typ))
    # 手ごとに付く欄（射撃武器）は、手の左右・上下を引き継ぐ（Right Missile Weapon など）。Bodies.xml の体には直接書かれていない
    lats = {p.get("Laterality") for p in root.iter("part") if p.get("Laterality")}
    for t in root.iter("bodyparttype"):
        if not t.get("ImpliedBy") or t.get("ImpliedPer") != "1":
            continue
        d = desc[t.get("Type")]
        ja_base = PLURAL_BASE.get(d) or dic.get(d) or dic.get(d.lower())
        for lat in sorted(lats):
            words = set(lat.replace(",", " ").split())
            if not ja_base or words - set(SIDE) - set(VERT) - set(FB) - set(IO) - {"Mid"}:
                continue
            en, ja_pre, io, _ = english_name(words, d)
            add(en, "".join(x + "の" for x in (ja_pre, io) if x) + ja_base, prefix.get(t.get("Type")))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("# 左右・上下などの付いた体の部位名（gen_bodypart_names.py で Bodies.xml から生成）\n")
        for en in sorted(names):
            f.write(f"{en}\t{names[en]}\n")
            if en.lower() != en:
                f.write(f"{en.lower()}\t{names[en]}\n")
    print(len(names), "件", "／訳の無い部位:", ", ".join(sorted(missing)) or "なし")


if __name__ == "__main__":
    main()
