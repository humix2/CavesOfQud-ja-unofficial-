"""ゲームの雛形（ExampleLanguage/*.example.xml、訳す所に ▶）と、配置した翻訳 XML（*.ja.xml）を
項目ごとに突き合わせ、見比べられる HTML を作る。

  python tools/compare_xml.py <ExampleLanguage> <配置先の Localization> <出力 HTML>

状態:
  訳あり   … 日本語の訳が入っている
  英語のまま … 訳の XML に項目はあるが日本語が無い（必須の属性を英語で埋めたものなど）
  未訳     … 訳の XML に項目が無い（ゲームは英語の原文を出す）
DLC 側のデータ（StreamingAssets/DLC）は雛形に無いので対象外。"""
import glob
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

MARK = "▶"
JA = re.compile(r"[぀-ヿ㐀-鿿！-ﾟ]")
KEY_NAMES = ["Name", "ID", "Command", "Class", "Part", "Tags", "WillBuy", "WillSell",
             "MatchAny", "Inverse", "Level", "x", "y", "name", "Type", "Context", "Key"]


# 雛形で ▶ が付いていても訳さないもの（操作のキー、キーの位置を決める英単語）
NO_TRANSLATE = {"key", "preferToHighlight"}
# 比較しないファイル（名前の自動生成の音節など。訳すと名前が壊れる）
SKIP_FILES = {"Naming.example.xml"}


def load(path):
    try:
        return ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        return None


def inner(e):
    """要素の中身（子要素を含む）を文字列で"""
    return (e.text or "") + "".join(ET.tostring(c, encoding="unicode") for c in e)


def keys_of(e):
    """照合に使う属性: キーになりうる属性のうち、原文側で訳す印（▶）の付いていないもの"""
    return [k for k in KEY_NAMES if e.get(k) is not None and not e.get(k).startswith(MARK)]


def pair(ex, ja, path, out):
    """雛形の要素と訳の要素を対応づける。同じ名前・キーの兄弟は出現順で区別する"""
    seen = {}
    for c in ex:
        ks = keys_of(c)
        i = c.tag + "".join(f"[{k}={c.get(k)}]" for k in ks)
        n = seen.get(i, 0)
        seen[i] = n + 1
        match = None
        if ja is not None:
            m = 0
            for jc in ja:
                if jc.tag == c.tag and all(jc.get(k) == c.get(k) for k in ks):
                    if m == n:
                        match = jc
                        break
                    m += 1
        p = f"{path}/{i}" + (f"#{n}" if n else "")
        out.append((p, c, match))
        pair(c, match, p, out)

def strings_rows(fname, ex, ja):
    jmap = {}
    if ja is not None:
        for s in ja.iter("string"):
            jmap[(s.get("Context"), s.get("ID"))] = s.get("Value") if s.get("Value") is not None else inner(s)
    rows = []
    for s in ex.iter("string"):
        en = inner(s).lstrip(MARK)
        key = (s.get("Context"), s.get("ID"))
        rows.append((fname, s.get("Context") or "", "", en, jmap.get(key)))
    return rows


def data_rows(fname, ex, ja):
    pairs = []
    pair(ex, ja, "", pairs)
    rows = []
    for p, e, j in pairs:
        for k, v in e.attrib.items():
            if v.startswith(MARK):
                rows.append((fname, p, k, v[1:], j.get(k) if j is not None else None))
        if e.text and e.text.startswith(MARK) and e.tag not in NO_TRANSLATE:
            en = inner(e)[1:]
            jv = inner(j) if j is not None and (j.text or len(j)) else None
            rows.append((fname, p, "(text)", en, jv))
    return rows

def status(en, ja):
    if ja is None:
        return "未訳"
    if JA.search(ja):
        return "訳あり"
    return "英語のまま"


def main():
    example, loc, out = sys.argv[1:4]
    rows = []
    for p in sorted(glob.glob(os.path.join(example, "*.example.xml"))):
        name = os.path.basename(p)
        if name in SKIP_FILES:
            continue
        ex = load(p)
        if ex is None:
            continue
        ja = load(os.path.join(loc, name.replace(".example.", ".ja.")))
        short = name.replace(".example.xml", "")
        if name.startswith("Strings"):
            rows += strings_rows(short, ex, ja)
        else:
            rows += data_rows(short, ex, ja)
    data = [[f, p, k, en, ja if ja is not None else "", status(en, ja)] for f, p, k, en, ja in rows]
    summary = {}
    for r in data:
        s = summary.setdefault(r[0], {"訳あり": 0, "英語のまま": 0, "未訳": 0})
        s[r[5]] += 1
    tot = {"訳あり": 0, "英語のまま": 0, "未訳": 0}
    for s in summary.values():
        for k in tot:
            tot[k] += s[k]
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
                .replace("__SUMMARY__", json.dumps(summary, ensure_ascii=False)))
    print(f"比較表: {out}")
    print(f"  全 {len(data)} 項目: 訳あり {tot['訳あり']} / 英語のまま {tot['英語のまま']} / 未訳 {tot['未訳']}")


