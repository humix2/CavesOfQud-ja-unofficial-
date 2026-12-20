using System;
using System.Collections.Generic;
using HarmonyLib;
using XRL;
using XRL.World;
using XRL.World.Parts;

namespace QudJPLang
{
    // ケルブ（CherubimSpawner / HexacherubimSpawner）の生成。
    // ゲームは表示名 "tree cherub" を半角の空白で区切って種族名を取り出すので、空白の無い「木のケルブ」では例外になり、
    // ケルブの代わりに [invalid blueprint:CherubimSpawn3B] が置かれてしまう。日本語のときは説明文をこちらで組み立てる。
    // 属性名（glass など）と階級の説明も英語で直書きされているので、あわせて日本語にする
    public static class CherubJapanese
    {
        private const string Suffix = "のケルブ";

        private const string Mechanical = "機械の";

        private const string Base = "ガリウムの血管が水晶のような{0}を内側から押し上げ、温かくきらめいている。その体は完璧で、全身が羊水のぬめりに濡れている。たった今、油絵のカンバスから自らを剥がしてきたのだろうか？ それとも、夢見る脳がしたたらせて、この物質の世界に産み落としたのだろうか？ どんな胚から生まれたにせよ、今や{1}の元型そのものだ。非の打ちどころのない似姿として、すべてがそこにある。{2}。完璧さが、ここに実現している。";

        private const string BaseMechanical = "合成の{0}の下とプラスチックの関節の内側で、目盛り盤が時を刻み、真空管が泡立つように並んでいる。{2}が、広大で枝分かれした機械から、{1}の理想の形に作り上げられている。巧みな造りのおかげで本物によく似ているが、こちらにのぞく歯車、あちらの排気弁が、その正体を明かしている。動きは小刻みで、物真似めいている。生命の山と想像の山のあいだの谷に住まう者だ。";

        // 肌と特徴（Creatures.xml の TextFragments）のうち、データ側で英語のまま残るもの
        private static readonly Dictionary<string, string> Fragments = new Dictionary<string, string>
        {
            { "skin", "肌" }, { "fur", "毛皮" }, { "feathers", "羽毛" }, { "chitin", "キチン" }, { "scales", "鱗" },
            { "annuli", "環帯" }, { "keratin", "ケラチン質" }, { "chassis", "車台" }, { "membrane", "膜" },
            { "cuticle", "クチクラ" }, { "glaze", "釉薬" }, { "tonguey flesh", "舌のような肉" },
            { "shiny teeth", "輝く歯" }, { "hispid skin", "剛毛の生えた肌" }, { "spheric hooves", "球形の蹄" },
            { "vast shoulders", "広い肩" }, { "gentle countenance", "穏やかな顔つき" }, { "musing eyes", "物思う目" },
            { "ageless shelf of shell", "老いを知らぬ甲羅の棚" }, { "titanic claws", "巨大なはさみ" }, { "stilted eyes", "柄の先の目" },
            { "oily nose", "脂ぎった鼻" }, { "ageless eyes", "老いを知らぬ目" },
            { "sagittal beak", "矢のようなくちばし" }, { "cherubic wings", "智天使の翼" }, { "proud bearing", "誇り高い振る舞い" },
            { "contoured fins", "なだらかなひれ" }, { "iridescence", "虹色の輝き" }, { "slim dimensionality", "薄い体つき" },
            { "diaphanous wings", "透きとおる翅" }, { "airy spiracles", "風通しのよい気門" }, { "photofractal eyes", "光を刻む複眼" },
            { "stony stillness", "石のような静けさ" }, { "lidded eyes", "まぶたの重い目" },
            { "tall forehead", "広い額" }, { "outstretched legs", "伸ばした脚" }, { "eyes full of wonder", "驚異に満ちた目" },
            { "eightfold gams", "八本の脚" }, { "hundred lenses", "百のレンズ" }, { "ageless bearing", "老いを知らぬ振る舞い" },
            { "triangle ears", "三角の耳" }, { "pearly whiskers", "真珠色のひげ" },
            { "undulation", "うねり" }, { "geometric simplicity", "幾何学的な単純さ" },
            { "chromium sheen", "クロムの光沢" }, { "winking diodes", "またたくダイオード" }, { "air vents", "通気口" },
            { "flawless geometry", "欠けるところのない幾何学" }, { "translucence", "半透明の体" }, { "peaceful squish", "安らかなやわらかさ" },
            { "artfulness", "巧みな造形" }, { "gentle stillness", "優しい静寂" }, { "childlike wonder", "子どものような驚き" },
            { "ethereal petals", "この世ならぬ花びら" }, { "simple geometry", "単純な幾何学" }, { "ageless beauty", "老いを知らぬ美しさ" },
            { "braided feet", "編み込まれた足" }, { "lust for water", "水への渇望" },
            { "wheezing gills", "喘ぐようなひだ" }, { "turgidness", "膨張" }, { "hunger for dead things", "死骸への渇望" },
            { "verdurous bearing", "緑豊かな振る舞い" }, { "labyrinth of fingers", "指の迷宮" }, { "sensuality", "官能" },
            { "quincunx spines", "五点形に並ぶとげ" }, { "sphericality", "球形の体" },
            { "fluted stems", "溝のある茎" }, { "plush hair", "柔らかな毛" }, { "enormity", "巨大さ" }
        };

