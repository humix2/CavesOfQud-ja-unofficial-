using HarmonyLib;
using XRL.World.Capabilities;
using XRL.World;
using XRL.World.Effects;
using XRL.World.Text;

namespace QudJPLang
{
    // 拘束の状態（動けない・捕まっている）。ゲームは "stuck in a web" のような英語をコードでつなぐので、
    // 日本語の語順で組み立て直す。この文は、名前の後ろの [ ] と、拘束されたときのメッセージに使われる。
    // 効果が持つ Adjective の値（stuck・grabbed）は比べるのに使われるので変えない。
    internal static class StuckText
    {
        public static string State(string adjective, GameObject from)
        {
            bool grabbed = adjective == "grabbed";
            if (!grabbed && adjective != "stuck")
            {
                return null;
            }
            string by = GameObject.Validate(ref from) ? from.an() : null;
            if (string.IsNullOrEmpty(by))
            {
                return grabbed ? "捕まっている" : "動けない";
            }
            return by + (grabbed ? "に捕まっている" : "にはまって動けない");
        }
    }

    [HarmonyPatch(typeof(Stuck), nameof(Stuck.GetStateDescription), new[] { typeof(GameObject) })]
    public static class StuckStatePatch
    {
        public static void Postfix(Stuck __instance, GameObject From, ref string __result)
        {
            if (!Japanese.Active)
            {
                return;
            }
            if (From == null && !string.IsNullOrEmpty(__instance.DependsOn))
            {
                From = GameObject.FindByID(__instance.DependsOn);
            }
            __result = StuckText.State(__instance.Adjective, From) ?? __result;
        }
    }

    [HarmonyPatch(typeof(Stuck), nameof(Stuck.GetDetails))]
    public static class StuckDetailsPatch
    {
        public static bool Prefix(Stuck __instance, ref string __result)
        {
            if (!Japanese.Active)
            {
                return true;
            }
            string state = StuckText.State(__instance.Adjective, __instance.CheckDependsOn());
            if (state == null)
            {
                return true;
            }
            using (TextBuilder text = TextBuilder.Get())
            {
                text.Append(state).Append("。");
                SavingThrows.AppendSaveBonusDescription(text, __instance.DefendingSaveBonus, __instance.DefendingSaveBonusVs);
                __result = text.ToString();
            }
            return false;
        }
    }
}
