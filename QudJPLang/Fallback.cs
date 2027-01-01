// 実行時の取りこぼし対策。
// ゲーム本体の多言語対応（Strings.ja.xml・データ XML・文法クラス）を通らずに、コードで英語のまま組み立てられる文
// （XDidY のメッセージ、操作メニュー、ポップアップの選択肢など）を、表示の直前に UI 辞書・数値入りの文の型・
// メッセージのパターン（Data/ui-*.tsv）で訳す。言語が日本語のときだけ働く。
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Reflection;
using System.Text.RegularExpressions;
using XRL.Messages;
using HarmonyLib;
using UnityEngine;
using XRL;
using XRL.UI;

namespace QudJPLang
{
    // UI の文字を、完全一致の辞書で日本語に差し替える。
    // 割り込むのは UITextSkin（ゲームの UI 文字表示）の SetText と Apply の入口だけ。
    // 正規表現は使わず、辞書を引くだけなので軽い。
    [HasModSensitiveStaticCache]
    public static class UITranslation
    {
        private const string DictionaryFile = "ui-dictionary.tsv";

        private const string TemplateFile = "ui-templates.tsv";

        private static Dictionary<string, string> table;

        // 数値入りの文の「型」。数値・ダイス表記を <#0> <#1> … に置き換えた英文 → 訳文
        private static Dictionary<string, string> templates;

        // 行ごとの訳の結果（同じ文が何度も表示されるので覚えておく）
        private static readonly Dictionary<string, string> lineCache = new Dictionary<string, string>(StringComparer.Ordinal);

        public static string ModDirectory()
        {
            foreach (ModInfo mod in ModManager.Mods)
            {
                if (mod.ID == "QudJPLang")
                {
                    return mod.Path;
                }
            }
            return null;
        }

        [ModSensitiveCacheInit]
        public static void Load()
        {
            table = null;
            templates = null;
            lineCache.Clear();
            try
            {
                string dir = ModDirectory();
                string tpath = dir == null ? null : Path.Combine(dir, "Data", TemplateFile);
                if (tpath != null && File.Exists(tpath))
                {
                    Dictionary<string, string> t = new Dictionary<string, string>(StringComparer.Ordinal);
                    foreach (string line in File.ReadAllLines(tpath))
                    {
                        int tab = line.IndexOf('\t');
                        if (tab <= 0 || line.StartsWith("#"))
                        {
                            continue;
                        }
                        string key = Unescape(line.Substring(0, tab));
                        if (!t.ContainsKey(key))
                        {
                            t.Add(key, Unescape(line.Substring(tab + 1)));
                        }
                    }
                    templates = t;
                    Debug.Log("[QudJPLang] 数値入りの文の型を読み込みました: " + t.Count + " 件");
                }
                string path = dir == null ? null : Path.Combine(dir, "Data", DictionaryFile);
                if (path == null || !File.Exists(path))
                {
                    Debug.LogWarning("[QudJPLang] UI辞書が見つかりません: " + path);
                    return;
                }
                Dictionary<string, string> d = new Dictionary<string, string>(StringComparer.Ordinal);
                foreach (string line in File.ReadAllLines(path))
                {
                    int tab = line.IndexOf('\t');
                    if (tab <= 0)
                    {
                        continue;
                    }
                    string key = Unescape(line.Substring(0, tab));
                    if (!d.ContainsKey(key))
                    {
                        d.Add(key, Unescape(line.Substring(tab + 1)));
                    }
                }
                table = d;
                Debug.Log("[QudJPLang] UI辞書を読み込みました: " + d.Count + " 件");
                TranslatePopupButtons();
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] UI辞書の読み込みエラー: " + ex);
            }
        }

