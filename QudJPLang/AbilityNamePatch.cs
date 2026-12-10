// アビリティ名の訳。
// 能力の名前はアビリティを得たときに英語のままキャラクターに保存され（ActivatedAbilityEntry.DisplayName）、
// 一部はコードに直接書かれている（Scrounge・Night Vision など）。保存された名前は書き換えず、
// 表示に使う変数 =ability.name=（アビリティ欄・管理画面）を出すときだけ UI 辞書で訳す。
// 名前を書き換えないので、言語を英語に戻せば英語で表示される。
using System;
using HarmonyLib;
using UnityEngine;
using XRL.World.Parts;
using XRL.World.Text.Delegates;

namespace QudJPLang
{
    [HarmonyPatch(typeof(AbilitiesReplacers), nameof(AbilitiesReplacers.Name))]
    public static class AbilityNameReplacerPatch
    {
        public static bool Prefix(VariableContext Context, ActivatedAbilityEntry Ability)
        {
            try
            {
                if (!Japanese.Active || Ability == null || string.IsNullOrEmpty(Ability.DisplayName))
                {
                    return true;
                }
                Context.Value.Append(UITranslation.Translate(Ability.DisplayName));
                return false;
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] アビリティ名の翻訳エラー: " + ex);
                return true;
            }
        }
    }
}
