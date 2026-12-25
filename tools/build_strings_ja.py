"""DLC 版（Diaspora）の文字列テーブル Strings.ja.xml を作る。

ゲーム同梱の雛形（ExampleLanguage/Strings.example.xml など）の各 <string> について、
ID（英文）を 自作の訳で引き、訳せたものだけを書き出す。訳せなかったものは
レビュー用の TSV に出す（Context と ID と、どの段階でも当たらなかったこと）。

照合の順:
  1. UI 辞書（ui-dictionary.tsv）と ui-overrides などの完全一致
  2. =var= を仮の語に置き換えて、メッセージのパターン（ui-messages.tsv の正規表現）と
     数値入りの文の型（ui-templates*.tsv の <#n>）に当てる。訳文に変数がすべて残るときだけ採用
  3. 色指定 {{X|...}} で区切った断片ごとに 1 と同じ辞書を引く（英字を含む断片がすべて訳せたとき）

使い方:
  python -I build_strings_ja.py <ExampleLanguage のフォルダ> <辞書.tsv[;辞書2.tsv...]> <ui-messages.tsv>
         <ui-templates.tsv> <出力 Strings.ja.xml> <未訳一覧.tsv>
"""
import re
import sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

SOURCES = ["Strings.example.xml", "Strings.appendix.example.xml"]

VAR_RE = re.compile(r"=[^=\s][^=]*?=")
LATIN_RE = re.compile(r"[A-Za-z]")
MARKUP_RE = re.compile(r"(\{\{[^|{}]+\||\}\})")


# 動詞が変数の中にある文（=subject.Does:drop= =object.the.name=. など）。英語の語順で組み立てられるので訳が要る
VERB_VAR_RE = re.compile(r"=[^=\s]*(?:[Dd]oes[:#]|verb[:#]|\.verb=)")


CTX_DICT = {}  # (文脈, 英文) → 訳


def unescape_tsv(s):
    return s.replace("\\n", "\n").replace("\\t", "\t")


def load_dict(path):
    """「英文<TAB>訳」の TSV か、<strings><string ID="英文">訳</string></strings> の XML（tools/overrides）"""
    d = {}
    if path.lower().endswith(".xml"):
        for el in ET.parse(path).getroot().iter("string"):
            sid = el.get("ID")
            val = el.get("Value") if el.get("Value") is not None else (el.text or "")
            if sid and val and val != sid:
                d.setdefault(sid, val)
        return d
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            if line.startswith("@") and line.count("\t") >= 2:
                # 「@文脈<TAB>英文<TAB>訳」: 同じ英文でも、その文脈（Context）にだけ使う訳
                ctx, en, ja = line[1:].split("\t", 2)
                CTX_DICT.setdefault((ctx, unescape_tsv(en)), unescape_tsv(ja))
                continue
            en, ja = line.split("\t", 1)
            d.setdefault(unescape_tsv(en), unescape_tsv(ja))
    return d


def load_patterns(path):
    pats = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            rx, ja = line.split("\t", 1)
            try:
                pats.append((re.compile(rx), unescape_tsv(ja)))
            except re.error:
                pass
    return pats


def load_templates(path):
    """<#n> を数値のグループにした正規表現と、{n} 形式の訳に直す"""
    pats = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line or line.startswith("#") or "\t" not in line:
                continue
            en, ja = line.split("\t", 1)
            en, ja = unescape_tsv(en), unescape_tsv(ja)
            order = []

            def grp(m):
                order.append(int(m.group(1)))
                return r"(-?\d+(?:\.\d+)?)"

            parts = re.split(r"(<#\d+>)", en)
            rx = "".join(grp(re.match(r"<#(\d+)>", p)) if re.fullmatch(r"<#\d+>", p) else re.escape(p) for p in parts)
            # 訳の <#n> を、正規表現のグループ順の {k} に直す
            ja_fmt = re.sub(r"<#(\d+)>", lambda m: "{%d}" % order.index(int(m.group(1))) if int(m.group(1)) in order else m.group(0), ja)
            pats.append((re.compile("^" + rx + "$"), ja_fmt))
    return pats