        // ポップアップの共通ボタン（Yes / No / Cancel など）は、PopupMessage の静的な一覧に入っている。
        // 表示が UITextSkin を通らないので、一覧の文字そのものを1回だけ訳しておく
        private static void TranslatePopupButtons()
        {
            try
            {
                foreach (System.Reflection.FieldInfo f in typeof(Qud.UI.PopupMessage).GetFields(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static))
                {
                    List<Qud.UI.QudMenuItem> list = f.FieldType == typeof(List<Qud.UI.QudMenuItem>) ? f.GetValue(null) as List<Qud.UI.QudMenuItem> : null;
                    if (list == null)
                    {
                        continue;
                    }
                    for (int i = 0; i < list.Count; i++)
                    {
                        Qud.UI.QudMenuItem item = list[i];
                        if (!string.IsNullOrEmpty(item.text))
                        {
                            item.text = Translate(item.text);
                            list[i] = item;
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] ポップアップのボタンの翻訳エラー: " + ex);
            }
        }

        private static string Unescape(string s)
        {
            if (s.IndexOf('\\') < 0)
            {
                return s;
            }
            System.Text.StringBuilder sb = new System.Text.StringBuilder(s.Length);
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if (c == '\\' && i + 1 < s.Length)
                {
                    char n = s[++i];
                    sb.Append(n == 'n' ? '\n' : n == 't' ? '\t' : n);
                }
                else
                {
                    sb.Append(c);
                }
            }
            return sb.ToString();
        }

        // UI 辞書を引くだけ。無ければ null
        internal static string Lookup(string text)
        {
            Dictionary<string, string> d = table;
            string result;
            return d != null && text != null && d.TryGetValue(text, out result) ? result : null;
        }

        public static string Translate(string text)
        {
            Dictionary<string, string> d = table;
            if (d == null || string.IsNullOrEmpty(text) || !Japanese.Active)
            {
                return text;
            }
            string result;
            if (d.TryGetValue(text, out result))
            {
                return result;
            }
            if (text.Length <= 200 && text.IndexOf('\n') < 0)
            {
                string deco = TranslateDecorated(text);
                if (deco != null)
                {
                    return deco;
                }
            }
            if (templates != null && text.Length <= 6000)
            {
                // 複数行の文（変異の説明など）は行ごとに、辞書 → 型 の順で訳す
                if (text.IndexOf('\n') >= 0)
                {
                    // 改行をまたぐパターン（本の抜粋「…from X:\n\n"…"」など）は文全体で先に試す
                    string whole = WholeTextPattern(text);
                    return whole ?? TranslateLines(text);
                }
                string line = TranslateLine(text);
                if (!ReferenceEquals(line, text))
                {
                    return line;
                }
            }
            if (text.Length > 400)
            {
                return text;
            }

            // 前後の空白は残して中身だけ訳す
            int start = 0;
            int end = text.Length;
            while (start < end && char.IsWhiteSpace(text[start]))
            {
                start++;
            }
            while (end > start && char.IsWhiteSpace(text[end - 1]))
            {
                end--;
            }
            if (start > 0 || end < text.Length)
            {
                if (end > start && d.TryGetValue(text.Substring(start, end - start), out result))
                {
                    return text.Substring(0, start) + result + text.Substring(end);
                }
                return text;
            }

            // 全体が {{色|...}} で囲まれていれば中身を訳す
            if (text.StartsWith("{{") && text.EndsWith("}}"))
            {
                int bar = text.IndexOf('|');
                if (bar > 2 && text.IndexOf("{{", 2, StringComparison.Ordinal) < 0)
                {
                    string inner = text.Substring(bar + 1, text.Length - bar - 3);
                    if (d.TryGetValue(inner, out result))
                    {
                        return text.Substring(0, bar + 1) + result + "}}";
                    }
                }
            }
            return text;
        }

        // メニュー項目やアビリティバーのように、本文の前後に飾りが付いた文を訳す。
        // 前: 色指定（&C ^K）、キー表示（{{w|[k]}} や [k]）
        // 後: 状態表示（ {{K|[{{y|off}}]}}）、キー表示（ <2>）、空白
        // 飾りを外した本文が辞書にあれば、訳して飾りを付け直す。訳せなければ null
        private static string TranslateDecorated(string text)
        {
            int start = 0;
            int end = text.Length;
            bool moved = true;
            while (moved && start < end)
            {
                moved = false;
                char c = text[start];
                if ((c == '&' || c == '^') && start + 1 < end && text[start + 1] != c)
                {
                    start += 2;
                    moved = true;
                }
                else if (c == '{' && start + 1 < end && text[start + 1] == '{')
                {
                    int close = text.IndexOf("}}", start, StringComparison.Ordinal);
                    int bar = text.IndexOf('|', start);
                    // {{w|[k]}} のキー表示、または装備欄の主に使う手の印 {{G|*}}
                    if (close > 0 && bar > 0 && bar < close && bar + 1 < end && (text[bar + 1] == '[' || (text[bar + 1] == '*' && close == bar + 2))
                        && close - start <= 16 && text.IndexOf("{{", start + 2, close - start - 2, StringComparison.Ordinal) < 0)
                    {
                        start = close + 2;
                        moved = true;
                    }
                }
                else if (c == '[')
                {
                    int close = text.IndexOf(']', start);
                    if (close > 0 && close - start <= 8 && close + 1 < end && text[close + 1] == ' ')
                    {
                        start = close + 1;
                        moved = true;
                    }
                }
                while (start < end && text[start] == ' ')
                {
                    start++;
                }
            }
            moved = true;
            while (moved && end > start)
            {
                moved = false;
                while (end > start && char.IsWhiteSpace(text[end - 1]))
                {
                    end--;
                    moved = true;
                }
                if (end - start >= 4 && text[end - 1] == '}' && text[end - 2] == '}')
                {
                    // 末尾の {{...}} ブロック（入れ子あり）の始まりを探す
                    int depth = 0;
                    int i = end - 1;
                    for (; i > start; i--)
                    {
                        if (text[i] == '}' && text[i - 1] == '}') { depth++; i--; }
                        else if (text[i] == '{' && text[i - 1] == '{') { depth--; i--; if (depth == 0) break; }
                    }
                    if (depth == 0 && i > start && text[i - 1] == ' ')
                    {
                        end = i - 1;
                        moved = true;
                    }
                }
                else if (end - start >= 3 && text[end - 1] == '>')
                {
                    int open = text.LastIndexOf(" <", end - 1, end - start, StringComparison.Ordinal);
                    if (open > start && end - open <= 12)
                    {
                        end = open;
                        moved = true;
                    }
                }
            }
            if (start == 0 && end == text.Length || end <= start)
            {
                return null;
            }
            string core = text.Substring(start, end - start);
            string ja;
            if (table.TryGetValue(core, out ja))
            {
                return text.Substring(0, start) + ja + text.Substring(end);
            }
            // 本文がさらに {{y|...}} で囲まれている場合（ポップアップの選択肢 "{{W|[k]}} {{y|...}}" など）は中身を引く
            if (core.Length > 5 && core.StartsWith("{{") && core.EndsWith("}}"))
            {
                int bar = core.IndexOf('|');
                if (bar > 2 && bar < 12 && core.IndexOf("{{", 2, StringComparison.Ordinal) < 0)
                {
                    string inner = core.Substring(bar + 1, core.Length - bar - 3);
                    if (table.TryGetValue(inner, out ja))
                    {
                        return text.Substring(0, start) + core.Substring(0, bar + 1) + ja + "}}" + text.Substring(end);
                    }
                }
            }
            return null;
        }

        private static string TranslateLines(string text)
        {
            string[] lines = text.Split('\n');
            bool changed = false;
            for (int i = 0; i < lines.Length; i++)
            {
                string t = TranslateLine(lines[i]);
                if (!ReferenceEquals(t, lines[i]))
                {
                    lines[i] = t;
                    changed = true;
                }
            }
            return changed ? string.Join("\n", lines) : text;
        }

        // 複数行の文の全体にパターンを当てる。当たらなければ null（結果は覚えておく）
        private static readonly Dictionary<string, string> wholeCache = new Dictionary<string, string>(StringComparer.Ordinal);

        private static string WholeTextPattern(string text)
        {
            // 末尾の改行だけの文は対象外（正規表現の $ が末尾の改行の前に当たり、改行が消えるため）
            if (text.Length > 2000 || text.IndexOf('\n') >= text.Length - 1 || !HasLatinWord(text))
            {
                return null;
            }
            lock (wholeCache)
            {
                string cached;
                if (wholeCache.TryGetValue(text, out cached))
                {
                    return cached;
                }
                string result = MessageTranslation.MatchPatterns(text);
                if (wholeCache.Count > 1024)
                {
                    wholeCache.Clear();
                }
                wholeCache[text] = result;
                return result;
            }
        }

        // 複数行をまとめて {{R|…}} で囲んだ文は、行に分けると「{{R|1行目」「最後の行}}」のように色指定が途中で切れる。
        // 切れた色指定を外して訳し、付け直す（変異を選べない理由など）。1行だけの {{R|…}} もここで中身を引く。訳せなければ null
        private static string TranslateOpenColor(string line)
        {
            int opens = 0;
            int closes = 0;
            for (int i = 0; i + 1 < line.Length; i++)
            {
                if (line[i] == '{' && line[i + 1] == '{') { opens++; i++; }
                else if (line[i] == '}' && line[i + 1] == '}') { closes++; i++; }
            }
            int start = 0;
            int end = line.Length;
            if (opens >= closes && line.StartsWith("{{", StringComparison.Ordinal))
            {
                int bar = line.IndexOf('|');
                if (bar < 3 || bar > 16)
                {
                    return null;
                }
                start = bar + 1;
            }
            if (closes >= opens && closes > 0 && line.EndsWith("}}", StringComparison.Ordinal))
            {
                end -= 2;
            }
            // 囲みが1組で、全体を囲むか、片方だけのものに限る
            if (opens > 1 || closes > 1 || start == 0 && end == line.Length || end <= start || opens == closes && (start == 0 || end == line.Length))
            {
                return null;
            }
            string inner = line.Substring(start, end - start);
            string ja = TranslateLine(inner);
            return ReferenceEquals(ja, inner) || ja == inner ? null : line.Substring(0, start) + ja + line.Substring(end);
        }

        // 1行を訳す。訳せなければ同じ参照を返す
        private static string TranslateLine(string line)
        {
            if (line.Length == 0 || line.Length > 600)
            {
                return line;
            }
            string cached;
            // 説明文はゲーム側のスレッドでも訳すので、読み書きを守る
            lock (lineCache)
            {
                if (lineCache.TryGetValue(line, out cached))
                {
                    return cached ?? line;
                }
            }
            string result = null;
            string exact;
            if (table.TryGetValue(line, out exact))
            {
                result = exact;
            }
            else
            {
                List<string> values;
                string key = Templatize(line, out values);
                string ja;
                if (values.Count > 0 && templates.TryGetValue(key, out ja))
                {
                    StringBuilder sb = new StringBuilder(ja);
                    for (int i = 0; i < values.Count; i++)
                    {
                        sb.Replace("<#" + i + ">", values[i]);
                    }
                    result = sb.ToString();
                }
                else if (values.Count == 0 && templates.TryGetValue(line, out ja))
                {
                    result = ja;
                }
                else if ((result = TemplateWithoutColor(line)) != null)
                {
                    // 行全体に色が付いている文（"&G+12% to natural healing rate" など）
                }
                else if (HasLatinWord(line) || line.StartsWith("{{y|:}} ", StringComparison.Ordinal))
                {
                    // 名前や数値が入る文（メッセージ・ポップアップなど）は正規表現のパターンで
                    // （「{{y|:}} 」は MOD の構成が違うときの窓の一覧の行頭。MOD の名前が日本語だけでも「・」に直す）
                    result = MessageTranslation.MatchPatterns(line);
                }
                // 訳文の中に差し込まれた数値の単位（「10 rounds続く」など）
                if (result == null && line.IndexOf(" round", StringComparison.Ordinal) > 0 && JapaneseWrap.HasJapanese(line))
                {
                    string r = RoundUnit.Replace(line, "$1ラウンド");
                    if (r != line)
                    {
                        result = r;
                    }
                }
            }
            if (result == null)
            {
                result = TranslateOpenColor(line);
            }
            string site = SiteNames.Fix(result ?? line);
            if (site != (result ?? line))
            {
                result = site;
            }
            // 食べ物の感想は、文末が英語の「.!?」でないと「.」が足される（Food.cs）。「苦い。.」の余分な「.」を取る
            string end = result ?? line;
            if (end.EndsWith("。.", StringComparison.Ordinal) || end.EndsWith("！.", StringComparison.Ordinal) || end.EndsWith("？.", StringComparison.Ordinal))
            {
                result = end.Substring(0, end.Length - 1);
            }
            lock (lineCache)
            {
                if (lineCache.Count > 8192)
                {
                    lineCache.Clear();
                }
                lineCache[line] = result;
            }
            return result ?? line;
        }

        // 先頭の &X ^X や、全体を囲む {{X|...}} を外して型を引く。当たらなければ null
        private static string TemplateWithoutColor(string line)
        {
            int start = 0;
            while (start + 1 < line.Length && (line[start] == '&' || line[start] == '^') && line[start + 1] != line[start])
            {
                start += 2;
            }
            string prefix = line.Substring(0, start);
            string inner = line.Substring(start);
            string suffix = "";
            if (inner.StartsWith("{{") && inner.EndsWith("}}"))
            {
                int bar = inner.IndexOf('|');
                if (bar > 2 && bar < 12 && inner.IndexOf("{{", 2, StringComparison.Ordinal) < 0)
                {
                    prefix += inner.Substring(0, bar + 1);
                    inner = inner.Substring(bar + 1, inner.Length - bar - 3);
                    suffix = "}}";
                }
            }
            if (inner.Length == line.Length)
            {
                return null;
            }
            List<string> values;
            string key = Templatize(inner, out values);
            string ja;
            if (!templates.TryGetValue(values.Count > 0 ? key : inner, out ja) && !table.TryGetValue(inner, out ja))
            {
                return null;
            }
            StringBuilder sb = new StringBuilder(ja);
            for (int i = 0; i < values.Count; i++)
            {
                sb.Replace("<#" + i + ">", values[i]);
            }
            return prefix + sb + suffix;
        }

        private static readonly System.Text.RegularExpressions.Regex RoundUnit = new System.Text.RegularExpressions.Regex(
            @"(\d(?:\}\})?) rounds?(?![A-Za-z])", System.Text.RegularExpressions.RegexOptions.CultureInvariant);

        // 英単語（英字2文字以上の連なり）を含むか。日本語だけの文にはパターンを当てない
        private static bool HasLatinWord(string s)
        {
            int run = 0;
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'))
                {
                    if (++run >= 2) return true;
                }
                else
                {
                    run = 0;
                }
            }
            return false;
        }

