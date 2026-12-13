"""歴史文の HistorySpice を日本語にする。

入力:
  tools/history/ja/*.txt  語彙の訳。dump_spice.py の出力と同じ書式（@@@ 経路 のあとに 1 行 1 語。# は注記）。
                          英語の並びを丸ごと置き換える（数は英語と違ってよい）。「(文字列)」の経路は 1 行だけ書く。
  tools/strings/strings-ja-*.tsv  歴史の雛形の訳（どの語彙が日本語の雛形から届くかを調べるのに使う）

出力:
  QudJPLang/historyspice.history.ja.json   "lang":"ja" の上書き（並びごとに「キー=」で置き換え）
  QudJPLang/Localization/RelicTypes.ja.xml  遺物の種類の語（日本語）→ 種類（LongBlade など）の対応。
                                            ゲームは items.types・itemTypes の語で遺物の形を決める（RelicGenerator.TypeMap）

検査（どれかがあれば終了コード 1）:
  - 訳の経路が英語の HistorySpice に無い
  - 訳の中の spice 参照が、上書き後の HistorySpice で解決できない
  - 日本語の雛形・歴史のコードから届く並びに、英語のまま残っているものがある（--allow-english で警告のみ）

使い方: python -I tools/history/gen_history_spice.py <逆コンパイルのフォルダ> [--allow-english] [--todo 未訳一覧.txt]
"""
import collections
import copy
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spice_lib import ROOT, load_spice, load_strings, refs_in, leaves, resolve, get  # noqa: E402
from dump_spice import HIST_CTX, SKIP_CTX, code_refs  # noqa: E402

JA_DIR = os.path.join(ROOT, "tools", "history", "ja")
OUT_JSON = os.path.join(ROOT, "QudJPLang", "historyspice.history.ja.json")
OUT_RELIC = os.path.join(ROOT, "QudJPLang", "Localization", "RelicTypes.ja.xml")
OTHER_JSON = [os.path.join(ROOT, "QudJPLang", f) for f in ("historyspice.ja.json", "historyspice.village.ja.json")]
STRINGS = os.path.join(ROOT, "tools", "strings")

# 英語のまま残してよい並び（識別子として使われる・画面に出ない）
KEEP_ENGLISH = [
    r"\.@types$", r"@professions$", r"_staticfailureredirect$", r"_failureredirect$",
    r"^pronouns\.", r"^extradimensional\.cultSymbols", r"^digits$",
    # 英語の名前の型だけで使う冠詞・前置詞と内部の識別名（日本語の型では使わない）
    r"\.(nameArticle|titleArticle|of)$", r"^history\.regions\.organizingPrinciple\.profession\.name$",
    # 村の政体の識別名（villages.mayorTemplate.<これ> を引く）
    r"\.@mayorTemplate$",
    # 料理レシピの名づけと共用（村の名物料理は jaHistory.dishes に別に置く）
    r"^cooking\.recipeNames\.",
    # 喰らう者の墓の銘板（マルコフ連鎖の英文と組み合わさるので英語のまま）
    r"^tombstones\.cryptPlaque\.",
]


def load_ja():
    """{経路: [訳] または 文字列}"""
    out = {}
    for f in sorted(glob.glob(os.path.join(JA_DIR, "*.txt"))):
        key, vals, is_str = None, [], False
        for raw in open(f, encoding="utf-8"):
            line = raw.rstrip("\r\n")
            if line.startswith("@@@ "):
                if key:
                    out[key] = vals[0] if is_str else vals
                head = line[4:].strip()
                is_str = head.endswith("(文字列)")
                key, vals = head.replace("(文字列)", "").strip(), []
                if key in out:
                    print("同じ経路が二度ある: %s (%s)" % (key, os.path.basename(f)))
                continue
            if not line.strip() or line.startswith("#"):
                continue
            vals.append(line)
        if key:
            out[key] = vals[0] if is_str else vals
    return out


def set_path(tree, path, value):
    node = tree
    for k in path[:-1]:
        if isinstance(node, list):
            node = node[int(k)]
        else:
            node = node.setdefault(k, {})  # jaHistory.* のように本体にない経路も作る
    if isinstance(node, list):
        node[int(path[-1])] = value
    else:
        node[path[-1]] = value


