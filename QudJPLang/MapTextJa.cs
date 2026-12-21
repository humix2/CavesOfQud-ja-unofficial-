using System.Collections.Generic;
using System.Reflection;
using ConsoleLib.Console;
using HarmonyLib;
using UnityEngine;
using XRL;
using XRL.UI;

namespace QudJPLang
{
    // マップの上に浮かぶ文字（叫び声・ダメージ表示など）を日本語で出す。
    // TextMeshPro ではない古い仕組みで描かれるので、JapaneseFont.cs の登録が効かない:
    //   1. CombatJuice の浮かぶ文字（TextMesh）: フォントに日本語の字形が無い
    //      → 日本語を含むときだけ、ゲームに入っている Source Han Mono（無ければ Windows の日本語フォント）に替える
    //   2. タイル文字の粒子（ParticleManager.Add）: CP437 のタイルで描くので日本語は出せない
    //      → 日本語を含むときだけ、1 の浮かぶ文字で出し直す
    // 考え方は「ケイブス・オブ・クアド 日本語化パッチ」（髭匠さん、MIT License）の Fonts.cs・Patches.cs を参考にした。
    // あちらは浮かぶ文字が出るたびにシーン中の TextMesh を全部探すが、ここでは SimpleTextMeshTweener.init で
    // 使う部品を覚え、同じ CombatJuice._text の後でその部品だけを直す。
    internal static class MapTextJa
    {
        private static Font jaFont;
        private static bool jaFontTried;

        // 部品（プールで使い回される）ごとの元のフォント
        private static readonly Dictionary<int, Font> OriginalFont = new Dictionary<int, Font>();

        internal static bool HasJapanese(string s)
        {
            if (string.IsNullOrEmpty(s))
            {
                return false;
            }
            foreach (char c in s)
            {
                if (TranslatorJapanese.IsCJK(c))
                {
                    return true;
                }
            }
            return false;
        }

        private static Font JaFont
        {
            get
            {
                if (jaFont == null && !jaFontTried)
                {
                    jaFontTried = true;
                    try
                    {
                        foreach (Font f in Resources.LoadAll<Font>(""))
                        {
                            if (f != null && f.name == "SourceHanMono")
                            {
                                jaFont = f;
                                break;
                            }
                        }
                        if (jaFont == null)
                        {
                            jaFont = Font.CreateDynamicFontFromOSFont(new[] { "BIZ UDGothic", "Yu Gothic", "Meiryo", "MS Gothic" }, 32);
                        }
                        Debug.Log("[QudJPLang] 浮かぶ文字の日本語フォント: " + (jaFont != null ? jaFont.name : "なし"));
                    }
                    catch (System.Exception e)
                    {
                        Debug.LogError("[QudJPLang] 浮かぶ文字の日本語フォントを用意できません: " + e);
                    }
                }
                return jaFont;
            }
        }

        // 文字に合わせてフォントを替える（日本語なら日本語フォント、そうでなければ元に戻す）。
        // 縁取り（SimpleTextOutline）の子の TextMesh はフォントを親から写すが、字形の絵（テクスチャ）は
        // 最初に作ったマテリアルのままなので、子のマテリアルのテクスチャも合わせる。
        internal static void Apply(TextMesh mesh)
        {
            if (mesh == null)
            {
                return;
            }
            int id = mesh.GetInstanceID();
            bool ja = HasJapanese(mesh.text);
            Font target;
            if (ja)
            {
                target = JaFont;
                if (target == null)
                {
                    return;
                }
                if (!OriginalFont.ContainsKey(id))
                {
                    OriginalFont[id] = mesh.font;
                }
            }
            else if (!OriginalFont.TryGetValue(id, out target) || target == null || mesh.font == target)
            {
                return;
            }
            if (mesh.font != target)
            {
                mesh.font = target;
            }
            Texture tex = target.material != null ? target.material.mainTexture : null;
            if (tex == null)
            {
                return;
            }
            foreach (MeshRenderer r in mesh.GetComponentsInChildren<MeshRenderer>(true))
            {
                // .material は部品ごとの複製（縁取りの子は最初から複製）なので、ほかの文字に影響しない
                Material m = r.material;
                if (m != null && m.mainTexture != tex)
                {
                    m.mainTexture = tex;
                }
            }
        }

