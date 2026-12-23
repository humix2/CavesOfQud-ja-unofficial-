"""
言語パック（QudJPLang）のデータ XML と会話の訳を作る（deploy.ps1 が呼ぶ）。

入力:
  - ゲームの StreamingAssets/Base/ExampleLanguage/*.example.xml  (翻訳対象の一覧。訳文は "▶英語")
  - ゲームの StreamingAssets/Base/Conversations.xml など         (会話の英語原文)
  - tools/data/*.tsv・tools/conv・tools/overrides/*.xml          (自作の訳)
  - UI 辞書（tools/build_ui_dict.py の出力）

使い方: python -I tools/build_ja.py --pack-in <会話> --pack-out <出力先> --pack-report <集計.tsv> [--game <Base>] [--pack-ui-dict <辞書.tsv>]
"""
import argparse
import copy
import glob
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # リポジトリのルート（tools/overrides・tools/report）

DEFAULT_GAME = r"D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud\CoQ_Data\StreamingAssets\Base"

MARK = "\u25b6"  # ▶ 見本ファイルで訳文を示す印
JA = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff01-\uff9f]")
# 生成しないファイル
#  - Naming: 照合が順番頼みで不安定
#  - Relics: Name は画面に出ず、HistorySpice の品物の種類の語（英語のまま）を遺物の種類に
#    当てはめる見出し。HistorySpice を訳さない限り英語のままでなければ一致しない
SKIP_DATA = {"Naming.example.xml", "Relics.example.xml"}


def has_ja(s):
    return bool(s) and bool(JA.search(s))


def hand_ok(english, s):
    """手訳は英字だけでも、原文と違えば採る（"Hit Points" → "HP"、"+2 DV" → "DV+2" など）"""
    return has_ja(s) or (bool(s) and s != english)


# 引数（: や | の後ろ）は空白を含むことがある（=reflected.if:via reflected damage=）
VAR = re.compile(r"=[A-Za-z_][^=\s:|]*(?:[:|][^=\n]*)?=")
REJECTED = []  # 変数が壊れていて採用しなかった訳


# 旧バージョン向けの書式・全角化で壊れた変数
BROKEN = re.compile(r"＝[A-Za-z_.']+＝|<spice|\*\w*Name\*|\*[A-Za-z]+\*")


OLD_BRACE = re.compile(r"(?<!\{)\{[A-Za-z_][A-Za-z_0-9]*\}(?!\})")


def var_names(s):
    # =ifplayerplural:君たち:そなた= のように引数は訳されることがあるので名前部分だけ比べる
    return {re.split(r"[:|]", t.strip("="))[0] for t in VAR.findall(s)}


def vars_ok(english, japanese, where=""):
    """訳文の変数が今のゲームで使えるか。
    代名詞などの変数を日本語で省くのは自然なので許可し、
    全角化・旧書式・英語原文に無い変数を含む訳だけを不採用にする。"""
    english = english or ""
    japanese = japanese or ""
    bad = False
    if BROKEN.search(japanese) and not BROKEN.search(english):
        bad = True
    elif set(OLD_BRACE.findall(japanese)) - set(OLD_BRACE.findall(english)):
        bad = True  # 今のゲームでは値が入らない {name} 形式の変数
    else:
        extra = var_names(japanese) - var_names(english)
        # =subject.Does:slip= を日本語の語順にするため =subject.T= と書くように、
        # 英文に同じ対象（subject. など）の変数があれば別の形で使ってよい
        roots = {n.split(".")[0] for n in var_names(english) if "." in n}
        if any(not ("." in n and n.split(".")[0] in roots) for n in extra):
            bad = True
    if bad:
        REJECTED.append((where, english, japanese))
        return False
    return True


def is_tr(v):
    return v is not None and v.lstrip().startswith(MARK)


def strip_mark(s):
    s = s.lstrip()
    return s[1:] if s.startswith(MARK) else s


def norm_lines(s):
    """会話ローダーと同じ正規化: 前後の空白除去・各行のインデント除去"""
    return "\n".join(line.strip() for line in s.strip().splitlines()).strip()


