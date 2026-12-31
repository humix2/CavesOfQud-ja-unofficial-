// 「仕事はないか」と聞いたときの、クエストをくれる人への道案内（=subject.listDirectionsTo#questGivers=）。
// ゲームは「名前, in his hut, to the northeast」の順に組み立てるので、訳文の助詞が方角の後ろに付いて
// 「Yr Neqahiqerd，北東にを探して…」となり、名前も呼びかけに見える。
// 日本語では場所を名前の前に置き、「北東にいる〇〇」の形にする。
using System;
using System.Collections.Generic;
using System.Text;
using HarmonyLib;
using UnityEngine;
using XRL.World;
using XRL.World.Parts;
using XRL.World.Text.Delegates;
using GameObject = XRL.World.GameObject;

namespace QudJPLang
{
    [HarmonyPatch(typeof(ListReplacers), nameof(ListReplacers.ListDirectionsTo))]
    public static class DirectionsList
    {
        public static bool Prefix(VariableContext Context, GameObject Describer, IReadOnlyList<GameObject> Destinations)
        {
            try
            {
                if (!Japanese.Active || Describer == null || Destinations == null)
                {
                    return true;
                }
                StringBuilder sb = new StringBuilder();
                string last = null;
                for (int i = 0; i < Destinations.Count; i++)
                {
                    GameObject who = Destinations[i];
                    string dir = Describer.GetDirectionToward(who, General: true);
                    if (i > 0)
                    {
                        sb.Append("か、");
                    }
                    string name = "{{Y|" + who.GetDisplayName(Stripped: true, WithoutTitles: true, BaseOnly: true) + "}}";
                    sb.Append(Place(dir, dir == last, Landmark(who))).Append(name);
                    last = dir;
                }
                Context.Value.Append(sb.ToString());
                return false;
            }
            catch (Exception ex)
            {
                Debug.LogError("[QudJPLang] 道案内の組み立てエラー: " + ex);
                return true;
            }
        }

        // 「自分の小屋に」「アーガイブの作業場に」「ウォーターヴァイン畑のそばに」。目印がなければ null
        private static string Landmark(GameObject who)
        {
            IZoneLandmark mark = who.CurrentCell == null ? null : IZoneLandmark.GetBestFor(who.CurrentCell);
            if (mark == null)
            {
                return null;
            }
            string owner = null;
            if (mark.OwnerBlueprint == who.Blueprint || (who.HasID && mark.OwnerID == who.BaseID))
            {
                owner = "自分";
            }
            else
            {
                Zone zone = mark.ParentObject.CurrentZone;
                GameObject o = mark.OwnerID != 0 ? zone?.FindObjectByID(mark.OwnerID) : null;
                if (o == null && !string.IsNullOrEmpty(mark.OwnerBlueprint))
                {
                    o = zone?.FindObject(mark.OwnerBlueprint);
                }
                owner = o?.GetDisplayName(Stripped: true, WithoutTitles: true, Short: true);
            }
            return LandmarkText(owner, mark.GetDisplayName(), mark.Preposition);
        }

        internal static string LandmarkText(string owner, string name, string preposition)
        {
            return (string.IsNullOrEmpty(owner) ? "" : owner + "の") + name + (preposition == "by" ? "のそばに" : "に");
        }

        internal static string Place(string dir, bool same, string landmark)
        {
            string d = Compass(dir);
            if (landmark != null)
            {
                return (d == null ? "" : (same ? "同じく" : "") + d + "の") + landmark + "いる";
            }
            if (d == null)
            {
                return dir == "." ? "すぐそこにいる" : "";
            }
            return (same ? "同じく" : "") + d + "にいる";
        }

        private static string Compass(string dir)
        {
            switch (dir?.ToUpperInvariant())
            {
                case "N": return "北";
                case "NE": return "北東";
                case "E": return "東";
                case "SE": return "南東";
                case "S": return "南";
                case "SW": return "南西";
                case "W": return "西";
                case "NW": return "北西";
                case "U": return "上";
                case "D": return "下";
                case "?": return "どこか";
                default: return null;
            }
        }
    }
}
