"""生成した文字列テーブル（Strings.ja.xml）を検査する。

  UNKNOWN_VAR  訳にあって ID に無い変数（根の名前で比べる。打ち間違いはゲームでエラー表示になる）
  MARKUP       色指定 {{ と }} の数が ID と訳で違う（警告のみ）
  ENGLISH      訳に英単語（小文字 3 文字以上）が残っている
  SHORT        変数なし・3 語以下の短い UI 文字列（文脈なしで誤訳しやすいので目で確かめる用。--short のときだけ）

使い方: python -I check_strings_ja.py <Strings.ja.xml> [--short]
問題があれば一覧を出し、UNKNOWN_VAR があれば終了コード 1。
"""
import re
import sys
import xml.etree.ElementTree as ET

VAR_RE = re.compile(r"=[^=\s][^=]*?=")
MARKUP_RE = re.compile(r"(\{\{[^|{}]+\||\}\})")
# 訳に英語のまま残ってよい語（単位・略号・固有の表記）
ALLOW = {"sp", "mb", "lbs", "vs", "xp", "hp", "av", "dv", "ma", "mod", "mods", "qud", "caves", "of", "diaspora", "freehold", "games"}


def root(v):
    """=subject.the.name's:withTitles|color:W= → subject"""
    return re.split(r"[.:|#']", v.strip("="), maxsplit=1)[0]


def main():
    path = sys.argv[1]
    show_short = "--short" in sys.argv
    bad = 0
    for el in ET.parse(path).getroot().iter("string"):
        ctx, sid, val = el.get("Context") or "", el.get("ID"), el.get("Value")
        if val is None:
            val = el.text or ""
        id_roots = {root(v) for v in VAR_RE.findall(sid)}
        # =subject.ternaryVerb#positive:gain:lose= の positive も引数（ゲームが SetArgument で渡す）
        id_roots |= {m for v in VAR_RE.findall(sid) for m in re.findall(r"#(\w+)", v)}
        unknown = sorted({v for v in VAR_RE.findall(val) if root(v) not in id_roots})
        if unknown:
            print("UNKNOWN_VAR\t%s\t%s\t%s\t%s" % (ctx, sid, val, " ".join(unknown)))
            bad += 1
        if sid.count("{{") != val.count("{{") or sid.count("}}") != val.count("}}"):
            print("MARKUP\t%s\t%s\t%s" % (ctx, sid, val))  # 警告のみ（訳で色を足す・外すことはある）
        bare = re.sub(r"<[^>]*>", "", MARKUP_RE.sub("", VAR_RE.sub("", val)))
        words = [w for w in re.findall(r"[A-Za-z]{3,}", bare) if w.lower() not in ALLOW and not w.isupper()]
        if words and re.search(r"[぀-ヿ一-鿿]", val):
            print("ENGLISH\t%s\t%s\t%s\t%s" % (ctx, sid, val, " ".join(words)))
        if show_short and not VAR_RE.search(sid) and len(sid.split()) <= 3:
            print("SHORT\t%s\t%s\t%s" % (ctx, sid, val))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
