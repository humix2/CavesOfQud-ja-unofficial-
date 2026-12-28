"""DLC「Pets of Harvest Dawn」（PetsPack1）の日本語を、ゲームが読む Lang 付き XML にする。

  python tools/petspack/gen_petspack.py [--game "<Caves of Qud のフォルダ>"]

入力: tools/petspack/ja.txt（自作訳。書き方はファイル先頭の説明）
出力: QudJPLang/Localization/ の
  PetsPack1.Objects.ja.xml   設計図の表示名・説明・撫でたときの反応など（Load="MergeIfExists"：DLC が無ければ何もしない）
  PetsPack1.Books.ja.xml     ペットの本と、ペットがしゃべる文の本（同じ ID の本を置き換える）
  Strings.PetsPack1.ja.xml   会話（英語原文 → 訳。会話は文字列テーブルで引かれる）
ゲームの DLC の XML と突き合わせ、英語に無いキー・訳していない文を表示する。
変異（Teleport To Leader）と設定項目（either / or）は訳さない: 言語ファイルの側に ID が無いと
中身の欠けた項目が新しく作られるため、DLC を持っていない人の環境を壊す。
"""
import argparse
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_GAME = r"D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud"
OUT = os.path.join(ROOT, "QudJPLang", "Localization")


def unindent(s):
    # ConversationXMLBlueprint が文字列テーブルを引く前にかける Unindent() と同じ
    return "\n".join(l.lstrip() for l in s.strip().split("\n"))


def load_ja(path):
    entries = []
    key = None
    buf = []

    def flush():
        if key is not None:
            entries.append((key, "\n".join(buf).strip("\n")))

    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("@@@ "):
                flush()
                key = line[4:].strip()
                buf = []
            elif key is None or (line.startswith("#") and not buf):
                continue
            elif line.startswith("########"):
                continue
            else:
                buf.append(line)
    flush()
    return entries


def load_english(pets_dir):
    objs = {}   # (設計図, 要素, Name, 属性) → 英語
    books = {}  # 本ID → (Title, [ページ])
    conv = {}   # 英語（Unindent 済み）→ 会話ID
    for d in sorted(glob.glob(os.path.join(pets_dir, "Freehold_Pet_*"))):
        p = os.path.join(d, "ObjectBlueprints.xml")
        if os.path.exists(p):
            for o in ET.parse(p).getroot().iter("object"):
                for el in o:
                    for k, v in el.attrib.items():
                        objs[(o.get("Name"), el.tag, el.get("Name") or "", k)] = v
        p = os.path.join(d, "Books.xml")
        if os.path.exists(p):
            for b in ET.parse(p).getroot().iter("book"):
                books[b.get("ID")] = (b.get("Title"), [unindent(pg.text or "") for pg in b.iter("page")])
        p = os.path.join(d, "Conversations.xml")
        if os.path.exists(p):
            for c in ET.parse(p).getroot().iter("conversation"):
                for el in c.iter():
                    if el.tag in ("text", "choice") and (el.text or "").strip():
                        t = unindent(el.text)
                        if t != "..." and not VAR_RE.fullmatch(t):
                            conv.setdefault(t, c.get("ID"))
    return objs, books, conv


# 訳で変数・色指定が壊れていないかを見る（=subject.T= など＝…= と {{X| の数）
VAR_RE = re.compile(r"=[A-Za-z][A-Za-z0-9_.:|]*=")


def check_vars(where, en, ja, errors):
    en_vars = set(VAR_RE.findall(en))
    for v in VAR_RE.findall(ja):
        if v not in en_vars and v not in ("=subject.T=", "=object.t=", "=name="):
            errors.append(f"{where}: 英語に無い変数 {v}")
    if ja.count("{{") - ja.count("}}") != en.count("{{") - en.count("}}"):
        errors.append(f"{where}: {{{{ と }}}} の数が合わない")


def indent_xml(el, level=0):
    pad = "\n" + "  " * level
    if len(el):
        if not (el.text or "").strip():
            el.text = pad + "  "
        for c in el:
            indent_xml(c, level + 1)
        if not (c.tail or "").strip():
            c.tail = pad
    if level and not (el.tail or "").strip():
        el.tail = pad


