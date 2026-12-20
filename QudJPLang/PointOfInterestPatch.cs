using System;
using ConsoleLib.Console;
using HarmonyLib;
using JoppaTutorial;
using Qud.UI;
using UnityEngine;
using XRL.World;
using XRL.World.Parts;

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

    // チュートリアルの最後の「メフメットを選びましょう」。案内は一覧の項目を英語の "mehmet [ne]" で探すので、
    // 日本語だと見つからず、何を選べばよいか分からないまま止まって見える。日本語の項目名に置き換えて探させる
    [HarmonyPatch(typeof(TutorialManager), nameof(TutorialManager.HighlightByCID))]
    public static class TutorialMehmetPatch
    {
        private const string Prefix0 = "QudTextMenuItem:";

        public static void Prefix(ref string CID)
        {
            if (CID != "QudTextMenuItem:mehmet [ne]" || !Japanese.Active)
            {
                return;
            }
            string name = (TutorialManager.currentStep as ExploreJoppa)?.mehmet?.GetReferenceDisplayName();
            if (string.IsNullOrEmpty(name))
            {
                return;
            }
            string head = Prefix0 + name.Strip().ToLower();
            foreach (ControlId item in UnityEngine.Object.FindObjectsByType<ControlId>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (item.id != null && item.id.StartsWith(head, StringComparison.Ordinal))
                {
                    CID = item.id;
                    return;
                }
            }
        }
    }

    // 見つけた後の名前は部品の DisplayName に英語で入っている。作成済みのセーブにも残っているので、現れるときに置き換える
    [HarmonyPatch(typeof(HiddenRender), nameof(HiddenRender.Reveal))]
    public static class HiddenRenderNamePatch
    {
        public static void Prefix(HiddenRender __instance)
        {
            if (Japanese.Active && __instance.DisplayName == "stone crack")
            {
                __instance.DisplayName = "岩の割れ目";
            }
        }
    }
}
