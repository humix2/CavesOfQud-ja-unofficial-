using HarmonyLib;
using Qud.API;
using XRL.World.Text.Delegates;

namespace QudJPLang
{
    // 訳文に差し込まれる「スルタン」の呼び名（=sultanTerm=。彫刻・絵の説明や勢力の関心）。ゲームは英語の "sultan" をそのまま入れる
    [HarmonyPatch(typeof(VariableReplacers), nameof(VariableReplacers.SultanTerm))]
    internal static class SultanTermPatch
    {
        public static bool Prefix(VariableContext Context)
        {
            if (!Japanese.Active)
            {
                return true;
            }
            string ja = Name(HistoryAPI.GetSultanTerm());
            if (ja == null)
            {
                return true;
            }
            Context.Value.Append(ja);
            return false;
        }

        internal static string Name(string term)
        {
            switch (term)
            {
                case "sultan":
                    return "スルタン";
                case "freeholder":
                    return "自由民";
                case "Resheph":
                    return "レシェフ";
                default:
                    return null;
            }
        }
    }
}