using System.Text.RegularExpressions;
using HarmonyLib;
using XRL.World.Effects;

namespace QudJPLang
{
    // 画面下の「効果中」と効果の一覧では、液体の効果が名前の前に付く形（「血まみれの」）のまま出る。
    // 後ろに名前が続かない場所なので、終わりの「の」を取る
    [HarmonyPatch]
    public static class LiquidEffectTextPatch
    {
        private static readonly Regex Ending = new Regex(@"の((?:\}\})*)$", RegexOptions.CultureInvariant);

        [HarmonyPatch(typeof(LiquidCovered), nameof(LiquidCovered.GetDescription))]
        [HarmonyPostfix]
        public static void Covered(ref string __result)
        {
            __result = Trim(__result);
        }

        [HarmonyPatch(typeof(LiquidStained), nameof(LiquidStained.GetDescription))]
        [HarmonyPostfix]
        public static void Stained(ref string __result)
        {
            __result = Trim(__result);
        }

        private static string Trim(string text)
        {
            return string.IsNullOrEmpty(text) || !Japanese.Active ? text : Ending.Replace(text, "$1");
        }
    }
}