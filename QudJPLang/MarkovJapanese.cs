using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using HarmonyLib;
using XRL;
using XRL.Rules;
using XRL.World;
using XRL.World.Parts;
using Debug = UnityEngine.Debug;

namespace QudJPLang
{
    // ランダムに作られる本（MarkovBook）の題名・本文・抜粋、落書き・刺青・墓碑の文は、LibraryCorpus.json の英文を
    // マルコフ連鎖でつないで作られるので、文字列としては訳せない。日本語のときは、自作訳から作ったコーパス
    // （Data/LibraryCorpus.ja.json。tools/markov/build_corpus.py が作る。分かち書き済み、文末の語に「.」）に差し替え、
    // できた文から分かち書きの空白と文末の「.」を取り除く。
    // イズナー家の破滅の在りかの手がかり（英文コーパスに混ぜられる秘密の文）も、日本語の文にして混ぜる。
    internal static class MarkovJapanese
    {
        public const string CorpusName = "LibraryCorpus.json";

        private const string JaFile = "LibraryCorpus.ja.json";

        // 日本語コーパスから作った連鎖（ゲームごとに作り直される）
        public static MarkovChainData Ja;

        private static string[] jaKeys;

        [Serializable]
        private class CorpusFile
        {
            public int order;
            public List<string> sentences;
        }

        public static bool IsJa(MarkovChainData data)
        {
            return data != null && ReferenceEquals(data, Ja);
        }

        // 日本語の連鎖を作る。ファイルが無ければ null
        public static MarkovChainData Build()
        {
            string dir = UITranslation.ModDirectory();
            string path = dir == null ? null : Path.Combine(dir, "Data", JaFile);
            if (path == null || !File.Exists(path))
            {
                return null;
            }
            CorpusFile file = UnityEngine.JsonUtility.FromJson<CorpusFile>(File.ReadAllText(path, Encoding.UTF8));
            if (file?.sentences == null || file.sentences.Count == 0)
            {
                return null;
            }
            StringBuilder sb = new StringBuilder();
            foreach (string s in file.sentences)
            {
                if (string.IsNullOrEmpty(s))
                {
                    continue;
                }
                if (sb.Length > 0)
                {
                    sb.Append(' ');
                }
                sb.Append(s.Trim());
            }
            MarkovChainData data = MarkovChain.BuildChain(sb.ToString(), file.order > 0 ? file.order : 2);
            Ja = data;
            jaKeys = null;
            return data;
        }

        public static string[] Keys()
        {
            if (jaKeys == null && Ja != null)
            {
                jaKeys = new string[Ja.Chain.Count];
                Ja.Chain.Keys.CopyTo(jaKeys, 0);
            }
            return jaKeys;
        }

        // 分かち書きの空白と文末の印「.」を取り除く。英数字の語どうしの間の空白だけ残す。2 回かけても同じ結果になる
        public static string Detokenize(string s)
        {
            if (string.IsNullOrEmpty(s))
            {
                return s;
            }
            string[] parts = s.Split(' ');
            StringBuilder sb = new StringBuilder(s.Length);
            foreach (string p in parts)
            {
                if (p.Length == 0)
                {
                    continue;
                }
                string t = p == "." ? "。" : p;
                if (t.Length > 1 && t[t.Length - 1] == '.' && !IsAsciiWord(t[t.Length - 2]))
                {
                    t = t.Substring(0, t.Length - 1);
                }
                if (sb.Length > 0 && IsAsciiWord(sb[sb.Length - 1]) && IsAsciiWord(t[0]))
                {
                    sb.Append(' ');
                }
                sb.Append(t);
            }
            return sb.ToString();
        }

        private static bool IsAsciiWord(char c)
        {
            return c < 0x80 && char.IsLetterOrDigit(c);
        }

        public static bool HasJapanese(string s)
        {
            foreach (char c in s)
            {
                if (c >= 0x3040 && c <= 0x9FFF)
                {
                    return true;
                }
            }
            return false;
        }

        // 題名の終わりに来ると不自然な記号と助詞（長いものから順に見る）
        private const string BadEndMarks = "、。．，・―…！？：";

