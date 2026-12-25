// 操作の割り当て画面の名前（「Move northwest」など）と分類。
// 名前は Base/Commands.xml から多言語対応を通らずに読まれ、画面にも確認の文にもそのまま出る。
// XML を重ねると、書かなかった UpgradeFrom などが初期値に戻って割り当ての引き継ぎが変わるので、
// 読み込んだあとの表示名だけを Data/commands.tsv（ID・英語・訳）で差し替える。
using System;
using System.Collections.Generic;
using System.IO;
using HarmonyLib;
using Qud.UI;
using UnityEngine;
using XRL;
using XRL.UI;
using XRL.UI.Framework;

namespace QudJPLang
{
    [HasModSensitiveStaticCache]
    public static class CommandNames
    {
        // ID（分類は「@」＋英語の名前）→ [英語, 訳]
        private static Dictionary<string, string[]> names;

        [ModSensitiveCacheInit]
        public static void Load()
        {
            names = null;
            try
            {
                string dir = UITranslation.ModDirectory();
                string path = dir == null ? null : Path.Combine(dir, "Data", "commands.tsv");
                if (path == null || !File.Exists(path))
                {
                    Debug.LogWarning("[QudJPLang] 操作名の表が見つかりません: " + path);
                    return;
                }
                names = Parse(File.ReadAllLines(path));
                Debug.Log("[QudJPLang] 操作名を読み込みました: " + names.Count + " 件");
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 操作名の読み込みエラー: " + ex);
            }
        }

        internal static Dictionary<string, string[]> Parse(string[] lines)
        {
            Dictionary<string, string[]> d = new Dictionary<string, string[]>(StringComparer.Ordinal);
            foreach (string line in lines)
            {
                string[] p = line.Split('\t');
                if (p.Length == 3 && !line.StartsWith("#"))
                {
                    d[p[0]] = new string[] { p[1], p[2] };
                }
            }
            return d;
        }

        // 今の言語での名前。表に無いもの、原文が変わったもの、ほかの MOD が付けた名前はそのまま返す
        internal static string Name(string id, string current, bool japanese)
        {
            string[] n;
            if (names == null || id == null || !names.TryGetValue(id, out n))
            {
                return current;
            }
            if (japanese)
            {
                return current == n[0] ? n[1] : current;
            }
            return current == n[1] ? n[0] : current;
        }

        // 分類と名前を、日本語・英語の両方で並べた検索用の語
        internal static string SearchWords(string id, string category, string current)
        {
            string[] n;
            string english = names != null && id != null && names.TryGetValue(id, out n) ? n[0] : "";
            return category + " " + Name("@" + category, category, true) + " " + english + " " + current;
        }
        // 確認の文（「〇〇にはすでに〜」）は GameCommand の名前を直に使うので、元の名前を今の言語にそろえる
        internal static void Apply()
        {
            if (names == null || CommandBindingManager.CommandsByID == null)
            {
                return;
            }
            bool japanese = Japanese.Active;
            foreach (KeyValuePair<string, GameCommand> c in CommandBindingManager.CommandsByID)
            {
                c.Value.DisplayText = Name(c.Key, c.Value.DisplayText, japanese);
            }
        }
    }

    [HarmonyPatch(typeof(KeybindsScreen), nameof(KeybindsScreen.QueryKeybinds))]
    public static class KeybindsScreen_QueryKeybinds_Patch
    {
        public static void Prefix()
        {
            CommandNames.Apply();
        }
    }

    // QueryKeybinds が一覧を作ったあと、並べる前に呼ばれる。検索は日本語でも英語でも当たるようにする
    [HarmonyPatch(typeof(KeybindsScreen), nameof(KeybindsScreen.FilterItems))]
    public static class KeybindsScreen_FilterItems_Patch
    {
        public static void Prefix(KeybindsScreen __instance)
        {
            if (!Japanese.Active || __instance.menuItems == null)
            {
                return;
            }
            foreach (FrameworkDataElement item in __instance.menuItems)
            {
                KeybindCategoryRow category = item as KeybindCategoryRow;
                if (category != null)
                {
                    category.CategoryDescription = CommandNames.Name("@" + category.CategoryId, category.CategoryDescription, true);
                    continue;
                }
                KeybindDataRow row = item as KeybindDataRow;
                if (row != null)
                {
                    row.SearchWords = CommandNames.SearchWords(row.KeyId, row.CategoryId, row.KeyDescription);
                }
            }
        }
    }
}
