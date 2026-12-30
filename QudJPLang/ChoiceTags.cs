using System.Collections.Generic;
using System.Text.RegularExpressions;
using HarmonyLib;
using XRL.World.Conversations;

namespace QudJPLang
{
    // 会話の選択肢の後ろに付く札（[Accept Quest]、[learn to cook …: 50 reputation] など）。コードに英語のまま書かれている。
    internal static class ChoiceTags
    {
        private static readonly Dictionary<string, string> Fixed = new Dictionary<string, string>
        {
            { "Accept Quest", "クエストを受ける" },
            { "Accept Quest - level-based reward", "クエストを受ける - 報酬はレベルに応じる" },
            { "Complete Quest Step", "クエストの段階を終える" },
            { "Complete Quest", "クエストを終える" },
            { "Complete Quest - level-based reward", "クエストを終える - 報酬はレベルに応じる" },
            { "Select limb to infect", "感染させる肢を選ぶ" },
            { "Fight", "戦う" },
            { "victory", "勝利" },
            { "greater victory", "大いなる勝利" },
        };

        private static readonly KeyValuePair<Regex, string>[] Rules =
        {
            Rule(@"^learn to cook (.+): (\{\{.+\}\}) reputation$", "$1の作り方を覚える: 評判$2"),
            Rule(@"^become infected with (.+): (\{\{.+\}\}) reputation$", "$1に感染する: 評判$2"),
            Rule(@"^gain (\{\{\w\|\d+\}\}) \{\{W\|skill points\}\}: (\{\{.+\}\}) reputation$", "{{W|スキルポイント}}を$1得る: 評判$2"),
            Rule(@"^gain (.+): (\{\{.+\}\}) reputation$", "$1を得る: 評判$2"),
            Rule(@"^learn (.+): (\{\{\w\|-?\d+\}\}) reputation, (\{\{C\|-\d+\}\}) SP$", "$1を覚える: 評判$2、スキルポイント$3"),
            Rule(@"^learn (.+): (\{\{.+\}\}) reputation$", "$1を覚える: 評判$2"),
            Rule(@"^(\{\{\w\|-?\d+\}\}) reputation, (\{\{C\|-\d+\}\}) SP$", "評判$1、スキルポイント$2"),
            Rule(@"^(\{\{.+\}\}) reputation$", "評判$1"),
            Rule(@"^begin water ritual; (\{\{\w\|1\}\}) dram of (.+)$", "水の儀式を始める: $2 $1ドラム"),
            Rule(@"^Hated by (?:the )?(.+)$", "$1に憎まれている"),
            Rule(@"^Disliked by (?:the )?(.+)$", "$1に嫌われている"),
            Rule(@"^Indifferent to (?:the )?(.+)$", "$1に関心を持たれていない"),
            Rule(@"^Liked by (?:the )?(.+)$", "$1に好かれている"),
            Rule(@"^Loved by (?:the )?(.+)$", "$1に愛されている"),
        };

        private static readonly Regex Shape = new Regex(@"^(\{\{\w+\|\[)(.+)(\]\}\})$", RegexOptions.CultureInvariant);

        private static KeyValuePair<Regex, string> Rule(string pattern, string ja)
        {
            return new KeyValuePair<Regex, string>(new Regex(pattern, RegexOptions.CultureInvariant), ja);
        }

        internal static string Translate(string tag)
        {
            Match m = string.IsNullOrEmpty(tag) ? Match.Empty : Shape.Match(tag);
            if (!m.Success)
            {
                return tag;
            }
            string body = m.Groups[2].Value;
            string ja;
            if (!Fixed.TryGetValue(body, out ja))
            {
                foreach (KeyValuePair<Regex, string> rule in Rules)
                {
                    if (rule.Key.IsMatch(body))
                    {
                        ja = rule.Key.Replace(body, rule.Value);
                        break;
                    }
                }
            }
            return ja == null ? tag : m.Groups[1].Value + ja + m.Groups[3].Value;
        }
    }

    [HarmonyPatch(typeof(GetChoiceTagEvent), nameof(GetChoiceTagEvent.For))]
    public static class ChoiceTagPatch
    {
        public static void Postfix(ref string __result)
        {
            if (Japanese.Active)
            {
                __result = ChoiceTags.Translate(__result);
            }
        }
    }
}