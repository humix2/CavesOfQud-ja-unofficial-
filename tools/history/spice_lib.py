"""HistorySpice を扱う共通の処理（歴史文の日本語化で使う）。"""
import json
import os
import re
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME = r"D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud\CoQ_Data\StreamingAssets"
SPICE = os.path.join(GAME, "Base", "HistorySpice.jsonc")
EXAMPLES = os.path.join(GAME, "Base", "ExampleLanguage")

# =spice:path= / =^:path= / =^.set:path:$var= / =spice.entity:x= は別扱い
REF_RE = re.compile(r"=(spice|\^)(?:\.set)?:([A-Za-z0-9_@$.!:'-]+?)(?=[|=])")


def load_spice():
    t = open(SPICE, encoding="utf-8").read()
    t = re.sub(r"^\s*//.*$", "", t, flags=re.M)
    t = re.sub(r",(\s*[\]}])", r"\1", t)
    return json.loads(t)["spice"]


def load_strings():
    """文字列テーブルの雛形 [(Context, ID)]"""
    out = []
    for fn in ("Strings.example.xml", "Strings.appendix.example.xml"):
        p = os.path.join(EXAMPLES, fn)
        if os.path.exists(p):
            for el in ET.parse(p).getroot().iter("string"):
                out.append((el.get("Context") or "", el.get("ID")))
    return out


def get(node, path):
    for k in path:
        if isinstance(node, list):
            node = node[int(k)]
        else:
            node = node[k]
    return node


def resolve(spice, path, base=None):
    """参照の経路から、当たりうる節点 [(節点, 経路)] を返す。$x・entity@x・@x の段は全部の子に広げる"""
    segs = [s for s in path.split(".") if s]
    if base is None and segs and (segs[0].startswith("$") or "@" in segs[0]):
        return []
    cur = [(spice, [])] if base is None else [base]
    for s in segs:
        if s.startswith("!") or s.startswith("@random"):
            break
        nxt = []
        for n, p in cur:
            if not isinstance(n, dict):
                continue
            if s.startswith("$") or "@" in s or "$" in s:
                nxt.extend((v, p + [k]) for k, v in n.items())
            elif s in n:
                nxt.append((n[s], p + [s]))
        cur = nxt
    return cur


def refs_in(spice, text, ctxpath):
    """文の中の spice 参照が指す節点 [(節点, 経路, 参照の文字列)]"""
    out = []
    for m in REF_RE.finditer(text):
        kind, path = m.group(1), m.group(2).split(":")[0]
        if kind == "spice":
            res = resolve(spice, path)
        else:
            # 値の入っている並び（または文字列）の、親の辞書から見る
            parent = list(ctxpath)
            while parent and parent[-1].isdigit():
                parent = parent[:-1]
            parent = parent[:-1]
            try:
                res = resolve(spice, path, (get(spice, parent), list(parent)))
            except (KeyError, IndexError, ValueError):
                res = []
        out.extend((n, p, m.group(0)) for n, p in res)
    return out


def leaves(node, path):
    """節点の下の「葉」（文字列の並び、または文字列）を [(経路, 値)] で返す"""
    if isinstance(node, str):
        return [(path, node)]
    if isinstance(node, list):
        if all(isinstance(x, str) for x in node):
            return [(path, node)]
        out = []
        for i, x in enumerate(node):
            out.extend(leaves(x, path + [str(i)]))
        return out
    out = []
    for k, v in node.items():
        out.extend(leaves(v, path + [k]))
    return out
