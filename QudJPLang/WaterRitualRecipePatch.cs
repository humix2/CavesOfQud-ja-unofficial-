using HarmonyLib;
using XRL.World.Conversations.Parts;

namespace QudJPLang
{
    // 水の儀式で料理を教わるときの言葉。派閥のデータ（Factions.xml の RecipeText）にあるが、
    // ゲームの翻訳用の見本から漏れているため、選択肢を作るときに辞書で訳す
    [HarmonyPatch(typeof(WaterRitualCookingRecipe), nameof(WaterRitualCookingRecipe.GetSpecificRecipe))]
    public static class WaterRitualRecipePatch
    {
        public static void Postfix(WaterRitualCookingRecipe __instance)
        {
            if (!string.IsNullOrEmpty(__instance.Text))
            {
                __instance.Text = UITranslation.Translate(__instance.Text);
            }
        }
    }
}