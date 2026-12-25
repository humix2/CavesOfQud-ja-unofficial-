using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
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

    // 画面下の「効果中:」の行。GetDescription を上書きして英語をそのまま返す効果（wading・stunned など）は
    // 上のパッチを通らないので、行を組み立てる所で受け取った名前を訳す
    [HarmonyPatch]
    internal static class AbilityBarEffectsPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(Qud.UI.AbilityBar), "InternalUpdateActiveEffects");

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        public static string Describe(Effect effect)
        {
            string s = effect.GetDescription();
            return string.IsNullOrEmpty(s) || !Japanese.Active ? s : UITranslation.Translate(s);
        }

        public static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            MethodInfo from = AccessTools.Method(typeof(Effect), "GetDescription", new System.Type[0]);
            MethodInfo to = AccessTools.Method(typeof(AbilityBarEffectsPatch), nameof(Describe));
            foreach (CodeInstruction code in instructions)
            {
                if (from != null && code.opcode == OpCodes.Callvirt && from.Equals(code.operand))
                {
                    code.opcode = OpCodes.Call;
                    code.operand = to;
                }
                yield return code;
            }
        }
    }

    // 相手を見る画面の状態の一覧など、文の中の =effect.name=・=effect.description=・=effect.details=。
    // ここで並べてから「、」でつなぐので、つなぐ前に1つずつ訳す
    [HarmonyPatch]
    internal static class EffectReplacersPatch
    {
        private static IEnumerable<MethodBase> TargetMethods()
        {
            foreach (string name in new[] { "Name", "Description", "Details" })
            {
                MethodBase m = AccessTools.Method(typeof(XRL.World.Text.Delegates.EffectReplacers), name);
                if (m != null)
                {
                    yield return m;
                }
            }
        }

        public static void Postfix(ref string __result)
        {
            if (!string.IsNullOrEmpty(__result) && Japanese.Active)
            {
                __result = UITranslation.Translate(__result);
            }
        }
    }
    // 効果の詳しい説明。能力値の画面と「効いている効果」の一覧は、ここを通してから字下げして1つの文章にまとめる
    [HarmonyPatch]
    internal static class EffectDetailsPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(XRL.World.Parts.Campfire), "ProcessEffectDescription");

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        public static void Prefix(ref string description)
        {
            if (!string.IsNullOrEmpty(description) && Japanese.Active)
            {
                description = UITranslation.Translate(description);
            }
        }
    }
}
