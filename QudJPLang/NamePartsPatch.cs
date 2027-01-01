using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using HarmonyLib;
using UnityEngine;
using XRL.World.Capabilities;

namespace QudJPLang
{
    // 物の名前に付く形容詞と札のうち、コードに英語のまま書かれているもの（"[{{r|rusted}}]"、"mighty" など）の訳。
    // 翻訳表（Strings.ja.xml）を通らないので、名前を組み立てる JapaneseDescriptionBuilder から引く。
    // 載っていない語はそのまま返す
    internal static class JapaneseNameParts
    {
        private static readonly Dictionary<string, string> Adjectives = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "grafted", "接ぎ木された" },
            { "cyberized", "サイバー化" },
            { "chromed", "クロームめっき" },
            { "lost", "迷子の" },
            { "stable", "安定した" },
            { "burrowing", "穴掘り" },
            { "keen", "鋭い" },
            { "mighty", "剛力" },
            { "orthopedic", "整形外科用" },
            { "overbuilt", "過剰設計" },
            { "gigantic", "巨大な" },
            { "empty", "空の" },
            { "disarmed", "解除済み" },
            { "{{B|anti-gravity}}", "{{B|反重力}}" },
            { "{{love|defib}}", "{{love|除細動}}" },
            { "{{K|flare-compensating}}", "{{K|閃光補正}}" },
            { "{{lovesickness|heartstopper}}", "{{lovesickness|心臓止め}}" },
            { "{{hypervelocity|hypervelocity}}", "{{hypervelocity|超高速}}" },
            { "{{Y|lege{{W|n}}dary}}", "{{Y|伝{{W|説}}の}}" },
            { "{{overloaded|massively overloaded}}", "{{overloaded|極度の過負荷}}" },
            { "{{c|metallized}}", "{{c|金属化}}" },
            { "{{Y|mi{{R|c}}roserra{{R|t}}ed}}", "{{Y|微{{R|細}}鋸{{R|刃}}}}" },
            { "{{K|nanochelated}}", "{{K|ナノキレート}}" },
            { "{{c|smart}}", "{{c|スマート}}" },
            { "{{K|deactivated}}", "{{K|停止中}}" },
        };

        private static readonly Dictionary<string, string> TagWords = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "rusted", "さび" },
            { "cracked", "ひび割れ" },
            { "prone", "伏せ" },
            { "sitting", "座っている" },
            { "swimming", "水泳中" },
            { "wading", "水の中を歩いている" },
            { "deactivated", "停止中" },
            { "no cells", "セルなし" },
            { "stuck", "はまっている" },
        };

        // "[{{r|rusted}}]" と "{{y|[{{K|deactivated}}]}}"
        private static readonly Regex Tag = new Regex(@"^((?:\{\{y\|)?\[\{\{\w\|)([a-z ]+)(\}\}\](?:\}\})?)$", RegexOptions.CultureInvariant);

        private static readonly Regex On = new Regex(@"^\[\{\{B\|(lying on|sitting on|enclosed in|engulfed by) (.+)\}\}\]$", RegexOptions.CultureInvariant);

        // 電気やぜんまいの残量の札 "{{y|(capacitor: {{W|使いかけ}})}}"。残量の言葉は ChargeStatusPatch が訳す
        private static readonly Regex Power = new Regex(@"^\{\{y\|\(([a-z ]+): (.+)\)\}\}$", RegexOptions.CultureInvariant);

        private static readonly Dictionary<string, string> PowerNames = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "capacitor", "コンデンサー" },
            { "biocapacitor", "生体コンデンサー" },
            { "circuitry", "回路" },
            { "clockwork", "ぜんまい" },
            { "flywheel", "はずみ車" },
            { "integrated power", "内蔵電源" },
        };

        private static readonly Regex Cells = new Regex(@"^\{\{y\|\[(\d+) cells?\]\}\}$", RegexOptions.CultureInvariant);

        private static readonly Regex Seconds = new Regex(@"^\{\{y\|\[\{\{R\|(-?\d+) sec\}\}\]\}\}$", RegexOptions.CultureInvariant);

        // 知性を持つ武器の名前: "{{R|名前}} the" ＋ 武器の名前
        private static readonly Regex SmartName = new Regex(@"^(\{\{R\|.+\}\}) the$", RegexOptions.CultureInvariant);

        public static string Adjective(string text)
        {
            string ja;
            if (string.IsNullOrEmpty(text))
            {
                return text;
            }
            if (Adjectives.TryGetValue(text, out ja))
            {
                return ja;
            }
            return text.EndsWith(" the", StringComparison.Ordinal) ? SmartName.Replace(text, "$1、") : text;
        }

        public static string TagText(string text)
        {
            if (text != null && text.StartsWith("{{y|(", StringComparison.Ordinal))
            {
                Match p = Power.Match(text);
                string power;
                return p.Success && PowerNames.TryGetValue(p.Groups[1].Value, out power) ? "{{y|(" + power + ": " + p.Groups[2].Value + ")}}" : text;
            }
            if (string.IsNullOrEmpty(text) || text.IndexOf('[') < 0)
            {
                return text;
            }
            Match m = Tag.Match(text);
            if (m.Success)
            {
                string ja;
                return TagWords.TryGetValue(m.Groups[2].Value, out ja) ? m.Groups[1].Value + ja + m.Groups[3].Value : text;
            }
            m = On.Match(text);
            if (m.Success)
            {
                string verb = m.Groups[1].Value;
                string after = verb == "lying on" ? "に横たわっている"
                    : verb == "sitting on" ? "に座っている"
                    : verb == "enclosed in" ? "の中にいる"
                    : "に包まれている";
                return "[{{B|" + m.Groups[2].Value + after + "}}]";
            }
            m = Cells.Match(text);
            if (m.Success)
            {
                return "{{y|[セル" + m.Groups[1].Value + "個]}}";
            }
            m = Seconds.Match(text);
            return m.Success ? "{{y|[{{R|" + m.Groups[1].Value + "秒}}]}}" : text;
        }
    }

    // 電池・ぜんまいなどの残量の言葉（"Low" など）。コードの配列に英語で書かれている。結果は {{色|言葉}} の形
    [HarmonyPatch(typeof(EnergyStorage), nameof(EnergyStorage.GetChargeStatus))]
    public static class ChargeStatusPatch
    {
        private static readonly Dictionary<string, string> Words = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            // 電気
            { "Drained", "空" }, { "Very Low", "残りわずか" }, { "Low", "残り少なめ" },
            { "Used", "使いかけ" }, { "Fresh", "残り十分" }, { "Full", "満タン" },
            // ぜんまい
            { "Run Down", "巻き切れ" }, { "Very Run Down", "巻き切れ寸前" }, { "Fairly Run Down", "だいぶ緩んだ" },
            { "Somewhat Run Down", "少し緩んだ" }, { "Well-Wound", "よく巻けた" }, { "Fully Wound", "巻ききった" },
            // はずみ車
            { "Stopped", "停止" }, { "Very Slow", "とても遅い" }, { "Somewhat Slow", "やや遅い" },
            { "Fairly Fast", "かなり速い" }, { "Nearly Full Speed", "ほぼ全速" }, { "Full Speed", "全速" },
            // ばねの張り
            { "Slack", "たるみきった" }, { "Very Slack", "とても緩い" }, { "Fairly Slack", "かなり緩い" },
            { "Somewhat Slack", "やや緩い" }, { "Tense", "張っている" }, { "Fully Tensed", "張りきった" },
            // 光
            { "Dark", "光なし" }, { "Very Dim", "とても暗い" }, { "Somewhat Dim", "やや暗い" },
            { "Somewhat Bright", "やや明るい" }, { "Fairly Bright", "かなり明るい" }, { "Bright", "明るい" },
            // 闇
            { "Gray", "灰色" }, { "Dark Gray", "濃い灰色" }, { "Murky Black", "濁った黒" },
            { "Black", "黒" }, { "Deep Black", "深い黒" }, { "Pure Black", "漆黒" },
            // 生体
            { "Exhausted", "疲れ果てた" }, { "Flagging", "へばった" }, { "Enervated", "ぐったり" },
            { "Fatigued", "疲れ気味" }, { "Lively", "元気" }, { "Vigorous", "活力十分" },
        };

        public static void Postfix(ref string __result)
        {
            if (Japanese.Active)
            {
                __result = Translate(__result);
            }
        }

        internal static string Translate(string status)
        {
            if (string.IsNullOrEmpty(status))
            {
                return status;
            }
            int bar = status.StartsWith("{{", StringComparison.Ordinal) && status.EndsWith("}}", StringComparison.Ordinal) ? status.IndexOf('|') : -1;
            string word = bar < 0 ? status : status.Substring(bar + 1, status.Length - bar - 3);
            string ja;
            if (!Words.TryGetValue(word, out ja))
            {
                return status;
            }
            return bar < 0 ? ja : status.Substring(0, bar + 1) + ja + "}}";
        }
    }
}