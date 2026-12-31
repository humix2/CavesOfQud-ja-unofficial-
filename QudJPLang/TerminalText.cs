using System.Text.RegularExpressions;
using HarmonyLib;
using Qud.UI;
using XRL.UI;
using XRL.UI.Framework;

namespace QudJPLang
{
    // 端末の画面（サイバネティクス、グリット・ゲートのメインフレーム）。
    // ゲームは文を67字で折り返してから1文字ずつ打ち出すので、表示の時点では元の文と一致しない。渡される前に訳す。
    internal static class TerminalText
    {
        private static readonly Regex Points = new Regex(@"\[(\d+) license points?\]", RegexOptions.CultureInvariant);

        private static readonly Regex Replace = new Regex(@"^(.+?) \[will replace (.+?)\](?=$|\{\{)", RegexOptions.CultureInvariant);

        private static readonly Regex Part = new Regex(@"^(.+) \[([A-Za-z][A-Za-z \-]*(?: \(\d+\))?)\](?=$| \{\{)", RegexOptions.CultureInvariant);

        private static readonly Regex Upgrade = new Regex(@"^Upgrade Your License \[(\{\{C\|\d+\}\}) credits?\]", RegexOptions.CultureInvariant);

        // 1行に入る全角の文字数。この画面は自分では折り返さず、長い行は右端で切れる（英語は67桁、全角なら47文字で端に届く）
        internal const int Columns = 42;

        internal static string Wrap(string text)
        {
            return BookWrap.Wrap(text, Columns);
        }

        internal static string Main(string text)
        {
            if (string.IsNullOrEmpty(text))
            {
                return text;
            }
            string whole = UITranslation.Translate(text);
            if (whole != text)
            {
                return whole;
            }
            string[] parts = text.Split(new[] { "\n\n" }, System.StringSplitOptions.None);
            for (int i = 0; i < parts.Length; i++)
            {
                parts[i] = UITranslation.Translate(parts[i]);
            }
            return string.Join("\n\n", parts);
        }

        internal static string Option(string text)
        {
            if (string.IsNullOrEmpty(text) || text.IndexOf('[') < 0)
            {
                return UITranslation.Translate(text);
            }
            string t = Upgrade.Replace(text, "ライセンスを上げる [$1 クレジット]");
            t = Points.Replace(t, "[ライセンスポイント$1]");
            t = t.Replace("[already installed]", "[取り付け済み]").Replace("[cannot be uninstalled]", "[取り外せない]")
                .Replace("[destroyed on uninstall]", "[外すと壊れる]").Replace("insufficent credits", "クレジット不足");
            t = Replace.Replace(t, m => BodyPartNames.Translate(m.Groups[1].Value) + " [" + m.Groups[2].Value + "と入れ替わる]");
            t = Part.Replace(t, m => m.Groups[1].Value + " [" + BodyPartNames.Translate(m.Groups[2].Value) + "]");
            return t == text ? UITranslation.Translate(text) : t;
        }
    }

    [HarmonyPatch(typeof(CyberneticsTerminalRow), nameof(CyberneticsTerminalRow.setData))]
    public static class TerminalTextPatch
    {
        public static void Prefix(FrameworkDataElement data)
        {
            CyberneticsTerminalLineData line = data as CyberneticsTerminalLineData;
            if (line == null || !Japanese.Active)
            {
                return;
            }
            if (line.OptionID >= 0)
            {
                line.Text = TerminalText.Wrap(TerminalText.Option(line.Text));
                return;
            }
            TerminalScreen current = CyberneticsTerminal.Instance?.CurrentScreen;
            string main = current?.MainText;
            if (!string.IsNullOrEmpty(main) && current.RenderedTextForModernUI == line.Text)
            {
                string ja = TerminalText.Main(main);
                if (ja != main)
                {
                    line.Text = TerminalText.Wrap(ja);
                }
            }
        }
    }
}