        // 数値・ダイス表記（例: 9, 1d4+1, -2, 25%, 1.5）を <#0> <#1> … に置き換える
        public static string Templatize(string line, out List<string> values)
        {
            values = new List<string>();
            StringBuilder sb = new StringBuilder(line.Length);
            int i = 0;
            while (i < line.Length)
            {
                char c = line[i];
                bool signed = (c == '+' || c == '-') && i + 1 < line.Length && char.IsDigit(line[i + 1])
                    && (i == 0 || !char.IsLetterOrDigit(line[i - 1]));
                if ((char.IsDigit(c) && (i == 0 || !char.IsLetter(line[i - 1]))) || signed)
                {
                    int start = i;
                    if (signed)
                    {
                        i++;
                    }
                    while (i < line.Length && char.IsDigit(line[i])) i++;
                    if (i + 1 < line.Length && line[i] == '.' && char.IsDigit(line[i + 1]))
                    {
                        i++;
                        while (i < line.Length && char.IsDigit(line[i])) i++;
                    }
                    if (i + 1 < line.Length && line[i] == 'd' && char.IsDigit(line[i + 1]))
                    {
                        i++;
                        while (i < line.Length && char.IsDigit(line[i])) i++;
                        if (i + 1 < line.Length && (line[i] == '+' || line[i] == '-') && char.IsDigit(line[i + 1]))
                        {
                            i++;
                            while (i < line.Length && char.IsDigit(line[i])) i++;
                        }
                    }
                    if (i < line.Length && line[i] == '%')
                    {
                        i++;
                    }
                    sb.Append("<#").Append(values.Count).Append('>');
                    values.Add(line.Substring(start, i - start));
                    continue;
                }
                sb.Append(c);
                i++;
            }
            return sb.ToString();
        }
    }

    [HarmonyPatch(typeof(UITextSkin), nameof(UITextSkin.SetText))]
    public static class UITextSkinSetTextPatch
    {
        // 訳してから元の処理に渡すので、「同じ文字なら何もしない」判定がそのまま効く
        public static void Prefix(ref string text)
        {
            text = UITranslation.Translate(text);
        }
    }

    // タイトル画面の項目（New Game など）は UITextSkin ではなく Unity の Text に直接書かれる
    [HarmonyPatch(typeof(MainMenuRow), nameof(MainMenuRow.setData))]
    public static class MainMenuRowPatch
    {
        public static void Postfix(MainMenuRow __instance)
        {
            try
            {
                if (__instance.text != null)
                {
                    __instance.text.text = UITranslation.Translate(__instance.text.text);
                }
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] タイトル画面の翻訳エラー: " + ex);
            }
        }
    }

    // 物の説明の小窓（装備の比較・取引・見回し）。経路によっては色指定が別の形式に変換されてから表示に渡り、
    // 表示の直前では訳せないので、説明文を作った時点で訳す
    [HarmonyPatch(typeof(Look), nameof(Look.GenerateTooltipInformation))]
    public static class TooltipInformationPatch
    {
        public static void Postfix(ref Look.TooltipInformation __result)
        {
            try
            {
                __result.LongDescription = UITranslation.Translate(__result.LongDescription);
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 説明の小窓の翻訳エラー: " + ex);
            }
        }
    }

    [HarmonyPatch(typeof(UITextSkin), nameof(UITextSkin.Apply))]
    public static class UITextSkinApplyPatch
    {
        // 画面部品にあらかじめ書かれている見出しなど、SetText を通らない文字用
        public static void Prefix(UITextSkin __instance)
        {
            __instance.text = UITranslation.Translate(__instance.text);
            StopCountingColorTags(__instance);
        }

        // 「周囲の物」などの小窓は、色指定を <color=#…> に変えた文を渡す。ゲームの折り返し（72文字）はこのタグも
        // 文字数に数えるので、色の多い名前が数文字ごとに改行される。小窓は TextMeshPro が枠の幅で折り返すので、
        // 文字数での折り返しは止めて、そちらに任せる
        private static void StopCountingColorTags(UITextSkin skin)
        {
            if (skin.useBlockWrap && Japanese.Active && skin.text != null
                && skin.text.IndexOf("<color=#", StringComparison.Ordinal) >= 0
                && skin.GetComponentInParent<ModelShark.TooltipStyle>(true) != null)
            {
                skin.useBlockWrap = false;
            }
        }
    }
    internal static class JapaneseWrap
    {
        // 日本語を含み、limit 文字以上ある行があるか。
        // ゲームの折り返しは文字数で数えるので、幅の広い日本語が入ると、ゲームが改行を入れたうえで
        // TextMeshPro がさらに幅で折り返し、改行が二重になる。そういう行があれば TextMeshPro の折り返しだけに任せる
        public static bool HasLongJapaneseLine(string s, int limit)
        {
            if (string.IsNullOrEmpty(s) || s.Length < limit)
            {
                return false;
            }
            int len = 0;
            bool ja = false;
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if (c == '\n')
                {
                    len = 0;
                    ja = false;
                    continue;
                }
                len++;
                if (c >= '　')
                {
                    ja = true;
                }
                if (ja && len >= limit)
                {
                    return true;
                }
            }
            return false;
        }

        private static bool IsKatakana(char c)
        {
            // ァ〜ヺ・ー（・ と ー も語の一部として扱う）
            return c >= 'ァ' && c <= 'ー';
        }

        // 2〜16文字のカタカナ語を <nobr>…</nobr> で囲む。囲むものがなければ同じ参照を返す
        public static string KeepKatakanaWords(string s)
        {
            if (string.IsNullOrEmpty(s) || s.IndexOf("<nobr>", StringComparison.Ordinal) >= 0)
            {
                return s;
            }
            string cached;
            if (nobrCache.TryGetValue(s, out cached))
            {
                return cached ?? s;
            }
            string result = AddNoBreak(s);
            if (nobrCache.Count > 4096)
            {
                nobrCache.Clear();
            }
            nobrCache[s] = ReferenceEquals(result, s) ? null : result;
            return result;
        }

        private static readonly Dictionary<string, string> nobrCache = new Dictionary<string, string>(StringComparer.Ordinal);

        private static string AddNoBreak(string s)
        {
            StringBuilder sb = null;
            int copied = 0;
            int i = 0;
            while (i < s.Length)
            {
                // {{シェーダー|…}} の中に <nobr> を入れると、文字ごとに色を変えるシェーダーがタグの文字にも
                // 色を付けてタグが壊れ、「<nobr>」がそのまま表示される。ブロックの中には入れず、
                // 中身が1つのカタカナ語ならブロックの外側ごと囲む
                if (s[i] == '{' && i + 1 < s.Length && s[i + 1] == '{')
                {
                    int blockEnd = FindMarkupEnd(s, i);
                    if (blockEnd < 0)
                    {
                        break;
                    }
                    if (IsSingleKatakanaWordBlock(s, i, blockEnd))
                    {
                        if (sb == null)
                        {
                            sb = new StringBuilder(s.Length + 32);
                        }
                        sb.Append(s, copied, i - copied).Append("<nobr>").Append(s, i, blockEnd - i).Append("</nobr>");
                        copied = blockEnd;
                    }
                    i = blockEnd;
                    continue;
                }
                if (!IsKatakana(s[i]))
                {
                    i++;
                    continue;
                }
                int start = i;
                while (i < s.Length && IsKatakana(s[i]))
                {
                    i++;
                }
                // 先頭の ・ は語の区切りなので外す
                while (start < i && s[start] == '・')
                {
                    start++;
                }
                int len = i - start;
                if (len < 2 || len > 16)
                {
                    continue;
                }
                if (sb == null)
                {
                    sb = new StringBuilder(s.Length + 32);
                }
                sb.Append(s, copied, start - copied).Append("<nobr>").Append(s, start, len).Append("</nobr>");
                copied = i;
            }
            if (sb == null)
            {
                return s;
            }
            sb.Append(s, copied, s.Length - copied);
            return sb.ToString();
        }

        // start の "{{" に対応する "}}" の直後の位置。閉じていなければ -1
        private static int FindMarkupEnd(string s, int start)
        {
            int depth = 0;
            int i = start;
            while (i + 1 < s.Length)
            {
                if (s[i] == '{' && s[i + 1] == '{')
                {
                    depth++;
                    i += 2;
                }
                else if (s[i] == '}' && s[i + 1] == '}')
                {
                    depth--;
                    i += 2;
                    if (depth == 0)
                    {
                        return i;
                    }
                }
                else
                {
                    i++;
                }
            }
            return -1;
        }

        // {{X|カタカナ語}} の形（入れ子なし、中身が2〜16文字のカタカナだけ）か
        private static bool IsSingleKatakanaWordBlock(string s, int start, int end)
        {
            int pipe = s.IndexOf('|', start + 2, end - 2 - (start + 2));
            if (pipe < 0)
            {
                return false;
            }
            int len = end - 2 - (pipe + 1);
            if (len < 2 || len > 16 || s[pipe + 1] == '・')
            {
                return false;
            }
            for (int k = pipe + 1; k < end - 2; k++)
            {
                if (!IsKatakana(s[k]))
                {
                    return false;
                }
            }
            return true;
        }

        public static bool HasJapanese(string s)
        {
            for (int i = 0; i < s.Length; i++)
            {
                if (s[i] >= '぀')
                {
                    return true;
                }
            }
            return false;
        }

        // 空白・改行で区切った塊のうち、limit 文字以上で日本語を含むものがあるか
        public static bool HasLongJapaneseRun(string s, int limit)
        {
            if (string.IsNullOrEmpty(s) || s.Length < limit)
            {
                return false;
            }
            int len = 0;
            bool ja = false;
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if (c == ' ' || c == '\n')
                {
                    len = 0;
                    ja = false;
                    continue;
                }
                len++;
                if (c >= '　')
                {
                    ja = true;
                }
                if (ja && len >= limit)
                {
                    return true;
                }
            }
            return false;
        }
    }
}

