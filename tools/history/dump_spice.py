"""歴史文が使う HistorySpice の語彙を、参照元つきで書き出す（訳す作業台）。

歴史の雛形（文字列テーブルのうち歴史・村の歴史・遺物などの文脈）と、逆コンパイルした歴史のコードの
Expand("spice....") から参照をたどり、届く語の並びを全部出す。

出力の形（訳はこの形で tools/history/ja/*.txt に書く。gen_history_spice.py が読む）:
  @@@ elements.glass.practices
  # 参照元の例
  英語の値（1 行 1 つ）

使い方: python -I tools/history/dump_spice.py <逆コンパイルのフォルダ> <出力.txt> [すでに訳した経路を省く: 1]
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spice_lib import load_spice, load_strings, refs_in, leaves, resolve  # noqa: E402

HIST_CTX = re.compile(r"Histor|Gospel|gospel|Mural|mural|Inscription|inscription|cognomen|Sultan|Resheph|Region|"
                      r"Relic|Heirloom|Worship|Tomb|Accomplishment", re.I)
SKIP_CTX = re.compile(r"Quest|Cook|Recipe|Tombstone|Settlements|Golem|Dimension", re.I)
# 歴史を作るコード
CODE_DIRS = ["XRL.Annals"]
CODE_FILES = ["RelicGenerator.cs", "VillageCoda.cs", "OpeningStory.cs"]
EXPAND_RE = re.compile(r'Expand\((?:[A-Za-z_.]+, )?"(spice\.[^"]+)"(?:, ([^,()]+(?:\([^)]*\))?))?(?:, "([^"]+)")?\)')


def code_refs(decomp):
    files = []
    for d in CODE_DIRS:
        files += glob.glob(os.path.join(decomp, d, "*.cs"))
    for f in CODE_FILES:
        files += glob.glob(os.path.join(decomp, "**", f), recursive=True)
    out = []
    for f in files:
        for line in open(f, encoding="utf-8"):
            for m in EXPAND_RE.finditer(line):
                path = m.group(1)[len("spice."):]
                if m.group(2):
                    path += ".$x"
                if m.group(3):
                    path += "." + m.group(3)
                out.append((os.path.basename(f), path))
    return out


def main():
    decomp, out_path = sys.argv[1], sys.argv[2]
    spice = load_spice()
    users = collections.defaultdict(list)  # 葉の経路 → 参照元の説明
    queue = []

    def push(text, ctxpath, label):
        for node, path, ref in refs_in(spice, text, ctxpath):
            queue.append((node, path, "%s: %s" % (label, text if len(text) < 160 else text[:160] + "…")))

    for ctx, sid in load_strings():
        if HIST_CTX.search(ctx) and not SKIP_CTX.search(ctx):
            push(sid, [], "[" + ctx + "]")
    for fn, path in code_refs(decomp):
        for node, p in resolve(spice, path):
            queue.append((node, p, "{%s} Expand(%s)" % (fn, path)))
    seen = set()
    while queue:
        node, path, label = queue.pop()
        for lp, val in leaves(node, path):
            key = ".".join(lp)
            if len(users[key]) < 4 and label not in users[key]:
                users[key].append(label)
            if key in seen:
                continue
            seen.add(key)
            vals = val if isinstance(val, list) else [val]
            for i, v in enumerate(vals):
                push(v, lp + ([str(i)] if isinstance(val, list) else []), ".".join(lp))
    keys = sorted(seen)
    total = 0
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        for key in keys:
            node = spice
            for k in key.split("."):
                node = node[int(k)] if isinstance(node, list) else node[k]
            vals = node if isinstance(node, list) else [node]
            total += len(vals)
            f.write("@@@ %s%s\n" % (key, "" if isinstance(node, list) else "  (文字列)"))
            for u in users[key]:
                f.write("# %s\n" % u)
            for v in vals:
                f.write(v + "\n")
            f.write("\n")
    tops = collections.Counter()
    for key in keys:
        node = spice
        for k in key.split("."):
            node = node[int(k)] if isinstance(node, list) else node[k]
        tops[key.split(".")[0]] += len(node) if isinstance(node, list) else 1
    print("並び %d、語 %d" % (len(keys), total))
    print(", ".join("%s %d" % kv for kv in tops.most_common()))


if __name__ == "__main__":
    main()
