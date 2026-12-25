"""操作の割り当て画面の名前（Base/Commands.xml）に、訳の抜けや原文の変更がないか調べる。

使い方: python tools/check_commands.py <StreamingAssets> <commands.tsv>

操作名は多言語対応を通らず、QudJPLang/Data/commands.tsv（ID・英語・訳）を CommandNamesPatch.cs が差し込む。
原文が増えたり変わったりしても、ほかの集計では気付けないので、配置のたびに調べる。抜けがあっても止めない。
"""
import glob
import os
import sys
import xml.etree.ElementTree as ET


def commands(assets):
    out = {}
    for path in sorted(glob.glob(os.path.join(assets, '**', '*.xml'), recursive=True)):
        with open(path, encoding='utf-8-sig') as f:
            data = f.read()
        if '<commands' not in data[:4000]:
            continue
        for c in ET.fromstring(data).iter('command'):
            if c.get('Category'):
                out.setdefault('@' + c.get('Category'), c.get('Category'))
            if c.get('DisplayText'):
                out[c.get('ID')] = c.get('DisplayText')
    return out


def main():
    want = commands(sys.argv[1])
    have = {}
    with open(sys.argv[2], encoding='utf-8-sig') as f:
        for line in f:
            p = line.rstrip('\r\n').split('\t')
            if len(p) == 3 and not line.startswith('#'):
                have[p[0]] = p
    bad = [(k, en) for k, en in want.items() if k not in have or have[k][1] != en or not have[k][2]]
    print(f'操作の割り当ての名前: {len(want)} 件のうち訳の無いもの・原文が変わったもの {len(bad)}')
    for row in bad:
        print('  未訳: ' + ' | '.join(row))
    for k in have:
        if k not in want:
            print('  ゲームに無い: ' + k)


if __name__ == '__main__':
    main()
