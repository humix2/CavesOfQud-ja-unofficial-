using System;
using System.Collections.Generic;
using HarmonyLib;
using XRL.World;

namespace QudJPLang
{
    // 像や祠にまつられた者の名前（WorshippedAs）を訳した。派閥は「まつられた者」の一覧を名前で照合し、
    // セーブにも名前で残すので、訳す前のセーブでは英語の名前のまま残っている。
    // 日本語の名前で見つからないときは英語の名前で探し、見つかったら日本語の名前に直す
    [HarmonyPatch(typeof(Faction), nameof(Faction.FindWorshippable), new[] { typeof(GameObject) })]
    public static class WorshipNamePatch
    {
        private static readonly Dictionary<string, string> English = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "オボロコル", "Oboroqoru" }, { "オボロ" + "クル", "Oboroqoru" }, { "ケレシュ", "Keresh" }, { "ニスロク", "Nisroch" }, { "ベル", "Bel" },
            { "シェキーナ", "Shekhinah" }, { "ダゴン", "Dagon" }, { "カーサックス", "Carthax" }, { "レシェフ", "Resheph" },
            { "アゴルゴット", "Agolgot" }, { "ベトサイダ", "Bethsaida" }, { "レルマドン", "Rermadon" },
            { "シュグルイス", "Shug'ruith" }, { "カス", "Qas" }, { "コン", "Qon" },
        };

        [HarmonyPostfix]
        public static void Postfix(Faction __instance, GameObject Object, ref Worshippable __result)
        {
            string name = __result?.Name ?? Object?.GetPropertyOrTag("WorshippedAs");
            if (__result != null || name == null || !English.TryGetValue(name, out string english))
            {
                return;
            }
            __result = __instance.FindWorshippable(english);
            if (__result != null)
            {
                __result.Name = name;
            }
        }
    }
}