using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using HarmonyLib;
using Qud.UI;
using UnityEngine;
using XRL.Core;
using XRL.UI.Framework;

namespace QudJPLang
{
    // 死因の文（You were bitten to death by a 熊. など）。ゲームのコード（Physics・Damage）が英語でつなぐ。
    // 「終わった冒険」には、死んだときの文がそのまま残るので、英語で遊んだころの記録もここで訳す。
    internal static class DeathText
    {
        private const string NameFile = "creature-names.tsv";

        // 死に方 → { 相手がいないとき, 相手がいるとき（{0} が相手） }
        private static readonly Dictionary<string, string[]> Ways = new Dictionary<string, string[]>(StringComparer.Ordinal)
        {
            { "killed", new[] { "殺された", "{0}に殺された" } },
            { "bitten to death", new[] { "噛み殺された", "{0}に噛み殺された" } },
            { "bled to death", new[] { "失血死した", "{0}から受けた傷で失血死した" } },
            { "cooked", new[] { "加熱されて死んだ", "{0}に加熱されて死んだ" } },
            { "immolated", new[] { "焼き殺された", "{0}に焼き殺された" } },
            { "vaporized", new[] { "蒸発させられた", "{0}に蒸発させられた" } },
            { "frozen to death", new[] { "凍死した", "{0}に凍死させられた" } },
            { "electrocuted", new[] { "感電死した", "{0}に感電死させられた" } },
            { "dissolved", new[] { "溶かされた", "{0}に溶かされた" } },
            { "disintegrated", new[] { "分解された", "{0}に分解された" } },
            { "plasma-burned to death", new[] { "プラズマで焼き殺された", "{0}にプラズマで焼き殺された" } },
            { "lased to death", new[] { "レーザーで焼き殺された", "{0}にレーザーで焼き殺された" } },
            { "illuminated to death", new[] { "光で焼き殺された", "{0}に光で焼き殺された" } },
            { "died of poison", new[] { "毒で死んだ", "{0}の毒で死んだ" } },
            { "died of asphyxiation", new[] { "窒息死した", "{0}のせいで窒息死した" } },
            { "metabolism failed", new[] { "代謝が止まって死んだ", "{0}のせいで代謝が止まって死んだ" } },
            { "vital essence was drained to extinction", new[] { "生命の精髄を吸い尽くされた", "{0}に生命の精髄を吸い尽くされた" } },
            { "psychically extinguished", new[] { "精神を消し去られた", "{0}に精神を消し去られた" } },
            { "mentally obliterated", new[] { "精神を破壊された", "{0}に精神を破壊された" } },
            { "pricked to death", new[] { "棘に刺されて死んだ", "{0}の棘に刺されて死んだ" } },
            { "consumed whole", new[] { "丸呑みにされた", "{0}に丸呑みにされた" } },
            { "turned to stone", new[] { "石にされた", "{0}に石にされた" } },
            { "head was exploded", new[] { "頭を破裂させられた", "{0}に頭を破裂させられた" } },
        };

        private static readonly Regex Death = new Regex(
            @"^[Yy]our? (convinced yourself your? )?(?:were )?(accidentally )?([a-z][a-z -]*?)( via reflected damage)?(?: (?:by colliding with (.+)|by the gaze of (.+)|(?:by|from|because of) (.+)))?[.!]$",
            RegexOptions.CultureInvariant);

        private static readonly Regex Explosion = new Regex(
            @"^[Yy]ou died in (?:an explosion|the explosion of (.+?))(?:,? (?:which )?(you caused)| caused by (.+))?[.!]$", RegexOptions.CultureInvariant);

        private static readonly Regex Source = new Regex(@"^[Yy]ou died from (?:an? )?(.+)[.!]$", RegexOptions.CultureInvariant);

        // 年代記の最後の行。月日の部分は先に訳されていることがある
        private static readonly Regex Dated = new Regex(@"^(While on fire, o|O)n the (.+?) of (.+?), (.+)$", RegexOptions.CultureInvariant);

        private static readonly Regex EndedEnglish = new Regex(@"^This game ended on (.+?) at (.+?)\.$", RegexOptions.CultureInvariant);

        private static readonly Regex EndedJapanese = new Regex(@"^このゲームは([A-Z][a-z]+, .+)に終わった。$", RegexOptions.CultureInvariant);

        private static readonly Regex State = new Regex(@"^(.+) (?:\{\{y\|)?\[(?:\{\{\w\|)?(swimming|flying|wading|prone)(?:\}\})?\](?:\}\})?$", RegexOptions.CultureInvariant);

        private const string Arrived = "you arrived at ";

        private static readonly Regex OrdinalDay = new Regex(@"^(\d+)(?:st|nd|rd|th)$", RegexOptions.CultureInvariant);

        // 年代記の行の頭に付く印
        private static readonly Regex Bullet = new Regex(@"^(\{\{C\|[^\w{}]\}\} )(.+)$", RegexOptions.CultureInvariant);

