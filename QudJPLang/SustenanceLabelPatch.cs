using HarmonyLib;
using XRL.World;
using XRL.World.Parts;

namespace QudJPLang
{
    // 食べた・飲んだあとの「You are now {満腹度} and {水分}.」に入る状態の名前。
    // ゲームはイベントで名前を尋ねるが、答える処理がどこにも無く、いつも空になる（本体の不具合。英語でも同じ）。
    // 空のときだけ、画面の上に出ている状態の名前で補う。本体が直れば何もしない。
    [HarmonyPatch(typeof(GetNutritionLevelEvent), nameof(GetNutritionLevelEvent.GetFor))]
    public static class NutritionLabelPatch
    {
        public static void Postfix(GameObject Actor, ref string __result)
        {
            if (Japanese.Active && string.IsNullOrEmpty(__result) && Actor != null)
            {
                __result = Nutrition.GetStage(Actor)?.ColoredLabel;
            }
        }
    }

    [HarmonyPatch(typeof(GetHydrationLevelEvent), nameof(GetHydrationLevelEvent.GetFor))]
    public static class HydrationLabelPatch
    {
        public static void Postfix(GameObject Actor, ref string __result)
        {
            if (Japanese.Active && string.IsNullOrEmpty(__result) && Actor != null)
            {
                __result = Hydration.GetStage(Actor)?.ColoredLabel;
            }
        }
    }
}
