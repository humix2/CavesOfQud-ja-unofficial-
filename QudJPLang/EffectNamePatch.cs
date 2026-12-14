using System.Reflection;
using HarmonyLib;
using XRL.World;

namespace QudJPLang
{
    // 効果の名前のうち、ゲームが文字列テーブルを通さずに英語で持っているもの（Lost の "lost" など）を、
    // 画面下の「効果中:」の行などに出す前に UI 辞書で訳す。辞書に無いもの・日本語でないときはそのまま。
    // GetDescription を上書きしていない効果（既定の実装が DisplayName を返す）だけが対象。
    [HarmonyPatch]
    internal static class EffectDescriptionPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Effect), "GetDescription", new System.Type[0]);

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        public static void Postfix(ref string __result)
        {
            if (!string.IsNullOrEmpty(__result) && Japanese.Active)
            {
                __result = UITranslation.Translate(__result);
            }
        }
    }

    // 迷子（Lost）の詳しい説明 "Can't fast travel." も文字列テーブルを通らない
    [HarmonyPatch]
    internal static class LostDetailsPatch
    {
        private static MethodBase Target => AccessTools.Method(AccessTools.TypeByName("XRL.World.Effects.Lost"), "GetDetails", new System.Type[0]);

        private static bool Prepare() => AccessTools.TypeByName("XRL.World.Effects.Lost") != null && Target != null;

        private static MethodBase TargetMethod() => Target;

        public static void Postfix(ref string __result)
        {
            if (!string.IsNullOrEmpty(__result) && Japanese.Active)
            {
                __result = UITranslation.Translate(__result);
            }
        }
    }
}