def load_xml(path):
    try:
        return ET.parse(path).getroot()
    except ET.ParseError as e:
        print(f"  ! XML parse error {path}: {e}", file=sys.stderr)
        return None


# ---------------------------------------------------------------- 訳の読み込み

def load_overrides():
    """tools/overrides/*.xml の <string Context ID>訳</string> を読み込む"""
    by_ctx, by_id = {}, {}
    for f in sorted(glob.glob(os.path.join(ROOT, "tools", "overrides", "*.xml"))):
        root = load_xml(f)
        if root is None:
            continue
        for s in root.iter("string"):
            sid = s.get("ID")
            val = s.get("Value") if s.get("Value") is not None else (s.text or "")
            if sid is None:
                continue
            by_ctx[(s.get("Context"), sid)] = val
            by_id.setdefault(sid, val)
    return by_ctx, by_id


# ---------------------------------------------------------------- 会話

def conv_texts(el):
    """要素直下の <text> を変種ごとのリストに展開（入れ子 <text> と '~' 区切りの両方に対応）。
    <text> が無い選択肢（<choice GotoID="..">本文</choice>）は、要素の本文そのものを使う"""
    out = []
    texts = [c for c in el if c.tag.lower() == "text"]
    if not texts and el.tag.lower() == "choice" and (el.text or "").strip():
        texts = [el]
        inline = True
    else:
        inline = False
    for t in texts:
        inner = [c for c in t if c.tag.lower() == "text"] if not inline else []
        if inner:
            out.extend(conv_texts(t))
        else:
            raw = t.text if inline else "".join(t.itertext())
            for part in raw.split("~"):
                n = norm_lines(part)
                if n:
                    out.append(n)
    return out


CONV_TAGS = ("conversation", "node", "choice", "start")


def conv_sig(c):
    """会話の要素を対応づける鍵: ID があれば ID、無ければ行き先（GotoID / Target）"""
    if c.get("ID") is not None:
        return ("id", c.get("ID"))
    return ("goto", c.get("GotoID") or c.get("Target") or "")


def build_conversation_map(game, loc):
    # 英文 → {訳: 回数}。同じ英文（"Yes." など）が場面ごとに別の訳になっていることがあるので、
    # いちばん多く使われている訳を選ぶ（同数なら先に出てきたもの）
    counts = {}

    def walk(b, q):
        bt, qt = conv_texts(b), conv_texts(q)
        if len(bt) == len(qt):
            for e, j in zip(bt, qt):
                if has_ja(j):
                    c = counts.setdefault(e, {})
                    c[j] = c.get(j, 0) + 1
        qidx = {}
        for c in q:
            if c.tag.lower() in CONV_TAGS:
                qidx.setdefault((c.tag.lower(), conv_sig(c)), []).append(c)
        seen = {}
        for c in b:
            if c.tag.lower() not in CONV_TAGS:
                continue
            key = (c.tag.lower(), conv_sig(c))
            n = seen.get(key, 0)
            seen[key] = n + 1
            cand = qidx.get(key, [])
            if n < len(cand):
                walk(c, cand[n])

    for name in ("Conversations", "HiddenConversations"):
        b = load_xml(os.path.join(game, name + ".xml"))
        q = load_xml(os.path.join(loc, name + ".jp.xml"))
        if b is not None and q is not None:
            walk(b, q)
    return {e: max(c.items(), key=lambda kv: kv[1])[0] for e, c in counts.items()}

# ---------------------------------------------------------------- strings 表

def translate_string(ctx, sid, overrides, extra):
    by_ctx, by_id = overrides
    if (ctx, sid) in by_ctx:
        return by_ctx[(ctx, sid)]
    if sid in by_id:
        return by_id[sid]
    val = lookup_conv(sid, extra)
    if val is not None and vars_ok(sid, val, ctx or ""):
        return val
    return None


EXTRA_WS = {}  # id(extra) → {空白をつぶした英文: 訳}


def collapse_ws(s):
    return " ".join(s.split())


