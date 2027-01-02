using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace QudJPLang
{
    // 史跡の名前（「六芒星Ekadのvillage」）に英語のまま入った語。
    // 語の表は tools/history/ja/01.txt で日本語にしたが、名前は世界を作ったときの形でセーブに残るので、表示するときに直す。
    internal static class SiteNames
    {
        private static readonly Dictionary<string, string> Kinds = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            { "hideout", "隠れ家" },
            { "den", "巣穴" },
            { "shelter", "避難所" },
            { "sanctuary", "聖域" },
            { "refuge", "隠れ処" },
            { "borough", "自治区" },
            { "district", "地区" },
            { "precinct", "管区" },
            { "town", "町" },
            { "village", "村" },
            { "hamlet", "集落" },
            { "abode", "住まい" },
            { "seat", "座" },
            { "region", "地方" },
            { "quarter", "街区" },
            { "nook", "小部屋" },
            { "niche", "くぼみ" },
            { "berth", "停泊地" },
            { "field", "野" },
            { "zone", "地帯" },
            { "point", "岬" },
            { "room", "間" },
            { "site", "地" },
            { "spot", "場所" },
            { "fringe", "外れ" },
            { "environs", "近郊" },
            { "central", "中心" },
            { "oppidan", "都市" },
            { "dwelling", "住居" },
        };

        private static readonly Dictionary<string, string> Colors = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "red", "赤の" },
            { "blue", "青の" },
            { "green", "緑の" },
            { "ivory", "象牙色の" },
            { "silver", "銀の" },
            { "ebony", "黒檀色の" },
            { "amber", "琥珀色の" },
            { "cyan", "青緑の" },
            { "yellow", "黄色の" },
            { "purple", "紫の" },
            { "black", "黒の" },
            { "white", "白の" },
            { "brown", "茶色の" },
        };

        // 「Ekadのvillage」「Ekadの3rd」。名前（英字）のすぐ後ろの「の」に限る
        private static readonly Regex Tail = new Regex(@"(?<=[A-Za-z]の)(?:([A-Za-z]+)|(-?\d+)(?:st|nd|rd|th))(?![A-Za-z' ]*[A-Za-z])", RegexOptions.CultureInvariant);

        // 「redEkad」「3rdEkad」
        private static readonly Regex Head = new Regex(@"(?<![A-Za-z0-9])(?:([a-z]+)|(-?\d+)(?:st|nd|rd|th))(?=[A-Z][a-z])", RegexOptions.CultureInvariant);

        // 「レシェフの祠、最後のスルタン」。英語は「shrine to 名前, 称号」の順でつなぐので（SultanShrine.cs）、称号を前に出す
        private static readonly Regex Shrine = new Regex(@"^([^、。\n]+)の祠、([^、。\n]+)$|(レシェフ)の祠、(最後のスルタン)", RegexOptions.CultureInvariant);

        // 地域の名前（「駐屯地 州 Tuvuh」）。英語の並び（the Garrison Province of Tuvuh）に日本語の語が入った形でセーブに残っている。
        // 語は tools/history/ja/06_history.txt の regions と同じもの
        private const string Uses = "庭園|樹木園|果樹園|湖|泉|池|博物館|図書館|学寮|学園|神学校|廃物|ごみ|滓|領事館|大使館|市場|討論広場|家|住居|劇場|競馬場|音楽堂|円形闘技場|体育場|穀倉|サイロ|配管|水道|水路|牢獄|兵舎|駐屯地|神殿|祠|幕屋|酒場|居酒屋|倶楽部";
        private const string Wealth = "貧民街|隔離街|下町|屋敷|ねぐら|住宅街|邸宅|館|宮殿|荘園|城";
        private const string Governments = "専制国|共和国|都市国家|王国|貴族国|寡頭国|民主国|神権国|管区|地区|街区|州";
        private const string Root = @"[A-Z][A-Za-z\u00C0-\u024F'’\-]+(?: [A-Z][A-Za-z\u00C0-\u024F'’\-]+)*";
        private const string NotJa = @"(?![\u3005\u30A1-\u30FC\u4E00-\u9FFF])";

        private static readonly Regex UseFirst = new Regex(@"(?:(?<![A-Za-z])[Tt]he )?(?<![\u30A1-\u30FC\u4E00-\u9FFF]) ?(" + Uses + ") (" + Governments + ") +(?:of +)?(" + Root + ")", RegexOptions.CultureInvariant);
        private static readonly Regex UseLast = new Regex(@"(?:(?<![A-Za-z])[Tt]he )?(?<![A-Za-z\u00C0-\u024F'’\-])(" + Root + ") (?:(" + Uses + ")|(" + Wealth + "))" + NotJa + "(?! (?:" + Governments + "))", RegexOptions.CultureInvariant);
        private static readonly Regex WorkLast = new Regex(@"(?<![A-Za-z\u00C0-\u024F'’\-])(" + Root + @"), ([^\s,、。「」{}|]{1,8})(郷|中洲)" + NotJa, RegexOptions.CultureInvariant);

        private static string FixRegion(string text)
        {
            text = UseFirst.Replace(text, "$3の$1$2");
            text = UseLast.Replace(text, m => m.Groups[1].Value + (m.Groups[3].Success ? "の" + m.Groups[3].Value : m.Groups[2].Value));
            return text.IndexOf(", ", StringComparison.Ordinal) >= 0 ? WorkLast.Replace(text, "$2の$3、$1") : text;
        }

        internal static string Fix(string text)
        {
            if (string.IsNullOrEmpty(text))
            {
                return text;
            }
            if (text.IndexOf(' ') >= 0 && JapaneseWrap.HasJapanese(text))
            {
                text = FixRegion(text);
            }
            if (text.IndexOf('の') >= 0)
            {
                text = Tail.Replace(text, m => Word(m, Kinds));
                if (text.IndexOf("の祠、", StringComparison.Ordinal) >= 0)
                {
                    text = Shrine.Replace(text, m => m.Groups[3].Success ? "最後のスルタン、レシェフの祠" : m.Groups[2].Value + "、" + m.Groups[1].Value + "の祠");
                }
            }
            return Head.Replace(text, m => Word(m, Colors));
        }

        private static string Word(Match m, Dictionary<string, string> words)
        {
            if (m.Groups[2].Success)
            {
                return "第" + m.Groups[2].Value + "番";
            }
            string ja;
            return words.TryGetValue(m.Groups[1].Value, out ja) ? ja : m.Value;
        }
    }
}
