using System;
using System.Collections.Generic;
using System.Reflection;
using System.Text;
using HarmonyLib;
using UnityEngine;
using XRL.World.Text;
using XRL.World.Text.Delegates;

namespace QudJPLang
{
    // 墓碑・骨壺・銘板の枠。ゲームは1行を 31 文字と数えて枠を描き、空白のある所でだけ折り返す。
    // 日本語は1文字が半角5/3 文字ぶんあり、空白も無いので、行が枠からはみ出して右の線がずれる。
    // 枠を描く前に見た目の幅で折り返し、描いた後に左右の余白を、はみ出す幅だけ減らす。
    // 全角 3 文字が半角 5 文字とちょうど同じ幅なので、全角の数が 3 の倍数になるように全角の空白を足して端数をなくす。
    [HarmonyPatch]
    public static class InscriptionBoxPatch
    {
        private const char NBSP = '\u00A0';
        private const char WideSpace = '\u3000';

        // 枠の中の幅は半角 31。文章は半角 25 くらいで折る（全角 15 文字）
        private const int Columns = 15;

        private static readonly string[] Names = { "Tombstone", "TombstoneRebekah", "VaryPlaque", "Urn" };

        public static IEnumerable<MethodBase> TargetMethods()
        {
            foreach (string name in Names)
            {
                MethodInfo method = AccessTools.Method(typeof(PostProcessors), name);
                if (method != null)
                {
                    yield return method;
                }
            }
        }

        public static bool Prepare()
        {
            foreach (MethodBase method in TargetMethods())
            {
                return true;
            }
            return false;
        }

        public static void Prefix(VariableContext Context, out bool __state)
        {
            __state = false;
            try
            {
                string text = Context.Value.ToString();
                if (!Japanese.Active || !TranslatorJapanese.HasCJK(text))
                {
                    return;
                }
                Context.Value.Clear().Append(BookWrap.Wrap(text, Columns));
                __state = true;
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 銘文の折り返しのエラー: " + ex);
            }
        }

        public static void Postfix(VariableContext Context, bool __state)
        {
            if (!__state)
            {
                return;
            }
            try
            {
                string[] lines = Context.Value.ToString().Split('\n');
                for (int i = 0; i < lines.Length; i++)
                {
                    lines[i] = Narrow(lines[i]);
                }
                Context.Value.Clear().Append(string.Join("\n", lines));
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 銘文の枠のエラー: " + ex);
            }
        }

        // 日本語が半角より広いぶんだけ、文の左右の余白を減らす
        internal static string Narrow(string line)
        {
            int first = -1;
            int last = -1;
            int wide = 0;
            for (int i = 0; i < line.Length; i++)
            {
                if (TranslatorJapanese.IsCJK(line[i]))
                {
                    wide++;
                    first = first < 0 ? i : first;
                    last = i;
                }
            }
            if (wide == 0)
            {
                return line;
            }
            // 文の前後でいちばん近い余白のかたまり
            int leftEnd = line.LastIndexOf(NBSP, first);
            int rightStart = line.IndexOf(NBSP, last);
            int leftStart = leftEnd;
            while (leftStart > 0 && line[leftStart - 1] == NBSP)
            {
                leftStart--;
            }
            int rightEnd = rightStart;
            while (rightEnd >= 0 && rightEnd + 1 < line.Length && line[rightEnd + 1] == NBSP)
            {
                rightEnd++;
            }
            int leftRoom = leftEnd < 0 ? 0 : leftEnd - leftStart + 1;
            int rightRoom = rightStart < 0 ? 0 : rightEnd - rightStart + 1;
            int room = leftRoom + rightRoom;
            int pad = (3 - wide % 3) % 3;
            int cut = (wide + pad) * 5 / 3 - wide;
            if (cut > room)
            {
                // 余白が足りないほど長い行は、空白を足さずに減らせるだけ減らす
                pad = 0;
                cut = Math.Min(room, wide * 2 / 3);
            }
            int padLeft = pad / 2;
            int cutLeft = (int)Math.Round(wide / 3.0 + padLeft * 5 / 3.0);
            cutLeft = Math.Max(cut - rightRoom, Math.Min(Math.Min(leftRoom, cut), cutLeft));
            int cutRight = cut - cutLeft;
            StringBuilder sb = new StringBuilder(line);
            if (rightRoom > 0)
            {
                sb.Remove(rightStart, cutRight).Insert(rightStart, new string(WideSpace, pad - padLeft));
            }
            if (leftRoom > 0)
            {
                sb.Remove(leftStart, cutLeft).Insert(leftStart, new string(WideSpace, padLeft));
            }
            return sb.ToString();
        }
    }
}
