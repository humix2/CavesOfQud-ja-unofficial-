using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using HarmonyLib;
using XRL.World.Skills.Cooking;

namespace QudJPLang
{
    // 料理名（「Hearty Sleep Yogurt」など）。ゲームが語を組み合わせて作り、できた英語の名前がセーブに残るので、
    // 語ごとの訳（Data/recipe-words.tsv）から表示のときに組み立て直す。1語でも分からなければ英語のままにする。
    // 元の名前は書き換えない（料理の絵を英語の名前から選んでいるため）。
    internal static class RecipeNames
    {
        private struct Word
        {
            public string Head;
            public string Modifier;
            public bool Noun;
        }

        private static Dictionary<string, Word> words;

        private static readonly Dictionary<string, string> cache = new Dictionary<string, string>(StringComparer.Ordinal);

        private static readonly Regex Preposition = new Regex(@" (with|inside of|on top of|in|over) ", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        private static readonly Regex Separator = new Regex(@", and |, | and ", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        private static readonly Regex Token = new Regex(@"([^\s\-]+)([\s\-]*)", RegexOptions.CultureInvariant);

        private static Dictionary<string, Word> Words
        {
            get
            {
                if (words == null)
                {
                    try
                    {
                        string dir = UITranslation.ModDirectory();
                        string path = dir == null ? null : Path.Combine(dir, "Data", "recipe-words.tsv");
                        words = Parse(path != null && File.Exists(path) ? File.ReadAllLines(path) : new string[0]);
                    }
                    catch (Exception ex)
                    {
                        words = new Dictionary<string, Word>();
                        UnityEngine.Debug.LogError("[QudJPLang] 料理名の語の読み込みエラー: " + ex);
                    }
                }
                return words;
            }
        }

        private static Dictionary<string, Word> Parse(string[] lines)
        {
            Dictionary<string, Word> result = new Dictionary<string, Word>(StringComparer.OrdinalIgnoreCase);
            foreach (string line in lines)
            {
                string[] c = line.Split('\t');
                if (line.StartsWith("#", StringComparison.Ordinal) || c.Length < 2)
                {
                    continue;
                }
                bool modifier = c.Length > 2 && c[2].Length > 0;
                result[c[0]] = new Word { Head = c[1] == "-" ? null : c[1], Modifier = modifier ? c[2] : c[1] + "の", Noun = !modifier };
            }
            return result;
        }

        // 分からない語があれば null
        internal static string Translate(string name)
        {
            if (string.IsNullOrEmpty(name))
            {
                return null;
            }
            string ja;
            if (!cache.TryGetValue(name, out ja))
            {
                ja = Whole(name.Trim());
                cache[name] = ja;
            }
            return ja;
        }

        private static string Whole(string name)
        {
            Word fixedName;
            if (Words.TryGetValue(name, out fixedName) && fixedName.Head != null)
            {
                return fixedName.Head;
            }
            Match m = Preposition.Match(name);
            if (!m.Success)
            {
                return List(name);
            }
            string dish = List(name.Substring(0, m.Index));
            string side = List(name.Substring(m.Index + m.Length));
            if (dish == null || side == null)
            {
                return null;
            }
            switch (m.Groups[1].Value.ToLowerInvariant())
            {
                case "with": return side + "を添えた" + dish;
                case "inside of": return side + "に詰めた" + dish;
                case "in": return side + "に入れた" + dish;
                case "over": return side + "にかけた" + dish;
                default: return side + "にのせた" + dish;
            }
        }

        private static string List(string text)
        {
            string[] items = Separator.Split(text);
            for (int i = 0; i < items.Length; i++)
            {
                items[i] = Phrase(items[i]);
                if (items[i] == null)
                {
                    return null;
                }
            }
            return string.Join(items.Length > 2 ? "、" : "と", items);
        }

        // 「hearty sleep yogurt」のような、語を並べただけの名前
        private static string Phrase(string text)
        {
            List<Match> tokens = Token.Matches(text).Cast<Match>().ToList();
            StringBuilder sb = new StringBuilder();
            int i = 0;
            while (i < tokens.Count)
            {
                Word word;
                int n;
                if (JapaneseWrap.HasJapanese(tokens[i].Value))
                {
                    // 材料の名前はそのとき表示されていた名前で入る。続く日本語はひとまとまりにする
                    n = 1;
                    string ja = tokens[i].Groups[1].Value;
                    while (i + n < tokens.Count && JapaneseWrap.HasJapanese(tokens[i + n].Value))
                    {
                        ja += tokens[i + n].Groups[1].Value;
                        n++;
                    }
                    word = new Word { Head = ja, Modifier = ja + "の", Noun = true };
                }
                else
                {
                    n = Longest(tokens, i, out word);
                    if (n == 0)
                    {
                        return null;
                    }
                }
                int next = i + n;
                if (next == tokens.Count)
                {
                    return word.Head == null ? null : sb.Append(word.Head).ToString();
                }
                bool hyphen = tokens[next - 1].Groups[2].Value.IndexOf('-') >= 0;
                string suffix = hyphen && word.Head != null ? Suffix(tokens[next].Groups[1].Value) : null;
                if (suffix != null && next + 1 < tokens.Count)
                {
                    sb.Append(word.Head).Append(suffix);
                    i = next + 1;
                    continue;
                }
                Word following;
                if (hyphen && word.Noun && Longest(tokens, next, out following) > 0 && following.Noun)
                {
                    sb.Append(word.Head).Append("と");
                }
                else
                {
                    sb.Append(word.Modifier);
                }
                i = next;
            }
            return null;
        }

        private static int Longest(List<Match> tokens, int start, out Word word)
        {
            for (int n = Math.Min(5, tokens.Count - start); n > 0; n--)
            {
                if (Words.TryGetValue(string.Join(" ", tokens.Skip(start).Take(n).Select(t => t.Groups[1].Value)), out word))
                {
                    return n;
                }
            }
            word = default(Word);
            return 0;
        }

        private static string Suffix(string word)
        {
            switch (word.ToLowerInvariant())
            {
                case "stuffed": return "を詰めた";
                case "cured": return "に漬け込んだ";
                case "rubbed": return "をすり込んだ";
                default: return null;
            }
        }

        // 表示用の名前（色の指定と、作った人の名前が付いている）
        internal static string Display(string shown, string name)
        {
            if (string.IsNullOrEmpty(shown))
            {
                return shown;
            }
            if (name == null)
            {
                name = shown.StartsWith("{{W|", StringComparison.Ordinal) && shown.EndsWith("}}", StringComparison.Ordinal)
                    ? shown.Substring(4, shown.Length - 6) : shown;
            }
            string ja = Translate(name);
            return ja == null ? shown : shown.Replace(name, ja);
        }
    }

    [HarmonyPatch]
    public static class RecipeNamePatch
    {
        [ThreadStatic]
        internal static bool KeepEnglish;

        // 名前の決まった料理は、それぞれのクラスが GetDisplayName を上書きしている
        public static IEnumerable<MethodBase> TargetMethods()
        {
            return typeof(CookingRecipe).Assembly.GetTypes()
                .Where(t => typeof(CookingRecipe).IsAssignableFrom(t))
                .Select(t => (MethodBase)t.GetMethod(nameof(CookingRecipe.GetDisplayName), BindingFlags.Instance | BindingFlags.Public | BindingFlags.DeclaredOnly, null, Type.EmptyTypes, null))
                .Where(m => m != null);
        }

        public static void Postfix(CookingRecipe __instance, ref string __result)
        {
            // 自分で付け直した名前には触らない
            if (KeepEnglish || !Japanese.Active || (__instance.DisplayName != null && __instance.OriginalName != null && __instance.DisplayName != __instance.OriginalName))
            {
                return;
            }
            __result = RecipeNames.Display(__result, __instance.DisplayName);
        }
    }

    // 料理の絵は、英語の名前に「yogurt」などが入っているかどうかで決まる
    [HarmonyPatch(typeof(CookingRecipe), nameof(CookingRecipe.GenerateRecipeTile))]
    public static class RecipeTilePatch
    {
        public static void Prefix()
        {
            RecipeNamePatch.KeepEnglish = true;
        }

        public static void Finalizer()
        {
            RecipeNamePatch.KeepEnglish = false;
        }
    }
}