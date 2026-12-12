"""
メッセージログ用の正規表現パターン表（ui-messages.tsv）を作る。
材料: tools/ui-messages.tsv と tools/ui-messages-*.tsv（自作・優先。-didx は DidX 系の自動生成）と、QudJP (MIT) の Localization/Dictionaries/messages.ja.json・journal-patterns.ja.json の "patterns"。
出力: 1行 = 正規表現<TAB>訳文（{0} {1} … が捕捉グループ）。改行は \\n、タブは \\t。

使い方: python -I tools/build_message_patterns.py <QudJPフォルダ> <出力ファイル>
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def esc(s):
    return s.replace("\t", "\\t").replace("\r", "").replace("\n", "\\n")


def main():
    qudjp, out = sys.argv[1], sys.argv[2]
    rows = []
    # 手書きの ui-messages.tsv を先に、自動生成などの ui-messages-*.tsv をその後に（名前順）。
    # ただし -didx は動詞ごとの汎用の形で、具体的な文を横取りしやすいので最後に
    extra = sorted(glob.glob(os.path.join(HERE, "ui-messages-*.tsv")), key=lambda p: (p.endswith("-didx.tsv"), p))
    owns = [os.path.join(HERE, "ui-messages.tsv")] + extra
    for own in owns:
        if not os.path.exists(own):
            continue
        for line in open(own, encoding="utf-8"):
            line = line.rstrip("\n")
            if line and not line.startswith("#") and "\t" in line:
                rows.append(line)
    n_own = len(rows)
    # messages.ja.json（メッセージ全般）と journal-patterns.ja.json（ジャーナル・場所の発見など）
    for name in ("messages.ja.json", "journal-patterns.ja.json"):
        path = os.path.join(qudjp, "Localization", "Dictionaries", name)
        if not os.path.exists(path):
            print(f"見つからないので飛ばします: {name}")
            continue
        j = json.load(open(path, encoding="utf-8"))
        for p in j.get("patterns", []):
            pat, tpl = p.get("pattern"), p.get("template")
            if isinstance(pat, str) and isinstance(tpl, str) and pat and "\t" not in pat and "\n" not in pat:
                rows.append(pat + "\t" + esc(tpl))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rows) + "\n")
    print(f"メッセージのパターン: {len(rows)} 件（自作 {n_own} 件 + QudJP {len(rows) - n_own} 件）")


if __name__ == "__main__":
    main()
