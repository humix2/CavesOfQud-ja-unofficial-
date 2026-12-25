"""翻訳の進み具合を集計し、README に貼る表を作る。

  python tools/coverage.py            表（Markdown）と、残っている未訳の内訳を表示
  python tools/coverage.py --list     まだ訳していないものを 1 件ずつ表示
  python tools/coverage.py --keep     英語のままでよいと判断したものを理由ごとに表示

deploy.ps1 が書き出す tools/strings/ の coverage-data.tsv・untranslated-data.tsv・untranslated.tsv を読む。
訳の無い項目を「英語のままでよいもの」（KEEP の規則に当てはまるもの）と「まだ訳していないもの」に分ける。
どの規則にも当てはまらないものは、必ず「まだ訳していないもの」に数える。"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "strings")

INTERNAL = "ゲームが内部で使う値（操作キーの文字、true / false、照合用の名前）"
GRAMMAR = "日本語の文では要らない語（冠詞 the / some、前置詞、数え方）"
ELSEWHERE = "文全体を別の所で訳しているもの（動詞、ダメージの原因）"
SYMBOL = "記号・略語・固有の表記（「……」、UI、AV / DV、権利の表示）"
DEV = "開発用・未使用の文"

# (理由, ファイル名, 場所の最後の要素, 項目, 英文)。None は何でもよい。場所に「/」を書いたら道筋の全体と比べる。上から順に、先に当たったものを使う
KEEP = [
    (INTERNAL, r"InventoryActions", r"key|preferToHighlight", None, None),
    (INTERNAL, None, r"xtagGrammar", r"Proper|massNoun", r"true|false"),
    (INTERNAL, None, None, r"ProperName", r"true|false"),
    (INTERNAL, None, r"tag\[HeroNameTitle\w+\]", None, None),
    (INTERNAL, None, r"tag\[(DisplayCharacter|PronounSet)\]", None, None),
    (INTERNAL, r"Books", r"book\[\w+\]", r"Title", r"[A-Z]\w+"),
    (INTERNAL, r"Items", r"part\[ArmsOnEquip\]", r"Category", None),
    (INTERNAL, r"Strings", r"HistoricEvent .*|Last Sultan Name|Golem Quest Mount Build Key|treasure grass .*", None, None),

    (GRAMMAR, None, r"xtagGrammar", r"iArticle|adjunctNoun|adjunctNounPost", None),
    (GRAMMAR, None, None, r"(In)?[Dd]efiniteArticle", None),
    (GRAMMAR, None, r"tag\[(In)?[Dd]efiniteArticle\]|tag\[FallPreposition\]", None, None),
    (GRAMMAR, None, None, r"Preposition|NamePreposition", None),
    (GRAMMAR, r"Strings", r".*([Aa]rticle|[Pp]reposition).*|Make(And|Or)List Final .*", None, r"the ?|some|and|or|in|by"),

    (ELSEWHERE, None, None, r"PassByVerb|VerbOnBoot\w+|FabricateVerb|HarvestVerb|ActivationVerb", None),
    (ELSEWHERE, None, r"part\[RefractLight\]", r"Verb", None),
    (ELSEWHERE, r"Liquids", r"verb|circulatoryLoss\w+", None, None),
    (ELSEWHERE, r"Liquids", None, r"Message|DamageMessage", None),
    (ELSEWHERE, r"DamageTypes", None, None, None),
    (ELSEWHERE, r"PhysicalPhenomena", r"part\[Render\]", r"DisplayName", r"pool"),
    (ELSEWHERE, r"Creatures", r".*Cherub\]/xtagTextFragments", r"Skin|PoeticFeatures", None),
    (ELSEWHERE, r"Strings", r".*([Vv]erb|Adjective|VerbOnBoot\w+|=intoWalls#totalWalls= replacer|\(TODO\)).*", None, None),

    (SYMBOL, None, None, None, r"[^A-Za-z]*[A-Za-z]?[^A-Za-z]*"),
    (SYMBOL, r"Options", None, r"Category", r"UI"),
    (SYMBOL, r"Statistics", None, None, r"[A-Z][A-Za-z]{1,2}"),
    (SYMBOL, r"Creatures", r"part\[Render\]", None, r"1-FF"),
    (SYMBOL, r"Worlds", None, r"Name", r"vqvtl 3"),
    (SYMBOL, r"Worlds", None, r"DisplayName", r"Qud"),
    (SYMBOL, r"Strings", r"keybind", None, None),
    (SYMBOL, r"Strings.*", None, None, r"(=[^= ]+=)+"),
    (SYMBOL, None, None, r"\(text\)", r"(\\n|\s)*<(stat|saveline) [^>]*/>(\\n|\s)*"),
    (SYMBOL, r"Manual|Books", None, r"\(text\)", r".*(Created by|License for).*"),

    (DEV, r"Strings.*", None, None, r"BASE SLYNTH .*|\[begin pax quest\]|\[pick a limb to infect\]|.*=MARKOVSENTENCE=.*"),
    (DEV, r"Strings", r".*(should never be used|[Dd]ebug|Wish|Error).*", None, None),
    (DEV, r"Walls", r"part\[Description\]", None, r"\[wall\]|sultan_wall"),
    (DEV, r"Items", r"part\[Render\]", None, r"BaseFloat"),
    (DEV, r"Furniture", None, r"NoAdjustSpecFailureDescription", None),
]

# README の表の行（種類, ファイル名の正規表現）。どれにも当たらなければ「その他のデータ」
GROUPS = [
    ("会話", r"Strings\.Conversations"),
    ("メニュー・メッセージなど、コードの中の文", r"Strings"),
    ("アイテム・食べ物・改造", r"Items|Foods|Mods"),
    ("生き物・派閥", r"Creatures|Factions|ChiliadFactions"),
    ("家具・壁・隠しオブジェクト", r"Furniture|Walls|HiddenObjects"),
    ("変異・スキル・能力", r"Mutations|HiddenMutations|Skills|ActivatedAbilities"),
    ("本", r"Books"),
    ("クエスト", r"Quests"),
    ("地名・地形", r"Worlds|WorldTerrain|ZoneTerrain|Biomes"),
    ("設定・操作メニュー", r"Options|InventoryActions"),
    ("DLC「Diaspora」のデータ", r"DLC\..*"),
    ("その他のデータ", r".*"),
]


def rows(name):
    with open(os.path.join(DIR, name), encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if line and not line.startswith("#"):
                yield line.split("\t")


def reason(file, path, attr, en):
    # 会話・文字列表の文脈には「/」が入ることがあるので、データ XML だけ最後の要素を取る
    leaf = path if file.startswith("Strings") else path.rsplit("/", 1)[-1]
    for why, *pats in KEEP:
        if (all(p is None or re.fullmatch(p, v, re.S) for p, v in zip(pats, (file, leaf, attr, en)))
                or "/" in (pats[1] or "") and re.fullmatch(pats[1], path) and re.fullmatch(pats[0], file) and re.fullmatch(pats[2], attr)):
            return why
    return None


def group(file):
    return next(g for g, p in GROUPS if re.fullmatch(p, file))


def main():
    done, total = collections.Counter(), collections.Counter()
    for r in rows("coverage-data.tsv"):
        if r[0] == "file":
            continue
        g = group(r[0].replace(".example.xml", ""))
        done[g] += int(r[1])
        total[g] += int(r[2])
    missing = [(r[0].replace(".example.xml", ""), r[1], r[2], r[3] if len(r) > 3 else "") for r in rows("untranslated-data.tsv")]
    code = [("Strings", r[0], "ID", r[1]) for r in rows("untranslated.tsv")]
    # 文字列表の全体の件数は、build_strings_ja.py が一覧の先頭に書く
    with open(os.path.join(DIR, "untranslated.tsv"), encoding="utf-8") as f:
        n = int(re.search(r"全体 (\d+)", f.readline()).group(1))
    g = group("Strings")
    total[g] += n
    done[g] += n - len(code)

    keep, left, why_n = collections.Counter(), collections.Counter(), collections.Counter()
    kept, todo = collections.defaultdict(list), []
    for m in missing + code:
        g, w = group(m[0]), reason(*m)
        if w:
            keep[g] += 1
            why_n[w] += 1
            kept[w].append(m)
        else:
            left[g] += 1
            todo.append(m)
    for g in total:
        if total[g] - done[g] != keep[g] + left[g]:
            sys.exit(f"件数が合いません: {g} 全体 {total[g]} 訳済み {done[g]} 一覧 {keep[g] + left[g]}")

    if "--list" in sys.argv:
        for m in todo:
            print("\t".join(m))
        return
    if "--keep" in sys.argv:
        for w, ms in kept.items():
            print(f"== {w}（{len(ms)} 件）")
            for m in ms:
                print("\t".join(m))
        return

    def pct(a, b):
        # 残りがあるのに四捨五入で 100.0% と出ないようにする
        v = int(1000 * a / b) / 10
        return "**100%**" if a == b else f"{v:.1f}%"

    print("| 種類 | 訳済み | 未訳 | 割合 | 英語のままでよいもの |\n|---|---:|---:|---:|---:|")
    for g, _ in GROUPS:
        print(f"| {g} | {done[g]:,} | {left[g]:,} | {pct(done[g], done[g] + left[g])} | {keep[g]:,} |")
    d, l, k = sum(done.values()), sum(left.values()), sum(keep.values())
    print(f"| **合計** | **{d:,}** | **{l:,}** | **{pct(d, d + l).strip('*')}** | **{k:,}** |\n")
    for w, c in why_n.most_common():
        print(f"- {w}：{c:,}件")
    print("\n未訳の内訳")
    for (f, a), c in collections.Counter((m[0], m[2]) for m in todo).most_common():
        print(f"  {c:4} {f} {a}")


if __name__ == "__main__":
    main()
