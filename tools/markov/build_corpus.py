"""ランダムに作られる本・落書き・刺青・墓碑の文のもとにする、日本語のコーパスを自作訳から作る。

  python -I tools/markov/build_corpus.py

ゲームは LibraryCorpus.json（英文）を空白で語に分け、2 語ずつのマルコフ連鎖で文をつなぐ。
日本語のときは QudJPLang/MarkovJapanese.cs が代わりにこのファイルを読む。
材料は tools/data/ の説明文・本の自作訳（QudJP の訳は使わない）。
分かち書きは辞書を使わない簡単な規則: ひらがなの後に漢字・カタカナ・英数字が来たところで切る
（「顔から」「走査して」のような文節に近いまとまりになる）。読点はその前の語に付ける。
文末の語は「。.」のように「.」を付ける（ゲームは「.」を含む語で文を終える。表示の前に取り除く）。

出力: QudJPLang/Data/LibraryCorpus.ja.json  {"order": 2, "sentences": ["語 語 語。.", ...]}
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "tools", "data")
OUT = os.path.join(ROOT, "QudJPLang", "Data", "LibraryCorpus.ja.json")

# 地の文の多い分類（設定・技能などの説明書きは入れない）
SOURCES = ["Books", "Creatures", "Items", "Furniture", "HiddenObjects", "Walls", "Foods", "DLC",
           "ZoneTerrain", "WorldTerrain"]

HIRA = re.compile(r"[ぁ-ゟ]")
CONTENT = re.compile(r"[一-鿿々〆ヶ゠-ヿA-Za-z0-9０-９]")
ENDS = "。！？"


def clean(s):
    s = s.replace("\\n", "\n")
    s = re.sub(r"\{\{[^|{}]*\|", "", s)       # 色指定 {{X|…}} は中身だけ
    s = s.replace("}}", "")
    s = re.sub(r"=[^=\s]+=", "", s)            # =subject.T= などの変数
    s = re.sub(r"<[^>]+>", "", s)              # <p> などのタグ
    s = re.sub(r"\[\[[^\]]*\]\]", "", s)
    s = re.sub(r"[「」『』（）()\[\]\"*_~^|]", "", s)
    s = s.replace("=", "").replace(".", "．").replace(",", "、").replace("…", "……")
    s = s.replace("!", "！").replace("?", "？").replace(":", "：")
    return s


def sentences(text):
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        buf = ""
        for ch in line:
            buf += ch
            if ch in ENDS:
                yield buf.strip()
                buf = ""
        # 句点で終わらない行（見出し・箇条書き）は使わない


PARTICLES = set("のをがにはとでへもやか")


def hira_tail(s):
    """s の末尾に続くひらがなの部分"""
    i = len(s)
    while i > 0 and HIRA_ONLY.match(s[i - 1]):
        i -= 1
    return s[i:]


HIRA_ONLY = re.compile(r"[ぁ-ゟ]")


def tokenize(sent):
    tokens = []
    cur = ""
    for ch in sent:
        if ch == " " or ch == "　":
            if cur:
                tokens.append(cur)
                cur = ""
            continue
        tail = hira_tail(cur)
        # ひらがなの後に漢字・カタカナ・英数字が来たら切る。ただし送り仮名 1 字（「突き出す」の「き」）と
        # 促音で終わるもの（「まっ白」）は語の途中なので切らない
        if CONTENT.match(ch) and tail:
            if not ((len(tail) == 1 and tail not in PARTICLES and len(tail) < len(cur)) or tail.endswith("っ")):
                tokens.append(cur)
                cur = ""
        cur += ch
    if cur:
        tokens.append(cur)
    # 記号だけの語は前の語に付ける
    out = []
    for t in tokens:
        if out and not CONTENT.search(t) and not HIRA.search(t):
            out[-1] += t
        else:
            out.append(t)
    return out


def main():
    seen = set()
    result = []
    for name in SOURCES:
        path = os.path.join(DATA, name + ".tsv")
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if "\t" not in line or line.startswith("#"):
                    continue
                ja = clean(line.split("\t", 1)[1])
                for s in sentences(ja):
                    if re.search(r"[A-Za-z]{2,}", s) or not HIRA.search(s):
                        continue
                    if not (8 <= len(s) <= 120) or s in seen:
                        continue
                    toks = tokenize(s)
                    if len(toks) < 4:
                        continue
                    seen.add(s)
                    toks[-1] += "."
                    result.append(" ".join(toks))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"order": 2, "sentences": result}, f, ensure_ascii=False, indent=0)
        f.write("\n")
    print(f"{len(result)} 文 → {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
