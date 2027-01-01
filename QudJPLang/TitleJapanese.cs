using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace QudJPLang
{
    // 生き物の肩書き（Naming.xml の Title・ExtraTitle・Honorific・Epithet）を日本語にする。
    // 肩書きは生き物が作られたときに英語の型（"legendary =creatureType="、"the village tinker" など）から
    // 組み立てられ、そのままセーブに残る（Titles パーツ）。=creatureType= には作られた時点の
    // 生き物の名前（日本語）が入るので、Naming.xml ではなく表示のときに型で訳す。
    // JapaneseDescriptionBuilder の AddTitle などから呼ぶので、既存のセーブの村人にも効く。
    internal static class JapaneseTitles
    {
        private static readonly Dictionary<string, string> Exact = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            // 村の役職（Title）
            { "village mayor", "村長" },
            { "the village mayor", "村長" },
            { "village elder", "村の長老" },
            { "the village elder", "村の長老" },
            { "village merchant", "村の商人" },
            { "the village merchant", "村の商人" },
            { "village tinker", "村の細工師" },
            { "the village tinker", "村の細工師" },
            { "village apothecary", "村の薬師" },
            { "the village apothecary", "村の薬師" },
            { "dromad merchant", "ドロマド商人" },
            // 聖堂騎士・渦動ワイトなど決まった肩書き（Title）
            { "Warmonger amongst the True", "真なる者たちの戦争屋" },
            { "Knight Commander of the Holy Temple", "聖なる神殿の騎士団長" },
            { "Wraith-Knight Templar of the Binary Honorum", "二進栄誉団の亡霊聖堂騎士" },
            { "Bridesmaid of Qas", "カスの花嫁付添人" },
            { "Bridesmaid of Qon", "コンの花嫁付添人" },
            { "librarian of the Stilt", "スティルトの司書" },
            { "servant of Ptoh", "プトーの僕" },
            { "chosen by Shekhinah", "シェキーナに選ばれし者" },
            { "Chrome-Tauted", "クロム張り" },
            { "Favorite of the Argent Fathers", "銀の父祖の寵児" },
            { "Baetyl Boy", "ベテルの子" },
            // 改宗者・追放された者など、ゲームのコードに英語で書かれた役割（ConvertSpawner.cs、HindrenQuestOutcome.cs、JollyWalkerSystem.cs）
            { "Mechanimist convert", "メカニマス教団への改宗者" },
            { "worshipper of Oboroqoru", "オボロコルの信徒" },
            { "denizen of the Yd Freehold", "イド自由領の住人" },
            { "Hindren Pariah", "ヒンドレンのはぐれ者" },
            { "jollyfriend", "陽気な友" },
            // 敬称（Honorific。名前の前に付く）
            { "Mayor", "村長" },
            { "Elder", "長老" },
            { "King", "王" },
            { "Queen", "女王" },
            { "Councilor", "評議員" },
            { "Senator", "元老" },
            { "Parliamentarian", "議員" },
            { "Viceroy", "副王" },
            { "governor", "総督" },
            { "Warden", "監視官" },
            { "Wardens", "監視官" },
            { "Grand Newfather", "大いなる新しい父" },
            { "High Mecha", "大メカ" },
            { "Pipe Milker", "管しぼり" },
            { "Gyre-Twin", "渦の双子" },
            { "Deep", "深き者" },
            { "Gasbright", "ガス光り" },
            // 異名（Epithet。名前の後ろに付く）
            { "of Agolgot", "アゴルゴットの者" },
            { "of Bethsaida", "ベトサイダの者" },
            { "of Shug'ruith", "シュグルイスの者" },
            { "-Rermadon", "＝レルマドン" },
            { "Stargazer", "星見" },
            { "Heartbiter", "心臓噛み" },
            { "Twicetalker", "二枚舌" },
            { "Souldrinker", "魂飲み" },
            { "Whitefinger", "白指" },
            { "Clovenhorn", "割れ角" },
        };

        // 「the 〇〇」の異名（Epithet）と、型の中の形容詞・名詞
        private static readonly Dictionary<string, string> Words = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            // 類人猿の異名
            { "Colorful", "色あざやかな者" }, { "Elegant", "優雅な者" }, { "Fashionable", "洒落者" }, { "Prismatic", "虹色の者" },
            { "Stylish", "伊達者" }, { "Suave", "物腰柔らかな者" }, { "Well-Dressed", "着こなし上手" }, { "Well-Garbed", "装い上手" },
            // 亀の異名
            { "Cantankerous", "へそ曲がり" }, { "Choleric", "癇癪持ち" }, { "Grouchy", "不機嫌屋" }, { "Morose", "陰気者" },
            { "Querulous", "ぼやき屋" }, { "Surly", "無愛想者" },
            // 鳥の異名
            { "Bard", "吟遊詩人" }, { "Minstrel", "楽人" }, { "Songster", "歌い手" }, { "Songstress", "歌姫" }, { "Troubadour", "吟遊歌人" },
            // 為政者の異名
            { "Erudite", "博識なる者" }, { "Judicious", "思慮深き者" }, { "Sage", "賢者" }, { "Sensible", "分別ある者" },
            { "Shrewd", "抜け目なき者" }, { "Sophic", "知者" }, { "Wary", "用心深き者" }, { "Wise", "賢き者" },
        };

        private static readonly Dictionary<string, string> Adjectives = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            // スナップジョー
            { "calloused", "たこだらけの" }, { "fearsome", "恐るべき" }, { "fleet-footed", "俊足の" }, { "hulking", "巨躯の" },
            { "learned", "物知りの" }, { "nimble", "身軽な" }, { "stalwart", "剛毅な" },
            // トロール
            { "twisted", "ねじくれた" }, { "everlasting", "不死身の" }, { "bestial", "獣じみた" }, { "frenetic", "狂乱の" },
            { "rubberhide", "ゴム皮の" }, { "bloodthirsty", "血に飢えた" }, { "two-headed", "双頭の" },
            // カニ
            { "echoing", "こだまする" }, { "many-legged", "多脚の" }, { "massive", "巨大な" }, { "one-clawed", "片ばさみの" },
            { "shell-cracked", "殻の割れた" },
            // ヒヒ
            { "7-ringed", "七つ輪の" },
            // バラサラム派
            { "acclaimed", "誉れ高き" }, { "distinguished", "高名な" }, { "esteemed", "敬われる" },
            // 鳥
            { "brooding", "物思いに沈む" }, { "cheerful", "陽気な" }, { "dour", "気難しい" }, { "merry", "愉快な" },
        };

        private static readonly Dictionary<string, string> Nouns = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            // スナップジョー
            { "Bear-baiter", "熊いじめ" }, { "Firesnarler", "火吠え" }, { "Gutspiller", "はらわた裂き" }, { "King", "王" },
            { "Skullsplitter", "頭蓋割り" }, { "Tot-eater", "子喰らい" },
            // トロール
            { "Skull-collector", "頭蓋集め" }, { "Heart-eater", "心臓喰らい" }, { "Hunt-master", "狩りの長" },
            { "Man-eater", "人喰らい" }, { "Caveking", "洞窟王" },
            // カニ
            { "Ancient", "古老" }, { "Deepcrawler", "深みを這う者" }, { "Goliath", "巨人" }, { "Lord", "君主" },
            { "Patriarch", "族長" }, { "Skuttler", "ちょこまか歩き" },
            // ヒヒ
            { "Philanderer", "色男" }, { "Riddler", "謎かけ屋" }, { "Hermit", "隠者" }, { "Sophisticate", "洗練された者" },
            { "Demagogue", "扇動者" }, { "Queen", "女王" },
            // バラサラム派
            { "arconaut", "アーコノート" }, { "lecturer", "講師" }, { "tinker", "細工師" }, { "tutor", "教師" },
        };

        private static readonly Regex Weaver = new Regex(@"^legendary (.+) and virtuoso weaver$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        private static readonly Regex Legendary = new Regex(@"^legendary (.+)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        private static readonly Regex HoneyLoving = new Regex(@"^renowned honey loving (.+)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        private static readonly Regex Renowned = new Regex(@"^renowned (.+)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        private static readonly Regex Snapjaw = new Regex(@"^the (\S+) Snapjaw (\S+)$", RegexOptions.CultureInvariant);
        private static readonly Regex Troll = new Regex(@"^the (\S+) Troll (\S+)$", RegexOptions.CultureInvariant);
        private static readonly Regex Baboon = new Regex(@"^the (\S+) Baboon (\S+)$", RegexOptions.CultureInvariant);
        private static readonly Regex Goatfolk = new Regex(@"^the Goatfolk Shaman of Clan (\S+)$", RegexOptions.CultureInvariant);
        private static readonly Regex Barathrumite = new Regex(@"^(\S+) Barathrumite (\S+)$", RegexOptions.CultureInvariant);
        private static readonly Regex Pariah = new Regex(@"^(.+) (Pariah|Iconoclast|Heretic)$", RegexOptions.CultureInvariant);
        // 「pariah to his people」（Pariah.cs）
        private static readonly Regex PariahTo = new Regex(@"^pariah to .+ people$", RegexOptions.CultureInvariant);
        private static readonly Regex Godhed = new Regex(@"^(.+)[ -]Godhed$", RegexOptions.CultureInvariant);
        private static readonly Regex GodhedOf = new Regex(@"^Godhed of (?:the )?(.+)$", RegexOptions.CultureInvariant);
        private static readonly Regex FriendTo = new Regex(@"^friend to (.+)$", RegexOptions.CultureInvariant);
        // 「the 形容詞 生き物 位」（カニ）。生き物の名前は日本語になっている
        private static readonly Regex Crab = new Regex(@"^the (\S+) (.+) (\S+)$", RegexOptions.CultureInvariant);
        private static readonly Regex TheWord = new Regex(@"^the (\S+)$", RegexOptions.CultureInvariant);
        private static readonly Regex AdjNoun = new Regex(@"^(\S+) (.+)$", RegexOptions.CultureInvariant);

        private static readonly Dictionary<string, string> Cache = new Dictionary<string, string>();

        public static string Translate(string title)
        {
            if (string.IsNullOrEmpty(title) || !Japanese.Active)
            {
                return title;
            }
            lock (Cache)
            {
                if (Cache.TryGetValue(title, out string cached))
                {
                    return cached;
                }
            }
            string result = title;
            try
            {
                result = TranslateCore(title) ?? title;
            }
            catch (Exception)
            {
                result = title;
            }
            lock (Cache)
            {
                if (Cache.Count > 4096)
                {
                    Cache.Clear();
                }
                Cache[title] = result;
            }
            return result;
        }

        private static readonly Regex PtohRank = new Regex("Osprey|Harrier|Owl|Condor|Strix|Eagle|Rukh", RegexOptions.CultureInvariant);

        private static readonly Dictionary<string, string> PtohBirds = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "Osprey", "ミサゴ" }, { "Harrier", "チュウヒ" }, { "Owl", "フクロウ" }, { "Condor", "コンドル" },
            { "Strix", "ストリクス" }, { "Eagle", "ワシ" }, { "Rukh", "ルフ" },
        };

        private static string TranslateCore(string t)
        {
            if (Exact.TryGetValue(t, out string ja))
            {
                return ja;
            }
            Match m;
            // プトーの僕（「プトーの真紅のOsprey」）: 鳥の階級だけが英語で入ってくる
            if (t.StartsWith("プトーの", StringComparison.Ordinal) && (m = PtohRank.Match(t)).Success)
            {
                return t.Substring(0, m.Index) + PtohBirds[m.Value] + t.Substring(m.Index + m.Length);
            }
            if ((m = Weaver.Match(t)).Success)
            {
                return "伝説の" + m.Groups[1].Value + "にして名うての織り手";
            }
            if ((m = Legendary.Match(t)).Success)
            {
                return "伝説の" + m.Groups[1].Value;
            }
            if ((m = HoneyLoving.Match(t)).Success)
            {
                return "はちみつ好きで名高い" + m.Groups[1].Value;
            }
            if ((m = Renowned.Match(t)).Success)
            {
                return "名高い" + m.Groups[1].Value;
            }
            if ((m = Snapjaw.Match(t)).Success && TryWords(m.Groups[1].Value, m.Groups[2].Value, out string a, out string n))
            {
                return a + "スナップジョーの" + n;
            }
            if ((m = Troll.Match(t)).Success && TryWords(m.Groups[1].Value, m.Groups[2].Value, out a, out n))
            {
                return a + "トロールの" + n;
            }
            if ((m = Baboon.Match(t)).Success && TryWords(m.Groups[1].Value, m.Groups[2].Value, out a, out n))
            {
                return a + "ヒヒの" + n;
            }
            if ((m = Goatfolk.Match(t)).Success)
            {
                return m.Groups[1].Value + "氏族のヤギ人の祈祷師";
            }
            if ((m = Barathrumite.Match(t)).Success && TryWords(m.Groups[1].Value, m.Groups[2].Value, out a, out n))
            {
                return a + "バラサラム派の" + n;
            }
            if (PariahTo.IsMatch(t))
            {
                return "同胞を追われた者";
            }
            if ((m = Pariah.Match(t)).Success)
            {
                string who = m.Groups[1].Value;
                switch (m.Groups[2].Value)
                {
                    case "Pariah": return "追放された" + who;
                    case "Iconoclast": return "偶像破壊者の" + who;
                    default: return "異端の" + who;
                }
            }
            // ゴッドヘッド: 「見捨てられた Godhed」「見捨てられた-Godhed」「Godhed of the 〇〇」
            if ((m = Godhed.Match(t)).Success)
            {
                return m.Groups[1].Value + "ゴッドヘッド";
            }
            if ((m = GodhedOf.Match(t)).Success)
            {
                return m.Groups[1].Value + "のゴッドヘッド";
            }
            if ((m = FriendTo.Match(t)).Success)
            {
                return m.Groups[1].Value + "の友";
            }
            if ((m = TheWord.Match(t)).Success && Words.TryGetValue(m.Groups[1].Value, out ja))
            {
                return ja;
            }
            if ((m = Crab.Match(t)).Success && TryWords(m.Groups[1].Value, m.Groups[3].Value, out a, out n))
            {
                return a + m.Groups[2].Value + "の" + n;
            }
            // 「気分 生き物」（鳥）
            if ((m = AdjNoun.Match(t)).Success && Adjectives.TryGetValue(m.Groups[1].Value, out a))
            {
                return a + m.Groups[2].Value;
            }
            return null;
        }

        private static bool TryWords(string adjective, string noun, out string a, out string n)
        {
            n = null;
            return Adjectives.TryGetValue(adjective, out a) && Nouns.TryGetValue(noun, out n);
        }
    }
}
