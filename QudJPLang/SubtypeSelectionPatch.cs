using System.Collections.Generic;
using HarmonyLib;
using XRL;
using XRL.CharacterBuilds.Qud;
using XRL.UI.Framework;

namespace QudJPLang
{
    // 12-18 のパッチで遺伝型の読み込みが Blueprint 方式になり、遺伝型の中の <subtypes>（SubtypeSelection）は
    // Name を `new` で隠しているため、TryFindByName（基底の Name で比べる）で既存のものが見つからない。
    // そのため日本語ファイルの <subtypes Name="Callings" Title="人型の職能"> が重ならずに新しい選択肢として足され、
    // 人型の職能が Native 扱いで 1 ページ目に並び、元の「Humanoid Callings」も英語のまま残っていた。
    // ここで後から足された同名の選択肢を元のものへ統合する（Title と上書き subtype の DisplayName を移す）。
    // また遺伝型の中の上書き subtype（<subtype Name="Wild Animal" Tile=..>）は DisplayName が無いと Name が
    // そのまま表示名になるので、その場合は職能クラス側の subtype の表示名（訳されたもの）を使う。
    public static class SubtypeSelectionFix
    {
        public static void Fix(GenotypeEntry genotype)
        {
            List<GenotypeEntry.SubtypeSelection> list = genotype?.Subtypes;
            if (list == null)
            {
                return;
            }
            for (int i = list.Count - 1; i > 0; i--)
            {
                GenotypeEntry.SubtypeSelection dup = list[i];
                int j = list.FindIndex(s => s.Name == dup.Name);
                if (j < 0 || j >= i)
                {
                    continue;
                }
                GenotypeEntry.SubtypeSelection first = list[j];
                if (!string.IsNullOrEmpty(dup.Title))
                {
                    first.Title = dup.Title;
                }
                foreach (SubtypeEntry o in dup.Overrides)
                {
                    if (string.IsNullOrEmpty(o.BaseDisplayName) || o.BaseDisplayName == o.Name)
                    {
                        continue;
                    }
                    SubtypeEntry target = first.Overrides.Find(x => x.Name == o.Name);
                    if (target != null)
                    {
                        target.BaseDisplayName = o.BaseDisplayName;
                    }
                }
                list.RemoveAt(i);
            }
            foreach (GenotypeEntry.SubtypeSelection s in list)
            {
                SubtypeClass cls = s.Class;
                if (cls == null || s.Overrides == null)
                {
                    continue;
                }
                foreach (SubtypeEntry o in s.Overrides)
                {
                    if (o.BaseDisplayName != null && o.BaseDisplayName != o.Name)
                    {
                        continue;
                    }
                    SubtypeEntry baseEntry = cls.GetSubtype(o.Name);
                    if (baseEntry != null && !string.IsNullOrEmpty(baseEntry.BaseDisplayName))
                    {
                        o.BaseDisplayName = baseEntry.BaseDisplayName;
                    }
                }
            }
        }

        public static void FixAll()
        {
            if (GenotypeFactory.Genotypes == null)
            {
                return;
            }
            foreach (GenotypeEntry g in GenotypeFactory.Genotypes)
            {
                Fix(g);
            }
        }
    }

    [HarmonyPatch(typeof(GenotypeFactory), nameof(GenotypeFactory.Load))]
    public static class GenotypeFactoryLoadSubtypeFixPatch
    {
        public static void Postfix()
        {
            SubtypeSelectionFix.FixAll();
        }
    }

    // 工場の読み込みが MOD のパッチより先に済んでいる場合に備えて、職能の画面を組み立てる直前にも直す（何度呼んでも同じ結果）
    [HarmonyPatch(typeof(QudSubtypeModule), nameof(QudSubtypeModule.PopulateOverrides))]
    public static class SubtypeModulePopulateOverridesPatch
    {
        public static void Prefix(QudSubtypeModule __instance)
        {
            SubtypeSelectionFix.Fix(__instance?.builder?.GetModule<QudGenotypeModule>()?.data?.Entry);
        }
    }

    // 「人型の職能」を選ぶ項目の説明 "Choose from humanoid callings." はコードに直に書かれている
    [HarmonyPatch(typeof(QudSubtypeModule), nameof(QudSubtypeModule.ChoiceFromSelection))]
    public static class SubtypeChoiceFromSelectionPatch
    {
        public static void Postfix(ChoiceWithColorIcon __result)
        {
            if (__result == null || !Japanese.Active || string.IsNullOrEmpty(__result.Title))
            {
                return;
            }
            __result.Description = __result.Title + "から選ぶ。";
        }
    }
}
