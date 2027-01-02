using HarmonyLib;
using XRL.World.ZoneParts;

namespace QudJPLang
{
    // オソの被害の報告。ゲームは「Beyond that,」と数の文を空白でつなぐので、「そのほかには、 ロボットが…」になる。その空白を取る
    [HarmonyPatch(typeof(ScriptCallToArms), nameof(ScriptCallToArms.GenerateResultConversation))]
    internal static class CallToArmsTextPatch
    {
        public static void Postfix(ref string __result)
        {
            if (Japanese.Active && __result != null)
            {
                __result = __result.Replace("、 ", "、");
            }
        }
    }
}