namespace QudJPLang
{
    // メッセージログの日本語化。
    // メッセージがログに追加される瞬間（MessageQueue.AddPlayerMessage）に1回だけ、正規表現のパターンで訳す。
    // 表示のたびには何もしないので軽い。パターンは自作分（tools/ui-messages*.tsv をまとめた Data/ui-messages.tsv）。
    [HasModSensitiveStaticCache]
    public static class MessageTranslation
    {
        private struct Rule
        {
            public Regex Pattern;
            public string Template;
        }

        private static List<Rule> rules;

        [ModSensitiveCacheInit]
        public static void Load()
        {
            rules = null;
            try
            {
                string dir = UITranslation.ModDirectory();
                string path = dir == null ? null : Path.Combine(dir, "Data", "ui-messages.tsv");
                if (path == null || !File.Exists(path))
                {
                    return;
                }
                List<Rule> list = new List<Rule>();
                foreach (string line in File.ReadAllLines(path))
                {
                    if (line.Length == 0 || line[0] == '#')
                    {
                        continue;
                    }
                    int tab = line.IndexOf('\t');
                    if (tab <= 0)
                    {
                        continue;
                    }
                    try
                    {
                        list.Add(new Rule
                        {
                            Pattern = new Regex(line.Substring(0, tab), RegexOptions.CultureInvariant),
                            Template = Unescape(line.Substring(tab + 1))
                        });
                    }
                    catch (Exception)
                    {
                        // 壊れたパターンは読み飛ばす
                    }
                }
                rules = list;
                Debug.Log("[QudJPLang] メッセージのパターンを読み込みました: " + list.Count + " 件");
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] メッセージのパターンの読み込みエラー: " + ex);
            }
        }