        // 英語で直書きされた浮かぶ文字（狂信者の叫び・*critical hit* など）を訳す。色は {{X|...}} で付け直す。訳せなければ同じ文字列
        internal static string TranslateText(string text)
        {
            if (!Japanese.Active || string.IsNullOrEmpty(text) || text.Length < 5 || HasJapanese(text) && !HasLatinWord(text))
            {
                return text;
            }
            string markup = Markup.Transform(text);
            string plain = ConsoleLib.Console.ColorUtility.StripFormatting(markup);
            if (!HasLatinWord(plain))
            {
                return text;
            }
            string ja = UITranslation.Translate(plain);
            if (ja == plain || !HasJapanese(ja))
            {
                return text;
            }
            return markup == plain ? ja : "{{" + ConsoleLib.Console.ColorUtility.ParseForegroundColor(markup) + "|" + ja + "}}";
        }

        // 英字が3つ以上続くところがあるか（火花などの記号は毎回大量に来るので、すぐ抜ける）
        internal static bool HasLatinWord(string s)
        {
            int run = 0;
            foreach (char c in s)
            {
                run = c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' ? run + 1 : 0;
                if (run >= 3)
                {
                    return true;
                }
            }
            return false;
        }

        // ParticleManager.Add の文字を浮かぶ文字で出し直す。出し直したら true
        internal static bool Reroute(string text, float x, float y)
        {
            if (!Japanese.Active || !HasJapanese(text) || !Options.UseCombatText)
            {
                return false;
            }
            XRL.World.Cell cell = The.ZoneManager?.ActiveZone?.GetCell((int)x, (int)y);
            if (cell == null)
            {
                return false;
            }
            string markup = Markup.Transform(text);
            char col = ConsoleLib.Console.ColorUtility.ParseForegroundColor(markup);
            string plain = ConsoleLib.Console.ColorUtility.StripFormatting(markup);
            if (!ConsoleLib.Console.ColorUtility.ColorMap.TryGetValue(col, out Color color))
            {
                color = Color.white;
            }
            // 長い叫びは読み終わるまで残す
            float duration = Mathf.Clamp(plain.Length * 0.12f, 1.5f, 5f);
            CombatJuice.floatingText(cell, plain, color, duration, 24f, 1f, true, null);
            return true;
        }
    }

    // CombatJuice._text の中で使われる部品を覚える（init の直後に同じメソッドの中で文字が入る）
    [HarmonyPatch]
    internal static class TextMeshTweenerInitPatch
    {
        [System.ThreadStatic]
        internal static TextMesh Last;

        private static MethodBase Target => AccessTools.Method(typeof(SimpleTextMeshTweener), "init");

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static void Postfix(SimpleTextMeshTweener __instance)
        {
            Last = __instance != null ? __instance.mesh : null;
        }
    }

    [HarmonyPatch]
    internal static class CombatJuiceTextPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(CombatJuice), "_text");

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static void Postfix()
        {
            TextMesh mesh = TextMeshTweenerInitPatch.Last;
            TextMeshTweenerInitPatch.Last = null;
            if (mesh == null)
            {
                return;
            }
            try
            {
                MapTextJa.Apply(mesh);
            }
            catch (System.Exception e)
            {
                Debug.LogError("[QudJPLang] 浮かぶ文字のフォント: " + e.Message);
            }
        }
    }

    [HarmonyPatch(typeof(CombatJuice), nameof(CombatJuice.floatingText), new[] { typeof(XRL.World.Cell), typeof(string), typeof(Color), typeof(float), typeof(float), typeof(float), typeof(bool), typeof(XRL.World.GameObject) })]
    internal static class FloatingTextPatch
    {
        private static void Prefix(ref string text)
        {
            try
            {
                text = ConsoleLib.Console.ColorUtility.StripFormatting(MapTextJa.TranslateText(text));
            }
            catch (System.Exception e)
            {
                Debug.LogError("[QudJPLang] 浮かぶ文字の訳: " + e.Message);
            }
        }
    }

    [HarmonyPatch]
    internal static class ParticleTextPatch
    {
        private static MethodBase Target => AccessTools.Method(typeof(ParticleManager), "Add", new[]
        {
            typeof(string), typeof(float), typeof(float), typeof(float), typeof(float), typeof(int), typeof(float), typeof(float), typeof(long),
        });

        private static bool Prepare() => Target != null;

        private static MethodBase TargetMethod() => Target;

        private static bool Prefix(ref string Text, float x, float y)
        {
            try
            {
                // 浮かぶ文字の設定が切ってあると日本語は描けないので、英語のまま出す
                if (Options.UseCombatText)
                {
                    Text = MapTextJa.TranslateText(Text);
                }
                return !MapTextJa.Reroute(Text, x, y);
            }
            catch
            {
                return true;
            }
        }
    }
}