def override_tree(ja):
    """上書きの JSON（並びの親までは辞書をたどり、葉は「キー=」）"""
    root = {}
    for key, val in ja.items():
        parts = key.split(".")
        node = root
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1] + "="] = val
    return root


def merged_spice(spice, ja):
    m = copy.deepcopy(spice)
    for f in OTHER_JSON:
        if os.path.exists(f):
            merge(m, json.load(open(f, encoding="utf-8"))["spice"])
    for key, val in ja.items():
        set_path(m, key.split("."), val)
    return m


def merge(root, mod):
    for k, v in mod.items():
        if k.endswith("="):
            root[k[:-1]] = v
        elif k in root and isinstance(v, dict) and isinstance(root[k], dict):
            merge(root[k], v)
        elif k in root and isinstance(v, list) and isinstance(root[k], list):
            root[k].extend(v)
        else:
            root[k] = v


def ja_templates():
    """歴史の雛形の、ゲームが使う文（訳があれば訳、無ければ英文）"""
    ctx_dict, id_dict = {}, {}
    for f in sorted(glob.glob(os.path.join(STRINGS, "strings-ja-*.tsv"))):
        for line in open(f, encoding="utf-8"):
            line = line.rstrip("\r\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            if line.startswith("@") and line.count("\t") >= 2:
                ctx, en, ja = line[1:].split("\t", 2)
                ctx_dict.setdefault((ctx, en), ja)
            else:
                en, ja = line.split("\t", 1)
                id_dict.setdefault(en, ja)
    out = []
    for ctx, sid in load_strings():
        if HIST_CTX.search(ctx) and not SKIP_CTX.search(ctx):
            out.append((ctx, ctx_dict.get((ctx, sid)) or id_dict.get(sid) or sid))
    return out


LATIN = re.compile(r"[A-Za-z]{2,}")
JA_CACHE = {}


def english_left(val):
    """参照・変数を除いて英字が残っているか"""
    t = re.sub(r"=[^=\s][^=]*?=", "", val)
    return bool(LATIN.search(t))


def main():
    decomp = sys.argv[1]
    allow_english = "--allow-english" in sys.argv
    todo_path = sys.argv[sys.argv.index("--todo") + 1] if "--todo" in sys.argv else None
    spice = load_spice()
    ja = load_ja()
    JA_CACHE.update(ja)
    errors = []
    for key in ja:
        try:
            orig = get(spice, key.split("."))
        except (KeyError, IndexError, ValueError):
            if not key.startswith("jaHistory."):  # 日本語のためだけに足す並び
                errors.append("英語に無い経路: " + key)
            continue
        if isinstance(orig, str) != isinstance(ja[key], str):
            errors.append("文字列と並びの別が英語と違う: " + key)
    m = merged_spice(spice, ja)

    # 日本語の雛形とコードから届く並び
    queue, seen, users = [], set(), collections.defaultdict(list)

    def push(text, ctxpath, label):
        for node, path, ref in refs_in(m, text, ctxpath):
            queue.append((node, path, label))
        # 解決できない参照
        for mm in re.finditer(r"=(spice|\^)(?:\.set)?:([A-Za-z0-9_@$.!:'-]+?)(?=[|=])", text):
            first = mm.group(2).split(".")[0]
            if "@" in first or first.startswith("$") or first.startswith("entity"):
                continue
            if not refs_in(m, mm.group(0) + "=", ctxpath):
                errors.append("解決できない参照 %s=（%s）" % (mm.group(0), label))

    for ctx, text in ja_templates():
        push(text, [], "[" + ctx + "]")
    for fn, path in code_refs(decomp):
        for node, p in resolve(m, path):
            queue.append((node, p, "{%s}" % fn))
    while queue:
        node, path, label = queue.pop()
        for lp, val in leaves(node, path):
            key = ".".join(lp)
            if len(users[key]) < 3 and label not in users[key]:
                users[key].append(label)
            if key in seen:
                continue
            seen.add(key)
            vals = val if isinstance(val, list) else [val]
            for i, v in enumerate(vals):
                push(v, lp + ([str(i)] if isinstance(val, list) else []), key)

    # 英語のまま届く並び（訳した並びの親を共有していても、訳が無い並び）
    left = []
    for key in sorted(seen):
        if any(re.search(p, key) for p in KEEP_ENGLISH):
            continue
        val = get(m, key.split("."))
        vals = val if isinstance(val, list) else [val]
        if any(english_left(v) for v in vals):
            left.append(key)
    total = sum(len(get(spice, k.split("."))) if isinstance(get(spice, k.split(".")), list) else 1 for k in left)

    # 出力
    data = {"lang": "ja", "spice": override_tree(ja)}
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    write_relic_types(spice, m)

    if todo_path:
        with open(todo_path, "w", encoding="utf-8", newline="\n") as f:
            for key in left:
                val = get(spice, key.split("."))
                f.write("@@@ %s%s\n" % (key, "" if isinstance(val, list) else "  (文字列)"))
                for u in users[key]:
                    f.write("# %s\n" % u)
                for v in (val if isinstance(val, list) else [val]):
                    f.write(v + "\n")
                f.write("\n")
    for e in errors:
        print(e)
    print("訳した並び %d、届く並び %d、英語のまま届く並び %d（%d 語）" % (len(ja), len(seen), len(left), total))
    if errors or (left and not allow_english):
        sys.exit(1)


# 遺物の種類: 英語の語 → 種類（Relics.xml の relictypemapping）。items.types で選んだ語が遺物の形を決める
def write_relic_types(spice, m):
    base = os.path.join(r"D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud\CoQ_Data\StreamingAssets",
                        "Base", "Relics.xml")
    import xml.etree.ElementTree as ET
    root = ET.parse(base).getroot()
    types = [el.get("Name") for el in root.iter("relictype")]
    en_map = {el.get("Name").lower(): el.get("Type") for el in root.iter("relictypemapping")}
    pairs = {}
    # 訳した並びのうち、英語の語が対応表にあるもの（items.weapons・professions.*.items など）を位置で対応させる
    for key, ja in JA_CACHE.items():
        if not isinstance(ja, list):
            continue
        try:
            en = get(spice, key.split("."))
        except (KeyError, IndexError, ValueError):
            continue  # 本体にない経路（jaHistory.*）
        if not isinstance(en, list):
            continue
        hits = [e for e in en if e.lower() in en_map]
        if not hits:
            continue
        if len(en) != len(ja):
            print("遺物の種類の語を含む並びは英語と同じ数で訳すこと: %s" % key)
            sys.exit(1)
        # 「=spice:numbers.!random=-sided die」は数の語ごとに広げる（英語と訳の numbers を位置で対応）
        num_ref = "=spice:numbers.!random="
        pairs_in = []
        for e, j in zip(en, ja):
            if num_ref in e and num_ref in j:
                pairs_in += [(e.replace(num_ref, ne), j.replace(num_ref, nj))
                             for ne, nj in zip(spice["numbers"], m["numbers"])]
            else:
                pairs_in.append((e, j))
        for e, j in pairs_in:
            t = en_map.get(e.lower())
            if t and j != e:
                if pairs.get(j, t) != t:
                    print("同じ訳語が別の遺物の種類に当たる: %s（%s / %s）" % (j, pairs[j], t))
                    sys.exit(1)
                pairs[j] = t
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             "<!-- tools/history/gen_history_spice.py が作る。日本語の遺物の種類の語 → 遺物の種類（手で直さない） -->",
             '<relics Lang="ja" Encoding="utf-8">', "  <relictypes>"]
    lines += ['    <relictype Name="%s" />' % t for t in types]
    lines += ["  </relictypes>", "  <relictypemappings>"]
    lines += ['    <relictypemapping Name="%s" Type="%s" />' % (w, t) for w, t in sorted(pairs.items())]
    lines += ["  </relictypemappings>", "</relics>", ""]
    with open(OUT_RELIC, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