def apply_fmt(ja, groups):
    """訳の {n} だけを n 番目のグループで置き換える（{{C|..}} の色指定はそのまま）"""
    bad = []

    def rep(m):
        i = int(m.group(1))
        if i >= len(groups) or groups[i] is None:
            bad.append(i)
            return ""
        return groups[i]

    r = re.sub(r"\{(\d+)\}", rep, ja)
    return None if bad else r


def leftover_english(ja):
    """パターンが変数をまたいで誤って当たると、訳文に英語の断片が残る（"... to attack ..."）。
    変数・色指定・タグを除いて、英小文字 2 文字以上の語（"at" など）が残っていれば誤訳とみなす"""
    t = VAR_RE.sub("", ja)
    t = MARKUP_RE.sub("", t)
    t = re.sub(r"<[^>]*>", "", t)
    t = re.sub(r"\bQud\b", "", t)  # 地名の Qud は訳でも英語の綴りのまま
    return re.search(r"[a-z]{2,}", t) is not None


def by_markup_segments(s, d):
    parts = MARKUP_RE.split(s)
    if len(parts) == 1:
        return None
    out = []
    any_tr = False
    for p in parts:
        if MARKUP_RE.fullmatch(p) or not LATIN_RE.search(p) or VAR_RE.fullmatch(p.strip()):
            out.append(p)
            continue
        core = p.strip()
        ja = d.get(core)
        if ja is None:
            return None
        lead = p[: len(p) - len(p.lstrip())]
        trail = p[len(p.rstrip()):]
        out.append(lead + ja + trail)
        any_tr = True
    return "".join(out) if any_tr else None


def with_vars(s, d, msg_pats, tpl_pats):
    names = VAR_RE.findall(s)
    if not names:
        return None
    uniq = list(dict.fromkeys(names))
    word_tok = {v: "Ꮩ%sꮩ" % chr(0x13A0 + i) for i, v in enumerate(uniq)}
    num_tok = {v: str(90001 + i * 7) for i, v in enumerate(uniq)}
    numeric_hint = re.compile(r"(amount|count|num|turns|damage|level|cost|weight|percent|chance|bonus|penalty|rounds|value|drams|xp|days|hours|price|=n=|\.cardinal)", re.I)
    mixed_tok = {v: (num_tok[v] if numeric_hint.search(v) else word_tok[v]) for v in uniq}

    for toks in (word_tok, num_tok, mixed_tok):
        sample = s
        for v in uniq:
            sample = sample.replace(v, toks[v])
        cands = []
        if sample in d:
            cands.append(d[sample])
        for rx, ja in msg_pats + tpl_pats:
            m = rx.match(sample)
            if m:
                r = apply_fmt(ja, m.groups())
                if r is not None:
                    cands.append(r)
                    break
        for r in cands:
            back = r
            ok = True
            for v in uniq:
                if back.count(toks[v]) < 1:
                    ok = False
                    break
                back = back.replace(toks[v], v)
            if ok and not any(t in back for t in toks.values()) and not leftover_english(back):
                return back
    return None


def dict_patterns(d):
    """辞書のうち {0} や {val} の穴がある項目を、穴を (.+?) にした正規表現の型にする"""
    pats = []
    hole = re.compile(r"\{(\w+)\}")
    for en, ja in d.items():
        names = hole.findall(en)
        if not names or len(set(names)) != len(names) or "{{" in en:
            continue
        if not all("{%s}" % n in ja for n in names):
            continue
        rx = "^" + "".join("(.+?)" if hole.fullmatch(p) else re.escape(p) for p in re.split(r"(\{\w+\})", en)) + "$"
        ja_fmt = ja
        for i, n in enumerate(names):
            ja_fmt = ja_fmt.replace("{%s}" % n, "{%d}" % i)
        try:
            pats.append((re.compile(rx), ja_fmt))
        except re.error:
            pass
    return pats