def add_conv_overrides(conv_map, convdir):
    """会話の自作訳（tools/conv/*.txt）を会話の対応表に入れる。
    DLC 版では、1つの <text> に「~」区切りで入っていた別案が入れ子の <text> に分かれたり、
    文中の空白が改行に変わったりして、conv_tool.py apply の照合から外れるものがある。
    英文と訳を「~」で分けて1案ずつ入れ、照合は空白の違いを無視する"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import conv_tool
    votes = {}
    by_ws = {}
    for k in conv_map:
        by_ws.setdefault(collapse_ws(k), []).append(k)
    n = 0
    for f in sorted(glob.glob(os.path.join(convdir, "**", "*.txt"), recursive=True)):
        for k, (en, ja) in conv_tool.read_blocks(f).items():
            if not ja or not en:
                continue
            ens, jas = en.split("~"), ja.split("~")
            if len(ens) != len(jas):
                continue
            for e, j in zip(ens, jas):
                e, j = norm_lines(e), norm_lines(j)
                if e and has_ja(j) and vars_ok(e, j, k):
                    votes.setdefault(e, []).append(j)
                    n += 1
    # 同じ英文に場面ごとの訳があるときは、いちばん多いもの（同数なら先のもの）を共通の訳にする。
    # 場面ごとの訳は conv_by_context が別に当てる
    for e, js in votes.items():
        j = max(js, key=js.count)
        conv_map[e] = j
        for other in by_ws.get(collapse_ws(e), ()):
            conv_map[other] = j
    EXTRA_WS[id(conv_map)] = {collapse_ws(k): v for k, v in conv_map.items()}
    return n


def conv_by_context(convdir):
    """会話の自作訳を場面ごとに引く表 {(文脈, 英文の空白をそろえたもの): 訳} を作る。
    「Yes.」のような短い返事は場面で訳が変わるので、英文だけでは引けない。
    文脈は雛形の Context と同じ形（会話ID.節ID.Text、会話ID.節ID.選択肢ID.Text。選択肢に ID が無ければ 行き先+Choice）"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import conv_tool
    table = {}
    for f in sorted(glob.glob(os.path.join(convdir, "**", "*.txt"), recursive=True)):
        for k, (en, ja) in conv_tool.read_blocks(f).items():
            if not en or not has_ja(ja) or not vars_ok(en, ja, k):
                continue
            conv, path, _ = k.split(" | ")
            names = [conv.partition("#")[0]]
            for seg in path.split(" / ") if path != "-" else ():
                tag, _, name = seg.rpartition("#")[0].partition(":")
                if name.startswith(">"):
                    name = name[1:] + "Choice"
                names.append(name)
            if all(names):
                ctx = "Conversation " + ".".join(names) + ".Text"
                table.setdefault((ctx, collapse_ws(en)), ja)
    return table


def lookup_conv(sid, extra):
    if extra:
        n = norm_lines(sid)
        if n in extra:
            return extra[n]
        # 空白と改行の違いだけなら同じ文とみなす（DLC 版で文中の空白が改行に変わったものがある）
        ws = EXTRA_WS.get(id(extra))
        if ws is not None and collapse_ws(n) in ws:
            return ws[collapse_ws(n)]
        if "~" in n:
            parts = [extra.get(norm_lines(p)) for p in n.split("~")]
            if all(parts):
                return "~".join(parts)
    return None


def build_strings(example_path, out_path, overrides, extra, report):
    root = load_xml(example_path)
    out = ET.Element("strings", {"Lang": "ja", "Encoding": "utf-8"})
    total = done = 0
    missing = []
    for s in root.iter("string"):
        sid = s.get("ID")
        ctx = s.get("Context")
        total += 1
        val = translate_string(ctx, sid, overrides, extra)
        if val is None:
            missing.append((ctx or "", sid))
            continue
        attrs = {}
        if ctx is not None:
            attrs["Context"] = ctx
        attrs["ID"] = sid
        e = ET.SubElement(out, "string", attrs)
        e.text = val
        done += 1
    write_xml(out, out_path)
    report.append((os.path.basename(example_path), done, total))
    return missing


