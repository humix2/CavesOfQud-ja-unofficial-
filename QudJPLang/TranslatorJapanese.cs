using System.Linq;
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
    //   - 物の名前の組み立て: 日本語の語同士の間に空白を入れない（JapaneseDescriptionBuilder）
    // 複数形（-s）・所有格（'s）はこのクラスでは差し替えられない（ゲームが英語の規則で直接付ける）ので、
    // 文字列テーブルの訳から |pluralize などを外して避ける（docs/translation-style.md）。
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

        // ---- 文字の幅（文字数で折り返すときの数え方。半角 1 文字を 1 とする）
        // 英語版は漢字・かなを 1.5、全角の記号（（）など）を 1 と数える。実際の表示では全角は半角のおよそ 1.6 倍あり、
        // 文字数で折り返した行が画面の幅からはみ出して、行末の数文字だけが次の短い行に落ちる。少し広めの 1.7 で数える
        public override float GetGraphemeWidth(ReadOnlySpan<char> c)
        {
            if (!c.IsEmpty && IsCJK(c[0]))
            {
                return 1.7f;
            }
            return base.GetGraphemeWidth(c);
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

        // ---- 物の名前の組み立て: 日本語の語同士（「彫り刻まれた」＋「青銅の短剣」）の間に空白を入れない
        public override DescriptionBuilder CreateDescriptionBuilder(int Cutoff = int.MaxValue, bool BaseOnly = false)
        {
            // 英語版（TranslatorBase）と同じ値で作る
            return new JapaneseDescriptionBuilder
            {
                Cutoff = int.MaxValue,
                BaseOnly = BaseOnly
            };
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
            List = QuoteTitles(List);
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

        // 司書に渡した本の一覧など、'題名' の並びは『題名』にする
        internal static IReadOnlyList<string> QuoteTitles(IReadOnlyList<string> List)
        {
            return List.Count > 0 && List.All(IsQuoted)
                ? List.Select(s => "『" + s.Substring(1, s.Length - 2) + "』").ToList()
                : List;
        }

        private static bool IsQuoted(string s)
        {
            return s != null && s.Length > 2 && s[0] == '\'' && s[s.Length - 1] == '\'';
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

    // 物の名前（形容詞・名前・付け足し）をつなぐクラス。前の語の終わりと次の語の頭が
    // どちらも日本語の文字なら空白を入れない。色指定（{{x|...}}・&x・^x）は飛ばして見る
    public class JapaneseDescriptionBuilder : DescriptionBuilder
    {
        // 肩書き・敬称・異名は英語の型で保存されているので、ここで日本語にする（TitleJapanese.cs）
        public override void AddTitle(string Title, int OrderAdjust = 0)
        {
            base.AddTitle(JapaneseTitles.Translate(Title), OrderAdjust);
        }

        public override void AddHonorific(string Honorific, int OrderAdjust = 0)
        {
            base.AddHonorific(JapaneseTitles.Translate(Honorific), OrderAdjust);
        }

        public override void AddEpithet(string Epithet, int OrderAdjust = 0)
        {
            base.AddEpithet(JapaneseTitles.Translate(Epithet), OrderAdjust);
        }

        // コードに英語のまま書かれた形容詞・札（[rusted] など）を日本語にする（NamePartsPatch.cs）
        public override void AddAdjective(string Adjective, int OrderAdjust = 0)
        {
            base.AddAdjective(BodyPartNames.CloseSpaces(JapaneseNameParts.Adjective(Adjective)), OrderAdjust);
        }

        // 切断された部位の名前（「〇〇の right arm」）は、切断したときの形でセーブに残っている
        public override void AddBase(string Base, int OrderAdjust = 0, bool Secondary = false)
        {
            base.AddBase(HardCodedText.Name(BodyPartNames.SeveredName(Base)), OrderAdjust, Secondary);
        }

        public override void AddTag(string Tag, int OrderAdjust = 0)
        {
            base.AddTag(JapaneseNameParts.TagText(Tag), OrderAdjust);
        }

        public override void AddWithClause(string Clause, int OrderAdjust = 0)
        {
            base.AddWithClause(Clause == "gearbox" ? "ギアボックス" : Clause, OrderAdjust);
        }

        // 「door with piping」の with 以下。訳は「パイピング付きの」なので、名前（順番 10）のすぐ前に置く。
        // 短い名前を求められて with 以下が省かれるとき（Cutoff）は、英語と同じように省く
        protected override void ResolvedWithClauses(string WithClauseJoined)
        {
            int order = 600 + GetWithClausesJoinedOrder();
            if (!BaseOnly && order < Cutoff)
            {
                Add(WithClause(WithClauseJoined), 5);
            }
        }

        // 「恐ろしい面相付きの」は「恐ろしい面相の」にする
        internal static string WithClause(string text)
        {
            const string Visage = "面相付きの";
            return text.EndsWith(Visage, StringComparison.Ordinal) ? text.Substring(0, text.Length - Visage.Length) + "面相の" : text;
        }
        protected override bool ShouldAddSpaceBetween(ReadOnlySpan<char> Building, string Adding)
        {
            char last = LastVisible(Building);
            char first = FirstVisible(Adding);
            if (last != '\0' && first != '\0' && TranslatorJapanese.IsCJK(last) && TranslatorJapanese.IsCJK(first))
            {
                return false;
            }
            // 「Simir、村の細工師」: 読点・閉じかっこの前と、開きかっこ・読点の後には空白を入れない
            if (first == '、' || first == '。' || first == '」' || first == '）' || last == '、' || last == '「' || last == '（')
            {
                return false;
            }
            return base.ShouldAddSpaceBetween(Building, Adding);
        }

        private static char LastVisible(ReadOnlySpan<char> s)
        {
            int i = s.Length - 1;
            while (i >= 0)
            {
                char c = s[i];
                if (c == '}' || c == '|')
                {
                    // "}}" の閉じ、または "{{x|" の区切り（色の名前は前にあるので飛ばす）
                    if (c == '|')
                    {
                        int open = LastIndexOfOpen(s, i);
                        if (open < 0)
                        {
                            return c;
                        }
                        i = open - 1;
                        continue;
                    }
                    i--;
                    continue;
                }
                if (i >= 1 && (s[i - 1] == '&' || s[i - 1] == '^'))
                {
                    i -= 2;
                    continue;
                }
                return c;
            }
            return '\0';
        }

        // s[pipe] が "{{x|" の '|' なら "{{" の位置を返す
        private static int LastIndexOfOpen(ReadOnlySpan<char> s, int pipe)
        {
            for (int j = pipe - 1; j >= 1; j--)
            {
                if (s[j] == '{' && s[j - 1] == '{')
                {
                    return j - 1;
                }
                if (s[j] == '}' || s[j] == ' ')
                {
                    break;
                }
            }
            return -1;
        }

        private static char FirstVisible(string s)
        {
            if (string.IsNullOrEmpty(s))
            {
                return '\0';
            }
            int i = 0;
            while (i < s.Length)
            {
                if (s[i] == '{' && i + 1 < s.Length && s[i + 1] == '{')
                {
                    int pipe = s.IndexOf('|', i + 2);
                    if (pipe < 0)
                    {
                        return s[i];
                    }
                    i = pipe + 1;
                    continue;
                }
                if ((s[i] == '&' || s[i] == '^') && i + 1 < s.Length)
                {
                    i += 2;
                    continue;
                }
                if (s[i] == '}')
                {
                    i++;
                    continue;
                }
                return s[i];
            }
            return '\0';
        }
    }
}
