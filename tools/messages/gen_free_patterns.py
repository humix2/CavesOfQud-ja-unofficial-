"""DidX 系以外の、文字列をつないで作る生の英文メッセージ（AddPlayerMessage・EmitMessage）の
自作パターンを作る。元の一覧は extract_raw_messages.py → split_freeform.py。
デバッグ用（ウィッシュ・Debug: など）は訳さない。

正規表現の中の略記:
  <S>  主語（冠詞を除いて捕捉）      <O>  目的語（冠詞・所有格を除いて捕捉）
  <P>  所有者（"the snapjaw's" の snapjaw を捕捉）
  <R>  再帰代名詞（捕捉しない）      <PR> 所有格の代名詞（捕捉しない）
  <N>  数（捕捉）
  {verb} → (?:verb|三人称)（例 {hit} → (?:hit|hits)）
使い方: python gen_free_patterns.py ../ui-messages-free.tsv"""
import re
import sys

S = r"(?:[Tt]he |[Aa]n? |[Ss]ome )?(.+?)"
O = r"(?:(?:[Tt]he|[Aa]n?|[Ss]ome|your|its|his|her|their|hir) )?(.+?)"
P = r"(?:[Tt]he |[Aa]n? |[Ss]ome )?(.+?)(?:'s|')"
R = r"(?:itself|himself|herself|themselves|themself|hirself|yourself)"
PR = r"(?:its|his|her|their|hir|your)"
N = r"(\d+)"

IRREGULAR = {"are": "is", "have": "has", "do": "does", "go": "goes", "don't": "doesn't",
             "were": "was"}


def third(w):
    if w in IRREGULAR:
        return IRREGULAR[w]
    if re.search(r"(s|sh|ch|x|z|o)$", w):
        return w + "es"
    if re.search(r"[^aeiou]y$", w):
        return w[:-1] + "ies"
    return w + "s"


def expand(r):
    r = re.sub(r"\{([a-z' ]+)\}", lambda m: "(?:%s|%s)" % (m.group(1), third(m.group(1))), r)
    for k, v in (("<S>", S), ("<O>", O), ("<P>", P), ("<R>", R), ("<PR>", PR), ("<N>", N)):
        r = r.replace(k, v)
    return "^" + r + "$"


