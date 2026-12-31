using System;
using HarmonyLib;
using UnityEngine;
using XRL.CharacterBuilds.Qud.UI;
using XRL.UI.Framework;

namespace QudJPLang
{
    // キャラクター作成の「ビルドのまとめ」。欄の高さが 200 に決め打ちされていて、突然変異が10個ほどになると
    // 最後の行が途中で切れる。行の数に合わせて欄を伸ばす（足りているときは元のまま）。
    [HarmonyPatch(typeof(QudBuildSummaryModuleWindow), nameof(QudBuildSummaryModuleWindow.BeforeShow))]
    public static class BuildSummaryHeightPatch
    {
        private const float Default = 200f;

        private const float Largest = 420f;

        internal static float Height(int lines)
        {
            // 見出しと余白で約 40、1行は最大で約 20
            return Math.Min(Largest, Math.Max(Default, 40f + lines * 20f));
        }

        internal static int Lines(string text)
        {
            return string.IsNullOrEmpty(text) ? 0 : text.TrimEnd('\r', '\n').Split('\n').Length;
        }

        public static void Postfix(QudBuildSummaryModuleWindow __instance)
        {
            if (!Japanese.Active || __instance.prefabComponent?.gridLayout == null)
            {
                return;
            }
            int lines = 0;
            foreach (FrameworkDataElement block in __instance.prefabComponent.scrollContext.data)
            {
                // 絵のある真ん中の欄は、絵の分だけ下がる
                SummaryBlockData summary = block as SummaryBlockData;
                int extra = summary != null && !string.IsNullOrEmpty(summary.IconPath) ? 2 : 0;
                lines = Math.Max(lines, Lines(block.Description) + extra);
            }
            Vector2 size = __instance.prefabComponent.gridLayout.cellSize;
            __instance.prefabComponent.gridLayout.cellSize = new Vector2(size.x, Height(lines));
        }
    }
}