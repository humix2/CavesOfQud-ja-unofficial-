using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using HarmonyLib;
using XRL.World.Parts;

namespace QudJPLang
{
    // ゲームのコードに英語のまま書かれた名前と説明文（データの XML には無いもの）。
    //   MechanimistLibrarian（司書シェバ）、MoltingBasilisk（脱皮するバジリスク）、RandomStatue（像）
    // できあがった文がセーブに残るので、表示するときに直す。
    internal static class HardCodedText
    {
        private static readonly Dictionary<string, string> Names = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            { "Sheba Hagadias", "シェバ・ハガディアス" },
            { "molting basilisk husk", "脱皮するバジリスクの抜け殻" },
            { "molting basilisk", "脱皮するバジリスク" },
            { "pool", "池" },
            { "open air", "空中" },
            { "craggy ledge", "ごつごつした岩棚" },
            // ヒューマーとゼリーの仮足。属性を選んだあとで名前を付け直す（Panhumor.cs、ElementalJelly.cs）
            { "{{R|flaming pseudopod}}", "{{R|炎の仮足}}" },
            { "{{C|hoary pseudopod}}", "{{C|霜の仮足}}" },
            { "{{G|acidic pseudopod}}", "{{G|酸の仮足}}" },
            { "{{W|sparking pseudopod}}", "{{W|火花の仮足}}" },
            // クローンリングの腕の刃物。前の訳のままセーブに残っている分（「雌」に見えるので改めた）
            { "メス", "手術メス" },
            // 武器を据えつけた砲塔。武器のタグ TurretName に英語のまま書かれている（Items.xml）
            { "flamethrower turret", "火炎放射砲塔" },
            { "sixgun turret", "六連発銃の砲塔" },
            { "miniature chaingun turret", "小型チェーンガン砲塔" },
            { "low-light laser turret", "低光量レーザー砲塔" },
            { "low-dimensionality eigenturret", "低次元固有砲塔" },
            { "di-thermo beam turret", "二温光線砲塔" },
            { "blood-gradient vacuum turret", "血の勾配の吸引砲塔" },
            { "low-vibe spaser turret", "低振動スペーサー砲塔" },
            { "space inverter turret", "空間反転砲塔" },
        };

        // 書き出し → 訳。残りは代名詞の変数だけなので、書き出しで見分ける
        private static readonly KeyValuePair<string, string>[] Descriptions =
        {
            new KeyValuePair<string, string>("In the narthex of the Stilt, cloistered beneath a marble arch",
                "スティルトの拝廊、大理石のアーチの下にこもり、銀の父祖のそば近くで、彼女はぼろぼろの写本に思いをめぐらせている。ここでは安全だが、昔からそうだったわけではない。幼いころ、同族は彼女をほとんど理解しなかった。クロマイク頌歌を一冊贈られて、彼女はようやく安らぎを、喜びを、理性を知った。スティルトへの旅には何年もかかったが、こうしてたどり着いた今、シェバは Qud の数知れぬクロームの小部屋にしまい込まれた、あらゆる時代の学問をひとつに集めようとしている。巡礼者が他者の知恵を学び、カサフェセンスの神性へと近づける住まいを、彼女はここに整えている。"),
            new KeyValuePair<string, string>("The sloughed off skin is dull quartz",
                "脱ぎ捨てられた皮はくすんだ石英で、彫像のようだ。"),
            new KeyValuePair<string, string>("A lizard of quartz scales reposes",
                "石英の鱗をもつトカゲが、芸術家の鋳型のような静けさの中で休んでいる。獲物がその生気のなさに気を許してぶらぶらと通りかかると、にわかに動きだし、雷鳴のように食らいつく。"),
        };