        private static readonly string[] BadEndParticles =
        {
            "からは", "からも", "には", "では", "とは", "へは", "にも", "でも", "とも", "から", "まで", "より", "など", "ので", "のに",
            "が", "を", "に", "は", "と", "で", "へ", "も", "や", "か", "の", "て", "し",
        };

        private static string TrimTitleEnd(string title)
        {
            bool changed = true;
            while (changed && title.Length > 0)
            {
                changed = false;
                if (BadEndMarks.IndexOf(title[title.Length - 1]) >= 0)
                {
                    title = title.Substring(0, title.Length - 1);
                    changed = true;
                    continue;
                }
                foreach (string p in BadEndParticles)
                {
                    if (title.Length > p.Length && title.EndsWith(p, StringComparison.Ordinal))
                    {
                        title = title.Substring(0, title.Length - p.Length);
                        changed = true;
                        break;
                    }
                }
            }
            return title;
        }

        // 日本語の題名。英語用の処理（冠詞を外す・大文字化）は使わない。
        // 文節に近い語を 1〜3 個つなぎ、終わりの助詞などを落とす
        public static string Title(MarkovChainData data)
        {
            string[] keys = Keys();
            for (int attempt = 0; attempt < 200; attempt++)
            {
                string seed = keys[Stat.Random(0, keys.Length - 1)];
                if (seed.Contains("."))
                {
                    continue;
                }
                List<string> words = new List<string>(seed.Split(' '));
                int length = Stat.Random(0, 1);
                for (int i = 0; i < length; i++)
                {
                    List<string> next;
                    if (!data.Chain.TryGetValue(words[words.Count - 2] + " " + words[words.Count - 1], out next) || next.Count == 0)
                    {
                        break;
                    }
                    string w = next[Stat.Random(0, next.Count - 1)];
                    if (w.Contains("."))
                    {
                        break;
                    }
                    words.Add(w);
                }
                string title = TrimTitleEnd(Detokenize(string.Join(" ", words)));
                if (title.Length >= 3 && title.Length <= 16 && title.IndexOf('、') < 0 && title[title.Length - 1] != 'っ')
                {
                    return title;
                }
            }
            return "無題";
        }