        private static string Unescape(string s)
        {
            return s.IndexOf('\\') < 0 ? s : s.Replace("\\n", "\n").Replace("\\t", "\t");
        }

        // メッセージの訳: UI 辞書・型・パターンを順に試す（UITranslation.Translate が全部やる）
        public static string Translate(string message)
        {
            if (string.IsNullOrEmpty(message) || message.Length > 2000)
            {
                return message;
            }
            return UITranslation.Translate(message);
        }

        private static int depth;

        // 訳文の {0} {t0} {d0} などを、捕捉した部分（辞書にあれば訳したもの）に置き換える
        private static readonly Regex Slot = new Regex(@"\{[a-z]*(\d+)\}", RegexOptions.CultureInvariant);

        // 先頭の {{X| に対応する }} が文末のものか（中に別の色指定が入れ子になっていてもよい）
        private static bool ClosesAtEnd(string line, int from)
        {
            int depth = 1;
            for (int i = from; i < line.Length - 1; i++)
            {
                if (line[i] == '{' && line[i + 1] == '{')
                {
                    depth++;
                    i++;
                }
                else if (line[i] == '}' && line[i + 1] == '}')
                {
                    depth--;
                    i++;
                    if (depth == 0)
                    {
                        return i == line.Length - 1;
                    }
                }
            }
            return false;
        }

