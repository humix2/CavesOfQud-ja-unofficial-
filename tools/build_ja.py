"""
Caves of Qud 公式ローカライズ基盤 (lang-experimental) 向けの日本語パックを生成する。

入力:
  - ゲームの StreamingAssets/Base/ExampleLanguage/*.example.xml  (翻訳対象の一覧。訳文は "▶英語")
  - ゲームの StreamingAssets/Base/Conversations.xml など         (会話の英語原文)
  - QudJP (Steam ワークショップ, MIT License) の Localization    (既存の日本語訳)
  - tools/overrides/*.xml                                          (手作業・追加の訳。最優先)

出力: dist/QudJA/ (そのまま Mods フォルダへコピーできる MOD)
      dist/report/ (未訳の一覧など)

使い方: python -I tools/build_ja.py [--game <CoQ_Data/StreamingAssets/Base>] [--qudjp <QudJP folder>]
"""
import argparse
import copy
import glob
import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # リポジトリのルート（tools/overrides・reference・dist）

DEFAULT_GAME = r"D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud\CoQ_Data\StreamingAssets\Base"
DEFAULT_QUDJP = r"D:\Program Files (x86)\Steam\steamapps\workshop\content\333640\3718988020"

MARK = "\u25b6"  # ▶ 見本ファイルで訳文を示す印
JA = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff01-\uff9f]")
# データ XML の要素照合に使う属性（見本の冒頭コメントで Key とされているもの）
KEY_NAMES = ["Name", "ID", "Command", "Class", "Part", "Tags", "WillBuy", "WillSell",
             "MatchAny", "Inverse", "Level", "x", "y", "name", "Type"]
IGNORE_ATTRS = {"Load", "Replace", "Lang", "Encoding", "LoadPriority"}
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


# QudJP の旧書式の変数を今の書式に直す（通常版の QudJP Lite が自前で埋めていたもの）
OLD_VARS = {
    "{year}": "=now.year=",
    "{day_of_year}": "=now.dayOfYear=",
}
OLD_BRACE = re.compile(r"(?<!\{)\{[A-Za-z_][A-Za-z_0-9]*\}(?!\})")


def fix_qudjp(s):
    """QudJP の値を今のゲーム向けに直す。
    QudJP の XML は Encoding 指定が無く CP437 として読まれる前提で書かれているため、
    0x80〜0xFF の文字（&#249; = ∙ など）を CP437 の文字に戻す。旧書式の {year} なども直す。"""
    if not s:
        return s
    if any("\x80" <= c <= "\xff" for c in s):
        s = "".join(bytes([ord(c)]).decode("cp437") if "\x80" <= c <= "\xff" else c for c in s)
    for k, v in OLD_VARS.items():
        s = s.replace(k, v)
    return s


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


def norm_key(s):
    s = re.sub(r"\{\{[^|}]*\|", "", s).replace("}}", "")
    s = re.sub(r"&[A-Za-z]|\^[A-Za-z]", "", s)
    return s.strip().lower()


def load_xml(path):
    try:
        return ET.parse(path).getroot()
    except ET.ParseError as e:
        print(f"  ! XML parse error {path}: {e}", file=sys.stderr)
        return None


# ---------------------------------------------------------------- QudJP 辞書

def load_qudjp_dict(qudjp):
    d = {}
    for f in glob.glob(os.path.join(qudjp, "Localization", "Dictionaries", "**", "*.json"), recursive=True):
        try:
            j = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(j, dict):
            continue
        for e in j.get("entries", []):
            if isinstance(e, dict) and isinstance(e.get("key"), str) and has_ja(e.get("text")):
                d.setdefault(e["key"], e["text"])
    return d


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


def build_conversation_map(game, qudjp, loc=None):
    # 英文 → {訳: 回数}。同じ英文（"Yes." など）が場面ごとに別の訳になっていることがあるので、
    # いちばん多く使われている訳を選ぶ（同数なら先に出てきたもの）
    counts = {}

    def walk(b, q):
        bt, qt = conv_texts(b), conv_texts(q)
        if len(bt) == len(qt):
            for e, j in zip(bt, qt):
                if has_ja(j):
                    c = counts.setdefault(e, {})
                    j = fix_qudjp(j)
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
        q = load_xml(os.path.join(loc or os.path.join(qudjp, "Localization"), name + ".jp.xml"))
        if b is not None and q is not None:
            walk(b, q)
    return {e: max(c.items(), key=lambda kv: kv[1])[0] for e, c in counts.items()}

# ---------------------------------------------------------------- strings 表

def translate_string(ctx, sid, overrides, qdict, qnorm, extra):
    by_ctx, by_id = overrides
    if (ctx, sid) in by_ctx:
        return by_ctx[(ctx, sid)]
    if sid in by_id:
        return by_id[sid]
    val = lookup_qudjp(sid, qdict, qnorm, extra)
    if val is not None and vars_ok(sid, val, ctx or ""):
        return val
    return None


