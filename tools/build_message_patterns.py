"""
メッセージログ用の正規表現パターン表（ui-messages.tsv）を作る。
材料: tools/ui-messages.tsv と tools/ui-messages-*.tsv（すべて自作。-didx は DidX 系の自動生成、-free は文字列をつないだ文）。
以前は QudJP (MIT) の messages.ja.json・journal-patterns.ja.json の "patterns" も足していたが、2026-12-12 に自作だけにした
（QudJP の 654 件は、自作で拾えるもの・文字列テーブルで訳されるもの・今のゲームに無い古い形・歴史の組み立て文・QudJP 自身の訳の後を拾う形のどれか）。
出力: 1行 = 正規表現<TAB>訳文（{0} {1} … が捕捉グループ）。改行は \\n、タブは \\t。

使い方: python -I tools/build_message_patterns.py <QudJPフォルダ（使わない。呼び出しの互換のため）> <出力ファイル>
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def allow_ja_possessive(row):
    """所有格 (.+?)'s を日本語の「の」にも合わせる。
    ゲームが組み立てる所有格は GrammarPatches.cs が「ヒルの」の形にするので、's だけでは拾えない"""
    pattern, tab, ja = row.partition("\t")
    for tail in ("(?:'s|')", "'s"):
        pattern = pattern.replace("(.+?)" + tail + " ", "(.+?)(?:'s|'|の) ")
    return pattern + tab + ja


def main():
    out = sys.argv[2]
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
                rows.append(allow_ja_possessive(line))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rows) + "\n")
    print(f"メッセージのパターン: {len(rows)} 件（すべて自作）")


if __name__ == "__main__":
    main()
