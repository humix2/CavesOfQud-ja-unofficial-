using HarmonyLib;
using Qud.API;
using XRL;
using XRL.World.Conversations;
using XRL.World.Conversations.Parts;

namespace QudJPLang
{
    // 「血縁と同族」でニーラヒンドに犯人を告発する会話の =motiveInfluence= などには、
    // 手がかりの種類（violence / illness / craft / trade）が英語のまま入る。
    // この値は報酬や結末の判定にも使われるので元の値は変えず、会話の文に入れるときだけ日本語にする
    public static class KithAndKinInfluence
    {
        public static string Get(string key, string fallback)
        {
            Conversation conversation = The.Conversation;
            object value;
            string influence = null;
            if (conversation != null && conversation.State != null && conversation.State.TryGetValue(key, out value))
            {
                JournalObservation note = value as JournalObservation;
                if (note == null || !note.TryGetAttribute("influence:", out influence))
                {
                    influence = null;
                }
            }
            switch (influence ?? fallback)
            {
                case "violence": return "暴力";
                case "illness": return "病";
                case "craft": return "細工";
                case "trade": return "取引";
                default: return influence;
            }
        }

        // ゲーム側で英語の値を入れた後に、同じ名前の引数を入れ直す
        public static void SetArguments(PrepareTextEvent E)
        {
            if (!Japanese.Active || E == null || E.Replace == null)
            {
                return;
            }
            string circumstance = Get("Circumstance", "trade");
            string motive = Get("Motive", "craft");
            E.Replace.SetArgument("allInfluence", circumstance == motive ? motive : circumstance + "と" + motive);
            E.Replace.SetArgument("motiveInfluence", motive);
        }
    }

    [HarmonyPatch(typeof(KithAndKinAccusation), nameof(KithAndKinAccusation.HandleEvent), new[] { typeof(PrepareTextEvent) })]
    public static class KithAndKinAccusationTextPatch
    {
        public static void Postfix(PrepareTextEvent E)
        {
            KithAndKinInfluence.SetArguments(E);
        }
    }

    [HarmonyPatch(typeof(KithAndKinFinale), nameof(KithAndKinFinale.HandleEvent), new[] { typeof(PrepareTextEvent) })]
    public static class KithAndKinFinaleTextPatch
    {
        public static void Postfix(PrepareTextEvent E)
        {
            KithAndKinInfluence.SetArguments(E);
        }
    }

    // ここだけは引数ではなく文を直接置き換えるので、先に日本語で置き換えておく
    [HarmonyPatch(typeof(KithAndKinMotive), nameof(KithAndKinMotive.HandleEvent), new[] { typeof(PrepareTextEvent) })]
    public static class KithAndKinMotiveTextPatch
    {
        public static void Prefix(PrepareTextEvent E)
        {
            if (Japanese.Active && E != null && E.Text != null)
            {
                E.Text.Replace("=circumstance.influence=", KithAndKinInfluence.Get("Circumstance", "trade"));
            }
        }
    }
}