        private static readonly Regex StatueName = new Regex(@"^(marble|stone|wood) (statue|carving) of (?:an? |some |the )?(.+)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        private static readonly Regex StatueText = new Regex(@"^This (statue|carving) worked from (marble|stone|wood) intricately depicts (?:an? |some |the )?(.+?):(?=\n|$)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        private const string DeathPilgrim = " and death pilgrim of the ";

        // ペット DLC の名前と説明。訳が当たっていなかった版で仲間になったペットは、英語のままセーブに残っている。
        // 英語の全文が一致したときだけ直す（表は tools/petspack/gen_petspack.py が作る）
        private static Dictionary<string, string> savedPets;

        private static Dictionary<string, string> SavedPets
        {
            get
            {
                if (savedPets == null)
                {
                    savedPets = new Dictionary<string, string>(StringComparer.Ordinal);
                    try
                    {
                        string dir = UITranslation.ModDirectory();
                        string path = dir == null ? null : Path.Combine(dir, "Data", "petspack-saved.tsv");
                        if (path != null && File.Exists(path))
                        {
                            foreach (string line in File.ReadAllLines(path))
                            {
                                int tab = line.IndexOf('\t');
                                if (tab > 0)
                                {
                                    savedPets[line.Substring(0, tab)] = line.Substring(tab + 1);
                                }
                            }
                        }
                    }
                    catch (Exception ex)
                    {
                        UnityEngine.Debug.LogError("[QudJPLang] ペットの表の読み込みエラー: " + ex);
                    }
                }
                return savedPets;
            }
        }

        internal static string Name(string name)
        {
            if (string.IsNullOrEmpty(name))
            {
                return name;
            }
            name = CloneName(OldQuestItemName(SkillsoftText.Name(FixOldWords(name))));
            string ja;
            if (Names.TryGetValue(name, out ja) || SavedPets.TryGetValue(name, out ja))
            {
                return ja;
            }
            // 自分の墓の壁画（PlayerMuralController.cs）
            if (name.StartsWith("mural of ", StringComparison.Ordinal) && JapaneseWrap.HasJapanese(name))
            {
                return name.Substring("mural of ".Length) + "の壁画";
            }
            // スルタンの墓の巡礼者（TombCultistTemplate.cs）
            int pilgrim = name.IndexOf(DeathPilgrim, StringComparison.Ordinal);
            if (pilgrim > 0)
            {
                return name.Substring(0, pilgrim) + "にして" + name.Substring(pilgrim + DeathPilgrim.Length) + "の死の巡礼者";
            }
            // タグの無い武器は「武器の名前 + turret」になる
            if (name.EndsWith(" turret", StringComparison.Ordinal) && JapaneseWrap.HasJapanese(name))
            {
                return name.Substring(0, name.Length - " turret".Length) + "砲塔";
            }
            if (name.IndexOf(" of ", StringComparison.Ordinal) > 0)
            {
                Match m = StatueName.Match(name);
                if (m.Success)
                {
                    return m.Groups[3].Value + "の" + Material(m.Groups[1].Value) + Kind(m.Groups[2].Value);
                }
            }
            return name;
        }

        internal static string Description(string text)
        {
            if (string.IsNullOrEmpty(text))
            {
                return text;
            }
            string pet;
            if (SavedPets.TryGetValue(text, out pet))
            {
                return pet;
            }
            text = FixOldWords(text);
            foreach (KeyValuePair<string, string> d in Descriptions)
            {
                if (text.StartsWith(d.Key, StringComparison.Ordinal))
                {
                    return d.Value;
                }
            }
            if (!text.StartsWith("This ", StringComparison.Ordinal))
            {
                return text;
            }
            return StatueText.Replace(text, m => Material(m.Groups[2].Value) + "で作られたこの"
                + Kind(m.Groups[1].Value) + "は、" + m.Groups[3].Value + "を精巧に描いている:");
        }

        // 前の版の表記。アイテムの名前と説明は作られた時点の訳がセーブに残る
        // クローンリングが作ったクローン（Cloneling.cs）: 「clone of ふたごヤツメ」→「ふたごヤツメのクローン」
        private static readonly Regex Clone = new Regex(@"^clone of (?:an? |some |the )?(.+)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        internal static string CloneName(string name)
        {
            return Clone.Replace(name, "$1のクローン");
        }

        // 村のクエストの品の名前。2026-12-20 より前に作られた世界では、英語の型に訳語が入った形でセーブに残っている。
        //   「ゴムの木の種 of the 慣習と伝承ic 棲み処」→「慣習と伝承の棲み処のゴムの木の種」、「慣習と伝承ic ゴムの木の種」→「慣習と伝承のゴムの木の種」
        private const string OldAdjective = @"([^\n]*[\u3040-\u30ff\u3400-\u9fff](?:\}\})*)(?:ian|ic|-like|ary|ique) ";

        private static readonly Regex OldQuestItemOf = new Regex(@"^(.+?) of the " + OldAdjective + "(.+)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        private static readonly Regex OldQuestItem = new Regex("^" + OldAdjective + "(.+)$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        internal static string OldQuestItemName(string name)
        {
            Match m = OldQuestItemOf.Match(name);
            if (m.Success)
            {
                return m.Groups[2].Value + "の" + m.Groups[3].Value + "の" + m.Groups[1].Value;
            }
            return OldQuestItem.Replace(name, "$1の$2");
        }

        private static string FixOldWords(string text)
        {
            return text.Replace("イッサカリ", "イサカリ").Replace("イッサカル", "イサカリ").Replace("オボロ" + "クル", "オボロコル");
        }

        private static string Material(string word)
        {
            switch (word.ToLowerInvariant())
            {
                case "marble": return "大理石";
                case "wood": return "木";
                default: return "石";
            }
        }

        private static string Kind(string word)
        {
            return word.Equals("carving", StringComparison.OrdinalIgnoreCase) ? "彫り物" : "像";
        }
    }

    [HarmonyPatch(typeof(Description), nameof(XRL.World.Parts.Description.GetShortDescription), new[] { typeof(bool), typeof(bool), typeof(string) })]
    public static class HardCodedDescriptionPatch
    {
        public static void Prefix(Description __instance)
        {
            if (Japanese.Active)
            {
                __instance._Short = HardCodedText.Description(__instance._Short);
            }
        }
    }

    // 「血まじりの 塩気のある水」のように、並べた液体の形容詞の間に残る空白を取る
    [HarmonyPatch(typeof(XRL.World.Text.Delegates.ListReplacers), "Join", new[] { typeof(XRL.World.Text.Delegates.VariableContext), typeof(IReadOnlyList<string>) })]
    public static class JoinedWordsPatch
    {
        public static void Postfix(ref string __result)
        {
            if (Japanese.Active)
            {
                __result = BodyPartNames.CloseSpaces(__result);
            }
        }
    }
}
