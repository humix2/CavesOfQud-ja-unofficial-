using HarmonyLib;
using XRL.World.Text.Delegates;

namespace QudJPLang
{
    // ベイ・ラーのクエスト「エスキンドを見つける」の会話に入る道の方角（=EskhindRoadDirection=）。
    // 世界を作ったときに "west" などの英語でセーブに入るので、値は変えず、表示するときだけ訳す。
    // 訳文は「〇〇へ続く道」なので、「に」「へ」は付けない
    [HarmonyPatch(typeof(GameStateReplacers), nameof(GameStateReplacers.GameStateEskhindRoadDirection))]
    public static class EskhindRoadDirectionPatch
    {
        public static void Postfix(ref string __result)
        {
            if (Japanese.Active)
            {
                __result = Translate(__result);
            }
        }

        internal static string Translate(string direction)
        {
            switch (direction)
            {
                case "north": return "北";
                case "south": return "南";
                case "east": return "東";
                case "west": return "西";
                default: return direction;
            }
        }
    }
}