PAGE = r"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>原文と訳の比較（QudJP Lang）</title>
<style>
body{font-family:"Yu Gothic UI","Meiryo",sans-serif;margin:0;background:#f6f7f8;color:#222}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ccc;padding:8px 12px;z-index:2}
h1{font-size:16px;margin:0 0 6px}
.ctl{display:flex;gap:10px;flex-wrap:wrap;align-items:center;font-size:13px}
input[type=search]{width:280px;padding:3px 6px}
main{display:flex;gap:12px;padding:10px 12px}
#side{width:300px;flex:none;font-size:12px}
#side table{border-collapse:collapse;width:100%;background:#fff}
#side td,#side th{border-bottom:1px solid #eee;padding:3px 5px;text-align:right}
#side td:first-child,#side th:first-child{text-align:left}
#side tr{cursor:pointer}#side tr.sel{background:#dbeafe}
.bar{height:6px;background:#eee;margin-top:2px}.bar i{display:block;height:6px;background:#3b82f6}
#list{flex:1;min-width:0}
table.rows{border-collapse:collapse;width:100%;background:#fff;font-size:13px;table-layout:fixed}
table.rows th{background:#eef;text-align:left;padding:4px;position:sticky;top:76px}
table.rows td{border-top:1px solid #eee;padding:4px;vertical-align:top;white-space:pre-wrap;word-break:break-word}
td.k{font-size:11px;color:#666}
tr.未訳 td.s{color:#b91c1c;font-weight:bold}tr.英語のまま td.s{color:#b45309;font-weight:bold}tr.訳あり td.s{color:#15803d}
#more{margin:10px;padding:6px 14px}
</style></head><body>
<header><h1>原文と訳の比較（ゲームの雛形 ExampleLanguage ⇔ 配置した *.ja.xml）</h1>
<div class="ctl">
<label><input type="checkbox" class="st" value="未訳" checked>未訳</label>
<label><input type="checkbox" class="st" value="英語のまま" checked>英語のまま</label>
<label><input type="checkbox" class="st" value="訳あり">訳あり</label>
<input type="search" id="q" placeholder="原文・訳文・場所で検索">
<span id="count"></span></div></header>
<main><div id="side"><table id="sum"></table></div>
<div id="list"><table class="rows"><colgroup><col style="width:16%"><col style="width:7%"><col style="width:37%"><col style="width:33%"><col style="width:7%"></colgroup>
<thead><tr><th>場所</th><th>項目</th><th>原文</th><th>訳</th><th>状態</th></tr></thead><tbody id="tb"></tbody></table>
<button id="more">さらに表示</button></div></main>
<script>
const D=__DATA__, S=__SUMMARY__;
let file=null, shown=0, hits=[];
const esc=s=>s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
function sum(){
  const t=document.getElementById('sum');
  let tot={訳あり:0,英語のまま:0,未訳:0};
  const names=Object.keys(S).sort((a,b)=>(S[b].未訳+S[b].英語のまま)-(S[a].未訳+S[a].英語のまま));
  names.forEach(n=>{for(const k in tot)tot[k]+=S[n][k]});
  const row=(n,s,label)=>{const all=s.訳あり+s.英語のまま+s.未訳,p=all?Math.round(s.訳あり*100/all):0;
    return `<tr data-f="${n??''}" class="${file===n?'sel':''}"><td>${esc(label)}<div class="bar"><i style="width:${p}%"></i></div></td><td>${s.未訳}</td><td>${s.英語のまま}</td><td>${s.訳あり}</td><td>${p}%</td></tr>`};
  t.innerHTML='<tr><th>ファイル</th><th>未訳</th><th>英語</th><th>訳あり</th><th>率</th></tr>'+row(null,tot,'（すべて）')+names.map(n=>row(n,S[n],n)).join('');
  t.querySelectorAll('tr[data-f]').forEach(r=>r.onclick=()=>{file=r.dataset.f||null;sum();filter()});
}
function filter(){
  const st=[...document.querySelectorAll('.st:checked')].map(c=>c.value);
  const q=document.getElementById('q').value.toLowerCase();
  hits=D.filter(r=>(!file||r[0]===file)&&st.includes(r[5])&&(!q||(r[1]+r[3]+r[4]).toLowerCase().includes(q)));
  document.getElementById('count').textContent=hits.length+' 件';
  document.getElementById('tb').innerHTML='';shown=0;more();
}
function more(){
  const h=hits.slice(shown,shown+300).map(r=>`<tr class="${r[5]}"><td class="k">${esc(r[0])}<br>${esc(r[1])}</td><td class="k">${esc(r[2])}</td><td>${esc(r[3])}</td><td>${esc(r[4])}</td><td class="s">${r[5]}</td></tr>`).join('');
  document.getElementById('tb').insertAdjacentHTML('beforeend',h);shown+=300;
  document.getElementById('more').style.display=shown<hits.length?'':'none';
}
document.querySelectorAll('.st').forEach(c=>c.onchange=filter);
let tm;document.getElementById('q').oninput=()=>{clearTimeout(tm);tm=setTimeout(filter,200)};
document.getElementById('more').onclick=more;
sum();filter();
</script></body></html>
"""

if __name__ == "__main__":
    main()
