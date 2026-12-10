"""配置した翻訳 XML の仕上げ（deploy.ps1 の最後に呼ぶ）。

  - タブを除く。DLC 版は説明文の行頭の空白を削らず、タブが CP437 の 9 番（○）として表示されるため。
    行頭のタブは消し、それ以外のタブは空白にする
  - ルート要素に Lang="ja" を付ける。日本語を選んだときだけ、ベースの XML の後に読み込まれる
    （すでに Lang がある場合はそのまま）

使い方: python -I finalize_xml.py <Localization フォルダ>
"""
import os
import re
import sys

COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
ROOT_RE = re.compile(r"<(?![?!])([A-Za-z_][\w.-]*)")


def finalize(text):
    text = re.sub(r"(?m)^\t+", "", text).replace("\t", " ")
    # コメントの中の "<tag" に当たらないよう、コメントを同じ長さの空白に置き換えた写しで探す
    masked = COMMENT_RE.sub(lambda m: " " * len(m.group(0)), text)
    m = ROOT_RE.search(masked)
    if not m:
        return text, None
    end = masked.index(">", m.start())
    if re.search(r"\sLang=", masked[m.start():end]):
        return text, False
    return text[: m.end()] + ' Lang="ja"' + text[m.end():], True


def main():
    tagged = total = 0
    for dirpath, _, files in os.walk(sys.argv[1]):
        for name in files:
            if not name.lower().endswith(".xml"):
                continue
            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8-sig") as f:
                text = f.read()
            text, added = finalize(text)
            if added is None:
                sys.exit("ルート要素が見つかりません: " + path)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            total += 1
            tagged += 1 if added else 0
    print("翻訳 XML の仕上げ: %d ファイル（Lang=\"ja\" を付けたもの %d）" % (total, tagged))


if __name__ == "__main__":
    main()
