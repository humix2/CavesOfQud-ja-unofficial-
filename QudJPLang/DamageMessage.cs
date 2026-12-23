using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace QudJPLang
{
    // 「〇〇 takes 5 damage from 〇〇の electrical discharge!」のようなダメージの文。
    // ゲームは「受けた側 ＋ takes 数 damage ＋ 原因」を英語でつなぐ。原因は決まった語句なので、表で訳して組み立て直す。
    // 原因が表に無ければ null を返し、メッセージのパターン（ui-messages.tsv）に任せる。
    internal static class DamageMessage
    {
        private static readonly Dictionary<string, string> Sources = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "electrical discharge", "放電" }, { "attack", "攻撃" }, { "{{g|poison}}", "{{g|毒}}" }, { "impalement", "串刺し" },
            { "freezing weapon", "凍てつく武器" }, { "flaming weapon", "燃える武器" }, { "pummeling", "殴打" }, { "flames", "炎" },
            { "stunning force", "衝撃の力" }, { "thorns", "棘" }, { "spores", "胞子" }, { "passage", "通過" },
            { "pyrokinesis", "パイロキネシス" }, { "cryokinesis", "クライオキネシス" }, { "projectile", "飛び道具" },
            { "freezing effect", "凍結の力" }, { "freeze", "凍結" }, { "explosion", "爆発" }, { "damage reflection", "ダメージ反射" },
            { "adrenal stress", "アドレナリンの負荷" }, { "scalding steam", "熱い蒸気" }, { "digestive enzymes", "消化酵素" },
            { "tiny spines", "小さな棘" }, { "failed assault on the structure of spacetime", "時空の構造への攻撃の失敗" },
            { "mental assault", "精神攻撃の積もった傷" }, { "falling rocks", "落石" }, { "sitting", "座ったこと" }, { "device", "装置" },
            { "{{G|hulk}} {{w|honey}}", "{{G|ハルク}}{{w|ハニー}}" },
            { "{{G|drinking acid}}", "{{G|酸を飲んだこと}}" }, { "{{K|drinking asphalt}}", "{{K|アスファルトを飲んだこと}}" },
            { "{{lava|drinking lava}}", "{{lava|溶岩を飲んだこと}}" }, { "{{G|acid}}", "{{G|酸}}" },
        };

        private static readonly Regex Whole = new Regex(
            @"^(.+?) takes? (no damage|(\d+) (.+?)) from (.+?)([!.])( \{\{[^|{}]+\|\(x\d+\)\}\})?$", RegexOptions.CultureInvariant);

        // 原因だけが先に日本語になっている文（「〇〇との衝突で。」など）
        private static readonly Regex Clause = new Regex(
            @"^(.+?) takes? (no damage|(\d+) (.+?)) ((?:\{\{[^|{}]+\|\(x\d+\)\}\} )?)(\S*[\u3040-\u9FFF].*)。$", RegexOptions.CultureInvariant);

        private static readonly Regex Wall = new Regex(@"^being slammed into (?:a wall|\{\{W\|(\d+)\}\} walls) by (.*?) ?charge$", RegexOptions.CultureInvariant);

        // 「the fire 〇〇が起こした」。起こした者の部分は文字列表（=object.startedBy=）で先に日本語になっている
        private static readonly Regex Fire = new Regex(@"^the fire (?:(自然発生|自分で起こした)|(.+?)が起こした)$", RegexOptions.CultureInvariant);

        private const string Shock = "an {{electrical|electrical shock}} delivered by ";

        private const string Trauma = "the cumulative trauma of ";

        // 訳せなければ null。name は名前などの部分を訳す処理
        public static string Translate(string line, Func<string, string> name)
        {
            Match m = Whole.Match(line);
            if (m.Success)
            {
                string source = Source(m.Groups[5].Value, name);
                if (source == null)
                {
                    return null;
                }
                string end = (m.Groups[6].Value == "!" ? "！" : "。") + m.Groups[7].Value;
                return Subject(m.Groups[1].Value, name)
                    + (m.Groups[3].Success ? source + "で" + Amount(m) + "を受けた" : source + "によるダメージを受けなかった") + end;
            }
            m = Clause.Match(line);
            if (m.Success)
            {
                return Subject(m.Groups[1].Value, name) + m.Groups[6].Value + "、"
                    + (m.Groups[3].Success ? Amount(m) + "を受けた。" : "ダメージは受けなかった。") + m.Groups[5].Value.TrimEnd();
            }
            return null;
        }

        private static string Subject(string who, Func<string, string> name)
        {
            return who == "You" ? "" : name(who) + "は";
        }

        // 「5ダメージ」「5の{{fiery|熱ダメージ}}」
        private static string Amount(Match m)
        {
            switch (m.Groups[4].Value)
            {
                case "{{fiery|heat damage}}": return m.Groups[3].Value + "の{{fiery|熱ダメージ}}";
                case "{{icy|cold damage}}": return m.Groups[3].Value + "の{{icy|冷気ダメージ}}";
                default: return m.Groups[3].Value + "ダメージ";
            }
        }

        private static string Source(string s, Func<string, string> name)
        {
            Match wall = Wall.Match(s);
            if (wall.Success)
            {
                return Owner(wall.Groups[2].Value, name) + "突進で"
                    + (wall.Groups[1].Success ? "{{W|" + wall.Groups[1].Value + "}}枚の" : "") + "壁に叩きつけられた衝撃";
            }
            Match fire = Fire.Match(s);
            if (fire.Success)
            {
                return fire.Groups[1].Value == "自然発生" ? "自然発生の火" : fire.Groups[1].Success ? "あなたが起こした火" : name(fire.Groups[2].Value) + "が起こした火";
            }
            if (s.StartsWith(Shock, StringComparison.Ordinal))
            {
                return Owner(s.Substring(Shock.Length), name) + "{{electrical|電気ショック}}";
            }
            if (s.StartsWith(Trauma, StringComparison.Ordinal))
            {
                s = s.Substring(Trauma.Length);
            }
            string key = null;
            foreach (string k in Sources.Keys)
            {
                if (s.EndsWith(k, StringComparison.Ordinal) && (key == null || k.Length > key.Length)
                    && (s.Length == k.Length || s[s.Length - k.Length - 1] == ' ' || s[s.Length - k.Length - 1] == 'の'))
                {
                    key = k;
                }
            }
            if (key != null)
            {
                return Owner(s.Substring(0, s.Length - key.Length), name) + Sources[key];
            }
            switch (s)
            {
                case "you": return "あなた";
                case "itself": case "himself": case "herself": case "themselves": case "yourself": return "自分";
            }
            string ja = name(s);
            return JapaneseWrap.HasJapanese(ja) ? ja : null;
        }

        private static string Owner(string s, Func<string, string> name)
        {
            s = s.Trim();
            switch (s)
            {
                case "": case "the": case "The": return "";
                case "your": return "あなたの";
                case "its": case "his": case "her": case "their": case "hir": return "自分の";
            }
            return s.EndsWith("の", StringComparison.Ordinal) ? name(s.Substring(0, s.Length - 1)) + "の" : name(s) + "の";
        }
    }
}
