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
}
