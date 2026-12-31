using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text.RegularExpressions;
using HarmonyLib;
using XRL.World;
using XRL.World.Anatomy;
using XRL.World.Text.Delegates;

namespace QudJPLang
{
    // 体の部位名（"right manipulator" など）と、切断された部位の名前・説明の訳。
    // 部位名は英語のまま文に差し込まれ、切断された部位の名前と説明は、切断したときの文がそのままセーブに残る。
    // 差し込むときと、残っている文を表示するときの両方で訳す（既に持っている部位にも効く）
    internal static class BodyPartNames
    {
        // 「2番目 right arm」の順番と名前。色 {{g|...}} が付くこともある
        private static readonly Regex Part = new Regex(@"^(\{\{\w+\|)?(?:(\d+番目) )?([A-Za-z][A-Za-z '-]*?)( \(\d+\))?(\}\})?$", RegexOptions.CultureInvariant);

        // 「巨大アメーバの sensory ganglion」
        private static readonly Regex Severed = new Regex(@"^(.+の) ((?:\{\{\w+\|)?[A-Za-z][A-Za-z '-]*(?:\}\})?)$", RegexOptions.CultureInvariant);

        private static readonly Regex SeveredText = new Regex(@"^(.+の切断された)(.+?)に、乾いた(.+?)がこびりついている。$", RegexOptions.CultureInvariant);

        private const string Cjk = @"[\u3000-\u30FF\u3400-\u9FFF\uFF00-\uFFEF]";

        // 日本語どうしの間の空白（色の指定をはさんでもよい）
        private static readonly Regex SpaceBetween = new Regex("(?<=" + Cjk + @"(?:\}\})*) +(?=(?:\{\{[^|{}]+\|)*" + Cjk + ")", RegexOptions.CultureInvariant);

        private static readonly Dictionary<string, string> Liquids = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "acid", "酸" }, { "algae", "藻" }, { "asphalt", "アスファルト" }, { "blood", "血" }, { "brainbrine", "脳髄汁" },
            { "cider", "サイダー" }, { "cloning", "クローン薬液" }, { "convalessence", "コンヴァレッセンス" }, { "gel", "ゲル" },
            { "goo", "緑のねば液" }, { "honey", "ハチミツ" }, { "ink", "インク" }, { "lava", "溶岩" },
            { "neutronflux", "中性子フラックス" }, { "oil", "油" }, { "ooze", "黒い軟泥" }, { "proteangunk", "原始スープ" },
            { "putrid", "腐敗液" }, { "salt", "塩" }, { "sap", "樹液" }, { "slime", "スライム" }, { "sludge", "茶色のヘドロ" },
            { "sunslag", "サンスラグ" }, { "warmstatic", "ウォームスタティック" }, { "water", "水" }, { "wax", "蝋" }, { "wine", "ワイン" },
        };

        internal static string Liquid(string id)
        {
            string ja;
            return id != null && Liquids.TryGetValue(id, out ja) ? ja : id;
        }

        // 辞書には大文字始まりの形しか無い部位もある
        private static string Lookup(string name)
        {
            return UITranslation.Lookup(name)
                ?? UITranslation.Lookup(name.ToLowerInvariant())
                ?? UITranslation.Lookup(CultureInfo.InvariantCulture.TextInfo.ToTitleCase(name.ToLowerInvariant()));
        }

        // 部位名を訳す。訳せなければ同じ文字列を返す
        internal static string Translate(string name)
        {
            if (string.IsNullOrEmpty(name))
            {
                return name;
            }
            Match m = Part.Match(name);
            string ja = m.Success ? Lookup(m.Groups[3].Value) : null;
            if (ja == null)
            {
                return name;
            }
            string order = m.Groups[2].Success ? m.Groups[2].Value + "の" : "";
            return m.Groups[1].Value + order + ja + m.Groups[4].Value + m.Groups[5].Value;
        }

        // 物の名前「〇〇の right manipulator」→「〇〇の右のマニピュレーター」
        internal static string SeveredName(string name)
        {
            if (string.IsNullOrEmpty(name) || name.IndexOf("の ", StringComparison.Ordinal) < 0)
            {
                return name;
            }
            Match m = Severed.Match(name);
            if (!m.Success)
            {
                return name;
            }
            string part = Translate(m.Groups[2].Value);
            return part == m.Groups[2].Value ? name : m.Groups[1].Value + part;
        }

        // 切断された部位の説明文。違う文なら null
        internal static string SeveredDescription(string line)
        {
            if (line.IndexOf("がこびりついている。", StringComparison.Ordinal) < 0)
            {
                return null;
            }
            Match m = SeveredText.Match(line);
            if (!m.Success)
            {
                return null;
            }
            string owner = CloseSpaces(m.Groups[1].Value.Replace(" Godhed", "ゴッドヘッド"));
            return owner + Translate(m.Groups[2].Value) + "に、乾いた" + Liquid(m.Groups[3].Value) + "がこびりついている。";
        }

        internal static string CloseSpaces(string text)
        {
            return string.IsNullOrEmpty(text) || text.IndexOf(' ') < 0 ? text : SpaceBetween.Replace(text, "");
        }
    }

    [HarmonyPatch(typeof(BodyPartReplacers), nameof(BodyPartReplacers.OrdinalName), new Type[] { typeof(VariableContext), typeof(BodyPart) })]
    public static class BodyPartOrdinalNamePatch
    {
        public static void Postfix(ref string __result)
        {
            if (Japanese.Active)
            {
                __result = BodyPartNames.Translate(__result);
            }
        }
    }

    [HarmonyPatch(typeof(BodyPartReplacers), nameof(BodyPartReplacers.Name), new Type[] { typeof(VariableContext), typeof(BodyPart) })]
    public static class BodyPartNamePatch
    {
        public static bool Prefix(VariableContext Context, BodyPart Part)
        {
            string name = Japanese.Active && Part != null ? Part.Name : null;
            string ja = BodyPartNames.Translate(name);
            if (ja == name)
            {
                return true;
            }
            Context.Value.Append(ja);
            return false;
        }
    }

    // 装備欄の部位名。同じ名前の部位が複数あると「Right Hand (2)」のように番号が付き、辞書をそのまま引けない
    [HarmonyPatch(typeof(BodyPart), nameof(BodyPart.GetCardinalDescription))]
    public static class BodyPartCardinalDescriptionPatch
    {
        public static void Postfix(ref string __result)
        {
            if (Japanese.Active)
            {
                __result = BodyPartNames.Translate(__result);
            }
        }
    }

    [HarmonyPatch(typeof(GameObjectReplacers), nameof(GameObjectReplacers.BleedLiquid))]
    public static class BleedLiquidPatch
    {
        public static void Postfix(ref string __result)
        {
            if (Japanese.Active)
            {
                __result = BodyPartNames.Liquid(__result);
            }
        }
    }
}
