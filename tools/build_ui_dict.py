"""
UI 辞書（英語 → 日本語の完全一致表）を作る。

材料:
  - tools/ui-overrides.tsv（最優先）
  - tools/overrides/*.xml の自作訳のうち、=変数= を含まない固定の文
  - tools/ui-dict-*.tsv（そのほかの UI の文の訳）
出力: TSV（1行 = 英語<TAB>日本語。改行は \\n、タブは \\t で表す）

使い方: python -I tools/build_ui_dict.py <出力ファイル>
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
VAR = re.compile(r"=[A-Za-z_][\w.\[\]#'|]*(?::[^=\n]*)?=")
JA = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff01-\uff9f]")


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "").replace("\n", "\\n")


def usable(key, val):
    if not key or not val or key == val:
        return False
    if not re.search(r"[A-Za-z]{2,}", key):  # 英字を含まないキー（記号・数字だけ）は誤爆しやすい
        return False
    if not JA.search(val):
        return False
    return True


def main():
    out = sys.argv[1]
    d = {}
    # 手で直した訳を最優先: tools/ui-overrides.tsv（英語<TAB>訳）
    fix = os.path.join(HERE, "ui-overrides.tsv")
    if os.path.exists(fix):
        for line in open(fix, encoding="utf-8"):
            line = line.rstrip("\n")
            if line and not line.startswith("#") and "\t" in line:
                k, v = line.split("\t", 1)
                d[k.replace("\\n", "\n")] = v.replace("\\n", "\n")
    # 自作訳を優先（新しい公式の訳文に合わせて作ったもの）
    for f in sorted(glob.glob(os.path.join(HERE, "overrides", "*.xml"))):
        for s in ET.parse(f).getroot().iter("string"):
            k, v = s.get("ID"), s.text or ""
            if k and not VAR.search(k) and not VAR.search(v) and usable(k, v):
                d.setdefault(k, v)
    # そのほかの UI の文の訳: tools/ui-dict-*.tsv（英語<TAB>訳）
    for f in sorted(glob.glob(os.path.join(HERE, "ui-dict-*.tsv"))):
        for line in open(f, encoding="utf-8"):
            line = line.rstrip("\n")
            if line and not line.startswith("#") and "\t" in line:
                k, v = line.split("\t", 1)
                d.setdefault(k.replace("\\n", "\n"), v.replace("\\n", "\n"))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for k, v in d.items():
            f.write(f"{esc(k)}\t{esc(v)}\n")
    print(f"UI辞書: {len(d)} 件")

if __name__ == "__main__":
    main()