EXTRA_WS = {}  # id(extra) → {空白をつぶした英文: 訳}


def collapse_ws(s):
    return " ".join(s.split())


def add_conv_overrides(conv_map, convdir):
    """会話の自作訳（tools/conv/*.txt）を会話の対応表に入れる（QudJP の訳より優先）。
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


def lookup_qudjp(sid, qdict, qnorm, extra):
    if sid in qdict:
        return qdict[sid]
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
    # 色指定などを含まない文だけ、表記ゆれを無視して照合
    if norm_key(sid) == sid.strip().lower() and norm_key(sid) in qnorm:
        return qnorm[norm_key(sid)]
    return None


def build_strings(example_path, out_path, overrides, qdict, qnorm, extra, report):
    root = load_xml(example_path)
    out = ET.Element("strings", {"Lang": "ja", "Encoding": "utf-8"})
    total = done = 0
    missing = []
    for s in root.iter("string"):
        sid = s.get("ID")
        ctx = s.get("Context")
        total += 1
        val = translate_string(ctx, sid, overrides, qdict, qnorm, extra)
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

def key_attrs(el):
    named = {k: v for k, v in el.attrib.items() if k in KEY_NAMES and not is_tr(v)}
    if named:
        return named
    return {k: v for k, v in el.attrib.items() if k not in IGNORE_ATTRS and not is_tr(v)}


class Index:
    """同じタグ・キー属性の要素をすばやく探すための索引"""

    def __init__(self, children):
        self.children = list(children)
        self.by_tag = {}
        for c in self.children:
            self.by_tag.setdefault(c.tag, []).append(c)
        self.cache = {}

    def find(self, ex, ordinal):
        ka = key_attrs(ex)
        same = self.by_tag.get(ex.tag, [])
        if not ka:
            return same[ordinal] if ordinal < len(same) else None
        sig = (ex.tag, tuple(sorted(ka)))
        idx = self.cache.get(sig)
        if idx is None:
            groups = {}
            for c in same:
                groups.setdefault(tuple(c.get(k) for k in sorted(ka)), []).append(c)
            idx = {}
            for key, cs in groups.items():
                if len(cs) == 1:
                    idx[key] = cs[0]
                    continue
                # 同じキーの要素が複数ある（HiddenMutations と Mutations の category Name="Physical"
                # など、同じ根タグのファイルを合わせたとき）。属性は訳のあるものを優先し、子は全部まとめる
                m = ET.Element(cs[0].tag)
                for c in cs:
                    for k, v in c.attrib.items():
                        if k not in m.attrib or (has_ja(v) and not has_ja(m.get(k))):
                            m.set(k, v)
                    if m.text is None or (has_ja(c.text) and not has_ja(m.text)):
                        m.text = c.text
                    m.extend(list(c))
                idx[key] = m
            self.cache[sig] = idx
        found = idx.get(tuple(ka[k] for k in sorted(ka)))
        if found is None and "ID" in ka:
            # 新版で ID が付いた要素（クエストなど）は、旧版の Name と照合する
            for c in same:
                if c.get("Name") == ka["ID"]:
                    return c
        return found


QDICT = {}  # 変異の説明文などデータ XML の補助に使う QudJP 辞書

# 言語パック用: UI 辞書（英文の完全一致 → 訳）。
# QudJP の XML に訳が無い項目（スキル名の DisplayName、InventoryActions、Statistics など）を埋める
UIDICT = {}

# 言語パック用: データ XML の手訳（tools/data/<雛形名>.tsv、英文 → 訳）。QudJP の訳より優先する。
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
    QudJP の訳は古い形で、こうした属性が英語のままか欠けていることがある"""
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


def convert_element(ex, q, stats, owner=None):
    """見本要素 ex と QudJP 側の対応要素 q から、日本語訳だけを持つ要素を作る。訳が無ければ None"""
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
                qv = fix_qudjp(q.get(k)) if q is not None else None
            if not has_ja(qv):
                qv = ui_lookup(ex, k, v)
            if has_ja(qv) and vars_ok(strip_mark(v), qv, f"{ex.tag} {k}"):
                out.set(k, qv)
                stats[0] += 1
                has = True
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
        if not done and q is not None:
            inner = fix_qudjp((q.text or "") + "".join(ET.tostring(c, encoding="unicode") for c in q))
            if has_ja(inner) and vars_ok(english, inner, ex.tag):
                out.text = fix_qudjp(q.text)
                for c in q:
                    cc = copy.deepcopy(c)
                    for e in cc.iter():
                        e.text = fix_qudjp(e.text)
                        e.tail = fix_qudjp(e.tail)
                    out.append(cc)
                done = True
        if not done and not len(ex):
            jt = UIDICT.get(strip_mark(ex.text))
            if has_ja(jt) and vars_ok(english, jt, ex.tag):
                out.text = jt
                done = True
        if not done and ex.tag == "description" and owner:
            jt = QDICT.get("mutation:" + owner)
            if has_ja(jt) and vars_ok(english, jt, "mutation " + owner):
                out.text = jt
                done = True
        if done and len(ex):
            fix_nested(ex, out)
        if done:
            stats[0] += 1
            has = True
        if len(ex):  # 混在コンテンツ（<p> など）は丸ごと扱ったので子は見ない
            return out if has else None
    qi = Index(q) if q is not None else None
    ordinals = {}
    for c in ex:
        n = ordinals.get(c.tag, 0)
        ordinals[c.tag] = n + 1
        qc = qi.find(c, n) if qi is not None else None
        r = convert_element(c, qc, stats, ex.get("Name") or owner)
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


