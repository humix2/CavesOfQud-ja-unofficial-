using System;
using System.Collections.Generic;
using System.Reflection;
using HarmonyLib;
using UnityEngine;

namespace QudJPLite
{
    // 会話の変数を置き換えるメソッドは、通常版では VariableReplacers、
    // DLC 版（Diaspora）では GameStateReplacers にある。どちらでもコンパイルが通るよう名前で探す。
    internal static class Replacers
    {
        private static readonly string[] TypeNames =
        {
            "XRL.World.Text.Delegates.VariableReplacers",
            "XRL.World.Text.Delegates.GameStateReplacers",
        };

        // 戻り値が string のものだけを返す（DLC 版の void のものは別の方法で訳す）
        public static MethodInfo FindStringMethod(string name)
        {
            foreach (string tn in TypeNames)
            {
                Type t = AccessTools.TypeByName(tn);
                if (t == null)
                {
                    continue;
                }
                MethodInfo m = AccessTools.Method(t, name);
                if (m != null && m.ReturnType == typeof(string))
                {
                    return m;
                }
            }
            return null;
        }
    }

    // 会話の変数（=EskhindRoadDirection= など）のうち、英単語の方角が入るものを日本語にする。
    // 値はワールド生成時に "north" などで保存されるので、表示のときに置き換える。
    [HarmonyPatch]
    public static class EskhindRoadDirectionPatch
    {
        public static bool Prepare()
        {
            return Replacers.FindStringMethod("GameStateEskhindRoadDirection") != null;
        }

        public static MethodBase TargetMethod()
        {
            return Replacers.FindStringMethod("GameStateEskhindRoadDirection");
        }

        public static void Postfix(ref string __result)
        {
            try
            {
                __result = Directions.ToJapanese(__result);
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLite] 方角の翻訳エラー: " + ex);
            }
        }
    }

    // オソの信号の話に差し込まれる一文（=V0tinkeraddendum=）。ゲームのコードに英語で書かれている。
    // 通常版: string を返すメソッドの戻り値を差し替える
    [HarmonyPatch]
    public static class VillageZeroTinkerAddendumPatch
    {
        public static bool Prepare()
        {
            return Replacers.FindStringMethod("GameStateVillageZeroTinkerAddendum") != null;
        }

        public static MethodBase TargetMethod()
        {
            return Replacers.FindStringMethod("GameStateVillageZeroTinkerAddendum");
        }

        public static void Postfix(ref string __result)
        {
            string ja;
            if (__result != null && TinkerAddendum.Texts.TryGetValue(__result.Trim(), out ja))
            {
                __result = ja;
            }
        }
    }

    // DLC 版: 文は Strings._S("Delegates Game State ... TinkerAddendum", 英文) で取り出されるので、その戻り値を差し替える
    [HarmonyPatch]
    public static class StringsTinkerAddendumPatch
    {
        private static MethodInfo Target()
        {
            Type t = AccessTools.TypeByName("XRL.Language.Strings");
            return t == null ? null : AccessTools.Method(t, "_S", new[] { typeof(string), typeof(string) });
        }

        public static bool Prepare()
        {
            return Target() != null;
        }

        public static MethodBase TargetMethod()
        {
            return Target();
        }

        public static void Postfix(string Context, ref string __result)
        {
            string ja;
            if (Context != null && Context.EndsWith("TinkerAddendum", StringComparison.Ordinal)
                && __result != null && TinkerAddendum.Texts.TryGetValue(__result.Trim(), out ja))
            {
                __result = ja;
            }
        }
    }

    internal static class TinkerAddendum
    {
        public static readonly Dictionary<string, string> Texts = new Dictionary<string, string>
        {
            { "It's been live for over a year.", "もう1年以上も発信が続いている。" },
            { "A tinker must have detected it and then recorded it onto the data disk you brought us. However, we've known about since it went live over a year ago.", "君が持ってきたデータディスクのものは、どこかの職人が探知して記録したのだろう。もっとも、我々は1年以上前に発信が始まったときから把握していたがね。" },
        };
    }

    internal static class Directions
    {
        public static string ToJapanese(string dir)
        {
            switch (dir)
            {
                case "north": return "北";
                case "south": return "南";
                case "east": return "東";
                case "west": return "西";
                case "northeast": return "北東";
                case "northwest": return "北西";
                case "southeast": return "南東";
                case "southwest": return "南西";
                default: return dir;
            }
        }
    }
}