        private static readonly Dictionary<string, string> Landmarks = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "Bethesda Susa", "ベテスダ・スーサ" },
            { "Golgotha", "ゴルゴタ" },
            { "Grit Gate", "グリット・ゲート" },
            { "Joppa", "ジョッパ" },
            { "Kyakukya", "キャクキャ" },
            { "Omonporch", "オモンポーチ" },
            { "Red Rock", "レッドロック" },
            { "the Six Day Stilt", "シックスデイ・スティルト" },
            { "the Yd Freehold", "イド自由領" },
        };

        private static readonly Dictionary<string, string> Directions = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "east", "東" }, { "west", "西" }, { "north", "北" }, { "south", "南" },
        };

        // LoreGenerator.RuinOfHouseIsnerLore の英文（「of the {Ruin of House Isner, said to be stored somewhere 5 parasangs east of Joppa.}」など）を
        // 分かち書きした日本語の文にする。読めなければ null
        public static string IsnerSecret(string secret)
        {
            Match m = Regex.Match(secret, @"\{(.+?), (said to be stored|rumored to be stored|located somewhere near|located|where I stored it|which I hid) (.*)\}");
            if (!m.Success)
            {
                return null;
            }
            string what = m.Groups[1].Value;
            string kind = m.Groups[2].Value;
            string rest = m.Groups[3].Value;
            string subject;
            if (what.StartsWith("masterwork pistol", StringComparison.Ordinal))
            {
                subject = "名品の拳銃、イズナー家の破滅";
            }
            else if (what.StartsWith("chest containing", StringComparison.Ordinal))
            {
                subject = "イズナー家の破滅を収めた箱";
            }
            else if (what.StartsWith("chest holding", StringComparison.Ordinal))
            {
                subject = "イズナー家の破滅を入れた箱";
            }
            else if (what.StartsWith("famous revolver", StringComparison.Ordinal))
            {
                subject = "名高いリボルバー、イズナー家の破滅";
            }
            else if (what.StartsWith("hiding place", StringComparison.Ordinal))
            {
                subject = "イズナー家の破滅の隠し場所";
            }
            else if (what.StartsWith("lost masterwork", StringComparison.Ordinal))
            {
                subject = "失われた名品の拳銃";
            }
            else
            {
                subject = "イズナー家の破滅";
            }
            string place = null;
            foreach (KeyValuePair<string, string> kv in Landmarks)
            {
                if (rest.Contains(kv.Key))
                {
                    place = kv.Value;
                    break;
                }
            }
            if (place == null)
            {
                return null;
            }
            Match d = Regex.Match(rest, @"\b(east|west|north|south)\b");
            if (!d.Success)
            {
                return null;
            }
            string dir = Directions[d.Groups[1].Value];
            Match n = Regex.Match(rest, @"(\d+) parasangs");
            string dist = n.Success ? n.Groups[1].Value + "パラサングの あたりに" : "1パラサングも ない あたりに";
            switch (kind)
            {
                case "where I stored it":
                    return "わたしは " + subject + "を、 " + place + "から " + dir + "へ " + dist + " しまっておいた。.";
                case "which I hid":
                    return "わたしは " + subject + "を、 " + place + "から " + dir + "へ " + dist + " 隠した。.";
                case "rumored to be stored":
                    return subject + "は、 " + place + "から " + dir + "へ " + dist + " しまわれていると うわさされる。.";
                case "said to be stored":
                    return subject + "は、 " + place + "から " + dir + "へ " + dist + " しまわれていると いう。.";
                default:
                    return subject + "は、 " + place + "から " + dir + "へ " + dist + " あると 伝えられる。.";
            }
        }
    }

    // 本のコーパスを読み込むところで、日本語のときは日本語のコーパスを代わりに読み込む
    [HarmonyPatch(typeof(MarkovBook), nameof(MarkovBook.EnsureCorpusLoaded))]
    public static class MarkovCorpusLoadPatch
    {
        public static bool Prefix(string Corpus)
        {
            if (Corpus != MarkovJapanese.CorpusName || !Japanese.Active)
            {
                return true;
            }
            try
            {
                if (MarkovBook.CorpusData.ContainsKey(Corpus))
                {
                    return false;
                }
                MarkovChainData data = MarkovJapanese.Build();
                if (data == null)
                {
                    return true;
                }
                MarkovBook.CorpusData[Corpus] = data;
                MarkovBook.PostprocessLoadedCorpus(data);
                return false;
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 日本語コーパスの読み込みエラー: " + ex);
                return true;
            }
        }
    }

    // イズナー家の破滅の手がかりを、日本語の文として連鎖に混ぜる（文の書き出しにも加える）
    [HarmonyPatch(typeof(MarkovChain), nameof(MarkovChain.AppendSecret))]
    public static class MarkovSecretPatch
    {
        public static bool Prefix(MarkovChainData Data, string Secret, ref MarkovChainData __result)
        {
            if (!MarkovJapanese.IsJa(Data))
            {
                return true;
            }
            try
            {
                string ja = MarkovJapanese.IsnerSecret(Secret ?? "");
                if (ja != null)
                {
                    // 先頭の「.」は、続く語を文の書き出しとして登録させるため
                    MarkovChain.AppendCorpus(Data, ". " + ja, true);
                }
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] イズナー家の手がかりの翻訳エラー: " + ex);
            }
            __result = Data;
            return false;
        }
    }

    [HarmonyPatch(typeof(MarkovChain), nameof(MarkovChain.GenerateSentence))]
    public static class MarkovSentencePatch
    {
        public static void Postfix(MarkovChainData Data, ref string __result)
        {
            if (MarkovJapanese.IsJa(Data))
            {
                __result = MarkovJapanese.Detokenize(__result);
            }
        }
    }

    [HarmonyPatch(typeof(MarkovChain), nameof(MarkovChain.GenerateFragment))]
    public static class MarkovFragmentPatch
    {
        public static void Postfix(MarkovChainData Data, ref string __result)
        {
            if (MarkovJapanese.IsJa(Data))
            {
                __result = MarkovJapanese.Detokenize(__result);
            }
        }
    }

    [HarmonyPatch(typeof(MarkovChain), nameof(MarkovChain.GenerateTitle))]
    public static class MarkovTitlePatch
    {
        public static bool Prefix(MarkovChainData Data, ref string __result)
        {
            if (!MarkovJapanese.IsJa(Data))
            {
                return true;
            }
            __result = MarkovJapanese.Title(Data);
            return false;
        }
    }

    // 短い文（墓碑・碑文）。元は語数で長さを測るが、空白を取った日本語では測れないので文字数で測る
    [HarmonyPatch(typeof(MarkovChain), nameof(MarkovChain.GenerateShortSentence))]
    public static class MarkovShortSentencePatch
    {
        public static bool Prefix(MarkovChainData Data, string seed, int maxWords, ref string __result)
        {
            if (!MarkovJapanese.IsJa(Data))
            {
                return true;
            }
            int max = Math.Max(maxWords, 1) * 3;
            string text = null;
            for (int n = 0; n < 50; n++)
            {
                text = MarkovChain.GenerateSentence(Data, seed);
                if (text.Length <= max)
                {
                    break;
                }
            }
            __result = text;
            return false;
        }
    }

    // 英単語で始まる鍵を探すところ。日本語のコーパスには無いので、元のままだと永遠に探し続ける
    [HarmonyPatch(typeof(MarkovChain), nameof(MarkovChain.GenerateSeedFromWord))]
    public static class MarkovSeedFromWordPatch
    {
        public static bool Prefix(MarkovChainData Data, ref string __result)
        {
            if (!MarkovJapanese.IsJa(Data))
            {
                return true;
            }
            string[] keys = MarkovJapanese.Keys();
            for (int n = 0; n < 100; n++)
            {
                string k = keys[Stat.Random(0, keys.Length - 1)];
                if (!k.Contains("."))
                {
                    __result = k;
                    return false;
                }
            }
            __result = keys[0];
            return false;
        }
    }

    // 題名の飾り「: Unabridged」は、訳した飾りの後にもう一度英語で足される（ゲームの処理）ので取り除く
    [HarmonyPatch(typeof(MarkovBook), nameof(MarkovBook.SetContents))]
    public static class MarkovBookSetContentsPatch
    {
        public static void Postfix(MarkovBook __instance)
        {
            try
            {
                if (__instance.BookCorpus != MarkovJapanese.CorpusName || MarkovJapanese.Ja == null || string.IsNullOrEmpty(__instance.Title))
                {
                    return;
                }
                const string Suffix = ": Unabridged";
                if (__instance.Title.EndsWith(Suffix, StringComparison.Ordinal))
                {
                    __instance.Title = __instance.Title.Substring(0, __instance.Title.Length - Suffix.Length);
                    if (__instance.ParentObject?.Render != null)
                    {
                        __instance.ParentObject.Render.DisplayName = __instance.Title;
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 本の題名の処理エラー: " + ex);
            }
        }
    }

    // 日本語にする前に作られた本は題名が英語のまま保存されているので、読むときに同じ種から日本語で作り直す
    [HarmonyPatch]
    public static class MarkovBookReadPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(MarkovBook), "HandleEvent", new[] { typeof(InventoryActionEvent) });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        public static void Prefix(MarkovBook __instance, InventoryActionEvent E)
        {
            try
            {
                if (E?.Command != "Read" || !Japanese.Active || __instance.BookCorpus != MarkovJapanese.CorpusName
                    || MarkovJapanese.HasJapanese(__instance.Title ?? ""))
                {
                    return;
                }
                MarkovBook.EnsureCorpusLoaded(__instance.BookCorpus);
                if (MarkovJapanese.Ja == null)
                {
                    return;
                }
                __instance.SetContents(__instance.BookSeed, __instance.BookCorpus);
                __instance.Pages = null;
                __instance.Sentence = null;
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 本の題名の作り直しエラー: " + ex);
            }
        }
    }
}
