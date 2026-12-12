"""料理の材料・食事の文（HistorySpice.jsonc の spice.cooking の一部）の日本語版を作る。

出力は MOD の historyspice.ja.json。"lang": "ja" なので日本語を選んだときだけ読まれ、
キーの末尾の "=" は「追記でなく置き換え」（HistoricSpice.MergeModJson）。
置き換えるのは食事の文（cookTemplate・ate）・材料の組み立て（ingredient・pinchOf）・土地ごとの材料（terrain）だけ。
料理名（recipeNames）・料理本の名前（cookbooks）は英語のまま。歴史の生成で使う spice:adjectives などは使わず、
材料用の形容詞を cooking.adjJa に自前で持つ。

使い方: python -I tools/gen_cooking_spice.py <ゲームの Base フォルダ> QudJPLang/historyspice.ja.json
"""
import json
import os
import re
import sys

CREATURE_PART = "=creaturePossessive==creatureBodyPart="

COOK_TEMPLATE = [
    "=ingredients.andList=を鍋に入れてかき混ぜた。",
    "食事のため、見つかる物をかき集めた: =ingredients.andList=。\n\nそれを鍋に入れてかき混ぜた。",
    "あたりを探って、こんな材料を見つけた: =ingredients.andList=。\n\nそれを鍋に入れてかき混ぜた。",
    "材料をいくつか集めた: =ingredients.andList=。\n\nそれを鍋に入れてかき混ぜた。",
]
ATE = ["食事をとった。"]
PINCH_OF = ["ひとつまみの", "少しの", "少しの", "ひと振りの", "ほんの少しの", "ぱらりとひと振りの", "ひとなめ分の", "1ドラムの"]
ADJ = ["妙な", "古びた", "湿った", "乾いた", "干からびた", "色あせた", "小さな", "黒ずんだ", "ねばつく", "ほのかに光る",
       "粉っぽい", "傷んだ", "新鮮な", "香ばしい", "ざらついた", "柔らかい", "硬い", "ひんやりした", "生温かい",
       "怪しげな", "ありふれた", "上等な", "焦げた", "苦い", "甘い", "しょっぱい", "酸っぱい", "つややかな"]
T = "=spice:cooking.terrain.$terrain."
G = "=spice:cooking.terrain.General."
P = "=spice:cooking.pinchOf.!random="
A = "=spice:cooking.adjJa.!random="
INGREDIENT = [
    P + T + "someIngredients.!random=", P + A + T + "someIngredients.!random=",
    T + "aIngredients.!random=", A + T + "aIngredients.!random=",
    P + T + "someIngredients.!random=", P + A + T + "someIngredients.!random=",
    T + "aIngredients.!random=", A + T + "aIngredients.!random=",
    P + G + "someIngredients.!random=", P + A + G + "someIngredients.!random=",
    G + "aIngredients.!random=", A + G + "aIngredients.!random=",
]