        // 属性 → 英語の名前の接頭辞、日本語の接頭辞、階級の説明
        private static readonly Dictionary<string, string[]> Elements = new Dictionary<string, string[]>
        {
            { "glass", new[] { "glass ", "ガラスの", "• 攻撃時、10%の確率で四肢を切断する。\n• 受けたダメージの25%を攻撃者に跳ね返す。" } },
            { "jewels", new[] { "jeweled ", "宝石の", "• 自我 +10\n• 攻撃時、わずかな確率で相手を宝石に変える。" } },
            { "stars", new[] { "star ", "星の", "• 光操作 10" } },
            { "time", new[] { "time ", "時の", "• 時間遁走 10" } },
            { "salt", new[] { "salt ", "塩の", "• 意志力 +10\n• HP +100%" } },
            { "ice", new[] { "ice ", "氷の", "• 冷気耐性 +100\n• 氷の息 10" } },
            { "scholarship", new[] { "learned ", "博識の", "• 知力 +10\n• 攻撃時、ぜんまい仕掛けの甲虫を放つ。" } },
            { "might", new[] { "mighty ", "剛力の", "• 筋力 +20" } },
            { "chance", new[] { "chaotic ", "混沌の", "• ダメージを受けそうになると、25%の確率で瞬間移動して逃れる。\n• 攻撃時、50%の確率で運命が思いのままに振る舞う。" } },
            { "circuitry", new[] { "electric ", "電気の", "• 電撃耐性 +100\n• 発電 10" } },
            { "travel", new[] { "quickened ", "俊足の", "• クイックネス +5\n• テレポート 10" } }
        };

        private static string Fragment(string text)
        {
            string key = (text ?? "").Trim();
            string ja;
            return Fragments.TryGetValue(key, out ja) ? ja : key;
        }

        // 「機械の木のケルブ」→「木」
        private static string CreatureType(string name)
        {
            if (name.StartsWith(Mechanical, StringComparison.Ordinal))
            {
                name = name.Substring(Mechanical.Length);
            }
            int end = name.IndexOf(Suffix, StringComparison.Ordinal);
            if (end > 0)
            {
                name = name.Substring(0, end);
            }
            return name == "異邦" ? "異邦人" : name;
        }

