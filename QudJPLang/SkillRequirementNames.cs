using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;
using XRL;
using XRL.Blueprints;

namespace QudJPLang
{
    // 技能の一覧の行に並ぶ「必要な技能」。右側の説明欄は表示名（突撃）を使うが、一覧の行は
    // 内部の名前（Charge）をそのまま出すので、一覧の行だけ英語になる。名前を読む所を表示名に替える。
    [HarmonyPatch]
    internal static class SkillRequirementNamesPatch
    {
        private static IEnumerable<MethodBase> TargetMethods()
        {
            MethodBase line = AccessTools.Method(typeof(XRL.UI.SPNode), "ModernUIText");
            if (line != null)
            {
                yield return line;
            }
            // 旧画面
            MethodBase console = AccessTools.Method(typeof(XRL.UI.SkillsAndPowersScreen), "Show");
            if (console != null)
            {
                yield return console;
            }
        }

        public static string Display(NamedBlueprint entry)
        {
            IPartEntry part = Japanese.Active ? entry as IPartEntry : null;
            string name = part?.GetDisplayName();
            return string.IsNullOrEmpty(name) ? entry.Name : name;
        }

        public static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            FieldInfo from = AccessTools.Field(typeof(NamedBlueprint), "Name");
            MethodInfo to = AccessTools.Method(typeof(SkillRequirementNamesPatch), nameof(Display));
            foreach (CodeInstruction code in instructions)
            {
                if (from != null && code.opcode == OpCodes.Ldfld && from.Equals(code.operand))
                {
                    code.opcode = OpCodes.Call;
                    code.operand = to;
                }
                yield return code;
            }
        }
    }

    // 技能を買う確認「〇〇を300 spで買いますか？」。これも内部の名前（Empty the Clips）を渡している。
    // 同じ変数は購入の記録にも使われるので、文に渡す所だけ表示名に替える。
    [HarmonyPatch(typeof(XRL.UI.SkillsAndPowersScreen), nameof(XRL.UI.SkillsAndPowersScreen.SelectNode))]
    internal static class SkillPurchaseNamePatch
    {
        public static string Display(string name, XRL.UI.SPNode node)
        {
            if (!Japanese.Active || node == null)
            {
                return name;
            }
            IPartEntry entry = node.Power != null && node.Power.Name == name ? (IPartEntry)node.Power
                : node.Skill ?? node.ParentNode?.Skill;
            string ja = entry?.GetDisplayName();
            return string.IsNullOrEmpty(ja) || entry.Name != name ? name : ja;
        }

        public static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            bool argument = false;
            foreach (CodeInstruction code in instructions)
            {
                yield return code;
                if (argument && code.IsLdloc())
                {
                    yield return new CodeInstruction(OpCodes.Ldarg_0);
                    yield return new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(SkillPurchaseNamePatch), nameof(Display)));
                }
                argument = code.opcode == OpCodes.Ldstr && "name".Equals(code.operand);
            }
        }
    }
}