# 土地ごとの材料の訳（英語 → 日本語）。固有の名前は Items・Creatures などの自作訳に合わせる
JA = {
    # 参照（同じ土地の中の別の表を引く）
    "=^:someEdible.!random=": "=^:someEdible.!random=", "=^:someInedible.!random=": "=^:someInedible.!random=",
    "=^:aEdible.!random=": "=^:aEdible.!random=", "=^:aInedible.!random=": "=^:aInedible.!random=",
    "=creaturePossessive= =creatureBodyPart=": CREATURE_PART,
    "congealed =tonicName=": "固まった=tonicName=",
    "page torn from =bookName=": "=bookName=から破り取ったページ",
    "=spice:commonPhrases.puff.!random= of =gasName=": "ひと吹きの=gasName=",
    "=spice:commonPhrases.astral.!random= =spice:objectNouns.!random|pluralize=": "星界のかけら",
    "=spice:commonPhrases.astral.!random= =spice:objectNouns.!random=": "星界のかけら",
    "=spice:adjectives.!random= clams": A + "ハマグリ",
    "=spice:adjectives.!random= clam": A + "ハマグリ",
    "=spice:adjectives.!random= seed": A + "種",
    "eroded remains of a =spice:history.gospels.EarlySultanate.vehicle.!random=": "星の乗り物の風化した残骸",
    # 一般
    "salt": "塩", "bones": "骨", "water": "水", "mint": "ミント", "saffron": "サフラン", "sesame": "ゴマ",
    "bulgur": "ブルグル", "cardamom": "カルダモン", "anise": "アニス", "berries": "ベリー", "cinnamon": "シナモン",
    "cumin": "クミン", "fenugreek": "フェヌグリーク", "uuyr": "ウーイル", "yyrabra": "イーラブラ", "paprika": "パプリカ",
    "vanilla": "バニラ", "foamcrete flake": "フォームクリートのかけら", "rust": "錆", "fulcrete flake": "フルクリートのかけら",
    "chrome": "クロム", "ash": "灰", "trash": "ごみ",
    "hunk of cheese": "チーズの塊", "crust of bread": "パンの耳", "mung bean": "緑豆", "soy bean": "大豆",
    "chickpea": "ヒヨコ豆", "sesame seed": "ゴマの種", "aniseed": "アニスの実", "berry": "ベリー", "apricot": "アンズ",
    "uuyr seed": "ウーイルの種", "yyrabra root": "イーラブラの根",
    "small stone": "小石", "cracked lens": "ひびの入ったレンズ", "fractured microchip": "割れたマイクロチップ",
    "burnt capacitor": "焼けたコンデンサー", "corroded circuit board": "腐食した回路基板",
    # 塩の砂丘
    "brinestalk": "ブラインストーク", "dogthorn": "ドッグソーン", "salt kraken larvae": "塩のクラーケンの幼生",
    "dromad hair": "ドロマドの毛", "dromad dander": "ドロマドのふけ", "Issachari nomad hair": "イサカリの遊牧民の髪",
    "dawnglider feather": "ドーングライダーの羽", "dawnglider egg": "ドーングライダーの卵", "dogthorn leaf": "ドッグソーンの葉",
    "thread from an Issachari banner": "イサカリの旗の糸", "fractus thorn": "フラクタスのとげ",
    # 塩沼
    "brineweed": "塩水草", "brine": "塩水", "witchwood": "ウィッチウッド", "glowfish cheek": "光る魚の頬肉",
    "dragonfly thorax": "トンボの胸", "croc meat": "ワニの肉", "fish meat": "魚の肉", "glowpad leaf": "光る葉",
    "blade of grass": "草の葉", "diaphanous wing": "透き通った羽", "dram of water": "1ドラムの水",
    # 砂漠の峡谷・丘陵・花畑
    "seed spit": "吐き出された種", "dog hair": "犬の毛", "shavings from a tortoise shell": "リクガメの甲羅の削りくず",
    "equimax hair": "エクイマックスの毛", "shale": "頁岩", "flake of shale": "頁岩のかけら",
    "thorn from a jilted lover": "振られた恋人のとげ", "boar tooth": "イノシシの牙", "chameleon horn": "カメレオンの角",
    "salthopper wing": "ソルトホッパーの羽", "glowcrow feather": "光るカラスの羽", "limestone": "石灰岩", "dust": "ほこり",
    "clay": "粘土", "gravel": "砂利", "silt": "泥", "tortoise shell": "リクガメの甲羅", "hermit dander": "隠者のふけ",
    "goat hair": "ヤギの毛", "pebble": "小石", "snapjaw fang": "スナップジョーの牙", "flower petals": "花びら",
    "flowers": "花", "flower petal": "花びら",
    # ジャングル
    "boar hair": "イノシシの毛", "ice frog spittle": "氷のカエルのつば", "albino ape hair": "白い猿の毛",
    "leech blood": "ヒルの血", "beetlebum chitin": "ビートルバムのキチン", "skunk hair": "スカンクの毛",
    "slug spit": "ナメクジのつば", "beetle chitin": "甲虫のキチン", "chip from the horn of a goatfolk": "ヤギ人の角のかけら",
    "swarmshade leaf": "スウォームシェイドの葉", "swarmshade root": "スウォームシェイドの根", "ziv leaf": "ジヴの葉",
    "ziv root": "ジヴの根", "shimscale leaf": "シムスケールの葉", "star palm frond": "スターパームの葉",
    "shimscale root": "シムスケールの根", "quillipede quill": "クイリピードの針", "mushroom cap": "キノコの傘",
    # 深いジャングル
    "ogre ape hair": "オーガ猿の毛", "crysteel shards": "クリスティールの破片", "lush acid": "濃い酸",
    "purple membrane": "紫の膜", "smeared urberry": "つぶれた原初の実", "nimbus bark": "ニンバスの樹皮",
    "star orchid dust": "スターオーキッドの粉", "displaced air": "押しのけられた空気", "mudroot": "マッドルート",
    "sunflower petal": "ヒマワリの花びら", "nachash tendril": "ナハシュの巻きひげ", "nachash root": "ナハシュの根",
    "nimbus leaf": "ニンバスの葉", "prism fragment": "プリズムのかけら", "fulcrete brick": "フルクリートのれんが",
    # 遺跡
    "scrap": "くず", "scrap crystal": "くず水晶", "scrap metal": "くず鉄", "scrap electronics": "電子部品のくず",
    "pure alloy": "純合金", "gunpowder": "火薬", "roasted antenna": "焼いた触角", "musket muzzle": "マスケット銃の銃口",
    "bolt from a rifle turret": "ライフル砲塔のボルト", "light attenuator": "光減衰器",
    "svardym spittle": "スヴァーディムのつば", "astral dander": "星界のふけ", "coolant": "冷却液", "antifreeze": "不凍液",
    "glass microtubing": "ガラスの極細管", "tetraxenonoglass": "テトラキセノノガラス", "psionic residue": "サイオニックの残りかす",
    "plasma": "プラズマ", "nanomaterials": "ナノ素材", "photonic matter": "光子物質", "vectorized pebbles": "ベクトル化した小石",
    "magnet": "磁石", "microcontroller": "マイクロコントローラー", "pristine circuit": "真新しい回路",
    "vectorized fossil": "ベクトル化した化石",
    # スピンドル
    "Eater dander": "喰らう者のふけ", "Spindle glitter": "スピンドルのきらめき", "flakes of grave moss": "墓苔のかけら",
    "bone dust": "骨の粉", "petrified hair": "石になった髪", "grave goods": "副葬品", "digestive jelly": "消化液のゼリー",
    "marble chalk": "大理石の粉", "sarcophagus juice": "石棺の汁", "bone brine": "骨の煮汁", "bone": "骨", "skull": "頭蓋骨",
    "clump of hair": "髪の塊", "piece of marble": "大理石のかけら", "stillvine leaf": "スティルヴァインの葉",
    "synthetic wing": "合成の翼", "charred bone": "焦げた骨", "mopango scale": "モパンゴのうろこ", "circuitboard": "回路基板",
    "cube of gelatin": "ゼラチンの立方体", "fingernail": "爪",
    # 水辺・山・菌類
    "madpole cheek": "マッドポールの頬肉", "madpole tooth": "マッドポールの歯", "bone of a cannibal": "人食いの骨",
    "lichen": "地衣類", "mold": "カビ", "fungus": "菌", "goop": "どろどろ", "smut": "黒穂", "sludge": "へどろ",
    "mushroom stalk": "キノコの柄", "toadstool": "毒キノコ",
    # バナナの林
    "musa": "バショウ", "plant matter": "植物のかけら", "gibbon hair": "テナガザルの毛",
    "asphodelyte petals": "アスフォデライトの花びら", "abraded stone": "すり減った石", "banana leaf": "バナナの葉",
    "banana peel": "バナナの皮", "chipped-off chunk of the Spindle": "スピンドルから欠け落ちた塊", "palm frond": "ヤシの葉",
    "dacca root": "ダッカの根", "diacalyptus leaf": "ディアカリプタスの葉", "gibbon eye": "テナガザルの目",
    "mural shaving": "壁画の削りくず",
    # ヒンノム湖・パラジウム礁
    "algae": "藻", "svardym egg shell": "スヴァーディムの卵の殻", "kelp": "昆布", "perch cheek": "パーチの頬肉",
    "eel hair": "ウナギの毛", "tunnel sponge": "トンネル海綿", "svardym drool": "スヴァーディムのよだれ",
    "algal water": "藻の水", "prism perch": "プリズムパーチ", "perch scale": "パーチのうろこ",
    "white esh feather": "白いエシュの羽", "junk dollar": "がらくたドル", "junk dollar spine": "がらくたドルのとげ",
    "sponge": "海綿", "spongy mass": "ふわふわの塊", "coral finger": "サンゴの指", "crysteel shard": "クリスティールの破片",
    "red coral": "赤サンゴ", "blue coral": "青サンゴ", "gold coral": "金サンゴ", "palladium": "パラジウム",
    "coral polyp": "サンゴのポリプ", "palladium strut": "パラジウムの支柱",
    # 月の階段
    "cool static": "ひんやりした雑音", "crystalline nectar": "結晶の蜜", "dilute static": "薄めた雑音",
    "psychal rhythm": "心のリズム", "candle quartz": "キャンドル水晶", "quantum fuzz": "量子の綿毛",
    "algebraic salt": "代数の塩", "quartz dust": "石英の粉", "hexagons": "六角形", "compressed thoughtstuff": "圧縮した思考の素",
    "entropy fungus": "エントロピー菌", "glitchtree leaves": "グリッチツリーの葉", "unimax tail hair": "ユニマックスの尾の毛",
    "dreamcrunglem": "ドリームクラングレム", "photons": "光子", "thoughtforms": "思考形態", "crystal flowers": "水晶の花",
    "crystal petal": "水晶の花びら", "psychal rhythm pebble": "心のリズムの小石", "hexagon": "六角形",
    "glitchtree leaf": "グリッチツリーの葉", "icosahedron": "正二十面体", "photon": "光子", "metacrystal": "メタクリスタル",
    "negative number": "負の数", "imaginary number": "虚数", "dream wren feather": "夢のミソサザイの羽",
    "leaf from Chavvah, the Tree of Life": "生命の樹チャヴァの葉", "platonic solid": "正多面体",
    "starshell scute": "星の殻の甲板", "blade of noise grass": "ノイズ草の葉",
    # ブライトシェオル
    "indeterminable qualia": "定めがたいクオリア", "dream dust": "夢の粉", "dim light": "ほの暗い光",
    "abstract form": "抽象的な形", "dim memory": "おぼろげな記憶", "bit": "ビット", "byte": "バイト",
    # 北シェバ
    "glittering spores": "きらめく胞子", "star dust": "星くず", "observation liquid": "観測液", "forest motes": "森の塵",
    "dust from the Great Machine": "大いなる機械のほこり", "ultraviolet light": "紫外線", "black shale flakes": "黒い頁岩のかけら",
    "Triangulum dust": "三角座のちり", "dark matter": "暗黒物質", "starship exhaust": "宇宙船の排気",
    "shattered stratum": "砕けた地層", "braided crysteel paper": "編んだクリスティールの紙",
    "labyrinthite flakes": "ラビリンサイトのかけら", "thurible smoke": "香炉の煙", "blueshifted dust of chrome": "青方偏移したクロムの粉",
    "shaving of understratum": "下層の削りくず", "pin from a dish horn": "皿形の角笛のピン", "sun ribbon panel": "太陽リボンのパネル",
    "pin from an underhorn": "下層の角のピン", "tiny crab": "小さなカニ", "shard from a glass dome": "ガラスのドームの破片",
    "force coupling": "力場の継手", "mover magnet": "移動用の磁石", "pin from a scrying horn": "透視の角笛のピン",
    "holographic coupler": "ホログラムの継手", "ecliptic glyph": "黄道の紋", "glittering spore": "きらめく胞子",
}


