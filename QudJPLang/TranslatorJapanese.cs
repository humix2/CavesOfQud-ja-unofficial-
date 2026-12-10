using System;
using System.Collections.Generic;
using XRL.Language;
using XRL.World;
using XRL.World.Text;

namespace QudJPLang
{
    // 日本語用の文法クラス。ゲームは言語に「日本語」（ja）が選ばれているとき、有効な MOD の中から
    // [LanguageProvider("ja")] の付いたこのクラスを探して使う（LanguageLoader.LoadLanguages）。
    // 英語版（TranslatorBase）を継承し、日本語で不要・不自然な所だけ差し替える:
    //   - 改行: 空白のほか、日本語の文字の前後でも改行できるようにする（禁則つき）
    //   - 冠詞: 付けない（a / an / the / some）。「a pair of boots」のような数え方の語も付けない
    //   - 持ち主: 「the snapjaw's 盾」ではなく「スナップジョーの盾」と前に付ける
    //   - 列挙: 「A、B、C」「AとB」「AかB」
    //   - 数詞: 算用数字
    // 所有格（'s）・不定冠詞（a/an）・複数形（-s）のうち、このクラスを通らずゲームが英語の規則で直接付ける
    // ものは GrammarPatches.cs で差し替える。
    [LanguageProvider("ja")]
    public class TranslatorJapanese : TranslatorBase
    {
        // 行頭に来てはいけない文字（禁則）
        private const string NoLineStart = "、。，．・：；？！ー～…‥）」』】〕〉》］｝ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ,.!?)]}:;%";

        // 行末に来てはいけない文字
        private const string NoLineEnd = "（「『【〔〈《［｛([{";

        // ---- 改行位置
        public override void NextPossibleLineBreakIndex(ReadOnlySpan<char> Span, int StartIndex, out int BreakBeforeIndex, out bool ReplaceIfBroken)
        {
            int depth = MarkupDepth(Span, StartIndex + 1);
            for (int i = StartIndex + 1; i < Span.Length; i++)
            {
                char c = Span[i];
                char prev = Span[i - 1];
                if (c == ' ' || c == '\n')
                {
                    BreakBeforeIndex = i;
                    ReplaceIfBroken = true;
                    return;
                }
                if (depth == 0 && (IsCJK(c) || IsCJK(prev)) && CanBreakBetween(Span, i))
                {
                    BreakBeforeIndex = i;
                    ReplaceIfBroken = false;
                    return;
                }
                // {{color|...}} の "{{xxx|" 部分（色の名前）の中では改行しない
                if (c == '{' && i + 1 < Span.Length && Span[i + 1] == '{')
                {
                    depth++;
                }
                else if (c == '|' && depth > 0)
                {
                    depth--;
                }
            }
            BreakBeforeIndex = -1;
            ReplaceIfBroken = false;
        }

        private static bool CanBreakBetween(ReadOnlySpan<char> s, int i)
        {
            char c = s[i];
            char prev = s[i - 1];
            if (NoLineStart.IndexOf(c) >= 0 || NoLineEnd.IndexOf(prev) >= 0)
            {
                return false;
            }
            // 色コード (&X, ^X) や "}}" "{{" の途中では切らない
            if (prev == '&' || prev == '^' || c == '}' || prev == '{')
            {
                return false;
            }
            if (i >= 2 && (s[i - 2] == '&' || s[i - 2] == '^') && !IsCJK(prev))
            {
                return false;
            }
            return true;
        }

        // end までに開いている "{{xxx|" の中（色の名前の部分）にいるかを数える
        private static int MarkupDepth(ReadOnlySpan<char> s, int end)
        {
            int depth = 0;
            for (int i = 0; i < end && i < s.Length; i++)
            {
                if (s[i] == '{' && i + 1 < s.Length && s[i + 1] == '{')
                {
                    depth++;
                    i++;
                }
                else if (s[i] == '|' && depth > 0)
                {
                    depth--;
                }
            }
            return depth;
        }

        internal static bool IsCJK(char c)
        {
            return (c >= '　' && c <= 'ヿ')   // 記号・ひらがな・カタカナ
                || (c >= '㐀' && c <= '鿿')   // 漢字
                || (c >= '豈' && c <= '﫿')
                || (c >= '＀' && c <= '￯');  // 全角英数・半角カナ
        }

        internal static bool HasCJK(string s)
        {
            if (s == null)
            {
                return false;
            }
            for (int i = 0; i < s.Length; i++)
            {
                if (IsCJK(s[i]))
                {
                    return true;
                }
            }
            return false;
        }

        // ---- 冠詞: 日本語には無い
        public override string DefiniteArticle(DefiniteArticleParams Params)
        {
            return "";
        }

        public override string IndefiniteArticle(IndefiniteArticleParams Params)
        {
            return "";
        }

        public override void AddArticle(AddArticleParams Params)
        {
        }