def load_qudjp_roots(qudjp, loc=None):
    roots = {}
    for f in glob.glob(os.path.join(loc or os.path.join(qudjp, "Localization"), "**", "*.xml"), recursive=True):
        r = load_xml(f)
        if r is not None:
            roots.setdefault(r.tag, []).append(r)
    return roots


def build_data(example_path, out_path, qroots, report):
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
    merged = ET.Element(ex.tag)
    for r in qroots.get(ex.tag, []):
        merged.extend(list(r))
    stats = [0, 0]
    out = convert_element(ex, merged, stats)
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


def build_lang_pack(game, qudjp, loc_in, loc_out, report_path, ui_dict=None):
    """言語パック（QudJP Lang）用: ゲームの雛形をもとに、訳の部分だけを持つ Lang="ja" の XML を作る。
    QudJP の XML（通常版向けにデータ定義を丸ごと上書きする形式）はそのまま置かず、訳を取り出すだけに使う。
      - データ XML（アイテム・クリーチャー・変異など）: <雛形名>.ja.xml
      - 会話: Strings.Conversations.ja.xml（会話の英語原文 → 訳）
    loc_in: QudJP の Localization（会話の自作訳を適用済みのもの）
    loc_out に同名のファイルがあれば手作りのものとして上書きしない（PronounSets.ja.xml など）。
    Strings.example / appendix は tools/build_strings_ja.py が受け持つ。"""
    example = os.path.join(game, "ExampleLanguage")
    qdict = load_qudjp_dict(qudjp)
    QDICT.update(qdict)
    UIDICT.update(load_ui_dict(ui_dict))
    qnorm = {}
    for k, v in qdict.items():
        qnorm.setdefault(norm_key(k), v)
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
    conv_map = build_conversation_map(game, qudjp, loc_in)
    add_conv_overrides(conv_map, os.path.join(os.path.dirname(os.path.abspath(__file__)), "conv"))
    report = []
    build_strings(os.path.join(example, "Strings.Conversations.example.xml"),
                  os.path.join(loc_out, "Strings.Conversations.ja.xml"),
                  overrides, qdict, qnorm, conv_map, report)
    qroots = load_qudjp_roots(qudjp, loc_in)
    for p in sorted(glob.glob(os.path.join(example, "*.example.xml"))):
        name = os.path.basename(p)
        if name.startswith("Strings") or name in SKIP_DATA:
            continue
        out_path = os.path.join(loc_out, name.replace(".example.", ".ja."))
        if os.path.exists(out_path):
            report.append((name + "（手作り）", 0, 0))
            continue
        build_data(p, out_path, qroots, report)
    # DLC（Diaspora など）のデータ。雛形を作ってから同じ手順で訳す（手訳は tools/data/DLC.<…>.tsv）
    for p in make_dlc_examples(game, os.path.join(ROOT, "tools", "report", "dlc-examples")):
        out_path = os.path.join(loc_out, os.path.basename(p).replace(".example.", ".ja."))
        if os.path.exists(out_path):
            report.append((os.path.basename(p) + "（手作り）", 0, 0))
            continue
        build_data(p, out_path, qroots, report)
    with open(report_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("file\ttranslated\ttotal\n")
        for n, d, t in report:
            f.write(f"{n}\t{d}\t{t}\n")
    # 変数が壊れていて採用しなかった訳の一覧（直すときの手がかり）
    with open(os.path.join(os.path.dirname(report_path), "rejected-vars-data.tsv"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write("# 場所\t英語\tQudJP の訳\n")
        for w, e, j in REJECTED:
            f.write("\t".join(x.replace("\n", "\\n").replace("\t", " ") for x in (w, e, j)) + "\n")
    td = sum(d for _, d, _ in report)
    tt = sum(t for _, _, t in report)
    print(f"データ XML・会話: 訳あり {td} / {tt}（{len([r for r in report if r[1]])} ファイル）、"
          f"変数が壊れていて不採用 {len(REJECTED)} 件")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default=DEFAULT_GAME)
    ap.add_argument("--qudjp", default=DEFAULT_QUDJP)
    ap.add_argument("--out", default=os.path.join(ROOT, "dist"))
    ap.add_argument("--pack-in", help="言語パック用: QudJP の Localization（会話の自作訳を適用済み）")
    ap.add_argument("--pack-out", help="言語パック用: 出力先の Localization フォルダ")
    ap.add_argument("--pack-report", help="言語パック用: カバー率の出力先 TSV")
    ap.add_argument("--pack-ui-dict", help="言語パック用: UI 辞書（XML に訳が無い項目を英文の完全一致で埋める）")
    a = ap.parse_args()
    if a.pack_out:
        build_lang_pack(a.game, a.qudjp, a.pack_in, a.pack_out, a.pack_report, a.pack_ui_dict)
        return

    example = os.path.join(a.game, "ExampleLanguage")
    if not os.path.isdir(example):
        # ゲームが通常版に戻っている場合は、保存しておいた見本（reference/）を使う
        refs = sorted(glob.glob(os.path.join(ROOT, "reference", "lang-experimental-*")))
        if not refs:
            sys.exit(f"ExampleLanguage が見つかりません: {example}\nlang-experimental ブランチに切り替えてください。")
        a.game = refs[-1]
        example = os.path.join(a.game, "ExampleLanguage")
        print(f"ゲームに ExampleLanguage が無いため、保存版を使います: {a.game}")

    mod_out = os.path.join(a.out, "QudJA")
    rep_out = os.path.join(a.out, "report")
    for d in (mod_out, rep_out):
        if os.path.isdir(d):
            shutil.rmtree(d)
    shutil.copytree(os.path.join(ROOT, "legacy", "QudJA"), mod_out)
    loc_out = os.path.join(mod_out, "Localization")

    print("QudJP 辞書を読み込み中...")
    qdict = load_qudjp_dict(a.qudjp)
    QDICT.update(qdict)
    qnorm = {}
    for k, v in qdict.items():
        qnorm.setdefault(norm_key(k), v)
    overrides = load_overrides()
    print(f"  辞書 {len(qdict)} 件 / 手動訳 {len(overrides[1])} 件")

    print("会話の対応表を作成中...")
    conv_map = build_conversation_map(a.game, a.qudjp)
    print(f"  会話 {len(conv_map)} 件")

    report = []
    missing_all = []
    for name in ("Strings.example.xml", "Strings.appendix.example.xml", "Strings.Conversations.example.xml"):
        p = os.path.join(example, name)
        if os.path.exists(p):
            extra = conv_map if "Conversations" in name else None
            miss = build_strings(p, os.path.join(loc_out, name.replace(".example.", ".ja.")),
                                 overrides, qdict, qnorm, extra, report)
            missing_all += [(name, c, i) for c, i in miss]

    print("データ XML を変換中...")
    qroots = load_qudjp_roots(a.qudjp)
    for p in sorted(glob.glob(os.path.join(example, "*.example.xml"))):
        name = os.path.basename(p)
        if name.startswith("Strings") or name in SKIP_DATA:
            continue
        build_data(p, os.path.join(loc_out, name.replace(".example.", ".ja.")), qroots, report)

    shutil.copy(os.path.join(a.qudjp, "LICENSE"), os.path.join(mod_out, "LICENSE-QudJP.txt"))

    os.makedirs(rep_out, exist_ok=True)
    with open(os.path.join(rep_out, "coverage.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("file\ttranslated\ttotal\n")
        for n, d, t in report:
            f.write(f"{n}\t{d}\t{t}\n")
    with open(os.path.join(rep_out, "untranslated_strings.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("file\tContext\tID\n")
        for n, c, i in missing_all:
            f.write(f"{n}\t{c}\t{i.replace(chr(10), '\\n')}\n")
    with open(os.path.join(rep_out, "rejected_broken_vars.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("where\tenglish\tjapanese\n")
        for w, e, j in REJECTED:
            f.write("\t".join(x.replace("\n", "\\n").replace("\t", " ") for x in (w, e, j)) + "\n")
    print(f"変数が壊れていて不採用にした訳: {len(REJECTED)} 件 (report/rejected_broken_vars.tsv)")

    print("\n訳文カバー率:")
    td = tt = 0
    for n, d, t in report:
        td += d
        tt += t
        print(f"  {n:<40} {d:>6} / {t:<6} ({(d * 100 // t) if t else 0}%)")
    print(f"  {'合計':<40} {td:>6} / {tt:<6} ({td * 100 // tt}%)")
    print(f"\n出力: {mod_out}")


if __name__ == "__main__":
    main()
