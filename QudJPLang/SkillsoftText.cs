using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using HarmonyLib;
using XRL.World;

namespace QudJPLang
{
    // スキルソフト・スキーマソフト（技能や設計図を得るサイバネティクス）の名前と効果文。
    // ゲームのコードに英語のまま書かれていて、名前は作られた時点の英語がセーブに残るので、表示するときに直す。
    //   {{Y|Skillsoft [{{W|技能}}]}} / {{Y|Skillsoft Plus [{{W|系統}}]}} / {{Y|Schemasoft [{{C|分類, Low Tier}}]}}
    internal static class SkillsoftText
    {
        // 設計図の分類。工作の画面（tools/data/Mods.tsv）と同じ訳
        private static readonly Dictionary<string, string> Categories = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            { "ammo and energy cells", "弾薬とエネルギーセル" },
            { "pistols", "拳銃" },
            { "rifles", "ライフル" },
            { "melee weapons", "近接武器" },
            { "grenades", "手榴弾" },
            { "tonics", "トニック" },
            { "utility", "便利品" },
            { "armor", "防具" },
            { "heavy weapons", "重火器" },
        };

        private static readonly Regex SkillName = new Regex(@"Skillsoft( Plus)? \[\{\{W\|([^{}]+)\}\}\]", RegexOptions.CultureInvariant);

        private static readonly Regex SchemaName = new Regex(@"Schemasoft \[\{\{C\|([^{},]+), (Low|Mid|High) Tier\}\}\]", RegexOptions.CultureInvariant);

        private static readonly Regex GainSkill = new Regex(@"You gain the skill ([^\n]+?)\.(?=\n|$)", RegexOptions.CultureInvariant);

        private static readonly Regex GainTree = new Regex(@"You gain access to the ([^\n]+?) skill tree\.", RegexOptions.CultureInvariant);

        private static readonly Regex GainSchema = new Regex(@"You gain access to every schematic of (low|mid|high) tier ([^\n]+?)\.(?=\n|$)", RegexOptions.CultureInvariant);

        internal static string Name(string name)
        {
            if (name.IndexOf("soft", StringComparison.Ordinal) < 0)
            {
                return name;
            }
            name = SkillName.Replace(name, m => (m.Groups[1].Success ? "スキルソフト・プラス" : "スキルソフト") + " [{{W|" + Skill(m.Groups[2].Value) + "}}]");
            return SchemaName.Replace(name, m => "スキーマソフト [{{C|" + Category(m.Groups[1].Value) + "、" + Tier(m.Groups[2].Value) + "}}]");
        }

        internal static string Behavior(string text)
        {
            if (string.IsNullOrEmpty(text) || text.IndexOf("You gain ", StringComparison.Ordinal) < 0)
            {
                return text;
            }
            text = GainSkill.Replace(text, m => "技能「" + Skill(m.Groups[1].Value) + "」を得る。");
            text = GainTree.Replace(text, m => "「" + Skill(m.Groups[1].Value) + "」の系統の技能をすべて得る。");
            return GainSchema.Replace(text, m => Tier(m.Groups[1].Value) + "の" + Category(m.Groups[2].Value) + "の設計図をすべて得る。");
        }

        private static string Skill(string name)
        {
            // 斧の突撃の技能は、内部の名前だけが画面の名前（Charging Strike）と違う
            return UITranslation.Lookup(name == "Charging Hack" ? "Charging Strike" : name) ?? name;
        }

        private static string Category(string name)
        {
            string ja;
            return Categories.TryGetValue(name, out ja) ? ja : name;
        }

        private static string Tier(string word)
        {
            switch (word.ToLowerInvariant())
            {
                case "low": return "低ティア";
                case "mid": return "中ティア";
                default: return "高ティア";
            }
        }
    }

    [HarmonyPatch(typeof(GetCyberneticsBehaviorDescriptionEvent), nameof(GetCyberneticsBehaviorDescriptionEvent.GetFor))]
    public static class SkillsoftBehaviorPatch
    {
        public static void Postfix(ref string __result)
        {
            if (Japanese.Active)
            {
                __result = SkillsoftText.Behavior(__result);
            }
        }
    }
}
