"""Quests.ja.xml に元のクエスト定義の属性を補う。

ゲームの QuestLoader.HandleQuest は、同じ ID のクエストを読み直すたびに
StepsByID を空にし、QuestGiverName などを属性の値（無ければ null）で上書きする。
言語ファイルに表示文だけを書くと、ステップの XP などが消えて経験値が 0 になり、
言語ファイルに無いステップはクエストから消える。そこで元の定義から
表示文以外の属性と、抜けているステップを写す。

使い方: python -I fix_quests_xml.py <Quests.ja.xml> <元の Quests.xml>...
"""
import sys
import xml.etree.ElementTree as ET

DISPLAY = {"Name", "ID", "Accomplishment", "Hagiograph", "Gospel"}
QUEST_RESET = ("QuestGiverName", "QuestGiverLocationName", "QuestGiverLocationZoneID")


def key_of(el):
    return el.get("ID") or el.get("Name")


def main():
    out_path, sources = sys.argv[1], sys.argv[2:]
    base = {}
    for src in sources:
        for q in ET.parse(src).getroot().iter("quest"):
            base[key_of(q)] = q

    tree = ET.parse(out_path)
    root = tree.getroot()
    fixed_attr = added = 0
    for q in root.iter("quest"):
        bq = base.get(key_of(q))
        if bq is None:
            continue
        for a in QUEST_RESET:
            if bq.get(a) is not None and q.get(a) is None:
                q.set(a, bq.get(a))
        lang_steps = {key_of(s): s for s in q.findall("step")}
        for s in list(q.findall("step")):
            q.remove(s)
        for bs in bq.findall("step"):
            sid = key_of(bs)
            s = lang_steps.pop(sid, None)
            if s is None:
                s = ET.Element("step", {"ID": sid, "Name": bs.get("Name", sid)})
                added += 1
            for a, v in bs.attrib.items():
                if a not in DISPLAY and s.get(a) is None:
                    s.set(a, v)
                    fixed_attr += 1
            have = {c.tag for c in s}
            for c in bs:
                if c.tag not in have:
                    s.append(c)
            q.append(s)
        for s in lang_steps.values():  # 元に無いステップ（DLC など）はそのまま残す
            q.append(s)
    ET.indent(root)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)
    print(f"Quests.ja.xml: 属性を補った {fixed_attr} / 補ったステップ {added}")


if __name__ == "__main__":
    main()
