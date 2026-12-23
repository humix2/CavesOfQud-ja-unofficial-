using System.Collections.Generic;
using HarmonyLib;
using Qud.UI;
using XRL.UI;

namespace QudJPLang
{
    // ペット DLC（PetsPack1）の設定。訳の XML に書くと、DLC の無い環境では中身の無い項目ができてしまうので、
    // 設定画面を開くときに、項目があれば訳す（検索も日本語でできるように、表示の直前ではなく項目そのものを直す）
    [HarmonyPatch(typeof(OptionsScreen), nameof(OptionsScreen.OptionsMenu))]
    public static class PetsOptionPatch
    {
        private const string English = "Pets";

        private const string Category = "ペット";

        public static void Prefix()
        {
            Dictionary<string, List<GameOption>> all = Options.OptionsByCategory;
            if (!Japanese.Active || all == null || !all.TryGetValue(English, out List<GameOption> pets))
            {
                return;
            }
            foreach (GameOption option in pets)
            {
                option.DisplayText = UITranslation.Translate(option.DisplayText);
                option.Category = Category;
            }
            all.Remove(English);
            if (all.TryGetValue(Category, out List<GameOption> existing))
            {
                existing.AddRange(pets);
            }
            else
            {
                all.Add(Category, pets);
            }
        }
    }
}