        public static bool SetDescription(GameObject obj, string description)
        {
            string name = obj?.Render?.DisplayName;
            Description part = obj?.GetPart<Description>();
            if (string.IsNullOrEmpty(name) || part == null)
            {
                return false;
            }
            string[] features = (obj.GetxTag("TextFragments", "PoeticFeatures") ?? "").Split(',');
            for (int i = 0; i < features.Length; i++)
            {
                features[i] = Fragment(features[i]);
            }
            string format = description == CherubimSpawner.BaseMechanicalDescription ? BaseMechanical : Base;
            part._Short = string.Format(format, Fragment(obj.GetxTag("TextFragments", "Skin")), CreatureType(name), string.Join("、", features));
            return true;
        }

        public static void TranslateElement(GameObject obj, string element, bool prependName)
        {
            string[] ja;
            if (obj == null || element == null || !Elements.TryGetValue(element, out ja))
            {
                return;
            }
            string name = obj.Render?.DisplayName;
            if (prependName && name != null && name.StartsWith(ja[0], StringComparison.Ordinal))
            {
                obj.Render.DisplayName = ja[1] + name.Substring(ja[0].Length);
            }
            foreach (IPart p in obj.PartsList)
            {
                RulesDescription rules = p as RulesDescription;
                if (rules != null && rules.Text != null && rules.Text.StartsWith("\nThis creature belongs to the caste of " + ja[0], StringComparison.Ordinal))
                {
                    rules.Text = "\nこの生き物は" + ja[1] + "ケルビムの階級に属する。\n" + ja[2];
                }
            }
        }

        // 「mechanical ガラスの機械の木のケルブ」→「機械のガラスの木のケルブ」
        public static void FixMechanicalName(GameObject obj)
        {
            const string english = "mechanical ";
            string name = obj?.Render?.DisplayName;
            if (name != null && name.StartsWith(english, StringComparison.Ordinal))
            {
                obj.Render.DisplayName = Mechanical + name.Substring(english.Length).Replace(Mechanical, "");
            }
        }
    }

    [HarmonyPatch(typeof(CherubimSpawner), nameof(CherubimSpawner.ReplaceDescription))]
    public static class CherubimReplaceDescriptionPatch
    {
        public static bool Prefix(GameObject Object, string Description)
        {
            string name = Object?.Render?.DisplayName;
            if (!Japanese.Active && name != null && name.IndexOf(' ') > 0)
            {
                return true;
            }
            return !CherubJapanese.SetDescription(Object, Description);
        }
    }

    [HarmonyPatch(typeof(CherubimSpawner), nameof(CherubimSpawner.BestowElement))]
    public static class CherubimBestowElementPatch
    {
        public static void Postfix(GameObject Object, string Element, bool PrependName)
        {
            if (Japanese.Active)
            {
                CherubJapanese.TranslateElement(Object, Element, PrependName);
            }
        }
    }

    [HarmonyPatch(typeof(CherubimSpawner), nameof(CherubimSpawner.HandleEvent), new[] { typeof(BeforeObjectCreatedEvent) })]
    public static class CherubimSpawnerNamePatch
    {
        public static void Postfix(BeforeObjectCreatedEvent E)
        {
            if (Japanese.Active)
            {
                CherubJapanese.FixMechanicalName(E?.ReplacementObject);
            }
        }
    }

    // 名前の cherub を hexacherub に置き換える処理も英語が前提
    [HarmonyPatch(typeof(HexacherubimSpawner), nameof(HexacherubimSpawner.HandleEvent), new[] { typeof(BeforeObjectCreatedEvent) })]
    public static class HexacherubimSpawnerNamePatch
    {
        public static void Postfix(BeforeObjectCreatedEvent E)
        {
            Render render = E?.ReplacementObject?.Render;
            if (Japanese.Active && render != null && render.DisplayName != null && render.DisplayName.EndsWith("のケルブ"))
            {
                render.DisplayName = render.DisplayName.Substring(0, render.DisplayName.Length - 3) + "ヘキサケルブ";
            }
        }
    }
}
