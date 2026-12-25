"""キャラクター作成の説明行（遺伝型・職能・分類）に、訳の抜けがないか調べる。

使い方: python tools/check_chargen.py <StreamingAssets> <配置先の Localization>

説明行はデータの中に <extrainfo>・<extra>・<line>・<p> のどれかで書かれ、ゲームは文字列テーブルを
Context「genotype.<Name>.extrainfo」などで引く。DLC の分は雛形に無く、手書きの
Strings.Diaspora.ja.xml で訳しているので、原文が増えたり変わったりしても、ほかの集計では気付けない。
抜けがあっても配置は止めない（一覧を出すだけ）。
"""
import glob
import os
import sys
import xml.etree.ElementTree as ET

CONTEXT = {'genotype': 'genotype.%s.extrainfo', 'subtype': 'subtype.%s.extrainfo',
           'category': 'genotypeCategory.%s.description', 'genotypecategory': 'genotypeCategory.%s.description'}
LINES = {'extrainfo', 'extra', 'line', 'p'}


def main():
    assets, loc = sys.argv[1:3]
    have = set()
    for path in glob.glob(os.path.join(loc, 'Strings*.xml')):
        for s in ET.parse(path).getroot().iter('string'):
            have.add((s.get('Context'), s.get('ID')))

    total, missing = 0, []

    def walk(node, owner, name):
        nonlocal total
        tag = node.tag.lower()
        if tag in CONTEXT and node.get('Name'):
            owner = CONTEXT[tag] % node.get('Name')
        text = (node.text or '').strip()
        if tag in LINES and owner and any(c.isalpha() for c in text):
            total += 1
            if (owner, text) not in have:
                missing.append((name, owner, text))
        for child in node:
            walk(child, owner, name)

    for sub in ('Base', 'DLC'):
        for path in sorted(glob.glob(os.path.join(assets, sub, '**', '*.xml'), recursive=True)):
            if 'ExampleLanguage' in path:
                continue
            with open(path, encoding='utf-8-sig') as f:
                data = f.read()
            low = data[:4000].lower()
            if '<genotype' not in low and '<subtype' not in low:
                continue
            walk(ET.fromstring(data), None, os.path.basename(path))

    print(f'キャラクター作成の説明行: {total} 行のうち訳の無いもの {len(missing)}')
    for row in missing:
        print('  未訳: ' + ' | '.join(row))


main()