        // ---- 物の名前
        // 英語版は「冠詞（または持ち主の 's）＋名前」を組み立てる。日本語では冠詞を付けず、
        // 持ち主は「〇〇の」を前に付ける。プレイヤー自身（二人称）の代名詞は英語版のまま（PronounSets.ja.xml で訳す）。
        public override string GameObjectDisplayName(GameObject GO, out bool AdjunctNounActive, GameObjectDisplayNameParams Params)
        {
            string owner = null;
            if (Params.AsPossessed)
            {
                owner = PossessorPrefix(GO, Params);
                Params.AsPossessed = false;
                Params.AsPossessedBy = null;
            }
            Params.WithDefiniteArticle = false;
            Params.WithIndefiniteArticle = false;
            Params.DefaultDefiniteArticle = null;
            if (Params.IncludeAdjunctNoun == null)
            {
                Params.IncludeAdjunctNoun = false;
            }
            string name = base.GameObjectDisplayName(GO, out AdjunctNounActive, Params);
            if (!string.IsNullOrEmpty(owner) && !string.IsNullOrEmpty(name))
            {
                name = owner + name;
            }
            return name;
        }

        private static string PossessorPrefix(GameObject GO, GameObjectDisplayNameParams Params)
        {
            GameObject by = Params.AsPossessedBy;
            if (by == null)
            {
                GameObject holder = GO.Holder;
                if (holder != null && holder.IsCreature)
                {
                    by = holder;
                }
            }
            if (by == null)
            {
                return null;
            }
            if (Params.SecondPerson && by.IsPlayer())
            {
                return Possessive(by.GetPronounProvider(AsIfKnown: true).PossessiveAdjective);
            }
            string ownerName = by.GetDisplayName(int.MaxValue, null, Params.Context, Params.AsIfKnown, Single: false, NoConfusion: Params.NoConfusion, NoColor: Params.NoColor, Stripped: Params.Stripped, ColorOnly: false, Visible: Params.Visible, WithoutTitles: true, ForSort: Params.ForSort, Short: true);
            return Possessive(ownerName);
        }

        // 「〇〇の」を作る。代名詞の所有形（あなたの など）はそのまま使う
        internal static string Possessive(string word)
        {
            if (string.IsNullOrEmpty(word))
            {
                return word;
            }
            switch (word)
            {
                case "you":
                case "You":
                case "YOU":
                case "your":
                case "Your":
                case "YOUR":
                    return "あなたの";
            }
            if (word.EndsWith("の"))
            {
                return word;
            }
            return word + "の";
        }

        // ---- ゾーン名: 形容詞と名詞の間に空白を入れない（日本語のとき）
        public override void MutateZoneName(MutateZoneNameParams Params)
        {
            if (!string.IsNullOrEmpty(Params.Adjective) && HasCJK(Params.Adjective) && Params.Buffer.Length > 0 && !Params.Buffer.Equals(ZoneNameSurface))
            {
                Params.Buffer.Insert(0, Params.Adjective);
                return;
            }
            base.MutateZoneName(Params);
        }

        // ---- 列挙: 「A、B、C」「AとB」「A、B、またはC」
        public override string MakeCommaList(IReadOnlyList<string> List)
        {
            return Join(List, "、", List.Count);
        }

        public override string MakeAndList(IReadOnlyList<string> List, MakeAndListParams Params = default(MakeAndListParams))
        {
            if (List.Count == 2)
            {
                return List[0] + "と" + List[1];
            }
            return Join(List, "、", List.Count);
        }

        public override string MakeOrList(IReadOnlyList<string> List, MakeOrListParams Params = default(MakeOrListParams))
        {
            if (List.Count == 0)
            {
                return "";
            }
            if (List.Count == 1)
            {
                return List[0];
            }
            if (List.Count == 2)
            {
                return List[0] + "か" + List[1];
            }
            return Join(List, "、", List.Count - 1) + "、または" + List[List.Count - 1];
        }

        private static string Join(IReadOnlyList<string> List, string Separator, int Count)
        {
            if (Count <= 0)
            {
                return "";
            }
            using (TextBuilder sb = TextBuilder.Get())
            {
                sb.Append(List[0]);
                for (int i = 1; i < Count; i++)
                {
                    sb.Append(Separator).Append(List[i]);
                }
                return sb.ToString();
            }
        }

        // ---- 数詞: 算用数字で表す
        public override string Cardinal(long num)
        {
            return num.ToString();
        }

        public override string CardinalNo(long num)
        {
            return num.ToString();
        }

        public override string Ordinal(long num)
        {
            return num + "番目";
        }

        // ゲーム内ではほぼ日付（"the 16th of ..."）に使われるので「16日」とする
        public override string OrdinalWithDigits(long num)
        {
            return num + "日";
        }

        public override string Multiplicative(long num)
        {
            return num == 0 ? "一度も" : num + "回";
        }
    }
}
