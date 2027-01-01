"""村まわりの HistorySpice を日本語にする。

出力:
  QudJPLang/historyspice.village.ja.json
    "lang":"ja" 付きの上書き。日本語を選んでいるときだけゲームが読み込む（HistoricSpice.Init）。
    村の会話（村長・番人・移住者・ペット）、ことわざ、うわさ話、村の説明文、クエストの依頼文を日本語の型に差し替える。
    英語の歴史文（gospels など）と共有している語彙（commonPhrases・instancesOf など）には手を付けず、
    日本語の型が使う語彙は jaVillage の下に別に持つ。
  tools/data/TextFragments.tsv
    生き物ごとの断片（xtagTextFragments の Activity・VillageActivity・SacredThing・ArableLand・ValuedOre・
    GuestActivity・NeedsItemFor）の手訳。
    属性の値（カンマ区切りの候補の並び）をそのまま英文のキーにする。build_ja.py がどの雛形でも読む。

断片の形:
  Activity・VillageActivity・GuestActivity は動詞の終止形の句（「うちの食べ物を食べる」）。型の側で「〜のに飽きた」「〜のが日課だ」とつなぐ。
  SacredThing・ArableLand・ValuedOre は名詞句。
  NeedsItemFor は「〜ために」などの句（後に「、それが欲しい」が続く）。

ゲーム本体の更新で HistorySpice.jsonc や断片が増えたら流し直す。足りない訳があれば終了コード 1。
使い方: python -I tools/gen_village_spice.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = r"D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud\CoQ_Data\StreamingAssets"
SPICE = os.path.join(GAME, "Base", "HistorySpice.jsonc")
OUT_JSON = os.path.join(ROOT, "QudJPLang", "historyspice.village.ja.json")
OUT_TSV = os.path.join(ROOT, "tools", "data", "TextFragments.tsv")


def load_spice():
    t = open(SPICE, encoding="utf-8").read()
    t = re.sub(r"^\s*//.*$", "", t, flags=re.M)
    t = re.sub(r",(\s*[\]}])", r"\1", t)
    return json.loads(t)["spice"]


# ---------------------------------------------------------------- 断片（xtagTextFragments）
FRAG = {
    "Activity": {
        "basking in the shade": "日陰でくつろぐ",
        "basking in the sun": "日なたぼっこをする",
        "being crawled over by insects": "虫に体を這い回られる",
        "bludgeoning things to death": "ものを殴り殺す",
        "burrowing into the earth": "土に潜る",
        "chirping at peers": "仲間にさえずる",
        "croaking under the Beetle Moon": "甲虫の月の下で鳴く",
        "droning for the hive": "巣のために羽音を立てる",
        "finding weird artifacts": "奇妙な遺物を見つける",
        "going about the tedious work of speaking to peers": "仲間と話すという退屈な務めをこなす",
        "gorging on the flesh of beasts by starlight": "星明かりの下で獣の肉をむさぼる",
        "hissing under the Beetle Moon": "甲虫の月の下でシューシュー鳴く",
        "howling at the Beetle Moon": "甲虫の月に吠える",
        "hunting and gathering": "狩りと採集をする",
        "incubating larvae": "幼虫を温める",
        "inside shells": "殻にこもる",
        "keeping the lah tame": "ラーを手なずけておく",
        "laying eggs": "卵を産む",
        "liquifying and congealing": "溶けては固まる",
        "napping in the shade": "日陰で昼寝する",
        "napping under the high salt sun": "高く昇った塩の太陽の下で昼寝する",
        "nesting": "巣ごもりする",
        "nestling in brineweed": "ブラインウィードに身をうずめる",
        "nibbling algae": "藻をかじる",
        "picking the meat off bones": "骨から肉をむしる",
        "plodding along": "のろのろと歩く",
        "putting roots down in the ground": "地面に根を下ろす",
        "raiding villages": "村を襲う",
        "reclining on warm rocks": "温かい岩の上で寝そべる",
        "recompositing meaning from centuries of bit flips": "何世紀ものビット反転から意味を組み直す",
        "resorbing matter": "物質を吸収し直す",
        "roaming around idly": "あてもなくうろつく",
        "roaming the curvature": "曲面をさまよう",
        "roaring at glowfish": "光る魚に吠えかかる",
        "rummaging through dung": "糞をあさる",
        "scrounging for food": "食べ物をあさる",
        "scuttling without purpose": "目的もなく這い回る",
        "singing birdsong": "鳥の歌を歌う",
        "sitting open invitingly": "誘うように口を開けて座る",
        "sleeping and chasing birds all through the day": "一日じゅう眠っては鳥を追いかける",
        "swallowing insects": "虫を飲み込む",
        "swaying in the wind": "風に揺れる",
        "swimming in circles": "ぐるぐる泳ぎ回る",
        "tunneling through the earth": "土にトンネルを掘る",
        "undulating": "うねる",
        "undulating serenely": "穏やかにうねる",
        "waiting for errant insects": "迷い込む虫を待つ",
        "wandering the salt dunes": "塩の砂丘をさまよう",
    },
    "VillageActivity": {
        "basking in the shade": "日陰でくつろぐ",
        "basking in the sun": "日なたぼっこをする",
        "bathing in our stews": "うちのシチューで水浴びする",
        "being inscrutable": "何を考えているのか分からない顔をする",
        "belting out birdsong": "鳥の歌を声高らかに歌う",
        "chirping at us": "わたしたちにさえずる",
        "communing with objects": "物と心を通わせる",
        "crawling about": "そこらを這い回る",
        "croaking under the Beetle Moon": "甲虫の月の下で鳴く",
        "eating our food": "うちの食べ物を食べる",
        "emitting a monotone pulse": "単調な信号を発する",
        "fastidiously nesting": "きちょうめんに巣を整える",
        "hibernating by our hearth": "うちの炉端で冬眠する",
        "hissing under the Beetle Moon": "甲虫の月の下でシューシュー鳴く",
        "howling at the moon": "月に吠える",
        "incubating larvae": "幼虫を温める",
        "jiggling rhythmically": "調子よくぷるぷる揺れる",
        "laying eggs and clicking": "卵を産んではカチカチ鳴らす",
        "laying its eggs": "卵を産む",
        "liquifying and congealing": "溶けては固まる",
        "lounging around": "ごろごろする",
        "making worm stews of our stews": "うちのシチューを虫のシチューにしてしまう",
        "multiplying in droves": "どんどん増える",
        "nestling in our brineweed": "うちのブラインウィードに身をうずめる",
        "peeling and eating musa": "バショウの皮をむいて食べる",
        "picking the meat off discarded bones": "捨てた骨から肉をむしる",
        "putting roots down in the ground": "地面に根を下ろす",
        "ramming things with @their@ horns": "角で物に体当たりする",
        "reading books": "本を読む",
        "reclining on warm rocks": "温かい岩の上で寝そべる",
        "reinforcing the walls of our homes": "うちの家の壁を補強する",
        "sitting in a ruminative pose": "物思いにふける格好で座る",
        "sitting open invitingly": "誘うように口を開けて座る",
        "sleeping in our bedrolls and sitting in our chairs": "うちの寝袋で眠ってうちの椅子に座る",
        "sleeping in our homes": "うちの家で眠る",
        "sleeping inside its shell": "殻の中で眠る",
        "swaying in the wind": "風に揺れる",
        "tending to our fields": "うちの畑の世話をする",
        "undulating": "うねる",
        "undulating near our stews": "うちのシチューのそばでうねる",
        "weaving webs in our homes": "うちの家に巣を張る",
    },
    "SacredThing": {
        "abundant food": "豊かな食べ物",
        "alcohol": "酒",
        "artistry": "芸術の技",
        "berries and twigs": "木の実と小枝",
        "bread and wine": "パンとワイン",
        "burrowing": "穴掘り",
        "burrows": "巣穴",
        "carbon dioxide": "二酸化炭素",
        "chirping by the light of the Beetle Moon": "甲虫の月明かりの下でのさえずり",
        "chitin": "キチン質",
        "drinking water from the soil": "土から水を飲むこと",
        "every hue of green": "あらゆる色合いの緑",
        "fluid dynamics": "流体力学",
        "gelatin": "ゼラチン",
        "grains of the earth": "大地の穀物",
        "graph theory": "グラフ理論",
        "having neither arms nor legs": "腕も脚も持たないこと",
        "having neither arms nor legs nor a head": "腕も脚も頭も持たないこと",
        "hexapoda": "六脚類",
        "honey": "はちみつ",
        "howling at the Beetle Moon": "甲虫の月に吠えること",
        "insect larvae": "虫の幼虫",
        "judgemental silence": "とがめるような沈黙",
        "larvae": "幼虫",
        "laying roots": "根を張ること",
        "machine life": "機械の生命",
        "naps": "昼寝",
        "necrotic biomass": "壊死した生体組織",
        "nesting": "巣づくり",
        "ooze": "軟泥",
        "otherness": "異質さ",
        "painting": "絵画",
        "peace and quiet": "平穏と静けさ",
        "pentalogies": "五部作",
        "philosophy": "哲学",
        "picking the meat from bones": "骨から肉をむしること",
        "platonic solids": "プラトンの立体",
        "pocket dimensions": "ポケット次元",
        "poetry": "詩",
        "ponds": "池",
        "pottery": "陶芸",
        "prattle": "おしゃべり",
        "quincunxes": "五点形",
        "shade from the salt sun": "塩の太陽をさえぎる日陰",
        "snarling": "うなり声",
        "stone fruit": "核果",
        "the Kasaphescence": "カサフェセンス",
        "the act of procreating": "子をなす営み",
        "the art of pinching": "はさむ技",
        "the art of speech and song": "言葉と歌の技",
        "the carapace": "甲羅",
        "the fin": "ひれ",
        "the gift of flight": "空を飛ぶという天与の力",
        "the home": "わが家",
        "the membrane": "膜",
        "the necessity of water": "水の大切さ",
        "the protection of an exoskeleton": "外骨格の守り",
        "the safety of enclosure": "囲いの中の安全",
        "the salt sun": "塩の太陽",
        "the salt-strewn air": "塩の舞う空気",
        "the sanctum of a hollow place": "うつろな場所という聖域",
        "the serenity of safety": "安全の安らぎ",
        "the sun": "太陽",
        "the tilled land of others": "他人の耕した土地",
        "vegetables": "野菜",
        "warm meals": "温かい食事",
        "warm rocks": "温かい岩",
        "warmth": "ぬくもり",
        "water": "水",
        "worms": "虫",
        "xenophagy": "異種食",
    },
    "ArableLand": {
        "a moist place": "湿った土地",
        "ample sunlight": "たっぷりの日差し",
        "arable land": "耕せる土地",
        "defenseless villages": "無防備な村",
        "free matter": "遊離した物質",
        "gelatin": "ゼラチン",
        "grazeland": "放牧地",
        "hapless farmers": "不運な農夫",
        "high branches": "高い枝",
        "hiving grounds": "巣を作る場所",
        "lakes": "湖",
        "livestock": "家畜",
        "nesting grounds": "営巣地",
        "pools of liquid": "液体のたまり",
        "pools of water": "水たまり",
        "quiet meadows": "静かな草地",
        "ripe corpses": "熟れた死骸",
        "rivers": "川",
        "shady nooks": "日陰の片隅",
        "the bounty of the earth": "大地の恵み",
        "the homes of sedentary creatures": "定住する生き物の住みか",
        "warm rocks": "温かい岩",
    },
    "ValuedOre": {
        "artifacts": "遺物",
        "carbon dioxide": "二酸化炭素",
        "chrome": "クローム",
        "chrome baubles": "クロームの飾り物",
        "cybernetics": "サイバネティクス",
        "fresh meat": "新鮮な肉",
        "insect larvae": "虫の幼虫",
        "jasper": "碧玉",
        "life": "命",
        "matter": "物質",
        "meat and bone": "肉と骨",
        "moisture": "湿り気",
        "organic matter": "有機物",
        "peace and quiet": "平穏と静けさ",
        "pollen": "花粉",
        "precious metals": "貴金属",
        "shade and vittle": "日陰と食べ物",
        "shiny baubles": "光る飾り物",
        "sunken treasure": "沈んだ宝",
        "sunlight": "日光",
        "the nectar of the Eaters": "喰らう者の甘露",
        "tracks": "足跡",
        "warm rocks": "温かい岩",
        "water": "水",
    },
    "GuestActivity": {
        "breaking bread": "食事を共にする",
    },
    "NeedsItemFor": {
        "as something to howl at": "吠えかける相手として",
        "because of its trade value": "高く売れるから",
        "for burying in the soil": "土に埋めるために",
        "for croaking at": "鳴きかけるために",
        "for hissing at": "シューシュー威嚇するために",
        "for my hive": "巣のために",
        "for my own collection": "自分の収集品に加えたいから",
        "for resorbing purposes": "吸収し直すために",
        "for the games we play under the Beetle Moon": "甲虫の月の下でやる遊びのために",
        "so I can engulf it": "体で包み込むために",
        "to absorb it": "吸収するために",
        "to be my muse": "霊感の源として",
        "to chirp at": "さえずりかけるために",
        "to help with farm work": "畑仕事に役立てるために",
        "to hide in my nest": "巣に隠しておくために",
        "to hide in my shell": "殻の中に隠しておくために",
        "to hide in the water": "水の中に隠しておくために",
        "to impress the other plants": "ほかの植物に見せびらかすために",
        "to inspire my art": "芸術の霊感を得るために",
        "to inspire my poetry": "詩の霊感を得るために",
        "to nest more effectively": "もっとうまく巣ごもりするために",
        "to sit on and keep me warm": "上に座って暖を取るために",
        "to slake my greed": "欲を満たすために",
        "to snarl at meaninglessly": "意味もなくうなりかけるために",
    },
    # 子どもの生き物を真似た話し方（Lallated）で、せりふの前後に挟まる声。カンマ区切りは「どれか1つ」
    "YounglingNoise": {
        "*beep*": "*ピー*",
        "*boop*": "*プー*",
        "*bleat*": "*メェ*",
        "*blub*": "*ブクブク*",
        "*bthp*": "*ブブッ*",
        "*bzzz*": "*ブーン*",
        "*chirp*": "*ピヨピヨ*",
        "*click*": "*カチッ*",
        "*croak*": "*ゲロゲロ*",
        "*growl*": "*ウゥー*",
        "*heh*": "*ヘヘ*",
        "*heheh*": "*ヘヘヘ*",
        "*heheheh*": "*ヘヘヘヘ*",
        "*hoot*": "*ホー*",
        "*mew*": "*ミャー*",
        "*prrrup*": "*プルルッ*",
        "*rrrraaah*": "*ガアァァ*",
        "*rrraah*": "*ガアァ*",
        "*rrah*": "*ガァ*",
        "*shloop*": "*ズルッ*",
        "*slither*": "*ズルズル*",
        "*squeak*": "*キーキー*",
        "*squish*": "*グチュ*",
        "*spurt*": "*ピュッ*",
        "*ssss*": "*シューッ*",
        "*sway*": "*ユラユラ*",
        "*undulate*": "*うねうね*",
        "*whine*": "*クーン*",
        "*xxxff*": "*ズズッ*",
    },
}


def gen_fragments():
    """見本 XML の xtagTextFragments から、属性の値ごとの訳を作る。足りない語を返す"""
    files = [os.path.join(GAME, "Base", "ExampleLanguage", "Creatures.example.xml")]
    files += glob.glob(os.path.join(ROOT, "tools", "report", "dlc-examples", "*.example.xml"))
    out, missing = {}, set()
    for f in files:
        t = open(f, encoding="utf-8").read()
        for m in re.finditer(r"<xtagTextFragments([^>]*)/?>", t):
            for k, v in re.findall(r'(\w+)="([^"]*)"', m.group(1)):
                if k not in FRAG:
                    continue
                en = v.lstrip("▶")
                parts = []
                for p in en.split(","):
                    ja = FRAG[k].get(p)
                    if ja is None:
                        missing.add("%s: %s" % (k, p))
                    parts.append(ja or p)
                ja = ",".join(parts)
                if en in out and out[en][1] != ja:
                    missing.add("属性ごとに訳が違う値: %s (%s / %s)" % (en, out[en][0], k))
                out.setdefault(en, (k, ja))
    return out, missing


# ---------------------------------------------------------------- 日本語の語彙（jaVillage の下）
TERRAIN = {
    "flats": ["平原のただなか", "毒をはらむ塩の突風の下", "三日月形の砂丘に埋もれて"],
    "marsh": ["ホタルの光の粒に包まれて", "ブラインウィードに絡まれて", "静まりかえった沼の水のなか"],
    "canyon": ["大地の裂け目の奥深く", "迷路のような日陰の下", "崩れかけた頁岩に抱かれて"],
    "hills": ["塩のきらめく丘のあいだに抱かれて", "裂けた谷間", "高く昇った塩の太陽に照らされて"],
    "flowers": ["虹色の土の上", "スイカズラの草原", "花びらの散り敷く草原のただなか"],
    "jungle": ["息の詰まるような林冠に隠されて", "根に絡めとられて大地に縛られ", "クロームの壁に猿の声がこだまする場所"],
    "deepjungle": ["息の詰まるような林冠に隠されて", "根の迷路に取り巻かれて", "くり抜かれた光輪の柱のなか"],
    "fungal": ["胞子の星雲のなか", "原始スープの小川をぬけた先", "万華鏡のようなキノコの下"],
    "hinnom": ["藻の花が咲き乱れて", "珊瑚の指が編み込まれて", "海綿の多孔質の川床をぬけた先"],
    "reef": ["ポリプの散らばる格子の下", "珊瑚の指が編み込まれて", "珊瑚の迷宮に折り重なって"],
    "moonstair": ["水晶の迷宮をぬけた先", "温かな静電気の池にかこまれて", "黒大理石の空き地", "低いうなりに包まれて"],
    "ruins": ["クロームのアーチの下", "編み込まれた錆のもつれをぬけた先", "回路の石棺に葬られて"],
    "baroque": ["クリスティールの欄干の下", "星蘭の軒蛇腹の上", "謎めいた帯状装飾の向こう", "回路の石棺に葬られて"],
    "mountains": ["高い砦の上", "毒のジャングルを見下ろして", "石灰岩に刻まれて"],
}
RIVER_TAIL = ["塩水に朽ちて", "巨人たちのクロームの亡骸の下"]
TERRAIN_KEYS = {
    "Saltdunes": "flats", "Tremblezone": "flats", "Saltmarsh": "marsh", "Watervine": "marsh",
    "DesertCanyon": "canyon", "Hills": "hills", "Flowerfields": "flowers", "Jungle": "jungle",
    "DeepJungle": "deepjungle", "Fungal": "fungal", "LakeHinnom": "hinnom", "PalladiumReef": "reef",
    "MoonStair": "moonstair", "Ruins": "ruins", "RustWell": "ruins", "BaroqueRuins": "baroque",
    "Mountains": "mountains",
}
RIVERS = {
    "RiverSvy": "スヴィ川の奔流に浸されて", "Water": "川の奔流に浸されて", "BananaGrove": "川の奔流に浸されて",
    "OpalDuskwaters": "オパール川の奔流に浸されて", "RiverOpal": "オパール川の奔流に浸されて",
    "RiverYonth": "ヨンス川の奔流に浸されて", "MountainStream": "沖積の奔流に浸されて",
}

ADVENTURER = ["旅の人", "さすらいの人", "旅のお方", "流れの人", "友よ"]

JA = {
    "adventurer": ADVENTURER,
    "revere": ["崇める", "敬う", "尊ぶ", "愛する"],
    "gather": ["集まって暮らしている", "寄り集まって住んでいる", "身を寄せ合って暮らしている"],
    "profane": ["冒涜する", "あざける", "踏みにじる", "けなす"],
    "kin": ["仲間", "同族", "一族", "同胞"],
    "settlement": ["集落", "寄り合い", "住みか", "群れ"],
    "love": ["愛し", "敬い", "崇め", "尊び", "慈しみ"],
    "abhor": ["忌み嫌う", "憎む", "蔑む", "退ける"],
    "clan": ["民", "一族", "部族", "共同体"],
    "aboveAllElse": ["何はともあれ", "何があろうと", "礼儀さえ守るなら", "われらのしきたりにより"],
    "harm": ["傷つけようとする", "おとしめようとする", "害そうとする", "踏みにじろうとする"],
    "group": ["集団", "一派", "組織", "一行", "秘密結社", "仲間うち", "恋人たちの一団"],
    "someone": ["誰か", "誰か", "誰か", "何者か", "何者か", "謎の人物", "子ども", "女", "男", "赤ん坊"],
    "bless": ["に祝福あれ", "に感謝を", "をたたえよ", "に栄えあれ", "に誉れあれ"],
    "curse": ["に呪いあれ", "に災いあれ", "に禍あれ"],
    "personNoun": ["子", "後継ぎ", "僭称者", "亡霊", "伴侶", "旅人", "救い主", "戦士", "師", "司祭",
                   "ガラス職人", "学者", "料理人", "放浪者", "賢者", "細工師", "天文学者", "剣闘士"],
    "placeNoun": ["炉端", "農場", "祠", "湖", "泉", "井戸", "辺境", "丘", "畑", "川辺", "ギルド会館"],
    "noun": ["夜明け", "黄昏", "真夜中", "星", "輪", "鍵", "塩", "砂", "杯", "骨", "種", "ガラス", "水袋",
             "祭り", "祈り", "友", "災い", "恵み", "炉", "荷車", "指", "髪", "宝石", "時", "知恵", "刃"],
    "adj": ["奇妙な", "気高い", "賢い", "卑しい", "勇敢な", "古い", "聖なる", "寡黙な", "飢えた", "老いた",
            "名高い", "優美な", "抜け目ない", "敬虔な"],
    "adjNoun": ["賢明", "勇敢", "謙虚", "大胆", "寡黙", "正直", "風変わり", "高潔", "慎重", "貪欲", "陽気", "物静か"],
    "sanctity": ["尊さ", "神聖さ", "清らかさ", "善さ", "知恵", "徳"],
    "profanity": ["冒涜", "汚れ", "不敬", "卑しさ", "醜さ"],
    "divineFeeling": ["知恵", "思慮", "分別", "愛", "神聖", "神性"],
    "profaneFeeling": ["冒涜", "残酷さ", "不敬", "汚れ", "卑しさ", "下劣さ"],
    "hearth": ["炉端", "わが家", "住まい", "ねぐら"],
    "terrainOver": {k: TERRAIN[v] for k, v in TERRAIN_KEYS.items()},
}
for k, v in RIVERS.items():
    JA["terrainOver"][k] = [v] + RIVER_TAIL


def j(key):
    return "=spice:jaVillage.%s.!random=" % key


# ---------------------------------------------------------------- 村の型
def leader(task):
    return {
        "reasonIBecame=": ["=spice:villages.grewTiredOf.!random=。そんなとき、この村と村人たちに出会った。村人たちに、%sと頼まれたのさ。" % task],
        "villageTask=": [task],
    }


def trade(done, task):
    return {
        "reasonIBecame=": ["=spice:villages.grewTiredOf.!random=。そんなとき、この村と村人たちに出会って、%s。" % done],
        "villageTask=": [task],
    }


VILLAGES = {
    "description=": [
        "=terrainFragment=、=spice.entity:sacredThing=を%s人々が%s" % (j("revere"), j("gather")),
        "=spice.entity:sacredThing=を%s人々が、=terrainFragment=、%s" % (j("revere"), j("gather")),
        "=terrainFragment=、=spice.entity:profaneThing=を%sために人々が%s" % (j("profane"), j("gather")),
        "=spice.entity:profaneThing=を%sために、人々が=terrainFragment=、%s" % (j("profane"), j("gather")),
        "=terrainFragment=、=faction.the.name=とその%sの%sがある" % (j("kin"), j("settlement")),
        "=faction.the.name=とその%sの%sが、=terrainFragment=、ひっそりとある" % (j("kin"), j("settlement")),
    ],
    "reasonForFounding": {
        "farming": {
            "defaultFoundingText=": ["近くの=arableLand=のため"],
            "sacredThing=": ["=sacredThing=を愛する者のために=arableLand=を見つけること"],
            "profaneThing=": ["=arableLand=と=sacredThing=に逆らう者たち"],
        },
        "escapePersecution": {
            "defaultFoundingText=": ["=sacredThing=を憎む者たちの迫害を逃れるため"],
            "sacredThing=": ["=sacredThing=を愛するがゆえの迫害から逃れること"],
            "profaneThing=": ["=sacredThing=を愛する者を迫害する者たち"],
        },
        "monastery": {
            "defaultFoundingText=": ["=sacredThing=を観想するため"],
            "sacredThing=": ["=sacredThing=の観想"],
            "profaneThing=": ["=sacredThing=を冒涜すること"],
        },
        "outpost": {
            "defaultFoundingText=": ["=sacredThing=と、=activity=という営みを守るため"],
            "sacredThing=": ["=sacredThing=を守ること"],
            "profaneThing=": ["=sacredThing=を攻めること"],
        },
        "prospecting": {
            "defaultFoundingText=": ["=valuedOre=を探すため"],
            "sacredThing=": ["=activity=のにうってつけの場所を見つけること"],
            "profaneThing=": ["=activity=ことへの憎しみ"],
        },
        "proselytization": {
            "defaultFoundingText=": ["=sacredThing=の教えを広めるため"],
            "sacredThing=": ["=sacredThing=の教えを広めること"],
            "profaneThing=": ["=sacredThing=を冒涜する者たち"],
        },
    },
    "SignatureHistoricObject=": ["最古の=var=", "最も純粋な=var=", "=legendaryFigure=の=var="],
    "grewTiredOf=": ["=activity=のに飽きてしまってね", "何年も=activity=日々を送っていたんだ"],
    "immigrants": {
        "immigrantPopReason=": ["何年も=activity=日々を送ったのち、われわれはこの村に行き着き、村人たちと共に暮らすようになった。"],
    },
    "mayor": dict(leader("統治の腕をふるって村を率いてほしい"), **{
        "introDialog=": ["=spice:villages.mayor.welcome.!random=。=spice:villages.mayor.hereYoullFind.!random=。"
                         "=spice:villages.mayor.youMayDrink.!random=。"],
        "welcome=": ["=spice.entity:name=の村へようこそ、%s" % j("adventurer"),
                     "%s、=spice.entity:name=の村へようこそ" % j("adventurer")],
        "hereYoullFind=": ["ここには日陰と食べ物があり、錆の洞窟で宝を探すのに役立つ品々もそろっている",
                           "われらは=spice.entity:sacredThing=を%s、=spice.entity:profaneThing=を%s%sだ"
                           % (j("love"), j("abhor"), j("clan"))],
        "youMayDrink=": ["%s、ここの真水を飲んで渇きをいやすといい" % j("aboveAllElse")],
    }),
    "warden": dict(leader("武芸の腕をふるって村を守ってほしい"), **{
        "introDialog=": ["身の回りに気をつけろ、%s。" % j("adventurer"),
                         "生きて飲め、%s。" % j("adventurer"),
                         "面倒は起こすなよ、%s。" % j("adventurer"),
                         "見張っているぞ、%s。" % j("adventurer")],
    }),
    "merchant": trade("自分の商いの店を開いた", "商いの店を開く"),
    "tinker": trade("工房を構えて村の機械を直すことにした", "工房を構えて村の機械を直す"),
    "apothecary": trade("店を開いて薬を調合することにした", "店を開いて薬を調合する"),
    "villager": trade("ここに落ち着いた", "ここに落ち着く"),
    "pet": {
        "originStorySingle=": [
            "=petName=はある日ふらりと現れて、それから=villageActivity=ようになったんだ。",
            "ある日ふらりと現れて、それからずっと=villageActivity=んだよ。",
            "物心ついたころからずっとここにいて、=villageActivity=のが日課さ。",
            "=petName=なら、物心ついたころからここにいるよ。=villageActivity=のが日課さ。",
            "=petName=？ さあね。",
            "本人に聞いてみな。",
            "ここなら=valuedOre=が見つかると思ったんじゃないか。",
            "ああ、=petName=か？ =spice.entity:sacredThing=が好きだからだろうね。",
        ],
        "originStoryMultiple=": [
            "=petNames.andList=はある日ふらりと現れて、それから=villageActivity=ようになったんだ。",
            "ある日ふらりと現れて、それからずっと=villageActivity=んだよ。",
            "物心ついたころからずっとここにいて、=villageActivity=のが日課さ。",
            "=petNames.andList=なら、物心ついたころからここにいるよ。=villageActivity=のが日課さ。",
            "=petNames.andList=？ さあね。",
            "本人たちに聞いてみな。",
            "ここなら=valuedOre=が見つかると思ったんじゃないか。",
            "ああ、=petNames.andList=か？ =spice.entity:sacredThing=が好きだからだろうね。",
        ],
    },
}

PROVERBS = {
    "bless": "=sacredThing=%s" % j("bless"),
    "curse": "=profaneThing=%s" % j("curse"),
    "onlyKnow": "%sだけが=sacredThing=を知りうる" % j("personNoun"),
    "divinePlace": "%sには%sが宿る" % (j("placeNoun"), j("divineFeeling")),
    "profanePlace": "%sには%sが潜む" % (j("placeNoun"), j("profaneFeeling")),
    "ore": "=valuedOre=も=sacredThing=には及ばない",
    "seeds": "=arableLand=に種をまき、=sacredThing=を刈り取れ",
    "knowsSanctity": "%s%sは=sacredThing=の%sを知っている" % (j("adj"), j("personNoun"), j("sanctity")),
    "knowsProfanity": "%s%sは=profaneThing=の%sを知っている" % (j("adj"), j("personNoun"), j("profanity")),
    "leadsTo": "=activity=ことは=profaneThing=に通じる",
    "noWay": "=activity=ことで=sacredThing=をたたえることはできない",
    "strangersSanctity": "=villageActivity=よそ者も迎え入れよ。ただし=sacredThing=の%sは教えよ" % j("sanctity"),
    "strangersProfanity": "=villageActivity=よそ者も迎え入れよ。ただし=profaneThing=の%sは教えよ" % j("profanity"),
    "dontTrek": "%sへは旅をするな" % j("placeNoun"),
    "today": "今日の%sは明日の%sに値する" % (j("noun"), j("noun")),
    "knowing": "=sacredThing=を知ることは%sを知ること" % j("noun"),
    "compare": "=sacredThing=は=sacredThing=に比べられぬ",
    "like": "%sにとっての%sのように、われらにとっての=sacredThing=" % (j("personNoun"), j("noun")),
    "dwells": "=sacredThing=は%sに宿る" % j("hearth"),
    "dontAsk": "%sに%sを教わろうとするな" % (j("personNoun"), j("sanctity")),
    "eye": "自分の%sから目を離すな" % j("noun"),
    "better": "%sであるより%sであれ" % (j("adjNoun"), j("adjNoun")),
    "find": "あらゆる%sに%sを見いだせ" % (j("noun"), j("sanctity")),
}
PROVERB_KEYS = ["bless", "curse", "onlyKnow", "divinePlace", "profanePlace", "ore", "seeds", "knowsSanctity",
                "knowsProfanity", "leadsTo", "noWay", "strangersSanctity", "strangersProfanity", "dontTrek", "today",
                "knowing", "compare", "like", "dwells", "dontAsk", "eye", "better", "find"]
CODA_KEYS = ["bless", "curse", "onlyKnow", "ore", "seeds", "knowsSanctity", "knowsProfanity", "leadsTo", "noWay",
             "strangersSanctity", "strangersProfanity", "knowing", "compare", "like", "dwells"]

GOSSIP = {
    "twoFaction=": [
        "=f1=が=f2=から=item.name|strip=を盗んだ。",
        "=f1=が=f2=に=item.name|strip=を法外な値で売りつけた。",
        "=f1=が=f2=の指導者を殺した。",
        "=f1=が=f2=の信仰に疑いを投げかけた。",
        "=f1=が=f2=の女たちを侮辱した。",
        "=f1=が=f2=をだまして真水を分けさせた。",
        "=f1=が=f2=の畑に塩をまいた。",
        "=f1=が=f2=の有名な定理を反証した。",
        "=f1=が=f2=の先祖の墓を掘り返した。",
        "=f1=が=f2=の村に火を放った。",
        "=f1=がさいころ勝負で=f2=を何度も負かした。",
        "=f1=が=f2=の野営地に蛇を放った。",
        "=f1=が=f2=の敬愛する名高い詩人をけなした。",
        "=f1=が=f2=の真水に毒を入れた。",
        "=f1=が=f2=の指導者になりすました。",
        "=f1=が略奪隊を率いて=f2=の野営地を襲った。",
        "=f1=が=f2=に腐った料理を出した。",
        "=f1=が=f2=に下品な冗談を聞かせた。",
        "=f1=がのろしを上げて=f2=の敵に危険を知らせた。",
        "=f1=が=f2=を地元の図書館に入れなかった。",
        "=f1=が冒険者に、=f2=の宝物庫への地図を売りつけた。",
        "=f1=が=f2=の果物をごっそり食べてしまった。",
        "=f1=が=f2=のロボットのプログラムを書き換えた。",
        "=f1=が=f2=の指導者をかたどった人形を燃やした。",
        "=f1=が=f2=に縁起の悪い星占いを告げた。",
        "=f1=が月の起源に疑問を唱え、=f2=の信仰を侮辱した。",
        "=f1=がきわめてエントロピーの高い存在をたたえ、=f2=を侮辱した。",
    ],
    "leadIns=": ["聞いたかい？", "こんな話を聞いた。", "人から聞いた話だ。", "噂になっている。", "鳥たちがさえずっていた。"],
}


# ---------------------------------------------------------------- クエストの依頼文
# 1 文ずつの部品。句点は文字列テーブルの側（tools/strings/strings-ja-27.tsv）で付ける。
# =verb= は助詞つきの動詞（「に祈る」「を開ける」）。物の名前のすぐ後に置く
JA.update({
    "questGift": ["恵み", "贈り物", "助け", "幸い"],
    "questProspect": ["商い", "芸術", "財政", "信仰", "祈りの営み", "祭り", "安全", "音楽", "建築", "技術"],
    "questKinOurs": ["うちの一族", "うちの者たち", "わが部族", "わが氏族", "仲間たち"],
    "questTreasure": ["宝", "秘密", "富", "珠玉", "謎"],
    "questRelic": ["聖遺物", "祠", "祭壇"],
    "questRecently": ["最近", "ついさっき", "少し前", "先日"],
    "questTraveler": ["旅の学者たち", "旅の戦士たち", "旅の司祭たち", "旅の細工師たち", "旅の料理人たち",
                      "放浪者たち", "流浪の民", "旅の占星術師たち", "遍歴の賢者たち"],
    "questSuspicious": ["怪しげに", "ためらいがちに", "警戒して", "注意深く", "不安げに"],
    "questPay": ["礼はする", "働きには報いる", "手間賃は払う", "骨折りには報いる"],
})

ADV = j("adventurer")
COME_CLOSE = ["こっちへ、近くへ！ ", "%s！ " % ADV, "生きて飲め、%s。" % ADV, "聞いてくれ、%s。" % ADV,
              "%s%sにかけて、%s、聞いてくれ。" % (j("adj"), j("noun"), ADV)]
PAY = [j("questPay")]
TARGET = "=deliveryTarget|initLowerIfArticle|colorSafe="
ACT = "=sample.fragment:Activity:activity="

QUESTS = {
    "questContext": {
        "itemNameMutation=": ["=adj==itemName=", "=adj==itemName=", "=adj==itemName=",
                              "=adj=%sの=itemName=" % j("noun")],
    },
    "intro=": ["仕事を探している。", "何か仕事はあるか？", "頼みたい仕事があるなら引き受けよう。", "このあたりに仕事はないか？"],
    "thanks=": ["礼を言う、%s" % ADV, "力を貸してくれてありがとう、%s" % ADV, "%s、村を代表して感謝する" % ADV],
    "FindaSpecificItem": {
        "sacred": {
            "intro=": ["%s=^:weUsedTo.!random=" % c for c in COME_CLOSE[:4]] + ["=^:weUsedTo.!random="],
            "weUsedTo=": ["%sは昔、=^:spentOurDays.!random=" % j("questKinOurs"),
                          "知っているか、%sはかつて=^:spentOurDays.!random=" % j("questKinOurs"),
                          "%sには、=^:spentOurDaysTime.!random=" % j("questKinOurs")],
            "spentOurDays=": ["%s日々を送っていた" % ACT, "%sことに時間のすべてを費やしていた" % ACT,
                              "日がな一日、%s暮らしをしていた" % ACT],
            "spentOurDaysTime=": ["%s日々を送っていた時代があった" % ACT, "%sことに明け暮れた時代があった" % ACT],
            "afterLearning=": ["だが=sanctityOfSacredThing=を知ってからは、=^:changedWays.!random=、=^:composedRituals.!random="],
            "changedWays=": ["暮らしぶりを改め", "しきたりを変え", "習わしを改め", "生き方を変え"],
            "composedRituals=": ["新しい儀式を作り上げた", "新しい祭儀を編み出した", "新しい習慣を生み出した", "新しい通過儀礼を定めた"],
            "lostOur=": ["=villager.basename|strip=がわれらの=item.name=をなくしてしまった",
                         "われらの=item.name=が盗まれてしまった",
                         "=^:fate.!random=、われらは=item.name=と引き離されてしまった"],
            "fate=": ["運命のいたずらで", "ふとしたことで", "バショウの皮のむけ具合ひとつで", "不運にも"],
            "willingToRecover=": ["取り戻してきてはくれないか？ ", "探し出して、われらのもとへ持ち帰ってくれないか？ ",
                                  "取り戻してくれる者が要るのだ、%s。やってくれるか？ " % ADV],
            "takenTo=": ["%sの話では、%sに持ち去られたらしい" % (j("questKinOurs"), TARGET),
                         "%sに持ち去られたと聞いている" % TARGET],
            "rewardYou=": PAY,
        },
        "personal": {
            "intro=": COME_CLOSE + ["いいところに来てくれた、%s。" % ADV,
                                    "来てくれてありがたい。%s%sに感謝だ、%s。" % (j("adj"), j("noun"), ADV)],
            "iHaveATask=": ["頼みたい仕事がある", "片づけてほしい用事がある", "あなたの手を借りたいことがある", "ひとつ、引き受けてほしい仕事がある"],
            "rumor=": ["=^:someoneLearned.!random=", "=^:iVisited.!random=", "=^:iLost.!random="],
            "someoneLearned=": ["%s、=^:itemAtPlace.!random=と知った" % j("questRecently"),
                                "%s、=villager.basename|strip=が、=^:itemAtPlace.!random=と聞きつけてきた" % j("questRecently"),
                                "%s、=^:itemAtPlace.!random=という話が耳に入った" % j("questRecently")],
            "itemAtPlace=": ["近くの%sに=item.a.name=がある" % TARGET, "%sに=item.a.name=が眠っている" % TARGET,
                             "%sに=item.a.name=が流れ着いた" % TARGET],
            "iVisited=": ["%s、%sを訪れて=item.a.name=を見かけた" % (j("questRecently"), TARGET),
                          "%s、%sまで旅をして=item.a.name=を見つけた" % (j("questRecently"), TARGET)],
            "iLost=": ["%s、%sを訪れたときに=item.a.name=をなくしてしまった" % (j("questRecently"), TARGET),
                       "%s、%sで=item.name=をなくしてしまった" % (j("questRecently"), TARGET)],
            "loveToHave=": ["=subject.fragment:NeedsItemFor=、=^:wantIt.!random="],
            "wantIt=": ["それが欲しい", "それが必要だ", "ぜひ手に入れたい", "なんとしても手に入れたい", "それが欲しくてたまらない"],
            "ifYouRetrieveIt=": ["取ってきてくれたら、%s" % PAY[0], "見つけてきてくれ。%s" % PAY[0],
                                 "%s。手に入れてきてくれるならな" % PAY[0]],
            "willYouDoIt=": ["やってくれるか？", "頼めるか？", "どうだ？", "どう思う？"],
        },
    },
    "FindaSite": {
        "travelers": {
            "intro=": ["=spice:quests.FindaSpecificItem.personal.intro.!random="],
            "cameToOurVillage=": ["先日、%sがこの村を訪れた" % j("questTraveler")],
            "spokeOfPlace=": ["=sample.fragment:GuestActivity:breaking bread=うちに、客人たちは=^:interesting.!random=場所の話をしてくれた。=siteName=だ"],
            "interesting=": ["興味深い", "気になる", "楽しげな", "心ひかれる"],
            "wouldYouFindIt=": ["われらのために見つけてくれないか？ ", "その場所を突き止めてはくれないか？ "],
            "greatBoon=": ["村の%sにとって、大きな%sになるだろう" % (j("questProspect"), j("questGift"))],
            "rewardYou=": PAY,
        },
        "records": {
            "intro=": ["%s、=^:poringOver.!random=うちに、民に忘れられた土地が近くにあると分かった。=siteName=だ" % ADV],
            "poringOver=": ["村の記録を読みふける", "互いに昔話を語り合う", "村の年代記を読む", "%sと話す" % j("questTraveler")],
            "whatTreasures=": ["そこにはどんな%sが眠っているのだろう" % j("questTreasure"), "その地はどんな%sを隠しているのだろう" % j("questTreasure")],
            "ifYouFindIt=": ["見つけてくれたら、%s" % PAY[0], "場所を突き止めてくれたら、%s" % PAY[0]],
        },
        "typeOfDirections": {
            "radius": {"intro=": ["聞くところでは、=landmark.text=のすぐそばにあるそうだ"]},
            # 英語の語句には radius_Failsafe が無い（ゲーム側の抜け）ので足す。元に無い項目の中ではキーの末尾の = が外されないので、付けない
            "radius_Failsafe": {"intro": ["聞くところでは、=landmark.text=の近くにあるそうだ"]},
            "direction": {"intro=": ["聞くところでは、=landmark.text=から=direction.expandedDirection=へ=min=から=max=パラサングのあたりにあるそうだ"]},
            "path": {"intro=": ["聞くところでは、=landmark.text=を通る=path=を=direction.expandedDirection=へたどれば見つかるそうだ"]},
        },
    },
    "InteractWithAnObject": {
        "holyitem": {
            "intro=": ["%s、=deliveryTarget|initLowerIfArticle|strip=にある=item.the.name|strip=%s" % (ADV, t)
                       for t in ("のことを聞いたことはあるか", "を知っているか", "の話を耳にしたことはあるか")],
            "itIsHoly=": ["われらにとって、それは=^:holy.!random=%sだ" % j("questRelic")],
            "holy=": ["聖なる", "清らかな", "神々しい", "尊い", "清められた"],
            "itIsDespicable=": ["それは=sacredThing=にとって、そしてわれらが=^:holdDear.!random=すべてのものにとって、=^:vile.!random==^:horror.!random=だ"],
            "holdDear=": ["大切にしている", "いとおしむ", "尊んでいる"],
            "vile=": ["卑しむべき", "恥ずべき", "下劣な", "忌まわしい", "汚らわしい", "呪われた", "おぞましい"],
            "horror=": ["汚点", "忌むべきもの", "恥", "災い", "悪行の証し"],
            "willInteract=": ["われらはよくそこへ巡礼し、=item.the.name|strip==verb=。そして=sacredThing=に思いをはせるのだ"],
            "honorUs=": ["あなたも同じようにしてくれるなら、%s" % t for t in ("光栄だ", "これほどの喜びはない", "われらにとって何よりの恵みだ")],
            "honorUsDesecrate=": ["あなたが=item.the.name|strip==verb=なら、%s" % t
                                  for t in ("この上ない光栄だ", "これほどの喜びはない", "われらにとって何よりの恵みだ")],
            "willYou=": ["やってくれるか", "引き受けてくれるか", "どうだろう"],
            "rewardYou=": PAY,
        },
        "strangeplan": {
            "intro=": ["*%sあたりを見回す*" % j("questSuspicious"),
                       "*%sあたりを見回し、=^:leansIn.!random=*" % j("questSuspicious")],
            "leansIn=": ["身を寄せてくる", "近づいてくる", "身を乗り出す", "声をひそめる"],
            "comeClose=": COME_CLOSE,
            "myPlan=": ["わたしの=plan=はもうじき実を結ぶ。=^:oneMoreStep.!random=", "わたしの=plan=はほぼ完成している。=^:oneMoreStep.!random=",
                        "ひそかな=plan=を実行に移しているところだ", "ひそかな=plan=を進めているところだ"],
            "oneMoreStep=": ["残すはあと一歩だ", "あとひとつの段階を残すのみだ", "あとひとつだけ、やるべきことがある"],
            "goTo=": ["誰かに=deliveryTarget|initLowerIfArticle=へ行って、そこにある=item.the.name|strip==verb=役を頼みたい"],
            "IRewardYou=": PAY,
            "byThe_TellNoOne=": ["=sacredThing=にかけて、=^:tellNoOne.!random=", "=^:tellNoOne.!random="],
            "tellNoOne=": ["このことは誰にも言うな", "この件は誰にも話すな", "この会話はなかったことにしてくれ"],
        },
    },
}


# ---------------------------------------------------------------- 好かれる・嫌われる理由（friendOrFoe）
# 「…（理由: 〇〇）」「…は〇〇ことにより、…に敬われる」の〇〇に入る。過去の出来事を「〜した」で書く
#（生き物ごとの StaticLikeReason・StaticHateReason と同じ形）
NOUN = j("noun")
PNOUN = j("personNoun")
ADJ = "=spice:adjectives.!random="
MARKOV = "=shortMarkov="

HATE = [
    "彼らの%sをあざけった" % NOUN, "大切な家宝を盗んだ", "彼らの指導者をひとり殺した", "彼らの子をひとり食べた",
    "彼らの信仰に疑いを投げかけた", "彼らをだまして真水を分けさせた", "誰も覚えていない何かをした", "彼らの畑に塩をまいた",
    "有名な定理を反証した", "彼らの先祖の墓を掘り返した", "彼らの村をひとつ焼き払った", "サイコロ勝負で何度も彼らを打ち負かした",
    "彼らの野営地に蛇を放った", "有名な詩人をけなした", "彼らの真水に毒を入れた", "彼らの指導者になりすました",
    "彼らの野営地への襲撃を率いた", "彼らに腐った食事を作った", "下品な冗談を言った", "のろしを上げて彼らの敵に知らせた",
    "彼らを地元の図書館に入れなかった", "彼らの宝物庫の地図を冒険者に売った", "彼らの果物を食べ尽くした",
    "彼らの秘密の儀式を盗み聞きした", "彼らのお気に入りのロボットを書き換えた", "ウト・ヤラ・ウクスの祭りを台なしにした",
    "彼らの指導者をかたどった人形を焼いた", "彼らの仲間に縁起の悪い星占いをした", "月の起源に疑問を投げかけた",
    "きわめてエントロピックな存在を崇めた",
]
LIKE = [
    "彼らの%sをほめたたえた" % NOUN, "彼らに真水を分け与えた", "晩餐の宴で彼らを温かくもてなした", "溺れかけた彼らの子を救った",
    "彼らの偶像のひとつに似ていた", "埋葬の地の神聖さを敬った", "同じ神々を崇めた", "彼らの指導者の葬儀に参列した",
    "彼らに対する陰謀を暴いた", "心を打つ詩を書いた", "下品な冗談を言った", "彼らにすばらしい食事を作った",
    "彼らの仲間に縁起のよい星占いをした", "彼らの戯曲を忠実に翻案した", "彼らの敵にアスファルトを浴びせた",
    "クロマイク頌歌の意味を説き明かした", "彼らが一番嫌っていたロボットを書き換えた", "至日を熱烈に祝った",
    "ガラス嵐のさなかに彼らをかくまった",
]
HEB = [
    "無理数を発明した", "%s数を滅ぼした" % ADJ, "夢に見て=dimension=を生み出した", "%sという概念を発明した" % NOUN,
    "%sと%sの見え方を入れ替えた" % (NOUN, NOUN), "時空の一角をねじ曲げて=spice:history.gospels.EarlySultanate.location.!random=に変えた",
]
REASONS = {"default": {"hateReasons=": HATE, "likeReasons=": LIKE}, "HEB": {"hateReasons=": HEB, "likeReasons=": HEB}}

# ---------------------------------------------------------------- 墓碑・骨壺・納骨堂の銘板（tombstones）
# 墓碑は「前書き／名前／死因」の3段。前書きは名前の上に来るので、言い切りの形にする
URN = ["追悼", "愛をこめて偲ぶ", "安らかに夢を見よ", "亡骸ここに眠る"]


def known(name, texts):
    """[x3] は3倍の重み。ゲームと同じく、正体の分かった名前（asIfKnown）のほうを出やすくする"""
    out = []
    for t in texts:
        out.append(t % ("=%s=" % name[0]))
        out.append("[x3]" + t % ("=%s=" % name[1]))
    return out


def article(key):
    return ("%s.a.name|strip" % key, "%s.a.name:asIfKnown|strip" % key)


def adjunct(key):
    return ("%s.name:includeAdjunctNoun|strip" % key, "%s.name:asIfKnown:includeAdjunctNoun|strip" % key)


def caste(noun, adj, words):
    return {
        "cognomenNoun=": "=spice:instancesOf.%s.!random=" % noun,
        "familyCognomen=": ["=^:cognomenNoun=たち、", "=spice:instancesOf.%s.!random==^:cognomenNoun=たち、" % adj,
                            "=spice:instancesOf.%s.!random=%sたち、" % (adj, PNOUN), "%s=^:cognomenNoun=たち、" % ADJ],
        "familyWords=": [w + MARKOV for w in words],
    }


FACTION = "=faction.the.name="
DUDE = "=dude.a.name:withTitles|strip="
BOOK = "=book.name:asIfKnown|strip="
TOMBSTONES = {
    "intro=": ["ここに眠る", "安らかに眠れ", "ここに憩う", "亡骸ここに眠る", "亡骸ここに憩う", "追悼", "愛をこめて偲ぶ"],
    "genericUrnIntro=": URN,
    "barathrumiteUrnIntro=": URN,
    "ydFreeholderUrnIntro=": ["友の光のなか、ここに憩う", "友とともに眠れ", "この礁の下に眠る", "われらが自由領の光のもとで夢を見よ"]
                             + ["=^:genericUrnIntro.!random="] * 4,
    "eaterUrnIntro=": ["ギャウスの光のなか、ここに憩う", "ギャウスに護られ、ここに眠る", "追悼", "ギャウスの光のなかで眠れ",
                       "愛をこめて偲ぶ", "安らかに夢を見よ", "ギャウスの光のなかで夢を見よ"],
    "cryptIntroSingular=": ["=maybeFamilyCognomen=ここに憩う", "=maybeFamilyCognomen=ここに眠る", "=maybeFamilyCognomen=この内に眠る",
                            "=maybeFamilyCognomen=この内に憩う", "=maybeFamilyCognomen=ギャウスに護られ、ここに眠る"],
    "cryptIntroPlural=": ["=maybeFamilyCognomen=ともにここに憩う", "=maybeFamilyCognomen=ともにここに眠る",
                          "=maybeFamilyCognomen=ともにこの内に眠る", "=maybeFamilyCognomen=ともにこの内に憩う",
                          "=maybeFamilyCognomen=ギャウスに護られ、ともに眠る"],
    "cryptPlaque": {
        "familyTitleSingular=": ["=familyName=", "=familyName=の=spice:commonPhrases.familySingular.!random=",
                                 "=familyName=の=spice:commonPhrases.familySingular.!random=", "=familyName=の家族", "=familyName=家"],
        "familyTitlePlural=": ["=familyName=の=spice:commonPhrases.familyPlural.!random="],
        "tutor": caste("tutor", "tutorAdj", ["=spice:commonPhrases.wisdom.!random=を求めよ。", "=spice:instancesOf.tutorAdj.!random=者だけが知っている。",
                       "=spice:commonPhrases.wisdom.!random=、=spice:elements.scholarship.nounsPlural.!random=、そして問い。", "問え。"]),
        "warrior": caste("warrior", "warriorAdj", ["=spice:instancesOf.warriorIdeal.!random=こそすべて。",
                         "=spice:instancesOf.warriorFoe.!random==spice:instancesOf.approach.!random=。",
                         "=spice:instancesOf.trembleBefore.!random=。",
                         "=spice:instancesOf.warriorIdeal.!random=、=spice:elements.might.nounsPlural.!random=、そして勝利。"]),
        "priest": caste("priest", "priestAdj", ["=spice:instancesOf.priestIdeal.!random=とともにあれ。", "=spice:instancesOf.bless.!random=。",
                        "%sを=spice:commonPhrases.love.!random=。" % NOUN,
                        "=spice:commonPhrases.prayer.!random=を=spice:commonPhrases.voice.!random=。"]),
        "royal": caste("kindred", "royalAdj", ["われらの%s。" % NOUN, "われらはここにあり。", "=spice:commonPhrases.hark.!random=！"]),
    },
    "generallyMurdered=": [DUDE + t for t in ("に刺し殺される", "に手製の刃物で刺される", "に撃ち殺される", "に毒を盛られる", "に崖から突き落とされる",
                           "にだまされて溶岩の池に飛び込む", "に湖で溺れさせられる", "に酸の池へ投げ込まれる")],
    "itemDeath1=": known(article("item"), ["%sをめぐる決闘で命を落とす", "%sを失い、絶望に沈む"]),
    "itemDeath2=": known(adjunct("item"), ["落ちてきた%sに押しつぶされる", "なくした%sを取り戻そうとして崖から落ちる"]),
    "factionDeath=": [FACTION + t for t in (
        "の手で、謎めいた状況のうちに殺される", "に生きたまま食われる", "に生け贄にされる", "をけなしたのち、暗殺される",
        "に腐った食事を作ったのち、殺される", "に火あぶりにされる", "に崖から投げ落とされる", "に生き埋めにされる",
        "から盗んだ報いに、頭を割られる", "から盗んだ報いに、刺される", "から盗んだ報いに、撃たれる", "に料理され、糧となる",
        "にミイラにされる", "に細切れにされる", "に溶けた蝋を浴びせられる", "に八つ裂きにされる")],
    "foodDeath=": ["=food.a.name|strip=を喉に詰まらせる", "=food.shortname|strip=を食べすぎる", "=food.shortname|strip=ばかり食べ、栄養失調で死ぬ"],
    "tonicDeath1=": known(article("tonic"), ["%sを飲み込む", "%sを過剰に摂取する", "%sを誤って口にする"]),
    "tonicDeath2=": known(("tonic.name|strip", "tonic.name:asIfKnown|strip"), ["%sを1本打ちすぎる"]),
    "gasDeath=": known(article("gas"), ["%sを吸って窒息する"])
                 + known(adjunct("gas"), ["%sのなかで息絶える", "%sを吸いすぎる", "%sの容器を開けてしまう"]),
    "grenadeDeath=": known(article("grenade"), ["%sの上に座る", "%sを飲み込む", "%sのことを忘れる", "%sをひっくり返す"]),
    "bookDeath1=": ["『%s』で頭を殴られる" % BOOK, "『%s』を広めた罪で火あぶりにされる" % BOOK],
    "bookDeath2=": ["『%s』に取りつかれ、食べることを忘れる" % BOOK],
    "lightDeath=": known(article("light"), ["%sで焼け死ぬ", "%sの炎に身を焼かれる", "%sの炎に包まれる", "%sの上で眠り込む"]),
    "liquidDeath=": known(adjunct("liquid"), ["毒の入った%sから飲む"]),
    "apeDeath=": known(("ape.a.name:withTitles|strip", "ape.a.name:withTitles:asIfKnown|strip"), ["%sの鳴きまねをしすぎる"]),
    "naturalDeath=": ["老いにより没す", "天寿を全うす"],
    "genericDeath=": ["天寿を全うす"] + [t + "原因により没す" for t in ("不自然な", "謎めいた", "形而上学的な", "数学的な", "化学的な", "儀式上の", "不明の", "マグマ的な")],
}

# ---------------------------------------------------------------- 墓碑・料理書・農場の名前が引く共通の語句
COMMON = {
    "familySingular=": ["一門", "氏族", "家族", "部族"],
    "familyPlural=": ["子ら", "民", "親族", "縁者", "末裔"],
    "cooking=": ["焼き菓子", "煮物", "蒸し煮", "醸造", "直火焼き", "料理", "発酵食", "揚げ物", "網焼き", "漬物", "あぶり焼き", "焼き物", "蒸し物", "煮込み"],
    "recipes=": ["ごちそう", "料理", "コース料理", "郷土料理", "皿", "食べ物", "献立", "食事", "飯", "食卓", "ごった煮", "レシピ", "一皿", "軽食", "食糧", "糧食"],
    "entropist=": ["エントロピスト"],
    "hunter=": ["追跡者", "暗殺者"],
    "secluded=": ["人里離れた", "静かな", "小さな", "遠く離れた"],
    "farm=": ["農場", "農園", "屋敷", "畑", "耕地", "地所"],
    "starapplefarm=": ["=^:farm.!random=", "果樹園", "木立"],
    "pigfarm=": ["=^:farm.!random=", "牧場", "牧草地"],
}
INSTANCES = {
    "warriorIdeal=": ["流血", "勇敢さ", "戦い", "勇気", "猛々しさ", "名誉", "力", "守護", "武勇", "暴力", "戦", "守り手の務め"],
    "warriorFoe=": ["敵", "戦い", "死", "死にゆくこと", "仇敵", "宿敵", "不運", "死の定め", "虚空"],
    "approach=": ["に近づけ", "に立ち向かえ", "と向き合え", "を迎え撃て", "に挑め", "を取り囲め", "を脅かせ", "に歩み寄れ"],
    "trembleBefore=": ["畏れよ", "恐れよ", "おののけ", "身を震わせよ", "遠ざかれ", "ひれ伏せ"],
    "priestIdeal=": ["ギャウス", "神性", "信仰", "神", "敬神", "聖性", "敬虔", "徳"],
    "forestPlaces=": ["茂み", "谷", "小谷", "林間の空き地", "峡谷", "渓谷", "木立", "草地", "根", "谷間", "森林", "枝垂れ", "森"],
    "tar=": ["タール", "アスファルト", "どろどろ", "樹脂", "膠", "タール", "タール"],
    "farmyPrefixes=": ["塩の", "遠い", "地の底の", "狭い"],
    "starapplefarmyPrefixes=": ["果実の", "リンゴの", "赤い", "甘い"] + ["=^:farmyPrefixes.!random="] * 3,
    "pigfarmyPrefixes=": ["泥の", "豚の", "豚鼻の"] + ["=^:farmyPrefixes.!random="] * 3,
}

# ---------------------------------------------------------------- 料理書の名前（cooking.cookbooks）
COOKING = "=spice:commonPhrases.cooking.!random="
RECIPES = "=spice:commonPhrases.recipes.!random="
COOKBOOKS = {
    "genericName=": ["%sの%s" % (NOUN, COOKING), "%sと%s" % (COOKING, NOUN)]
                    + ["=MARKOVTITLE=", "=^:cookingPrefix.!random==MARKOVTITLE="] * 2
                    + [ADJ + RECIPES, "%s%sと%s" % (ADJ, RECIPES, COOKING)],
    "focalName=": ["=focus=：%sの%s" % (NOUN, COOKING), "=focus=の%s" % NOUN, "=focus=を使った" + COOKING] + ["=focus=：=MARKOVTITLE="] * 3
                  + ["=focus=を使った" + ADJ + RECIPES, "=focus=を使った%s%sと%s" % (ADJ, RECIPES, COOKING)],
    "cookingPrefix=": [COOKING + "："],
}

# ---------------------------------------------------------------- 別の次元と、その教団（extradimensional）
CULT = "=cult="
COLOR, METAL = "=spice:colors.!random=", "=spice:metals.!random="
PLACES = ["=spice:geometricPatterns.!random=", "=spice:2Dshapes.!random=", "=spice:3Dshapes.!random="]
EXTRADIMENSIONAL = {
    "cultForms=": ["=cultSymbol=の=spice:commonPhrases.cult.!random="],
    "dimensionNames=": [c + "=^:%s.!random=" % k for k in ("realm", "void") for c in (COLOR, METAL)]
                       + ["=dimensionSymbol=の=^:%s.!random=" % k for k in ("realm", "void")]
                       + ["=^:vacuous.!random=" + x for x in PLACES + PLACES[:1]] + ["=^:immense.!random=" + x for x in PLACES]
                       + ["=spice:bigNumbers.!random="] * 3,
    "realm=": ["領域", "天球", "地帯", "領土", "領国", "軌道", "平面", "広がり", "単位", "量", "半径", "空間", "度数", "階層"],
    "void=": ["虚空", "冥界", "真空", "虚無", "零", "深淵", "裂け目", "亀裂", "湾", "隙間", "空隙", "胎", "無", "分裂"],
    "vacuous=": ["うつろな", "空いた", "空洞の", "不毛の", "青ざめた", "しみひとつない", "白紙の", "からっぽの", "平凡な", "わびしい", "死んだ", "平坦な", "動かぬ", "見捨てられた"],
    "immense=": ["巨大な", "広大な", "永遠の", "果てしない", "無限の"],
}
EXTRADIMENSIONAL.update({k + "=": [t.replace("X", CULT) for t in v] for k, v in {
    "Beguiling": ["魅惑のX", "愛のX"], "Burgeoning": ["青々としたX", "植物の相のX"], "Clairvoyance": ["すべてを見通すX", "眼のX"],
    "Confusion": ["エントロピーのX", "混沌のX"], "Cryokinesis": ["極寒のX", "冬の相のX"], "Domination": ["専制のX"],
    "Disintegration": ["=^:void.!random=の相のX"], "Ego Projection": ["アストラルのX", "星幽体投射のX"], "Force Bubble": ["隠されたX", "失われたX"],
    "Force Wall": ["ばらばらのX", "分かたれしX"], "Light Manipulation": ["輝けるX", "光のX"], "Mass Mind": ["統合されたX", "一なる相のX"],
    "Mental Mirror": ["二つの顔のX", "並行のX"], "Precognition": ["以前のX", "神託のX"], "Psychometry": ["クロームと真鍮のX", "回路の迷路のX"],
    "Pyrokinesis": ["熱に浮かされたX", "炎の相のX"], "Spacetime Vortex": ["旅するX", "宇宙のX", "扉のX"],
    "Stunning Force": ["荒々しきX", "慣性の相のX"], "Sunder Mind": ["大脳のX", "精神のX"], "Syphon Vim": ["吸血のX", "夢魔のX"],
    "Teleportation": ["ここでありそこであるX", "もつれしX"], "Teleport Other": ["移り気なX", "気まぐれなX"],
    "Time Dilation": ["今とあの時のX", "不死のX"], "Temporal Fugue": ["多なるX", "人気のX"]}.items()})

# ---------------------------------------------------------------- プトーの僕の肩書き（「プトーの」に続く）
RANK = "=rank="
SEEKERS = [
    COLOR + RANK, COLOR + "衣の" + RANK, METAL + RANK, "第%s階の%s" % (j("rankNumber"), RANK), "=spice:anatomicalLocation.!random=" + RANK,
    "サイキックの=spice:2Dshapes.!random=の" + RANK, "サイキックの=spice:3Dshapes.!random=の" + RANK, "=spice:geometricPatterns.!random=の" + RANK,
    RANK + "にして=spice:commonPhrases.scion.!random=", METAL + "板に=spice:commonPhrases.stamped.!random=" + RANK,
    RANK + "にして=spice:commonPhrases.ghost.!random=", RANK + "にして=spice:commonPhrases.spouse.!random=",
    "=spice:commonPhrases.bodyOfWater.!random=の" + RANK, "=spice:instancesOf.illness.!random=をもたらす" + RANK,
    "=spice:instancesOf.forestPlaces.!random=の" + RANK,
]
JA["rankNumber"] = [str(n) for n in range(0, 31)]

# ---------------------------------------------------------------- 商人の広告・衛星電力が届かない理由・その土地の姿の生き物
NOTE, AT = "=mapnote.text|initLower|colorSafe=", "=mapnote.location="
ADS = ["来たれ！\n\n%s。" % AT, "最高の品は%sにあり。\n\n行き先は%s。" % (NOTE, AT), "最上の品をお求めなら、%sへ。\n\n場所は%s。" % (NOTE, AT)]
OCCLUSION = ["軌道上の残骸", "ガラス嵐", "鳥の群れ", "酸性雨", "漂流膜", "正体不明の異常"]


def region(adj, noun, locale, cast):
    return {"creatureRegionAdjective=": adj, "creatureRegionNoun=": noun, "creatureAlteredLocale=": [locale], "creatureAlteredCast=": [cast]}


REGIONS = {
    "Hills": region(["丘の", "塚の", "太陽の", "石の", "岩の", "小山の"], ["石灰食らい", "丘の住人", "日に焼かれし者", "石食らい", "丘の子"], "丘陵", "石のような風合い"),
    "DesertCanyon": region(["峡谷の", "海溝の", "谷の", "崖の", "渓谷の"], ["渓谷の住人", "頁岩食らい", "崖の子", "斜面の者", "浸食者"], "峡谷", "頁岩のような風合い"),
    "Saltmarsh": region(["沼の", "塩水の", "睡蓮の", "空き地の", "泥の", "塩の水の", "菅の"], ["沼の住人", "塩水に忍ぶ者", "睡蓮食らい", "沼食らい", "泥食らい"], "沼地", "塩水めいた風合い"),
}


PHRASES = {
    "friendOrFoe": REASONS,
    "tombstones": TOMBSTONES,
    "commonPhrases": COMMON,
    "instancesOf": INSTANCES,
    "cooking": {"cookbooks": COOKBOOKS},
    "extradimensional": EXTRADIMENSIONAL,
    "seekers": {"title=": SEEKERS},
    "advertisements": {"merchants=": ADS},
    "satellitePower": {"occlusionReasons=": OCCLUSION},
    "history": {"regions": {"terrain": REGIONS}},
}


def check_keys(spice, over, path=""):
    """上書きする語句の名前が、すべてゲームの HistorySpice.jsonc に実在するか（綴り違いを防ぐ）"""
    bad = []
    for k, v in over.items():
        name = k.rstrip("=")
        if name not in spice:
            bad.append("ゲームに無い語句: %s.%s" % (path, name))
        elif isinstance(v, dict) and not k.endswith("="):
            bad += check_keys(spice[name], v, path + "." + name)
    return bad


def check_quests():
    """文字列テーブルの型（英文の ID と、日本語の訳）が引く quests の語句が、すべて日本語にあるか"""
    t = open(os.path.join(GAME, "Base", "ExampleLanguage", "Strings.example.xml"), encoding="utf-8").read()
    t += open(os.path.join(ROOT, "tools", "strings", "strings-ja-27.tsv"), encoding="utf-8").read()
    bad = set()
    for path in set(re.findall(r"=spice:quests\.([\w.$]+?)\.!random", t)):
        for p in ([path.replace("$typeOfDirections", k) for k in QUESTS["FindaSite"]["typeOfDirections"]]
                  if "$" in path else [path]):
            v = QUESTS
            *head, last = p.split(".")
            for k in head:
                v = v.get(k, {})
            if last + "=" not in v and last not in v:
                bad.add("クエストの語句が無い: " + p)
    return sorted(bad)


def check_terrains(spice):
    """ゲームの地形の一覧と、日本語の地形断片の一覧が合っているか"""
    have = set(JA["terrainOver"])
    want = set(spice["history"]["regions"]["terrain"])
    return sorted("地形の断片が無い: " + t for t in want - have)


def main():
    spice = load_spice()
    frags, missing = gen_fragments()
    missing = sorted(missing) + check_terrains(spice) + check_quests() + check_keys(spice, PHRASES)
    if missing:
        print("\n".join(missing))
        sys.exit(1)
    data = {
        "lang": "ja",
        "spice": {
            "jaVillage": JA,
            "villages": VILLAGES,
            "proverbs=": [PROVERBS[k] for k in PROVERB_KEYS],
            "proverbsCoda=": [PROVERBS[k] for k in CODA_KEYS],
            "gossip": GOSSIP,
            "quests": QUESTS,
            **PHRASES,
        },
    }
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(OUT_TSV, "w", encoding="utf-8", newline="\n") as f:
        f.write("# 生き物ごとの断片（xtagTextFragments）の手訳。tools/gen_village_spice.py が作る。手で直さない\n")
        for en, (k, ja) in sorted(frags.items()):
            f.write("%s\t%s\n" % (en, ja))
    print("断片 %d 件、%s" % (len(frags), os.path.relpath(OUT_JSON, ROOT)))


if __name__ == "__main__":
    main()