def translate(s, d, msg_pats, tpl_pats, lower):
    if s in d:
        return d[s], "dict"
    # 字下げにノーブレークスペースを使っている ID がある。普通の空白とみなして引き、訳の行頭の空白を戻す
    if "\xa0" in s:
        alt = s.replace("\xa0", " ")
        if alt in d:
            return re.sub(r"(?m)^ +", lambda m: "\xa0" * len(m.group(0)), d[alt]), "dict"
    core = s.strip()
    lead = s[: len(s) - len(s.lstrip())]
    trail = s[len(s.rstrip()):]
    if core != s and core in d:
        return lead + d[core] + trail, "dict"
    # 大文字・小文字だけ違う（"By Class" と辞書の "by class"）。変数の無い短い語句に限る
    if not VAR_RE.search(core) and core.lower() in lower and len(core) <= 60:
        return lead + lower[core.lower()] + trail, "dict"
    r = with_vars(s, d, msg_pats, tpl_pats)
    if r is not None:
        return r, "pattern"
    r = by_markup_segments(s, d)
    if r is not None:
        return r, "segments"
    return None, None


def main():
    ex_dir, dict_paths, msg_path, tpl_path, out_path, miss_path = sys.argv[1:7]
    # 辞書は ; 区切りで複数渡せる。先に渡したものが優先（手訳の strings-ja.tsv を先頭に）
    d = {}
    for p in dict_paths.split(";"):
        for k, v in load_dict(p).items():
            d.setdefault(k, v)
    msg_pats = load_patterns(msg_path)
    tpl_pats = load_templates(tpl_path) + dict_patterns(d)
    lower = {}
    for k, v in d.items():
        lower.setdefault(k.lower(), v)

    entries = []
    for name in SOURCES:
        root = ET.parse(f"{ex_dir}/{name}").getroot()
        for el in root.iter("string"):
            entries.append((el.get("Context"), el.get("ID")))

    stats = {"dict": 0, "pattern": 0, "segments": 0}
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           "<!-- 自動生成: tools/build_strings_ja.py（ゲームの Strings.example.xml の ID を 自作の訳で引いたもの） -->",
           '<strings Lang="ja" Encoding="utf-8">']
    misses = []
    seen = set()
    for ctx, sid in entries:
        key = (ctx, sid)
        if key in seen or sid is None:
            continue
        seen.add(key)
        # 英雄の肩書き（Naming.xml。英語のまま動かし、表示だけ TitleJapanese.cs で訳す）と照らし合わせる語。
        # 訳すと「stalwart を含むか」などの判定が外れ、肩書きに応じた能力や装備が付かなくなる
        # NameForStatus は内部の識別名
        if ctx and ctx.endswith(("Naming.xml Context", "NameForStatus")) and (ctx, sid) not in CTX_DICT:
            continue
        bare = MARKUP_RE.sub("", VAR_RE.sub("", sid))
        if (not re.search(r"[A-Za-z]{2,}", bare) and not VERB_VAR_RE.search(sid)
                and (ctx, sid) not in CTX_DICT and sid not in d):
            continue  # 訳す語が無い（記号・色指定・変数・"A-Z" のような 1 文字だけ）。手訳に書いたもの（|pluralize を外す等）は出す
        if (ctx, sid) in CTX_DICT:
            ja, how = CTX_DICT[(ctx, sid)], "dict"
        else:
            ja, how = translate(sid, d, msg_pats, tpl_pats, lower)
        if ja is None:
            misses.append((ctx or "", sid))
            continue
        stats[how] += 1
        ctx_attr = " Context=%s" % quoteattr(ctx) if ctx else ""
        out.append("  <string%s ID=%s Value=%s />" % (ctx_attr, quoteattr(sid, {"\n": "&#xA;", "\r": "&#xD;", "\t": "&#x9;"}),
                                                     quoteattr(ja, {"\n": "&#xA;", "\r": "&#xD;", "\t": "&#x9;"})))
    out.append("</strings>")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    with open(miss_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# 全体 %d 件" % (sum(stats.values()) + len(misses)) + "。Context\tID（英文）。訳を足すには tools/strings/strings-ja-NN.tsv に「ID<TAB>訳」で書く\n")
        for ctx, sid in misses:
            f.write("%s\t%s\n" % (ctx, sid.replace("\n", "\\n")))
    total = sum(stats.values()) + len(misses)
    print("文字列テーブル: 訳あり %d / %d（辞書 %d・パターン %d・断片 %d）、未訳 %d" % (
        sum(stats.values()), total, stats["dict"], stats["pattern"], stats["segments"], len(misses)))


if __name__ == "__main__":
    main()