def load_jsonc(path):
    t = open(path, encoding="utf-8").read()
    out, i, ins = [], 0, False
    while i < len(t):
        c = t[i]
        if ins:
            out.append(c)
            if c == "\\":
                out.append(t[i + 1])
                i += 2
                continue
            if c == '"':
                ins = False
        elif c == '"':
            ins = True
            out.append(c)
        elif t.startswith("//", i):
            while i < len(t) and t[i] != "\n":
                i += 1
            continue
        elif t.startswith("/*", i):
            i = t.index("*/", i) + 2
            continue
        else:
            out.append(c)
        i += 1
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", "".join(out)))


def main():
    base, out = sys.argv[1], sys.argv[2]
    spice = load_jsonc(os.path.join(base, "HistorySpice.jsonc"))["spice"]
    terrain = {}
    missing = []
    for name, tables in spice["cooking"]["terrain"].items():
        t = {}
        for key, arr in tables.items():
            ja = []
            for x in arr:
                if x in JA:
                    ja.append(JA[x])
                else:
                    missing.append(x)
            t[key + "="] = ja
        terrain[name] = t
    doc = {
        "lang": "ja",
        "spice": {
            "cooking": {
                "ate=": ATE,
                "cookTemplate=": COOK_TEMPLATE,
                "ingredient=": INGREDIENT,
                "pinchOf=": PINCH_OF,
                "adjJa=": ADJ,
                "terrain": terrain,
            }
        },
    }
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("土地", len(terrain), "／訳の無い語:", ", ".join(sorted(set(missing))) or "なし")
    if missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