# ---------------------------------------------------------------- データ XML

# 言語パック用: UI 辞書（英文の完全一致 → 訳）。
# 手訳に無い項目（スキル名の DisplayName、InventoryActions、Statistics など）を埋める
UIDICT = {}

# 言語パック用: データ XML の手訳（tools/data/<雛形名>.tsv、英文 → 訳）。
# 生成中のファイルの分だけが入る（build_data が読み替える）
HAND = {}
# 同じ手訳を、混在コンテンツの空白・▶ 印の違いを無視したキーでも引けるようにしたもの。
# 手訳の TSV では <p> などを 1 行に詰めて書ける
HAND_NORM = {}


def norm_mixed(s):
    s = s.replace("▶", "")
    s = re.sub(r">\s+<", "><", s)
    return collapse_ws(s)


DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load_hand(name):
    d = {}
    path = os.path.join(DATA_DIR, name + ".tsv")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if "\t" not in line or line.startswith("#"):
                    continue
                k, v = line.split("\t", 1)
                if k and v:
                    d[k.replace("\\n", "\n")] = v.replace("\\n", "\n")
    return d


def load_ui_dict(path):
    d = {}
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if "\t" not in line or line.startswith("#"):
                    continue
                k, v = line.split("\t", 1)
                k = k.replace("\\n", "\n")
                v = v.replace("\\n", "\n")
                if k and v and k not in d:
                    d[k] = v
    return d


def fix_nested(ex, out):
    """混在コンテンツを丸ごと訳したあと、中の要素（statline の欄名・単位など）の訳す属性を埋める。
    手訳にこうした属性が英語のまま残っているか、欠けていることがある"""
    for e in ex.iter():
        if e is ex:
            continue
        tr = {k: strip_mark(v) for k, v in e.attrib.items() if is_tr(v)}
        if not tr:
            continue
        for o in out.iter(e.tag):
            if e.get("Name") is not None and o.get("Name") != e.get("Name"):
                continue
            for k, en in tr.items():
                cur = o.get(k)
                if has_ja(cur):
                    continue
                tv = HAND.get(en) or UIDICT.get(en)
                if has_ja(tv):
                    o.set(k, tv)
                elif cur is None:
                    o.set(k, en)


def ui_lookup(ex, k, v):
    """UI 辞書で属性を引く。識別名・文法の材料になる語は、同じ綴りの UI の語の訳を当てると誤訳になるので引かない
    （手訳 tools/data に書いたものは使う）"""
    if k == "NameForStatus" or ex.tag == "stag" or ex.get("Name") in ("WorshippedAs", "ServingType"):
        return None
    return UIDICT.get(strip_mark(v))


# 訳の無い項目の一覧（ファイル, 場所, 項目, 英文）。わざと英語のまま残すものかどうかは tools/coverage.py が見分ける
MISSING = []
BASE_MISSING = []


def element_label(ex):
    for k in ("Name", "ID", "Context"):
        v = ex.get(k)
        if v is not None:
            return f"{ex.tag}[{strip_mark(v) if is_tr(v) else v}]"
    return ex.tag