# (正規表現, 訳) 。プレイヤー版（You …）を他者版より先に書く
PATTERNS = [
    # 実績・設定
    (r"Unlocked Achievement: (.+?)", "実績解除: {0}"),
    (r"All Achievements Already Unlocked", "すべての実績は解除済み"),
    (r"Set Terse messages", "メッセージを簡潔な表示にした"),
    (r"Set Verbose messages", "メッセージを詳しい表示にした"),
    # グリッチ
    (r"<S> starts to glitch\.", "{0}がグリッチし始めた。"),
    (r"The liquid mixture inside <O> starts to glitch\.", "{0}の中の混合液がグリッチし始めた。"),
    # アビリティ
    (r"You must wait \{\{C\|<N> turns?\}\} to use that ability again\.",
     "そのアビリティを再び使うには{{C|{0}ターン}}待つ必要がある。"),
    (r"You must wait \{\{C\|(.+?)\}\} to use that ability again\.",
     "そのアビリティを再び使うには{{C|{0}}}待つ必要がある。"),
    (r"You must wait \{\{C\|<N> turns?\}\} before you can enable ambient light\.",
     "周囲の光を灯せるようになるまで{{C|{0}ターン}}待つ必要がある。"),
    (r"You must wait \{\{C\|(.+?)\}\} before you can enable ambient light\.",
     "周囲の光を灯せるようになるまで{{C|{0}}}待つ必要がある。"),
    (r"You suddenly feel ready to use (.+?) again\.", "ふと、{0}をまた使えそうな気がした。"),
    (r"\{\{rules\|All your mental cooldowns are refreshed\.\}\}", "{{rules|精神系の能力の再使用待ちがすべて解消した。}}"),
    (r"A flash of insight overcomes you!", "ひらめきが走った！"),
    (r"You gain <N> mutation points?!", "突然変異ポイントを{0}得た！"),
    (r"Spear skills unlocked\.", "槍の技能が解放された。"),
    # 集落・従者
    (r"Alarms blare across the enclave\.", "集落じゅうに警報が鳴り響いた。"),
    (r"<S> {are} no longer your follower\.", "{0}はもうあなたの従者ではない。"),
    (r"<S> {are} now your follower\.", "{0}はあなたの従者になった。"),
    # 物を落とす
    (r"You drop <O> down <O>\.", "{0}を{1}に落とした。"),
    (r"<S> {drop} <O> down <O>\.", "{0}は{1}を{2}に落とした。"),
    (r"You are fleeing from <O>!", "{0}から逃げている！"),
    # 飛行
    (r"You begin flying!", "飛び始めた！"),
    (r"<S> {begin} flying\.", "{0}は飛び始めた。"),
    (r"You begin using an additional flight capability\.", "もうひとつの飛行能力を使い始めた。"),
    (r"You return to the ground\.", "地上に降りた。"),
    (r"<S> {return} to the ground\.", "{0}は地上に降りた。"),
    (r"You cease using one of your flight capabilities\.", "飛行能力のひとつを使うのをやめた。"),
    (r"You fall to the ground!", "地面に落ちた！"),
    (r"One of your flight capabilities fails\.", "飛行能力のひとつが働かなくなった。"),
    # 傷・病気・状態
    (r"One of your wounds stops (.+?)\.", "傷のひとつの{0}が止まった。"),
    (r"One of <P> wounds stops (.+?)\.", "{0}の傷のひとつの{1}が止まった。"),
    (r"You are crippled for <N> turns?!", "{0}ターンのあいだ体が不自由になった！"),
    (r"Your feverish feeling eases up a bit\.", "熱っぽさが少し和らいだ。"),
    (r"Your feverish feeling is getting worse\.", "熱っぽさがひどくなってきた。"),
    (r"You feel feverish\.", "熱っぽい。"),
    (r"You feel less feverish\.", "熱っぽさが和らいだ。"),
    (r"You are \{\{C\|paralyzed\}\}\.", "{{C|麻痺}}した。"),
    (r"You feel increasingly unstable\.", "ますます不安定になってきた。"),
    (r"You start to feel unstable\.", "不安定になってきた。"),
    (r"You start to prowl\.", "忍び歩きを始めた。"),
    (r"You stop meditating and feel refreshed\.", "瞑想を終え、すっきりした。"),
    (r"You stop meditating\.", "瞑想をやめた。"),
    (r"You sense a subtle psychic disturbance\.", "かすかな精神の乱れを感じた。"),
    (r"Your body flushes with adrenaline!", "体じゅうにアドレナリンがあふれた！"),
    (r"Your adrenaline level returns to normal!", "アドレナリンの量が元に戻った！"),
    (r"You are healed for <N> by the cold\.", "冷気で{0}回復した。"),
    (r"You heal for <N> hit points?\.", "HPが{0}回復した。"),
    (r"<S> {heal} for <N> hit points?\.", "{0}はHPが{1}回復した。"),
    # 鼻血（CirculatoryLossTerm は bleeding など）
    (r"Your noses? {begin} (.+?) more heavily\.", "鼻からの{0}がひどくなった。"),
    (r"Your noses? {begin} (.+?)\.", "鼻から{0}が始まった。"),
    (r"Your noses? {stop} (.+?) quite so heavily\.", "鼻からの{0}が少し治まった。"),
    (r"Your noses? {stop} (.+?)\.", "鼻からの{0}が止まった。"),
    (r"<P> noses? {begin} (.+?) more heavily\.", "{0}の鼻からの{1}がひどくなった。"),
    (r"<P> noses? {begin} (.+?)\.", "{0}の鼻から{1}が始まった。"),
    (r"<P> noses? {stop} (.+?) quite so heavily\.", "{0}の鼻からの{1}が少し治まった。"),
    (r"<P> noses? {stop} (.+?)\.", "{0}の鼻からの{1}が止まった。"),
    # 生命吸収・光
    (r"<S> {resist} your life drain!", "{0}はあなたの生命吸収に抵抗した！"),
    (r"You resist <P> life drain!", "{0}の生命吸収に抵抗した！"),
    (r"Your glow dims until it's extinguished\.", "あなたの光は薄れていき、消えた。"),
    (r"<P> glow dims until it's extinguished\.", "{0}の光は薄れていき、消えた。"),
    (r"<S> {were} cracked\.", "{0}にひびが入った。"),
    (r"Your molecular cannon goes offline\.", "分子砲が停止した。"),
    (r"<P> molecular cannon goes offline\.", "{0}の分子砲が停止した。"),
    # 攻撃が効かない・貫通しない
    (r"Your attack bounces harmlessly off of <O>\.", "あなたの攻撃は{0}に弾かれ、傷を与えられなかった。"),
    (r"<P> attack bounces harmlessly off of <O>\.", "{0}の攻撃は{1}に弾かれ、傷を与えられなかった。"),
    (r"Your laser beam doesn't penetrate <P> armor\.", "あなたのレーザー光線は{0}の装甲を貫けなかった。"),
    (r"<P> laser beam doesn't penetrate your armor\.", "{0}のレーザー光線はあなたの装甲を貫けなかった。"),
    (r"Your mental attack does not affect <O>\.", "あなたの精神攻撃は{0}には効かない。"),
    (r"Your attack does not affect <O>\.", "あなたの攻撃は{0}には効かない。"),
    (r"You fail to deal damage with your attack! \[(.+?)\]", "攻撃でダメージを与えられなかった！ [{0}]"),
    (r"<S> {fail} to deal damage with <PR> attack! \[(.+?)\]", "{0}は攻撃でダメージを与えられなかった！ [{1}]"),
    (r"You don't penetrate <P> armor with <O>\. \{\{y\|\[(.+?)\]\}\}", "{1}で{0}の装甲を貫けなかった。 {{y|[{2}]}}"),
    (r"You don't penetrate <P> armor\. \{\{y\|\[(.+?)\]\}\}", "{0}の装甲を貫けなかった。 {{y|[{1}]}}"),
    (r"You don't penetrate <P> armor\.", "{0}の装甲を貫けなかった。"),
    (r"You don't penetrate <R> armor\.", "自分の装甲を貫けなかった。"),
    (r"<S> {don't} penetrate your armor with <O>! \[(.+?)\]", "{0}は{1}であなたの装甲を貫けなかった！ [{2}]"),
    (r"<S> {don't} penetrate your armor! \[(.+?)\]", "{0}はあなたの装甲を貫けなかった！ [{1}]"),
    (r"<S> {don't} penetrate your armor\.", "{0}はあなたの装甲を貫けなかった。"),
    (r"You fail to penetrate <P> armor with <O>!", "{1}で{0}の装甲を貫けなかった！"),
    (r"<S> {fail} to penetrate your armor with <O>!", "{0}は{1}であなたの装甲を貫けなかった！"),
    (r"<S> {fail} to penetrate <P> armor with <O>!", "{0}は{2}で{1}の装甲を貫けなかった！"),
    (r"<S> {fail} to penetrate <P> armor and {are} destroyed\.", "{0}は{1}の装甲を貫けずに壊れた。"),
    (r"You cannot reach <O>\.", "{0}に届かない。"),
    (r"<S> cannot reach <O>\.", "{0}は{1}に届かない。"),
    (r"Your attack passes through <O>!", "あなたの攻撃は{0}をすり抜けた！"),
    (r"<P> attack passes through <O>!", "{0}の攻撃は{1}をすり抜けた！"),
    (r"Your attack passes harmlessly through <O>\.", "あなたの攻撃は{0}を何事もなくすり抜けた。"),
    (r"<P> attack passes harmlessly through <O>\.", "{0}の攻撃は{1}を何事もなくすり抜けた。"),
    (r"(?:[Tt]he )?(.+?)(?:'s|') pincers pass through you harmlessly\.", "{0}のはさみはあなたを何事もなくすり抜けた。"),
    (r"You avoid <P> pincers\.", "{0}のはさみをかわした。"),
    # 盾・射撃
    (r"You stagger <O> with your shield block!", "盾で受け止め、{0}をよろめかせた！"),
    (r"You are staggered by <P> block!", "{0}に受け止められ、よろめいた！"),
    (r"Your shot goes wild!", "あなたの射撃は大きく外れた！"),
    (r"<P> shot goes wild!", "{0}の射撃は大きく外れた！"),
    (r"Your suppressive fire locks <O> in place\.", "あなたの制圧射撃で{0}はその場に釘付けになった。"),
    (r"<P> suppressive fire locks <O> in place\.", "{0}の制圧射撃で{1}はその場に釘付けになった。"),
    (r"Your flattening fire drops <O> to the ground!", "あなたのなぎ倒し射撃で{0}は地面に倒れた！"),
    (r"<P> flattening fire drops <O> to the ground!", "{0}のなぎ倒し射撃で{1}は地面に倒れた！"),
    # 命中（射撃: 会心は critically が付く）
    (r"You hit <O> in a vital area\.", "{0}の急所に命中した。"),
    (r"<S> {hit} <O> in a vital area\.", "{0}は{1}の急所に命中させた。"),
    (r"You critically hit <O> \(x<N>\) with <O> for <N> damage!", "{2}で{0}に会心の一撃、{3}ダメージを与えた！ (x{1})"),
    (r"You hit <O> \(x<N>\) with <O> for <N> damage!", "{2}で{0}に{3}ダメージを与えた！ (x{1})"),
    (r"You critically hit <O> \(x<N>\) with <O>!", "{2}で{0}に会心の一撃を与えた！ (x{1})"),
    (r"You hit <O> \(x<N>\) with <O>!", "{2}で{0}に命中した！ (x{1})"),
    (r"You critically hit <O> with <O>\.", "{1}で{0}に会心の一撃を与えた。"),
    (r"You hit <O> with <O> \(x<N>\) for <N> damage!", "{1}で{0}に{3}ダメージを与えた！ (x{2})"),
    (r"You hit <O> with <O>\.", "{1}で{0}に命中した。"),
    (r"Something hits <O> \(x<N>\) with <O> for <N> damage!", "何かが{2}で{0}に{3}ダメージを与えた！ (x{1})"),
    (r"Something hits <O> with <O>\.", "何かが{1}で{0}に命中した。"),
    (r"<S> critically {hit} you \(x<N>\) with <O> for <N> damage!", "{0}は{2}であなたに会心の一撃、{3}ダメージを与えた！ (x{1})"),
    (r"<S> {hit} you \(x<N>\) with <O> for <N> damage!", "{0}は{2}であなたに{3}ダメージを与えた！ (x{1})"),
    (r"<S> {hit} with <O> \(x<N>\) for <N> damage!", "{0}は{1}であなたに{3}ダメージを与えた！ (x{2})"),
    (r"<S> {hit} <O> with <O> \(x<N>\) for <N> damage!", "{0}は{2}で{1}に{4}ダメージを与えた！ (x{3})"),
    (r"<S> critically {hit} <O> \(x<N>\) with <O> for <N> damage!", "{0}は{3}で{1}に会心の一撃、{4}ダメージを与えた！ (x{2})"),
    (r"<S> {hit} <O> \(x<N>\) with <O> for <N> damage!", "{0}は{3}で{1}に{4}ダメージを与えた！ (x{2})"),
    (r"<S> critically {hit} <O> \(x<N>\) with <O>!", "{0}は{3}で{1}に会心の一撃を与えた！ (x{2})"),
    (r"<S> {hit} <O> \(x<N>\) with <O>!", "{0}は{3}で{1}に命中させた！ (x{2})"),
    (r"<S> critically {hit} you with <O>\.", "{0}は{1}であなたに会心の一撃を与えた。"),
    (r"<S> {hit} you with <O>\.", "{0}は{1}であなたに命中させた。"),
    # 体の変化・特殊な死
    (r"(?:[Aa]n? |[Ss]ome )?(.+?) grows out of your (.+?)!", "あなたの{1}から{0}が生えてきた！"),
    (r"(?:[Aa]n? |[Ss]ome )?(.+?) grows out of <P> (.+?)!", "{1}の{2}から{0}が生えてきた！"),
    (r"<S> burns into bright slag\.", "{0}は燃えて、まばゆい鉱滓になった。"),
    (r"(.+?) starts to flicker\.", "{0}が揺らめき始めた。"),
    (r"(.+?) implodes\.", "{0}は内側へ崩れ落ちた。"),
    (r"(.+?) is smeared into stone by the rasp of time\.", "{0}は時のやすりにこすられ、石と化した。"),
    (r"<S> {crumble} into beetles\.", "{0}は崩れて甲虫になった。"),
    (r"(.+?) is vacuumed to another place and time\. The void that remains is filled with three important objects from one of your side lives\.",
     "{0}は別の時と場所へ吸い出された。残された空隙は、あなたの別の人生のひとつに由来する3つの大切な品で満たされた。"),
    (r"<S> {atomize} and {recombine} into <O>\.", "{0}は原子に分解され、{1}へと組み直された。"),
    (r"(.+?)(?:'s|') consciousness dissipates\.", "{0}の意識は霧散した。"),
    (r"(.+?)(?:'s|') consciousness dissipates into (.+?)\.", "{0}の意識は霧散し、{1}になった。"),
    (r"(.+?) liquifies into several pools of ?(.+?)\&y\.", "{0}は液化し、{1}&yの水たまりがいくつもできた。"),
    (r"(.+?) is folded a trillion times by the pressure of the nether, causing the local region of spacetime to lose contiguity\.",
     "{0}は冥界の圧力で一兆回も折り畳まれ、あたりの時空は連続性を失った。"),
    (r"(.+?) is vectorized into a line of force\.", "{0}はベクトル化され、力の線になった。"),
    (r"(.+?) is vectorized into a line of normality\.", "{0}はベクトル化され、正常性の線になった。"),
    (r"(.+?) is vectorized into a line of plants\.", "{0}はベクトル化され、植物の列になった。"),
    (r"<S> {collapse} under the pressure of normality and {implode}\.", "{0}は正常性の圧力に押しつぶされ、内側へ崩れ落ちた。"),
    (r"<S> {start} to gleam with an \{\{K\|unearthly light\}\}\.", "{0}は{{K|この世ならぬ光}}を帯びて輝き始めた。"),
    (r"<S> {stop} gleaming\.", "{0}の輝きが消えた。"),
    (r"<P> astral tether snaps and <PR> binal specter substantiates as <O>\.",
     "{0}の星幽のつなぎ紐が切れ、その対の亡霊が{1}として実体化した。"),
    (r"In a glissade of light, your visage morphs into an image pleasing to (.+?)\.",
     "光が滑るように流れ、あなたの顔は{0}の好む姿へと変わった。"),
    (r"In a glissade of light, <P> visage morphs into an image pleasing to (.+?)\.",
     "光が滑るように流れ、{0}の顔は{1}の好む姿へと変わった。"),
    (r"The protuberance on your back shrinks\.", "背中のこぶが縮んだ。"),
    (r"The protuberance on <P> back shrinks\.", "{0}の背中のこぶが縮んだ。"),
    (r"A grotesque protuberance swells from your back as you begin to bud!", "あなたは出芽を始め、背中からグロテスクなこぶが膨れ上がった！"),
    (r"A grotesque protuberance swells from <P> back as \w+ {begin} to bud!", "{0}は出芽を始め、背中からグロテスクなこぶが膨れ上がった！"),
    # 注射・惚れ薬
    (r"<S> {inject} you with <O>\.", "{0}はあなたに{1}を注射した。"),
    (r"The injection fails\.", "注射は失敗した。"),
    (r"<S> {look} you over and {metabolize} the love tonic with no effect\.",
     "{0}はあなたをじろじろ眺めたが、惚れ薬は代謝されてしまい効かなかった。"),
    (r"(.+?) appear all around\.", "あたり一面に{0}が現れた。"),
    (r"Several (.+?) appear nearby\.", "近くに{0}が何体か現れた。"),
    # 包み込む・抜け出す
    (r"You try to get yourself into <O>, but fail\.", "{0}の中に入り込もうとしたが、うまくいかなかった。"),
    (r"<S> {try} to get <R> into <O>, but {fail}\.", "{0}は{1}の中に入り込もうとしたが、うまくいかなかった。"),
    (r"You try to extricate yourself from <O>, but fail!", "{0}から抜け出そうとしたが、うまくいかなかった！"),
    (r"<S> {try} to extricate <R> from <O>, but {fail}!", "{0}は{1}から抜け出そうとしたが、うまくいかなかった！"),
    (r"You extricate yourself from <O>\.", "{0}から抜け出した。"),
    (r"<S> {extricate} <R> from <O>\.", "{0}は{1}から抜け出した。"),
    (r"<S> {try} to engulf you, but {fail}\.", "{0}はあなたを包み込もうとしたが、うまくいかなかった。"),
    (r"<S> {try} to engulf <O>, but {fail}\.", "{0}は{1}を包み込もうとしたが、うまくいかなかった。"),
    (r"Suddenly <S> {start} flailing around and battering you!", "突然、{0}が暴れ回り、あなたを打ちすえ始めた！"),
    (r"Suddenly <S> {start} flailing around and battering <O>!", "突然、{0}が暴れ回り、{1}を打ちすえ始めた！"),
    (r"Two tubular sections of <O> flail around and batter you!", "{0}の2本の管状の部位が暴れ回り、あなたを打ちすえた！"),
    (r"Two tubular sections of <O> flail around and batter <O>!", "{0}の2本の管状の部位が暴れ回り、{1}を打ちすえた！"),
    # 液体を浴びる
    (r"Your (.+?) discharges <N> drams? of (.+?) all over you\.", "{0}が{2}を{1}ドラム、あなたの全身にぶちまけた。"),
    (r"<N> drams? of (.+?) discharges all over you\.", "{1}が{0}ドラム、あなたの全身にぶちまけられた。"),
    (r"<N> drams? of (.+?) discharges all over <O>\.", "{1}が{0}ドラム、{2}の全身にぶちまけられた。"),
    # 時空・ぬめり
    (r"You step on <O> and vibrate through spacetime\.", "{0}を踏み、振動しながら時空を抜けた。"),
    (r"<S> {step} on <O> and {vibrate} through spacetime\.", "{0}は{1}を踏み、振動しながら時空を抜けた。"),
    (r"<S> {are} lost in the goop!", "{0}はねばねばの中に消えた！"),
    (r"You hear a shloop and then a hitch\. Nothing happens\.", "シュルッという音に続いて、何かが引っかかる音がした。何も起こらない。"),
    (r"You hear a shloop and the world around you shifts\.", "シュルッという音がして、周りの世界がずれた。"),
    # 長剣の構え
    (r"(\d+) turns? remains? until your guard is down\.", "構えが解けるまであと{0}ターン。"),
    (r"<P> lunge is interrupted\.", "{0}の突進は阻まれた。"),
    (r"<P> lunge passes through <O>\.", "{0}の突進は{1}をすり抜けた。"),
    (r"You must be in a long blade stance to use that ability\.", "その技を使うには長剣の構えをとっている必要がある。"),
    (r"You aggressively swipe your blade in the air\.", "刃を空中で荒々しく振るった。"),
    (r"<S> aggressively {swipe} <PR> blade in the air\.", "{0}は刃を空中で荒々しく振るった。"),
    (r"You swipe your blade in the air, pushing your enemies backward\.", "刃を空中で振るい、敵を押し返した。"),
    (r"<S> {swipe} <PR> blade in the air, pushing <PR> foes backward\.", "{0}は刃を空中で振るい、敵を押し返した。"),
    (r"\{\{G\|En garde!\}\}", "{{G|いざ、勝負！}}"),
    # 踊りの儀式
    (r"You executed that step correctly! \[(.+?)\]", "今のステップは正しく踏めた！ [{0}]"),
    (r"You executed that step incorrectly! \[(.+?)\]", "今のステップを踏み違えた！ [{0}]"),
    # ほかの生き物・場所
    (r"The zealot mumbles inaudibly, encased in ice\.", "狂信者は氷に閉じ込められ、聞き取れない声でぶつぶつ言っている。"),
    (r"The (.+?) catalyzes (.+?) into (.+?)\.", "{0}が{1}を{2}に変えた。"),
    (r"The membrane of the egg sac snots apart\.", "卵嚢の膜がぬるりと裂けた。"),
    (r"The svardym eggs hatch\.", "スヴァーディムの卵が孵った。"),
    (r"The svardym egg hatches\.", "スヴァーディムの卵が孵った。"),
    (r"The Tabula Rasae adapt to (.+?) damage\.", "タブラ・ラサたちは{0}ダメージに適応した。"),
    # 罠の解除
    (r"You disarm <O>\.", "{0}を解除した。"),
    (r"You make some progress disarming <O>\.", "{0}の解除が少し進んだ。"),
    (r"You receive tinkering bits <\{\{\|(.+?)\}\}>", "工作用のビット「{{|{0}}}」を手に入れた。"),
    # 移動
    (r"You cannot go that way\.", "そちらへは進めない。"),
    (r"You are stopped short by <O>\.", "{0}に阻まれて止まった。"),
    (r"<S> cannot be moved\.", "{0}は動かせない。"),
    (r"<S> {are} stuck\.", "{0}は動けない。"),
    (r"You can't budge <O>\.", "{0}はびくともしない。"),
    (r"Are you sure you want to move into <O>\? Move (.+?) again to confirm\.",
     "本当に{0}に入る？ もう一度{1}へ移動すると決定。"),
    (r"Are you sure you want to drop down a level\? Move (.+?) again to confirm\.",
     "本当に下の階層へ降りる？ もう一度{0}へ移動すると決定。"),
    # 安らぎの鐘
    (r"You've been recalled to a resting place\.", "安息の場所へ呼び戻された。"),
    (r"You were not recalled as you're already in a resting place\.", "すでに安息の場所にいるため、呼び戻されなかった。"),
    (r"The Bell of Rest tolls! The dead will be recalled in <N> rounds\.",
     "安らぎの鐘が鳴った！ 死者は{0}ラウンド後に呼び戻される。"),
    (r"No faction found by that name\.", "その名前の勢力は見つからない。"),
    (r"You must collect more junk! \(minimum: <N> lbs\.\)", "もっとがらくたを集める必要がある！（最低{0}ポンド）"),

    # QudJP のパターンに頼っていた分（2026-12-12。今のコードに生の英文で残るもの）
    (r"A loud buzz is emitted\. The unauthorized glyph flashes on the display\.",
     "ブーッと大きな音が鳴り、表示に「許可なし」の紋様が点滅した。"),
    (r"You block with <O>! \(\+<N> AV\)", "{0}で防いだ！（AV+{1}）"),
    (r"You are carrying too much to move!", "荷物が重すぎて動けない！"),
    (r"You rifle through <O>, but you find nothing\.", "{0}をあさったが、何も見つからなかった。"),
    (r"You rifle through <O>, and find <O>\.", "{0}をあさり、{1}を見つけた。"),
    (r"You rifle through <O>\.", "{0}をあさった。"),
    (r"Somebody rifles through <O>\.", "誰かが{0}をあさっている。"),
    (r"(?!You )<S> {rifle} through <O>\.", "{0}は{1}をあさった。"),
    (r"You rip <O> out of <O>, but destroy (?:it|them|him|her|hir) in the process\.",
     "{1}から{0}を引き抜いたが、そのはずみで壊してしまった。"),
    (r"(?!You )<S> {rip} <O> out of <O>, but {destroy} (?:it|them|him|her|hir) in the process\.",
     "{0}は{2}から{1}を引き抜いたが、そのはずみで壊してしまった。"),
    (r"No valid targets for (.+?)\.", "{0}の対象が見つからない。"),
    (r"You have increased your (.+?) to (.+?)!", "{0}を{1}に上げた！"),
    (r"You swell with the inspiration to name an item\.", "アイテムに名前を付けたいという霊感がわき上がった。"),
    (r"You swell with the inspiration to name your (.+?)\. Do you wish to\?",
     "{0}に名前を付けたいという霊感がわき上がった。名前を付ける？"),
    (r"You toggle (.+?) on\.", "{0}をオンにした。"),
    (r"You toggle (.+?) off\.", "{0}をオフにした。"),
    (r"Your regenerative metabolism cures you of a malady\.", "再生する代謝が病を治した。"),
    (r"Your regenerative metabolism cures you of (.+?)\.", "再生する代謝が{0}を治した。"),
    (r"<S> cures you of a malady\.", "{0}が病を治した。"),
    (r"<S> cures you of (.+?)\.", "{0}が{1}を治した。"),
    # ジャーナルの実績（JournalAPI.AddAccomplishment に生の英文で渡すもの）
    (r"You slew <O> and watched their psyche radiate into nothingness\.",
     "{0}を倒し、その精神が虚無へと放射されていくのを見届けた。"),
    (r"You slew <O> and encoded their psyche's psionic bits on the holographic boundary of your own psyche\.",
     "{0}を倒し、その精神のサイオニック・ビットを自らの精神のホログラフィック境界に書き込んだ。"),
    (r"You slew <O>\.", "{0}を倒した。"),
    (r"You imbued <O> with life\. Why\?", "{0}に命を吹き込んだ。なぜ？"),
    (r"You drank the raw entropy of the universe and your genome fluctuated in and out of coherence\.",
     "宇宙の生のエントロピーを飲み、ゲノムがまとまりを得ては失った。"),
    (r"You drank the raw entropy of the universe and your mind fluctuated in and out of coherence\.",
     "宇宙の生のエントロピーを飲み、精神がまとまりを得ては失った。"),
    (r"You woke from a long, convincing dream and returned to your life as the (.+?)\.",
     "長く真に迫った夢から目覚め、{0}としての人生に戻った。"),
    (r"You started calling <O> by the name '(.+?)'\.", "{0}を「{1}」と呼ぶことにした。"),
    (r"While dimensionally lost, you discovered a passageway to the pocket dimension Tzimtzlum and traveled there\.",
     "次元のはざまで迷ううちに、ポケット次元ツィムツルムへの通路を見つけ、そこへ渡った。"),
    (r"You named (.+?) '(.+?)'\.", "{0}を「{1}」と名付けた。"),
    (r"You started calling a location '(.+?)'\.", "ある場所を「{0}」と呼び始めた。"),
    (r"You stopped calling a location '(.+?)' and start calling it '(.+?)'\.",
     "ある場所を「{0}」と呼ぶのをやめ、「{1}」と呼び始めた。"),
    (r"You found a new home for a young people\.", "若い民のために新しい住まいを見つけた。"),
    (r"(.+?) provided you with insightful commentary on (.+?)\.", "{0}が{1}について鋭い解説をしてくれた。"),
    (r"You recovered the historic relic, (.+?)\.", "歴史的な遺物、{0}を取り戻した。"),
    (r"Your larva gestated and you gained the (.+?) mutation\.", "幼生が育ち、変異「{0}」を得た。"),
    (r"You contracted (.+?) on your (.+?), endearing <R> to fungi across Qud\.",
     "{1}に{0}を患い、Qud じゅうの菌類に好かれるようになった。"),
    (r"You convinced <O> to join your cause\.", "{0}を説き伏せて仲間に加えた。"),
    (r"You had the feeling of being watched, and learned that there's a sight older than sight\.",
     "見られている感覚を覚え、視覚よりも古い視覚があることを知った。"),
    (r"You learned a cosmic truth, early among truths, about the locality of space and time as you knew them and an aether vaster than both\.",
     "数ある真理の中でも早くに知るべき宇宙の真理を知った。あなたの知る空間と時間の局所性と、その両方よりも広大なエーテルについての真理を。"),
    (r"You rebuked <O> into submission\.", "{0}を叱りつけて従わせた。"),
    (r"You became loved among (.+?) and were treated as one of their own\.",
     "{0}に愛され、仲間の一人として迎えられた。"),
    (r"You witnessed the rare formation of <O>\.", "{0}ができるという珍しい場面に立ち会った。"),
    (r"To the dismay of fungi everywhere, you cured the Pax Klanq infection on your (.+?)\.",
     "あらゆる菌類を落胆させつつ、{0}のパクス・クランクの感染を治した。"),
    (r"You ate <O>\.", "{0}を食べた。"),
    (r"Your genome destabilized and you gained the (.+?) mutation\.", "ゲノムが不安定になり、変異「{0}」を得た。"),
    (r"Your genome destabilized and you gained the (.+?) defect\.", "ゲノムが不安定になり、欠陥「{0}」を得た。"),
    (r"You crossed into Brightsheol\.", "ブライトシェオルへと渡った。"),
    (r"You crossed into the Thin World, rarefied, and stood before the gate to Brightsheol\.",
     "希薄となって薄き世界へと渡り、ブライトシェオルの門の前に立った。"),
    (r"You died and were entombed in the burial chamber of Resheph, the Last Sultan\.",
     "あなたは死に、最後のスルタン、レシェフの玄室に葬られた。"),
    (r"You were reconstituted in the material world with a stronger magnetic charge\.",
     "より強い磁気の電荷を帯びて、物質界に組み直された。"),
    (r"In sacred ritual you shared your (.+?) with (.+?)\.", "神聖な儀式で、{1}と{0}を分かち合った。"),
    (r"You journeyed to (.+?)\.", "{0}へ旅した。"),
    # レベルアップ: 種族特性のランク上昇（Mutations.cs。本文は行ごとに訳される）
    (r"Your species traits become more pronounced!", "種族の特性がいっそう際立った！"),
    (r"Species trait rank advancement", "種族特性のランク上昇"),
    (r"(.+?)(?:'s|') rank remains at \{\{C\|<N>\}\}\.", "{0}のランクは{{C|{1}}}のまま。"),
    (r"(.+?)(?:'s|') rank increases from \{\{C\|<N>\}\} to \{\{C\|<N>\}\}\.",
     "{0}のランクが{{C|{1}}}から{{C|{2}}}に上がった。"),
    (r"Choose a species trait to advance by an additional rank:", "さらに1ランク上げる種族特性を選んでください:"),
    (r"(.+?)\{\{G\| \+ grow a new body part\}\}", "{0}{{G| + 新しい体の部位が生える}}"),
    (r"You have advanced (.+?) by one additional rank to rank \{\{C\|<N>\}\}!",
     "{0}をさらに1ランク上げ、ランク{{C|{1}}}になった！"),
    # 急速変異
    # 「a mutation」の mutation は訳されて来る（「突然変異」。日本語の Grammar.A は冠詞を付けない）
    (r"Your genome enters an excited state! Would you like to spend \{\{rules\|4\}\} mutation points to buy (?:an? )?(.+?) before rapidly mutating\?",
     "ゲノムが励起状態に入った！ 急速変異の前に、突然変異ポイントを{{rules|4}}使って{0}を1つ得ますか？"),
    (r"Choose a physical mutation to rapidly advance\.", "急速に上げる身体の変異を選んでください。"),
    (r"You have rapidly advanced (.+?) by (?:.+?) ranks to rank \{\{C\|<N>\}\}!",
     "{0}を急速に上げ、ランク{{C|{1}}}になった！"),
    (r"You have no physical mutations to rapidly advance!", "急速に上げられる身体の変異が無い！"),
    (r"You gain \{\{C\|<N>\}\} skill points!", "スキルポイントを{{C|{0}}}得た！"),
    # 飛んでいた者が落ちる（Flight.cs: Object.Does("fall") + " to the ground."）
    (r"(?:[Tt]he |[Aa]n? |[Ss]ome )?(.+?) (?:fall|falls) to the ground\.", "{0}は地面に落ちた。"),
    # 料理（HistorySpice の cooking.cookTemplate。材料の名前は HistorySpice の英語のまま）
    (r"You gather whatever you can find for your meal: (.+?)\.", "食事のため、見つかる物をかき集めた: {0}。"),
    # 死んだときの記録（"On the <日> of <月>, " + 死因の文）
    # 死因は先頭を小文字にされる。大文字で始まる英文（訳し残しの別の文）は拾わない
    (r"On the (.+?) of (.+?), ((?![A-Z]).+)", "{1}の{0}、{2}"),
]


def main():
    out = ["# 文字列をつないで作る生の英文メッセージの自作パターン（gen_free_patterns.py で生成）"]
    for r, ja in PATTERNS:
        rx = expand(r)
        n = re.compile(rx).groups
        used = {int(x) for x in re.findall(r"\{(\d)\}", ja)}
        if used != set(range(n)):
            print("捕捉の数が合わない:", rx, ja)
        out.append(rx + "\t" + ja)
    open(sys.argv[1], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    print(len(out) - 1, "行")


if __name__ == "__main__":
    main()