        private static readonly Regex Markup = new Regex(@"\{\{[^|{}]+\||\}\}", RegexOptions.CultureInvariant);

        private static readonly Regex OuterColor = new Regex(@"^(\{\{[^|{}]+\|)(?=.*\}\}$)", RegexOptions.CultureInvariant);

        private static readonly Regex EnglishStart = new Regex(@"^[A-Za-z]{2}", RegexOptions.CultureInvariant);

        // 兼ねている肩書き。"X and hired guard"、"X and member of the Y"
        private static readonly Regex Also = new Regex(@"^(.+?) and (?:(hired guard)|member of the (.+))$", RegexOptions.CultureInvariant);

        private static readonly Regex Article = new Regex(@"^(?:[Aa]n?|[Tt]he|[Ss]ome) ", RegexOptions.CultureInvariant);

        private static readonly Regex Adjective = new Regex(@"^([a-z]+) ", RegexOptions.CultureInvariant);

        private static readonly Dictionary<string, string> Adjectives = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "bloody", "血まみれの" }, { "slimy", "ぬめった" }, { "salty", "塩気のある" }, { "wet", "濡れた" }, { "oily", "油まみれの" },
            { "tarred", "タールまみれの" }, { "gooey", "粘液まみれの" }, { "sappy", "樹液まみれの" }, { "muddy", "泥まみれの" },
        };

        private static readonly Dictionary<string, string> States = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "swimming", "泳いでいる" }, { "flying", "飛行中" }, { "wading", "水の中を歩いている" }, { "prone", "倒れている" },
        };

        // 英語で遊んだころの記録に残る生き物の名前。使うのは記録の画面だけなので、はじめて要るときに読む
        private static Dictionary<string, string> names;

        internal static void LoadNames(string path)
        {
            Dictionary<string, string> d = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            if (path != null && File.Exists(path))
            {
                foreach (string line in File.ReadAllLines(path))
                {
                    int tab = line.IndexOf('\t');
                    if (tab > 0)
                    {
                        d[line.Substring(0, tab)] = line.Substring(tab + 1);
                    }
                }
            }
            names = d;
        }

        private static Dictionary<string, string> Names()
        {
            if (names == null)
            {
                string dir = UITranslation.ModDirectory();
                LoadNames(dir == null ? null : Path.Combine(dir, "Data", NameFile));
            }
            return names;
        }

        // 訳せなければ null。name は名前の部分を訳す処理
        public static string Translate(string line, Func<string, string> name)
        {
            if (line.StartsWith("On the ", StringComparison.Ordinal) || line.StartsWith("While on fire, on the ", StringComparison.Ordinal))
            {
                Match d = Dated.Match(line);
                if (!d.Success)
                {
                    return null;
                }
                string what = d.Groups[4].Value;
                string rest = what.StartsWith(Arrived, StringComparison.Ordinal) && what.EndsWith(".", StringComparison.Ordinal)
                    ? name(what.Substring(Arrived.Length, what.Length - Arrived.Length - 1)) + "に到着した。"
                    : what.EndsWith("。", StringComparison.Ordinal) ? what : Translate(what, name);
                if (rest == null && what.StartsWith("you ", StringComparison.Ordinal))
                {
                    // 「you abandoned all hope.」など、決まった文は辞書にある
                    string whole = "Y" + what.Substring(1);
                    string t = name(whole);
                    rest = t == whole ? null : t;
                }
                return rest == null ? null : name(d.Groups[3].Value) + "の" + Day(d.Groups[2].Value) + "、"
                    + (d.Groups[1].Length > 1 ? "燃えながら、" : "") + rest;
            }
            if (line.StartsWith("This game ended on ", StringComparison.Ordinal))
            {
                Match e = EndedEnglish.Match(line);
                return e.Success ? Ended(e.Groups[1].Value + " " + e.Groups[2].Value) : null;
            }
            if (line.StartsWith("このゲームは", StringComparison.Ordinal))
            {
                Match e = EndedJapanese.Match(line);
                return e.Success ? Ended(e.Groups[1].Value) : null;
            }
            if (!line.StartsWith("You", StringComparison.OrdinalIgnoreCase))
            {
                return null;
            }
            Match m = Explosion.Match(line);
            if (m.Success)
            {
                string what = m.Groups[1].Success ? Name(m.Groups[1].Value, name) + "の爆発" : "爆発";
                string who = m.Groups[2].Success ? "自分が起こした" : m.Groups[3].Success ? Name(m.Groups[3].Value, name) + "が起こした" : "";
                return who + what + "で死んだ。";
            }
            m = Death.Match(line);
            string[] way;
            if (!m.Success || !Ways.TryGetValue(m.Groups[3].Value, out way))
            {
                m = Source.Match(line);
                return m.Success ? name(m.Groups[1].Value) + "で死んだ。" : null;
            }
            string text;
            if (m.Groups[5].Success)
            {
                text = Name(m.Groups[5].Value, name) + "に衝突して死んだ";
            }
            else if (m.Groups[6].Success)
            {
                text = Name(m.Groups[6].Value, name) + "の視線で石にされた";
            }
            else if (m.Groups[7].Success)
            {
                text = way[1].Replace("{0}", Name(m.Groups[7].Value, name));
            }
            else
            {
                text = way[0];
            }
            string head = (m.Groups[4].Success ? "反射ダメージで" : "") + (m.Groups[2].Success ? "誤って" : "");
            if (head.Length > 0)
            {
                text = head + (m.Groups[4].Success && !m.Groups[2].Success ? "、" : "") + text;
            }
            return m.Groups[1].Success ? text + "と思い込んで死んだ。" : text + "。";
        }

        // 古い記録の日は英語のまま（"11th"、15日は "Ides"）
        private static string Day(string day)
        {
            return day == "Ides" ? "15日" : OrdinalDay.Replace(day, "$1日");
        }

        private static string Ended(string when)
        {
            DateTime t;
            if (!DateTime.TryParse(when, CultureInfo.GetCultureInfo("en-US"), DateTimeStyles.None, out t))
            {
                return null;
            }
            return "このゲームは" + t.Year + "年" + t.Month + "月" + t.Day + "日（" + "日月火水木金土"[(int)t.DayOfWeek] + "）"
                + t.ToString("HH:mm:ss", CultureInfo.InvariantCulture) + "に終わった。";
        }

        private static string Name(string v, Func<string, string> name)
        {
            Match art = Article.Match(v);
            if (art.Success)
            {
                v = v.Substring(art.Length);
            }
            string state = "";
            Match st = State.Match(v);
            if (st.Success)
            {
                state = " [" + States[st.Groups[2].Value] + "]";
                v = st.Groups[1].Value;
            }
            Match also = Also.Match(v);
            if (also.Success)
            {
                string role = also.Groups[2].Success ? name(also.Groups[2].Value) : name(also.Groups[3].Value) + "の一員";
                return Name(also.Groups[1].Value, name) + "にして" + role + state;
            }
            // 色の付いた英語の名前は、色を外して引く（全体の色だけは残す）
            string open = "";
            string plain = Markup.Replace(v, "");
            if (plain.Length < v.Length && EnglishStart.IsMatch(plain))
            {
                Match outer = OuterColor.Match(v);
                open = outer.Success ? outer.Value : "";
                v = plain;
            }
            StringBuilder prefix = new StringBuilder();
            const string cloaca = " of the Cloaca";
            int at = v.IndexOf(cloaca, StringComparison.Ordinal);
            if (at > 0)
            {
                prefix.Append("総排泄腔の");
                v = v.Remove(at, cloaca.Length);
            }
            string ja;
            while (!Names().TryGetValue(v, out ja))
            {
                Match m = Adjective.Match(v);
                string adj;
                if (!m.Success || !Adjectives.TryGetValue(m.Groups[1].Value, out adj))
                {
                    ja = name(HardCodedText.Name(v));
                    break;
                }
                prefix.Append(adj);
                v = v.Substring(m.Length);
            }
            return open + BodyPartNames.CloseSpaces(prefix.Append(ja).ToString()) + (open.Length > 0 ? "}}" : "") + state;
        }

        // 記録の全文（冒険の記録・年代記・最後のメッセージ）を1行ずつ訳す
        internal static string Lines(string text)
        {
            string[] lines = text.Split('\n');
            for (int i = 0; i < lines.Length; i++)
            {
                Match m = Bullet.Match(lines[i]);
                lines[i] = m.Success ? m.Groups[1].Value + UITranslation.Translate(m.Groups[2].Value) : UITranslation.Translate(lines[i]);
            }
            return string.Join("\n", lines);
        }
    }

    // 「終わった冒険」で記録を選んだときの全文。長いのでポップアップの翻訳の対象にならない。保存された記録は変えず、写しを訳して渡す
    [HarmonyPatch(typeof(HighScoresScreen), nameof(HighScoresScreen.SelectedInfo))]
    public static class HighScoreDetailsPatch
    {
        public static void Prefix(ref FrameworkDataElement data)
        {
            try
            {
                HighScoresDataElement score = data as HighScoresDataElement;
                ScoreEntry2 e = score?.entry;
                if (!Japanese.Active || string.IsNullOrEmpty(e?.Details))
                {
                    return;
                }
                data = new HighScoresDataElement
                {
                    message = score.message,
                    leaderboardEntry = score.leaderboardEntry,
                    entry = new ScoreEntry2(e.Score, DeathText.Lines(e.Details), e.Turns, e.GameId, e.GameMode, e.Level, e.Name),
                };
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 冒険の記録の翻訳エラー: " + ex);
            }
        }
    }
}