        // 名前の前に付く状態の形容詞（ゲームが状態異常に応じて付ける）
        private static readonly Dictionary<string, string> Adjectives = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            { "wet", "濡れた" }, { "flaming", "燃えている" }, { "frozen", "凍った" }, { "burning", "燃えている" },
            { "bloody", "血まみれの" }, { "slimy", "ぬめった" }, { "oily", "油まみれの" }, { "tarred", "タールまみれの" }, { "tarry", "タールまみれの" },
            { "salty", "塩まみれの" }, { "muddy", "泥まみれの" }, { "sticky", "べたついた" }, { "dazed", "朦朧とした" },
            { "stunned", "気絶した" }, { "confused", "混乱した" }, { "prone", "倒れた" },
        };

        private static readonly Regex AdjectiveHead = new Regex(@"^(?:\{\{[\w ]+\|)?([A-Za-z]+)(?:\}\})? ", RegexOptions.CultureInvariant);

        // 捕捉した名前を訳す。先頭の状態の形容詞（"wet 巨大ムカデ" など）は外して訳し、日本語で前に付け直す
        // 液体の名前。ゲームは「主な液体の名前」の前に「混ざっている液体の形容詞」を並べる（例: salty water）
        private static readonly Dictionary<string, string> LiquidNames = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            { "water", "水" }, { "fresh water", "真水" }, { "salt", "塩" }, { "acid", "酸" }, { "algae", "藻" },
            { "asphalt", "アスファルト" }, { "blood", "血" }, { "brain brine", "脳髄汁" }, { "cider", "サイダー" },
            { "cloning draught", "クローン薬液" }, { "convalessence", "コンヴァレッセンス" }, { "gel", "ゲル" },
            { "green goo", "緑のねば液" }, { "honey", "ハチミツ" }, { "ink", "インク" }, { "lava", "溶岩" },
            { "neutron flux", "中性子フラックス" }, { "oil", "油" }, { "black ooze", "黒い軟泥" },
            { "primordial soup", "原始スープ" }, { "putrescence", "腐敗液" }, { "sap", "樹液" }, { "slime", "スライム" },
            { "brown sludge", "茶色のヘドロ" }, { "sunslag", "サンスラグ" }, { "warm static", "ウォームスタティック" },
            { "molten wax", "溶けた蝋" }, { "wine", "ワイン" },
        };

        private static readonly Dictionary<string, string> LiquidAdjectives = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            { "acidic", "酸" }, { "algal", "藻" }, { "tarry", "タール" }, { "bloody", "血" }, { "nervous", "脳髄汁" },
            { "spiced", "サイダー" }, { "homogenized", "クローン薬液" }, { "luminous", "コンヴァレッセンス" }, { "unctuous", "ゲル" },
            { "gooey", "ねば液" }, { "honeyed", "ハチミツ" }, { "inky", "インク" }, { "magmatic", "溶岩" },
            { "neutronic", "中性子" }, { "oily", "油" }, { "oozing", "黒い軟泥" }, { "soupy", "原始スープ" },
            { "putrid", "腐敗液" }, { "salty", "塩" }, { "brackish", "塩" }, { "sugary", "樹液" }, { "slimy", "スライム" },
            { "sludgy", "ヘドロ" }, { "radiant", "サンスラグ" }, { "entropic", "ウォームスタティック" }, { "waxen", "蝋" },
            { "lush", "ワイン" }, { "dilute", "水" },
        };

        private static readonly Regex ColorMarkup = new Regex(@"\{\{[^|{}]+\|([^{}]*)\}\}", RegexOptions.CultureInvariant);

        // "salty water" → "塩まじりの水"。知らない語があれば null
        private static string TranslateLiquid(string phrase)
        {
            string plain = ColorMarkup.Replace(phrase, "$1").Trim();
            string[] words = plain.Split(' ');
            int nameStart = -1;
            string name = null;
            for (int n = Math.Min(2, words.Length); n >= 1 && name == null; n--)
            {
                string tail = string.Join(" ", words, words.Length - n, n);
                if (LiquidNames.TryGetValue(tail, out name))
                {
                    nameStart = words.Length - n;
                }
            }
            if (name == null)
            {
                return null;
            }
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < nameStart; i++)
            {
                string adj;
                if (!LiquidAdjectives.TryGetValue(words[i], out adj))
                {
                    return null;
                }
                sb.Append(adj).Append(i + 1 < nameStart ? "と" : "まじりの");
            }
            return sb.Append(name).ToString();
        }

        // 「水たまり of salty water」→「水たまり（塩まじりの水）」
        private static readonly Regex PoolOf = new Regex(@"^(.*[^\x00-\x7F].*?) of (.+)$", RegexOptions.CultureInvariant);

        private static string TranslatePool(string v)
        {
            Match m = PoolOf.Match(v);
            if (!m.Success)
            {
                return null;
            }
            string liquid = TranslateLiquid(m.Groups[2].Value);
            return liquid == null ? null : m.Groups[1].Value + "（" + liquid + "）";
        }

        private static readonly Regex ListSeparator = new Regex(@",\s*(?:and\s+)?|\s+and\s+", RegexOptions.CultureInvariant);

        private static readonly Regex Article = new Regex(@"^(?:[Aa]n?|[Tt]he|[Ss]ome|[Yy]our) ", RegexOptions.CultureInvariant);

        // 「A X, a Y, and a Z」のような名前の一覧を「X、Y、Z」にする。どの項目にも日本語が入っているときだけ
        private static string TranslateList(string v)
        {
            if (v.IndexOf(',') < 0 && v.IndexOf(" and ", StringComparison.Ordinal) < 0)
            {
                return null;
            }
            string[] items = ListSeparator.Split(v);
            if (items.Length < 2)
            {
                return null;
            }
            for (int i = 0; i < items.Length; i++)
            {
                string item = Article.Replace(items[i].Trim(), "");
                if (item.Length == 0 || !JapaneseWrap.HasJapanese(item))
                {
                    return null;
                }
                items[i] = TranslateName(item);
            }
            return string.Join("、", items);
        }

        private static string TranslateName(string v)
        {
            string t = UITranslation.Translate(v);
            if (!ReferenceEquals(t, v))
            {
                return t;
            }
            string list = TranslateList(v);
            if (list != null)
            {
                return list;
            }
            // 「The サルヴ インジェクター」のように、日本語の名前の前に残った冠詞は外す
            Match art = Article.Match(v);
            if (art.Success && art.Length < v.Length && JapaneseWrap.HasJapanese(v))
            {
                return TranslateName(v.Substring(art.Length));
            }
            string pool = TranslatePool(v);
            if (pool != null)
            {
                return pool;
            }
            string liquid = TranslateLiquid(v);
            if (liquid != null)
            {
                return liquid;
            }
            StringBuilder prefix = null;
            string rest = v;
            for (int n = 0; n < 4; n++)
            {
                Match m = AdjectiveHead.Match(rest);
                string ja;
                if (!m.Success || m.Length >= rest.Length || !Adjectives.TryGetValue(m.Groups[1].Value, out ja))
                {
                    break;
                }
                (prefix ?? (prefix = new StringBuilder())).Append(ja);
                rest = rest.Substring(m.Length);
            }
            return prefix == null ? v : prefix.Append(UITranslation.Translate(rest)).ToString();
        }

        // 1行の文をパターンで訳す。当たらなければ null。
        // 色指定（先頭の &X ^X や、全体を囲む {{X|...}}）は外して照合し、訳文に付け直す
        public static string MatchPatterns(string line)
        {
            List<Rule> list = rules;
            if (list == null || line.Length < 4 || depth > 2)
            {
                return null;
            }
            int start = 0;
            while (start + 1 < line.Length && (line[start] == '&' || line[start] == '^') && line[start + 1] != line[start])
            {
                start += 2;
            }
            if (start > 0)
            {
                string inner = MatchPatterns(line.Substring(start));
                return inner == null ? null : line.Substring(0, start) + inner;
            }
            if (line.StartsWith("{{") && line.EndsWith("}}"))
            {
                int bar = line.IndexOf('|');
                if (bar > 2 && bar < 12 && ClosesAtEnd(line, bar + 1))
                {
                    string inner = MatchPatterns(line.Substring(bar + 1, line.Length - bar - 3));
                    return inner == null ? null : line.Substring(0, bar + 1) + inner + "}}";
                }
            }
            depth++;
            try
            {
                // 「〇〇 takes 5 damage from …」は原因の表で組み立てる（ほかの型に途中だけ当たるのを防ぐため先に試す）
                if (line.IndexOf(" damage", StringComparison.Ordinal) > 0)
                {
                    string damage = DamageMessage.Translate(line, TranslateName);
                    if (damage != null)
                    {
                        return damage;
                    }
                }
                string death = DeathText.Translate(line, TranslateName);
                if (death != null)
                {
                    return death;
                }
                string severed = BodyPartNames.SeveredDescription(line);
                if (severed != null)
                {
                    return severed;
                }
                for (int i = 0; i < list.Count; i++)
                {
                    Match m = list[i].Pattern.Match(line);
                    if (!m.Success)
                    {
                        continue;
                    }
                    string[] values = new string[m.Groups.Count - 1];
                    for (int g = 1; g < m.Groups.Count; g++)
                    {
                        // 名前などの部分も、辞書にあれば訳す
                        string v = m.Groups[g].Value;
                        if (v == "You" || v == "you")
                        {
                            values[g - 1] = "あなた";
                            continue;
                        }
                        values[g - 1] = v.Length < line.Length ? TranslateName(v) : v;
                    }
                    return Slot.Replace(list[i].Template, s =>
                    {
                        int n = int.Parse(s.Groups[1].Value);
                        return n < values.Length ? values[n] : s.Value;
                    });
                }
                return null;
            }
            finally
            {
                depth--;
            }
        }
    }

    // ポップアップの本文。表示側で折り返し（改行）が入る前に、行ごとに訳す
    [HarmonyPatch(typeof(XRL.UI.Popup), nameof(XRL.UI.Popup.WaitNewPopupMessage))]
    public static class PopupMessagePatch
    {
        public static void Prefix(ref string message)
        {
            try
            {
                message = MessageTranslation.Translate(message);
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] ポップアップの翻訳エラー: " + ex);
            }
        }
    }

    // Popup.Show / ShowYesNo / ShowBlock などの入口。これらは色指定 {{X|...}} を &X 形式に変換してから表示側に渡すので、
    // 変換される前（入口）で訳す。引数 Message（文字列）を持つ Popup のメソッドすべてが対象。
    [HarmonyPatch]
    public static class PopupEntryPatch
    {
        public static bool Prepare()
        {
            return System.Linq.Enumerable.Any(TargetMethods());
        }

        public static IEnumerable<MethodBase> TargetMethods()
        {
            foreach (MethodInfo m in typeof(XRL.UI.Popup).GetMethods(BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly))
            {
                if (m.IsGenericMethodDefinition || m.Name.StartsWith("Render") || m.Name == nameof(XRL.UI.Popup.WaitNewPopupMessage))
                {
                    continue;
                }
                ParameterInfo[] ps = m.GetParameters();
                for (int i = 0; i < ps.Length; i++)
                {
                    if (ps[i].Name == "Message" && ps[i].ParameterType == typeof(string))
                    {
                        yield return m;
                        break;
                    }
                }
            }
        }

        // 対象はどれも引数名が Message（string）なので、名前で受け取って書き換えられる
        public static void Prefix(ref string Message)
        {
            try
            {
                Message = MessageTranslation.Translate(Message);
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] ポップアップの翻訳エラー: " + ex);
            }
        }
    }

    // ポップアップの幅は本文の幅で決まる。日本語は短く収まるので、「食事をとった。」のような短い文だと
    // 枠の飾りより狭くなって枠が崩れる。開いたときに1回だけ、本文の最小幅を確保する
    [HarmonyPatch(typeof(Qud.UI.PopupMessage), nameof(Qud.UI.PopupMessage.SizeContentToWidth))]
    public static class PopupMinWidthPatch
    {
        private const float MinWidth = 360f;

        public static void Postfix(Qud.UI.PopupMessage __instance)
        {
            try
            {
                UnityEngine.UI.LayoutElement le = __instance.Message?.GetComponent<UnityEngine.UI.LayoutElement>();
                if (le == null || __instance.Message.text == "{{y|}}" || le.minWidth >= MinWidth)
                {
                    return;
                }
                le.minWidth = MinWidth;
                UnityEngine.UI.LayoutRebuilder.ForceRebuildLayoutImmediate(__instance.transform as RectTransform);
                __instance.ClampPopupPosition();
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] ポップアップの幅の調整エラー: " + ex);
            }
        }
    }

    // 選択肢のポップアップ（Esc メニュー、たき火のメニューなど）。見出し・本文・選択肢をまとめて訳す
    [HarmonyPatch]
    public static class PopupOptionsPatch
    {
        public static bool Prepare()
        {
            return System.Linq.Enumerable.Any(TargetMethods());
        }

        public static IEnumerable<MethodBase> TargetMethods()
        {
            // null を返すと Harmony が例外を投げて MOD のパッチ全体が止まるので、見つかったものだけ返す
            Type t = typeof(XRL.UI.Popup);
            foreach (string name in new[] { nameof(XRL.UI.Popup.PickOption), nameof(XRL.UI.Popup.PickOptionAsync), nameof(XRL.UI.Popup.PickSeveral) })
            {
                MethodInfo m = AccessTools.Method(t, name);
                if (m != null)
                {
                    yield return m;
                }
            }
        }

        // アイテムの操作メニューは "{{hotkey|d}}rop" のようにキーの色付けが単語の中に入っている。
        // そのままでは辞書に当たらないので、色付けを外して引き、訳があればそれを使う（キーは左の [d] に出る）
        private static readonly Regex Hotkey = new Regex(@"\{\{hotkey\|(.)\}\}", RegexOptions.CultureInvariant);

        private static string TranslateOption(string s)
        {
            string t = MessageTranslation.Translate(s);
            if (!ReferenceEquals(t, s) || s == null || s.IndexOf("{{hotkey|", StringComparison.Ordinal) < 0)
            {
                return t;
            }
            string plain = Hotkey.Replace(s, "$1");
            string ja = MessageTranslation.Translate(plain);
            if (ja != plain)
            {
                return ja;
            }
            // キーが大文字のとき（"mark {{hotkey|I}}mportant"）は小文字に戻して引く
            string lower = Hotkey.Replace(s, m => m.Groups[1].Value.ToLowerInvariant());
            ja = MessageTranslation.Translate(lower);
            return ja != lower ? ja : s;
        }

        public static void Prefix(ref string Title, ref string Intro, ref IReadOnlyList<string> Options)
        {
            try
            {
                Title = MessageTranslation.Translate(Title);
                Intro = MessageTranslation.Translate(Intro);
                if (Options != null && Options.Count > 0)
                {
                    string[] translated = new string[Options.Count];
                    bool changed = false;
                    for (int i = 0; i < translated.Length; i++)
                    {
                        translated[i] = TranslateOption(Options[i]);
                        changed |= !ReferenceEquals(translated[i], Options[i]);
                    }
                    if (changed)
                    {
                        Options = translated;
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 選択肢の翻訳エラー: " + ex);
            }
        }
    }

    [HarmonyPatch(typeof(MessageQueue), nameof(MessageQueue.AddPlayerMessage), new Type[] { typeof(string), typeof(string), typeof(bool) })]
    public static class AddPlayerMessagePatch
    {
        public static void Prefix(ref string Message)
        {
            try
            {
                Message = MessageTranslation.Translate(Message);
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] メッセージの翻訳エラー: " + ex);
            }
        }
    }
}
