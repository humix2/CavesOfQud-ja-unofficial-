using HarmonyLib;
using XRL.World;

namespace QudJPLang
{
    // 注目地点の一覧（「どの注目地点へ行きますか？」）の「名前 [here]」。
    // "here" はコードに直に書かれていて文字列テーブルを通らないので、組み立てた後で置き換える
    [HarmonyPatch(typeof(PointOfInterest), nameof(PointOfInterest.GetDisplayName))]
    public static class PointOfInterestDisplayNamePatch
    {
        public static void Postfix(ref string __result)
        {
            if (string.IsNullOrEmpty(__result) || !Japanese.Active || !__result.EndsWith("here]"))
            {
                return;
            }
            if (__result.EndsWith(" [here]"))
            {
                __result = __result.Substring(0, __result.Length - 7) + " [ここ]";
            }
            else if (__result.EndsWith(", here]"))
            {
                __result = __result.Substring(0, __result.Length - 7) + "、ここ]";
            }
        }
    }
}
