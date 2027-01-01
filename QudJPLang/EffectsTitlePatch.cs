using System;
using System.Collections.Generic;
using ConsoleLib.Console;
using HarmonyLib;
using XRL.UI;

namespace QudJPLang
{
    // 「効果を表示」の画面は本の画面を使い回していて、見出しは英語の "&WActive Effects&Y - " ＋ 名前。
    // 名前には液体や電気の残量の札まで付くので、見出しの幅からはみ出して切れる。見出しを訳し、札は外す。
    [HarmonyPatch(typeof(BookUI), nameof(BookUI.ShowBook), new Type[] { typeof(string), typeof(string), typeof(string), typeof(Action<int>), typeof(Action<int>) })]
    internal static class EffectsTitlePatch
    {
        private const string Head = "&WActive Effects&Y - ";

        public static void Prefix(ref string BookTitle)
        {
            if (Japanese.Active)
            {
                BookTitle = Translate(BookTitle);
            }
        }

        internal static string Translate(string title)
        {
            if (title == null || !title.StartsWith(Head, StringComparison.Ordinal))
            {
                return title;
            }
            string name = ColorUtility.StripFormatting(title.Substring(Head.Length));
            foreach (string tag in new[] { " [", " (" })
            {
                int at = name.IndexOf(tag, StringComparison.Ordinal);
                if (at > 0)
                {
                    name = name.Substring(0, at);
                }
            }
            return "&W効果&Y - " + name;
        }
    }
}