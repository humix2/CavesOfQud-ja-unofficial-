"""比較表（tools/report/compare.html）から、指定ファイルの未訳・英語のままの原文を重複なしで書き出す。
手訳の TSV（tools/data/<名前>.tsv）を作るときの下書き用。

  python tools/dump_untranslated.py <compare.html> <ファイル名（例: Statistics）> [出力 TSV]

出力: 原文<TAB>（空）<TAB>場所・項目（参考）。改行は \\n にする。"""
import json
import re
import sys


def main():
    page, name = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else None
    text = open(page, encoding="utf-8").read()
    m = re.search(r"const D=(\[.*?\]), S=", text, re.S)
    rows = json.loads(m.group(1).replace("<\\/", "</"))
    seen = {}
    for f, p, k, en, ja, st in rows:
        if f != name or st == "訳あり":
            continue
        seen.setdefault(en, f"{p} {k}")
    lines = [f"{en.replace(chr(10), chr(92) + 'n')}\t\t{where}" for en, where in seen.items()]
    if out:
        with open(out, "w", encoding="utf-8", newline="\n") as fo:
            fo.write("\n".join(lines) + "\n")
    else:
        sys.stdout.write("\n".join(lines) + "\n")
    print(f"{name}: {len(lines)} 件", file=sys.stderr)


if __name__ == "__main__":
    main()