def convert_element(ex, stats, path=""):
    """見本要素 ex から、日本語訳だけを持つ要素を作る。訳が無ければ None"""
    path = path + "/" + element_label(ex)
    out = ET.Element(ex.tag, {k: v for k, v in ex.attrib.items() if not is_tr(v)})
    has = False
    for k, v in ex.attrib.items():
        if is_tr(v):
            stats[1] += 1
            qv = HAND.get(strip_mark(v))
            if qv is None and MARK in strip_mark(v):
                # 「~」区切りの会話（SimpleConversation）は区切りごとに ▶ が付く。手訳の見出しは印なしで書く
                qv = HAND.get(strip_mark(v).replace(MARK, ""))
            if hand_ok(strip_mark(v), qv) and vars_ok(strip_mark(v), qv, f"{ex.tag} {k}"):
                out.set(k, qv)
                stats[0] += 1
                has = True
                continue
            if not has_ja(qv):
                qv = ui_lookup(ex, k, v)
            if has_ja(qv) and vars_ok(strip_mark(v), qv, f"{ex.tag} {k}"):
                out.set(k, qv)
                stats[0] += 1
                has = True
            else:
                MISSING.append((path, k, strip_mark(v)))
        elif v is not None and "|" + MARK in v:
            # 設定の選択肢 Values="Fit|▶Fit,Cover|▶Cover"（値|表示名）。表示名だけを手訳で置き換える
            parts, hit = [], False
            for p in v.split(","):
                val, sep, disp = p.partition("|")
                if sep and disp.startswith(MARK):
                    tv = HAND.get(disp[1:]) or UIDICT.get(disp[1:])
                    if has_ja(tv):
                        disp, hit = tv, True
                    else:
                        disp = disp[1:]
                parts.append(val + sep + disp)
            out.set(k, ",".join(parts))
            if hit:
                has = True
    text_tr = ex.text is not None and is_tr(ex.text)
    if text_tr:
        stats[1] += 1
        english = strip_mark(ex.text) + "".join(ET.tostring(c, encoding="unicode") for c in ex)
        done = False
        hv = HAND.get(english) or HAND_NORM.get(norm_mixed(english))
        if hand_ok(english, hv) and vars_ok(english, hv, ex.tag):
            frag = ET.fromstring("<x>" + hv + "</x>")
            out.text = frag.text
            for c in frag:
                out.append(c)
            done = True
        if not done and not len(ex):
            jt = UIDICT.get(strip_mark(ex.text))
            if has_ja(jt) and vars_ok(english, jt, ex.tag):
                out.text = jt
                done = True
        if done and len(ex):
            fix_nested(ex, out)
        if done:
            stats[0] += 1
            has = True
        else:
            MISSING.append((path, "(text)", english))
        if len(ex):  # 混在コンテンツ（<p> など）は丸ごと扱ったので子は見ない
            return out if has else None
    for c in ex:
        r = convert_element(c, stats, path)
        if r is not None:
            out.append(r)
            has = True
    if has:
        # 要素を出すときは、訳の無い属性も英語のまま残す。Name のように訳す対象で
        # しかも必須の属性があり（pregen など）、落とすと読み込みで欠ける
        for k, v in ex.attrib.items():
            if is_tr(v) and k not in out.attrib:
                out.set(k, strip_mark(v))
    return out if has else None


def build_data(example_path, out_path, report):
    ex = load_xml(example_path)
    if ex is None:
        return
    HAND.clear()
    name = os.path.basename(example_path).replace(".example.xml", "")
    # 生き物ごとの断片（xtagTextFragments）の訳は gen_village_spice.py が作る。どの雛形にも出うるので常に読む
    HAND.update(load_hand("TextFragments"))
    if name.startswith("DLC."):
        HAND.update(load_hand("DLC"))  # DLC の手訳はまとめて tools/data/DLC.tsv
    HAND.update(load_hand(name))
    HAND_NORM.clear()
    for k, v in HAND.items():
        HAND_NORM.setdefault(norm_mixed(k), v)
    stats = [0, 0]
    MISSING.clear()
    out = convert_element(ex, stats)
    BASE_MISSING.extend((os.path.basename(example_path),) + m for m in MISSING)
    report.append((os.path.basename(example_path), stats[0], stats[1]))
    if out is None:
        return
    out.set("Lang", "ja")
    out.set("Encoding", "utf-8")
    write_xml(out, out_path)


# ---------------------------------------------------------------- 出力

def indent_xml(elem, level=0):
    """ET.indent と同じ字下げ。ただし文の中には入らない。

    ゲームは <p> の中の空白と改行をそのまま表示するので、<p> の中と、
    文字と要素が混ざった所（混在コンテンツ）は書かれたまま残す。
    """
    if elem.tag == "p" or len(elem) == 0:
        return
    if (elem.text or "").strip() or any((c.tail or "").strip() for c in elem):
        return
    inner = "\n" + "  " * (level + 1)
    elem.text = inner
    for child in elem:
        indent_xml(child, level + 1)
        child.tail = inner
    elem[-1].tail = "\n" + "  " * level


