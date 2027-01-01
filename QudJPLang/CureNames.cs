using System.Collections.Generic;
using System.Reflection;
using ConsoleLib.Console;
using HarmonyLib;
using XRL;
using XRL.World;
using XRL.World.Parts;
using XRL.World.Text.Delegates;

namespace QudJPLang
{
    // 病気の治し方の本（コルプス・コリース）に差し込まれる薬の材料。ゲームは液体の内部の名前（blood・wine）を
    // そのまま返すので、表示名に替える。菌の感染の材料は、ゲームを始めたときの表示名がセーブに残っている
    // （英語で始めたセーブでは英語のまま）ので、内部の名前から引き直す。
    [HarmonyPatch]
    internal static class CureNamesPatch
    {
        // 差し込みを返すメソッド → 内部の名前が入っている状態の名前
        internal static readonly Dictionary<string, string> States = new Dictionary<string, string>
        {
            { nameof(GameStateReplacers.GameStateGlotrotCure1), "GlotrotCure1" },
            { nameof(GameStateReplacers.GameStateGlotrotCure2), "GlotrotCure2" },
            { nameof(GameStateReplacers.GameStateGlotrotCure3), "GlotrotCure3" },
            { nameof(GameStateReplacers.GameStateIronshankCure), "IronshankCure" },
            { nameof(GameStateReplacers.GameStateMonochromeCure), "MonochromeCure" },
            { nameof(GameStateReplacers.GameStateFungalCureLiquid), "FungalCureLiquid" },
            { nameof(GameStateReplacers.GameStateFungalCureWorm), "FungalCureWorm" },
        };

        private static IEnumerable<MethodBase> TargetMethods()
        {
            foreach (string name in States.Keys)
            {
                MethodBase m = AccessTools.Method(typeof(GameStateReplacers), name);
                if (m != null)
                {
                    yield return m;
                }
            }
        }

        public static void Postfix(MethodBase __originalMethod, ref string __result)
        {
            if (!Japanese.Active || !States.TryGetValue(__originalMethod.Name, out string state))
            {
                return;
            }
            string id = The.Game?.GetStringGameState(state);
            if (string.IsNullOrEmpty(id))
            {
                return;
            }
            string name = state == "FungalCureWorm"
                ? GameObjectFactory.Factory.GetBlueprintIfExists(id)?.DisplayName()
                : LiquidVolume.GetLiquid(id)?.GetName();
            if (!string.IsNullOrEmpty(name))
            {
                __result = ColorUtility.StripFormatting(name);
            }
        }
    }
}