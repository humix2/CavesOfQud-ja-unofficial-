using HarmonyLib;
using XRL.World.WorldBuilders;

namespace QudJPLang
{
    // 村の「場所を探す」依頼で、目印を通る道の種類（=path=）。
    // "road" と "river" はコードに直に書かれていて文字列テーブルを通らないので、受け取った後で置き換える
    [HarmonyPatch(typeof(WorldInfo), nameof(WorldInfo.FindLocationAlongPathFromLandmark))]
    public static class QuestPathNamePatch
    {
        public static void Postfix(ref string pathType)
        {
            if (!Japanese.Active)
            {
                return;
            }
            if (pathType == "road")
            {
                pathType = "街道";
            }
            else if (pathType == "river")
            {
                pathType = "川";
            }
        }
    }
}