def write_xml(root, name):
    indent_xml(root)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n')
        f.write(ET.tostring(root, encoding="unicode"))
        f.write("\n")
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default=DEFAULT_GAME)
    a = ap.parse_args()
    pets_dir = os.path.join(a.game, "CoQ_Data", "StreamingAssets", "DLC", "PetsPack1")
    if not os.path.isdir(pets_dir):
        sys.exit(f"PetsPack1 が見つかりません: {pets_dir}")
    en_objs, en_books, en_conv = load_english(pets_dir)
    entries = load_ja(os.path.join(HERE, "ja.txt"))
    errors = []

    objects = {}  # 設計図 → {(要素, Name): {属性: 訳}}
    books = {}    # 本ID → {"title": 訳, ページ番号: 訳}
    strings = {}
    for key, ja in entries:
        parts = key.split("|", 1)
        if not ja:
            errors.append(f"訳が空: {key}")
            continue
        if parts[0] == "O":
            bp, tag, name, attr = parts[1].split("|")
            en = en_objs.get((bp, tag, name, attr))
            if en is None:
                errors.append(f"英語に無い属性: {key}")
                continue
            if "\n" in ja:
                errors.append(f"属性の訳に改行がある: {key}")
            check_vars(key, en, ja, errors)
            objects.setdefault(bp, {}).setdefault((tag, name), {})[attr] = ja
        elif parts[0] == "B":
            bid, which = parts[1].split("|")
            if bid not in en_books:
                errors.append(f"英語に無い本: {key}")
                continue
            title, pages = en_books[bid]
            if which == "title":
                books.setdefault(bid, {})["title"] = ja
            else:
                n = int(which)
                if n >= len(pages):
                    errors.append(f"英語に無いページ: {key}")
                    continue
                check_vars(key, pages[n], ja, errors)
                books.setdefault(bid, {})[n] = ja
        elif parts[0] == "C":
            en = parts[1].replace("⏎", "\n")
            if en not in en_conv:
                errors.append(f"英語に無い会話の文: {en[:60]!r}")
                continue
            if en in strings and strings[en] != ja:
                errors.append(f"同じ文に別の訳: {en[:60]!r}")
            check_vars(key[:60], en, ja, errors)
            strings[en] = ja
        else:
            errors.append(f"見出しの形が違う: {key}")

    # 訳していないもの
    todo = []
    for (bp, tag, name, attr), v in en_objs.items():
        want = (tag == "part" and (name, attr) in (
                    ("Render", "DisplayName"), ("Description", "Short"), ("Fetches", "SniffMessage"),
                    ("Fetches", "FetchMessage"), ("Preacher", "Prefix"), ("Preacher", "Frozen"),
                    ("CannotBeInfluenced", "Messages"))) \
            or (tag == "tag" and name in ("PetResponse", "SpecialPetResponse") and attr == "Value")
        if want and attr not in objects.get(bp, {}).get((tag, name), {}):
            todo.append(f"設計図 {bp} {tag}[{name}].{attr} = {v[:50]}")
    for bid, (title, pages) in en_books.items():
        got = books.get(bid, {})
        if title and title != bid and "title" not in got:
            todo.append(f"本 {bid} の題")
        for n in range(len(pages)):
            if n not in got:
                todo.append(f"本 {bid} の {n} ページ")
    for en in en_conv:
        if en not in strings:
            todo.append(f"会話 {en_conv[en]}: {en[:60]!r}")

    root = ET.Element("objects", {"Lang": "ja", "Encoding": "utf-8"})
    for bp, els in objects.items():
        o = ET.SubElement(root, "object", {"Name": bp, "Load": "MergeIfExists"})
        for (tag, name), attrs in els.items():
            ET.SubElement(o, tag, {"Name": name, **attrs})
    p1 = write_xml(root, "PetsPack1.Objects.ja.xml")

    # 訳が当たる前に仲間になったペットは、英語の名前と説明がセーブに残っている。表示のときに直すための対応表（HardCodedText.cs）
    with open(os.path.join(ROOT, "QudJPLang", "Data", "petspack-saved.tsv"), "w", encoding="utf-8", newline="\n") as f:
        for bp, els in objects.items():
            for (tag, name), attrs in els.items():
                for attr, ja in attrs.items():
                    en = en_objs[(bp, tag, name, attr)]
                    if (name, attr) in (("Render", "DisplayName"), ("Description", "Short")) and en != ja:
                        f.write(f"{en}\t{ja}\n")

    root = ET.Element("books", {"Lang": "ja", "Encoding": "utf-8"})
    for bid, got in books.items():
        attrs = {"ID": bid}
        if "title" in got:
            attrs["Title"] = got["title"]
        elif en_books[bid][0]:
            attrs["Title"] = en_books[bid][0]
        b = ET.SubElement(root, "book", attrs)
        for n in range(len(en_books[bid][1])):
            pg = ET.SubElement(b, "page")
            pg.text = "\n" + got.get(n, en_books[bid][1][n]) + "\n"
    p2 = write_xml(root, "PetsPack1.Books.ja.xml")

    root = ET.Element("strings", {"Lang": "ja", "Encoding": "utf-8"})
    for en, ja in strings.items():
        s = ET.SubElement(root, "string", {"ID": en})
        s.text = ja
    p3 = write_xml(root, "Strings.PetsPack1.ja.xml")

    print(f"設計図 {len(objects)} 件 / 本 {len(books)} 冊 / 会話の文 {len(strings)} 件")
    for p in (p1, p2, p3):
        print("  " + os.path.relpath(p, ROOT))
    for t in todo:
        print("未訳: " + t)
    for e in errors:
        print("エラー: " + e)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