def write_xml(root, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    indent_xml(root)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n')
        f.write(ET.tostring(root, encoding="unicode"))
        f.write("\n")


MARK = "▶"

# Name によって訳す属性が変わる要素（tag の Value は Name="Gender" なら訳さない、など）
NAME_DEPENDENT = {"tag", "property", "stag", "part", "builder", "xtag"}

# DisplayName が無いとき Name がそのまま表示される要素
NAME_AS_DISPLAY = {"mutation", "subtype"}

# (ルート要素, 要素の道筋, キー属性, 表示属性)
DLC_EXTRA_SCHEMA = [
    ("genotypes", ("genotype", "subtypes"), {"Name"}, {"Title"}),
    ("genotypes", ("genotype", "subtypes", "subtype"), {"Name"}, {"DisplayName"}),
    # 分類の DisplayName は DLC の XML に無く Name（Mutated Animal）がそのまま出るので、Name から作る
    ("genotypes", ("category",), {"Name"}, {"DisplayName", "GenotypeDisplayName", "GenotypeNoun"}),
    # 職能クラスの DisplayName も無いと ID（Animal Callings）が出る（人型の職能の一覧から戻る項目の名前）
    ("subtypes", ("class",), {"ID"}, {"DisplayName"}),
    ("subtypes", ("class", "subtype"), {"Name"}, {"DisplayName", "CombinedName"}),
    ("subtypes", ("class", "category", "subtype"), {"Name"}, {"DisplayName"}),
]


def example_schema(example_dir):
    """Base の雛形から、ルート要素ごとに「要素の道筋 → キー属性・表示属性・本文が訳す対象か」を集める。"""
    schema = {}
    for p in glob.glob(os.path.join(example_dir, "*.example.xml")):
        name = os.path.basename(p)
        if name.startswith("Strings") or name in SKIP_DATA:
            continue
        ex = load_xml(p)
        if ex is None:
            continue
        sc = schema.setdefault(ex.tag, {})

        def walk(el, path):
            for c in el:
                if not isinstance(c.tag, str):
                    continue
                cp = path + (c.tag,)
                e = sc.setdefault(cp, {"keys": set(), "disp": set(), "text": False, "load": None, "by_name": {}})
                for k, v in c.attrib.items():
                    if v.startswith(MARK):
                        e["disp"].add(k)
                        if c.get("Name") is not None:
                            e["by_name"].setdefault(c.get("Name"), set()).add(k)
                    elif k == "Load":
                        e["load"] = v
                    else:
                        e["keys"].add(k)
                if (c.text or "").lstrip().startswith(MARK):
                    e["text"] = True
                else:
                    walk(c, cp)
        walk(ex, ())
    return schema


def make_dlc_examples(game, out_dir):
    """DLC のデータ XML から、Base の雛形と同じ形の雛形（訳す所に ▶）を作る。
    ゲームは DLC の雛形を同梱していないため。出力名は DLC.<フォルダ>.<ファイル>.example.xml。"""
    dlc_root = os.path.join(os.path.dirname(game), "DLC")
    if not os.path.isdir(dlc_root):
        return []
    schema = example_schema(os.path.join(game, "ExampleLanguage"))
    # Base のデータに無い形（DLC だけが使う）を足す
    for root_tag, path_, keys, disp in DLC_EXTRA_SCHEMA:
        e = schema.setdefault(root_tag, {}).setdefault(path_, {"keys": set(), "disp": set(), "text": False, "load": None, "by_name": {}})
        e["keys"].update(keys)
        e["disp"].update(disp)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    made = []
    # 他の DLC（ペットなど）は持っていない人もいるので、Diaspora だけを対象にする
    for path in sorted(glob.glob(os.path.join(dlc_root, "Diaspora", "**", "*.xml"), recursive=True)):
        src = load_xml(path)
        if src is None or src.tag not in schema:
            continue
        sc = schema[src.tag]

        def gen(el, path_):
            e = sc.get(path_)
            if e is None:
                return None
            out = ET.Element(el.tag)
            has = False
            for k in e["keys"]:
                if el.get(k) is not None:
                    out.set(k, el.get(k))
                elif k == "ID" and el.tag == "pregen" and el.get("Name"):
                    # プリセットは「ID、無ければ Name」で照合される（QudPregenModule）。DLC のものは ID が無いので
                    # Name を ID として残す（でないと訳した Name が別のプリセットとして増える）
                    out.set("ID", el.get("Name"))
            if e["load"] is not None:
                out.set("Load", e["load"])
            disp = e["disp"]
            if el.tag in NAME_DEPENDENT:
                disp = e.get("by_name", {}).get(el.get("Name"), set())
            for k in disp:
                v = el.get(k)
                if v is None:
                    # 属性の代わりに同名の子要素（<bearerDescription>）で書かれていることがある
                    for c in el:
                        if isinstance(c.tag, str) and c.tag.lower() == k.lower() and not len(c):
                            v = (c.text or "").strip()
                # 遺伝型の中の subtype は職能そのものの表示名を受け継ぐので、明示されたものだけを訳す
                if v is None and k == "DisplayName" and (
                        (el.tag in NAME_AS_DISPLAY and src.tag != "genotypes")
                        or (el.tag == "category" and src.tag == "genotypes")):
                    v = el.get("Name")  # ゲームの雛形も Name を表示名として出している
                if v is None and k == "DisplayName" and el.tag == "class" and src.tag == "subtypes":
                    v = el.get("ID") or el.get("Name")
                if v:
                    out.set(k, MARK + v)
                    has = True
            if e["text"]:
                if (el.text or "").strip() or len(el):
                    out.text = MARK + (el.text or "")
                    for c in el:
                        out.append(copy.deepcopy(c))
                    has = True
            else:
                for c in el:
                    if not isinstance(c.tag, str):
                        continue
                    g = gen(c, path_ + (c.tag,))
                    if g is not None:
                        out.append(g)
                        has = True
            return out if has else None

        root = ET.Element(src.tag)
        for c in src:
            if isinstance(c.tag, str):
                g = gen(c, (c.tag,))
                if g is not None:
                    root.append(g)
        if not len(root):
            continue
        rel = os.path.relpath(path, dlc_root).replace("\\", "/")[:-4].split("/")
        name = ".".join(["DLC"] + rel[1:]) if len(rel) > 1 else "DLC." + rel[0]
        root.set("Lang", "example")
        root.set("Encoding", "utf-8")
        out_path = os.path.join(out_dir, name + ".example.xml")
        write_xml(root, out_path)
        made.append(out_path)
    return made


def build_lang_pack(game, loc_in, loc_out, report_path, ui_dict=None):
    """言語パック（QudJPLang）用: ゲームの雛形をもとに、訳の部分だけを持つ Lang="ja" の XML を作る。
      - データ XML（アイテム・クリーチャー・変異など）: <雛形名>.ja.xml
      - 会話: Strings.Conversations.ja.xml（会話の英語原文 → 訳）
    loc_in: 会話の自作訳を適用済みの会話ファイルのフォルダ（conv_tool.py apply の出力）
    loc_out に同名のファイルがあれば手作りのものとして上書きしない（PronounSets.ja.xml など）。
    Strings.example / appendix は tools/build_strings_ja.py が受け持つ。"""
    example = os.path.join(game, "ExampleLanguage")
    UIDICT.update(load_ui_dict(ui_dict))
    overrides = load_overrides()
    # 会話の手訳（tools/data/Strings.Conversations*.tsv、「文脈<TAB>訳」）は何より優先する。
    # 文脈は雛形の Context から先頭の "Conversation " を除いたもの（例: Nuntu.Work.Text）
    conv_ex = load_xml(os.path.join(example, "Strings.Conversations.example.xml"))
    by_ctx = conv_by_context(os.path.join(os.path.dirname(os.path.abspath(__file__)), "conv"))
    for s in conv_ex.iter("string"):
        ja = by_ctx.get((s.get("Context"), collapse_ws(norm_lines(s.get("ID") or ""))))
        if ja:
            overrides[0][(s.get("Context"), s.get("ID"))] = ja
    ctx_to_id = {(s.get("Context") or "").replace("Conversation ", "", 1): s for s in conv_ex.iter("string")}
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "Strings.Conversations*.tsv"))):
        for ctx, ja in load_hand(os.path.basename(path)[:-4]).items():
            s = ctx_to_id.get(ctx)
            if s is None:
                print(f"  [会話の手訳] 文脈が雛形にありません: {ctx}")
                continue
            if vars_ok(s.get("ID"), ja, ctx):
                overrides[0][(s.get("Context"), s.get("ID"))] = ja
    conv_map = build_conversation_map(game, loc_in)
    add_conv_overrides(conv_map, os.path.join(os.path.dirname(os.path.abspath(__file__)), "conv"))
    report = []
    missing = [("Strings.Conversations.example.xml", ctx, "ID", sid or "") for ctx, sid in
               build_strings(os.path.join(example, "Strings.Conversations.example.xml"),
                             os.path.join(loc_out, "Strings.Conversations.ja.xml"),
                             overrides, conv_map, report)]
    BASE_MISSING.extend(missing)
    for p in sorted(glob.glob(os.path.join(example, "*.example.xml"))):
        name = os.path.basename(p)
        if name.startswith("Strings") or name in SKIP_DATA:
            continue
        out_path = os.path.join(loc_out, name.replace(".example.", ".ja."))
        if os.path.exists(out_path):
            report.append((name + "（手作り）", 0, 0))
            continue
        build_data(p, out_path, report)
    # DLC（Diaspora など）のデータ。雛形を作ってから同じ手順で訳す（手訳は tools/data/DLC.<…>.tsv）
    for p in make_dlc_examples(game, os.path.join(ROOT, "tools", "report", "dlc-examples")):
        out_path = os.path.join(loc_out, os.path.basename(p).replace(".example.", ".ja."))
        if os.path.exists(out_path):
            report.append((os.path.basename(p) + "（手作り）", 0, 0))
            continue
        build_data(p, out_path, report)
    with open(report_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("file\ttranslated\ttotal\n")
        for n, d, t in report:
            f.write(f"{n}\t{d}\t{t}\n")
    with open(os.path.join(os.path.dirname(report_path), "untranslated-data.tsv"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write("# ファイル\t場所\t項目\t英語\n")
        for m in BASE_MISSING:
            f.write("\t".join(x.replace("\n", "\\n").replace("\t", " ") for x in m) + "\n")
    # 変数が壊れていて採用しなかった訳の一覧（直すときの手がかり）
    with open(os.path.join(os.path.dirname(report_path), "rejected-vars-data.tsv"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write("# 場所\t英語\t訳\n")
        for w, e, j in REJECTED:
            f.write("\t".join(x.replace("\n", "\\n").replace("\t", " ") for x in (w, e, j)) + "\n")
    td = sum(d for _, d, _ in report)
    tt = sum(t for _, _, t in report)
    print(f"データ XML・会話: 訳あり {td} / {tt}（{len([r for r in report if r[1]])} ファイル）、"
          f"変数が壊れていて不採用 {len(REJECTED)} 件")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default=DEFAULT_GAME)
    ap.add_argument("--pack-in", required=True, help="会話の自作訳を適用済みの会話ファイルのフォルダ")
    ap.add_argument("--pack-out", required=True, help="出力先の Localization フォルダ")
    ap.add_argument("--pack-report", required=True, help="カバー率の出力先 TSV")
    ap.add_argument("--pack-ui-dict", help="UI 辞書（手訳に無い項目を英文の完全一致で埋める）")
    a = ap.parse_args()
    build_lang_pack(a.game, a.pack_in, a.pack_out, a.pack_report, a.pack_ui_dict)


if __name__ == "__main__":
    main()
