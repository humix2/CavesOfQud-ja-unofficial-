using System.Reflection;
using System.Text;
using HarmonyLib;
using XRL.Language;
using XRL.World.Text;

namespace QudJPLang
{
    // 文法クラス（TranslatorJapanese）を通らず、ゲームが英語の規則で直接付ける語を、日本語のときだけ差し替える。
    //   - 所有格: Grammar.MakePossessive（=x.the.name's= や |'s）  "snapjaw's" → 「スナップジョーの」
    //   - 不定冠詞: Grammar.A（|article）                            "a snapjaw" → 「スナップジョー」
    //   - 複数形: Grammar.Pluralize（|pluralize）                     日本語の語には -s を付けない
    // 言語が日本語以外のときは元の処理をそのまま通す。
    // パッチ先が無い版でも MOD 全体が止まらないよう、Prepare() で存在を確かめてから当てる。
    internal static class Japanese
    {
        public static bool Active
        {
            get
            {
                try
                {
                    return LanguageLoader.ActiveLanguage == "ja";
                }
                catch
                {
                    return false;
                }
            }
        }
    }

    [HarmonyPatch]
    internal static class MakePossessivePatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Grammar), "MakePossessive", new[] { typeof(string) });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static bool Prefix(string word, ref string __result)
        {
            if (!Japanese.Active || string.IsNullOrEmpty(word))
            {
                return true;
            }
            __result = TranslatorJapanese.Possessive(word);
            return false;
        }
    }

    [HarmonyPatch]
    internal static class ArticleStringPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Grammar), "A", new[] { typeof(string), typeof(bool) });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static bool Prefix(string Word, ref string __result)
        {
            if (!Japanese.Active || string.IsNullOrEmpty(Word) || Word[0] == '=')
            {
                return true;
            }
            __result = Word;
            return false;
        }
    }

    [HarmonyPatch]
    internal static class ArticleStringBuilderPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Grammar), "A", new[] { typeof(string), typeof(StringBuilder), typeof(bool) });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static bool Prefix(string Word, StringBuilder Result)
        {
            if (!Japanese.Active || string.IsNullOrEmpty(Word) || Word[0] == '=')
            {
                return true;
            }
            Result.Append(Word);
            return false;
        }
    }

    [HarmonyPatch]
    internal static class ArticleTextBuilderPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Grammar), "A", new[] { typeof(string), typeof(TextBuilder), typeof(bool) });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static bool Prefix(string Word, TextBuilder Result)
        {
            if (!Japanese.Active || string.IsNullOrEmpty(Word) || Word[0] == '=')
            {
                return true;
            }
            Result.Append(Word);
            return false;
        }
    }

    [HarmonyPatch]
    internal static class ArticleNumberPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Grammar), "A", new[] { typeof(int), typeof(bool) });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static bool Prefix(int Number, ref string __result)
        {
            if (!Japanese.Active)
            {
                return true;
            }
            __result = Number.ToString();
            return false;
        }
    }

    [HarmonyPatch]
    internal static class ArticleNumberStringBuilderPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Grammar), "A", new[] { typeof(int), typeof(StringBuilder), typeof(bool) });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static bool Prefix(int Number, StringBuilder Result)
        {
            if (!Japanese.Active)
            {
                return true;
            }
            Result.Append(Number);
            return false;
        }
    }

    // 日本語（かな・漢字）を含む語には複数形の語尾を付けない。英語のまま残っている語は英語の規則で複数形にする
    [HarmonyPatch]
    internal static class PluralizePatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Grammar), "Pluralize", new[] { typeof(string) });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static bool Prefix(string word, ref string __result)
        {
            if (!Japanese.Active || !TranslatorJapanese.HasCJK(word))
            {
                return true;
            }
            __result = word;
            return false;
        }
    }

    // 「the 〇〇, the 〇〇, and the 〇〇」。ゴーレムの説明に体の特徴を並べるときに使われる
    [HarmonyPatch(typeof(Grammar), nameof(Grammar.MakeTheList))]
    public static class MakeTheListPatch
    {
        [HarmonyPrefix]
        public static bool Prefix(System.Collections.Generic.IReadOnlyList<string> Words, ref string __result)
        {
            foreach (string word in Words)
            {
                if (!JapaneseWrap.HasJapanese(word))
                {
                    return true;
                }
            }
            __result = string.Join("、", Words);
            return false;
        }
    }
}
