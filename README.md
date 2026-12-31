# Caves of Qud 日本語化（非公式）

Caves of Qud を日本語で遊ぶための MOD と、それを作るツール一式です。個人で作っている非公式のものです。

## 導入方法（遊ぶ人向け）

**必要なもの:** Windows 版の Caves of Qud（DLC「Diaspora」以降の、メインメニューに **Language** があるビルド）。ほかの日本語化 MOD は要りません。

入れ方は2つあります。**両方を入れると二重になるので、どちらか片方だけにしてください。**

### Steam ワークショップから入れる（おすすめ）

更新は自動で届きます。

1. [ワークショップの作品ページ](https://steamcommunity.com/sharedfiles/filedetails/?id=3863148307)で「サブスクライブ」を押す
2. ゲームを起動し、Mods 画面で「Caves of Qud 日本語化（Diaspora 版）」を有効にする（ほかの日本語化 MOD は無効にする）
3. メインメニューの **Language** で「日本語」を選ぶ

- **zip 版から乗り換えるとき:** 先に `Mods` フォルダの中の `QudJPLang` フォルダを消してください
- **やめるとき:** Language を英語に戻し、サブスクライブを解除してください

### zip から入れる

1. [Releases](https://github.com/humix2/CavesOfQud-ja-unofficial-/releases) から `QudJPLang-v○○.zip` をダウンロードして展開する
2. ゲームを終了し、エクスプローラーのアドレス欄に `%USERPROFILE%\AppData\LocalLow\Freehold Games\CavesOfQud` を貼り付けて開く
3. `QudJPLang` フォルダを丸ごと `Mods` フォルダの中に置く（`Mods` が無ければ作る。`Mods\QudJPLang\manifest.json` がある形になれば正解）
4. ゲームを起動し、Mods 画面で「Caves of Qud 日本語化（Diaspora 版）」を有効にする（v0.1.0 では「QudJP Lang」という名前です。ほかの日本語化 MOD は無効にする）
5. メインメニューの **Language** で「日本語」を選ぶ

- **更新するとき:** 古い `QudJPLang` フォルダを消してから、新しいものを置いてください。上書きだと古いファイルが残ります
- **やめるとき:** Language を英語に戻し、`QudJPLang` フォルダを消してください

### 知っておいてほしいこと

- **英語のままのところ:** 三人称の代名詞などは英語のままです（v0.1.1 までは、村のクエストの依頼文も英語です）。`QUIT` など、確認のために打ち込む言葉もわざと英語のままにしています
- **途中のセーブで使うとき:** 村や歴史の文は世界を作るときに決まるので、新しく始めたゲームから日本語になります

## 翻訳の進み具合

v0.1.9（2026-12-31、ゲームのビルド 2.0.213.26）の時点で、ゲームが翻訳用に用意している項目のうち、訳す必要のある 20,913 件は**すべて訳済み**です。

ただし、ゲームのプログラムに直に書かれた文は、この件数に入っていません。見つけたものから訳していますが、まだ英語で出る文が残っている可能性があります。

| 種類 | 訳済み | 未訳 | 割合 | 英語のままでよいもの |
|---|---:|---:|---:|---:|
| 会話 | 4,536 | 0 | **100%** | 36 |
| メニュー・メッセージなど、コードの中の文 | 5,628 | 0 | **100%** | 52 |
| アイテム・食べ物・改造 | 2,423 | 0 | **100%** | 171 |
| 生き物・派閥 | 2,212 | 0 | **100%** | 195 |
| 家具・壁・隠しオブジェクト | 1,746 | 0 | **100%** | 216 |
| 変異・スキル・能力 | 1,141 | 0 | **100%** | 1 |
| 本 | 251 | 0 | **100%** | 12 |
| クエスト | 256 | 0 | **100%** | 0 |
| 地名・地形 | 764 | 0 | **100%** | 173 |
| 設定・操作メニュー | 593 | 0 | **100%** | 254 |
| DLC「Diaspora」のデータ | 401 | 0 | **100%** | 7 |
| その他のデータ | 962 | 0 | **100%** | 134 |
| **合計** | **20,913** | **0** | **100%** | **1,251** |

「割合」は、英語のままでよいものを除いて計算しています。項目は全部で 22,164 件ありますが、そのうち 1,251 件は次のとおり、訳さないほうがよいか、訳す必要がありません。

- ゲームが内部で使う値（操作キーの文字、true / false、照合用の名前）：720件
- 日本語の文では要らない語（冠詞 the / some、前置詞、数え方）：212件
- 文全体を別の所で訳しているもの（動詞、ダメージの原因）：154件
- 記号・略語・固有の表記（「……」、UI、AV / DV、権利の表示）：141件
- 開発用・未使用の文：24件

**v0.1.9 で直したもの**

- [x] 料理の名前（「Hearty Sleep Yogurt」など）と、作り方を覚えたときの文。すでに覚えた料理も日本語になります
- [x] サイバネティクスの端末に残っていた英語（挨拶、クレジットなどの表示、取り付け・取り外し・ライセンスの画面）
- [x] 端末の長い文が、画面の右端で切れていた不具合
- [x] 会話の選択肢に付く札（「[クエストを受ける]」「[評判50]」など）
- [x] キャラクター作成の「ビルドのまとめ」で、突然変異が多いと最後の行が切れていた不具合と、体の種類の名前（16種類）
- [x] サイバネティクスの端末での呼びかけ（Aristocrat）を「貴人さま」に統一

**v0.1.8 で直したもの**

- [x] ペット DLC（Pets of Harvest Dawn）の名前・説明・本などが英語で上書きされていた不具合。すでに仲間にいるペットの名前と説明も日本語になります
- [x] 操作の割り当て画面の名前と分類（216件）
- [x] 飛び道具の説明（武器種別・命中精度など）と、ロケットスケートなどのアイテムの説明に残っていた英語
- [x] 改宗者の肩書きと会話、仮足や状態の名前、「飛ぶ（機械の翼）」などのアビリティ名
- [x] 「〜付きの」の語順と、変異「多腕」を選べない理由の文
- [x] 表記のゆれ（地名の「Qud」、「イサカリ」「オボロコル」「日誌」）

**v0.1.7 で直したもの**

- [x] 動物・植物の系統を選ぶ画面に残っていた英語（熊の咆哮、突然変異ポイントなど6行）
- [x] スキルソフト・スキーマソフトの名前と効果文
- [x] 毒の後遺症（ill）を「体調不良」にして、病気（disease）と区別
- [x] 気絶が「朦朧」「スタン」と出る誤りと、朦朧・ヒルが取りつく文
- [x] 村のクエストの品の名前が「〜 of the 〜ic 〜」と崩れるところ、「clone of 〜」の名前
- [x] 説明の小窓で、色の付いた名前が数文字ごとに改行されるところ
- [x] 食事・飲み物のあとの状態の表示、派閥でのランクが上がった文、ヤックウィートの表記
- [x] 変異を選べない理由（「腕が1本以上必要。」など）と、アビリティの説明に付く増減の文（「〇〇により、持続時間が20%減っている。」など）
- [x] ゲームのプログラムに直に書かれていて英語のまま出ていた文（状態の説明、サイバネティクスの端末、再生タンク、移動や方向の案内など、およそ100文）
- [x] 祠の名前の語順（「最後のスルタン、レシェフの祠」）と、祠の説明に英語で残っていたスルタンの名前
- [x] 同じ特性の呼び名のゆれ（厚い毛皮、ねばつく舌、忍び歩き）

**v0.1.6 で直したもの**

- [x] 残っていた未訳（クエストの歴史の文、村の壁の材料、像と祠にまつられた者の名前、転送門の名前、体の特徴、機械の状態表示など）
- [x] 「終わった冒険」の記録（日時・死因・得点・年代記）
- [x] ペット DLC の設定と、設定・操作の割り当て・ヘルプ・ハイスコアなどの画面の見出し
- [x] 射撃の命中、水の儀式、修理、能力値、危険な液体に入る前の確認、飛べない理由、効果の説明など、プログラムが組み立てる文
- [x] 武器を据えつけた砲塔の名前、「右の射撃武器」「左の射撃武器」の欄
- [x] 「ティンカリング」「細工」と分かれていた技能の訳を「工作」に統一
- [x] 分解・修理で手に入るビットの前の「<」が崩れて表示されるところ

**v0.1.5 で直したもの**

- [x] 取引画面、装備の比較の小窓、防具の能力値の行、切断された部位、頭上に浮かぶ文字などに残っていた英語
- [x] 司書シェバ・像・脱皮するバジリスクの名前と説明、司書に本を渡したときに変数がそのまま出ていた文
- [x] ベイ・ラーのクエストの方角
- [x] 移動や探索が中断されたときの文（「移動のをやめた」など）と、出血・水場の文
- [x] スラッグスナウトの「ナメクジ」（正しくは鼻から撃つ弾）の誤訳、迷子から戻ったときの文

**v0.1.4 で直したもの:** 墓碑・骨壺・納骨堂の銘板で、枠の右の線が半文字ずれていたところ

**v0.1.3 で加わったもの**（文を組み立てる語句は、上の表の件数に数えていません）

- [x] 好かれる・嫌われる理由、墓碑・骨壺・納骨堂の銘板の文（枠が日本語でずれないようにする処理も）
- [x] 料理書・農場・別の次元の名前、プトーの僕の肩書き、商人の広告
- [x] 生き物の子どもの鳴き声
- [x] 「現れる」「消える」、動けない・捕まっている状態、弾がかすめる文、ダメージの原因（放電・炎・毒など）
- [x] チュートリアルの最後で、次に選ぶ相手（メフメット）の案内が出ない不具合の修正

**訳せないもの:** he / she / it などの三人称の代名詞は、ゲーム側に訳す場所がないため英語のままです。

ここから下は、訳を直したり自分で組み立てたりする人向けの説明です。

---

## このリポジトリの中身

DLC「Diaspora」以降のゲーム本体には、公式の多言語対応が入りました。翻訳は XML で渡します。このリポジトリは、その仕組みを使う日本語言語パック「Caves of Qud 日本語化（Diaspora 版）」（内部の ID とフォルダ名は `QudJPLang`）と、それを作る道具です。訳はすべて自作で、ほかの MOD は要りません。

| 場所 | 中身 |
|---|---|
| [QudJPLang/](QudJPLang/) | MOD 本体（C# と、手で書いた XML） |
| [tools/](tools/) | 訳のデータと、XML を作るスクリプト |
| [docs/](docs/) | 訳の文体・用語集、導入方法 |
| [workshop/](workshop/) | Steam ワークショップの題名・説明文と、上げる手順 |
| [deploy.ps1](deploy.ps1) / [release.ps1](release.ps1) | 組み立てて Mods フォルダに置く / Release 用の zip を作る |

対象は Diaspora 以降のビルドだけです。通常版用の QudJP Lite と、旧 `lang-experimental` 用の QudJA は終了しました。最後の状態はタグ [`legacy-final`](https://github.com/humix2/CavesOfQud-ja-unofficial-/tree/legacy-final/legacy) に残しています。

---

## 作り方と仕組み

### 自分で組み立てる

1. PowerShell で `./deploy.ps1` を実行する（Python 3 が必要）
   - ゲームのインストール先が既定と違う場合は、引数で指定します

     ```powershell
     ./deploy.ps1 -GamePath "<steamapps>\common\Caves of Qud"
     ```

   - 出力を `| Select-Object` などで途中で切らないでください。スクリプトごと止まります
   - .NET SDK（`dotnet`）があれば、配置の前に C# のコンパイル確認をします（[tools/compile-check/](tools/compile-check/)）。エラーがあれば配置しません
2. ゲームを起動し、Mods 画面で「Caves of Qud 日本語化（Diaspora 版）」を有効にする（ほかの日本語化 MOD は無効）
3. メインメニューの **Language** で「日本語」を選ぶ

訳を直したら `./deploy.ps1` を再実行して、ゲームを再起動すると反映されます。

### Release 用の zip を作る

`QudJPLang/manifest.json` の `Version` を上げてから `./release.ps1` を実行すると、`dist/QudJPLang-v<版>.zip` ができます。中身は `QudJPLang` フォルダと [導入方法.txt](docs/導入方法.txt) です。これを GitHub の Release に `v<版>` のタグで添付します。ゲームの配置は変わりません。

### 仕組み

ゲームは、ルートに `Lang="ja"` が付いた XML を、言語に「日本語」を選んだときだけ読み込みます。deploy.ps1 は次のものを作って Mods フォルダに置きます。

| 作るもの | 中身 |
|---|---|
| 言語の登録 | [QudJPLang/Languages.xml](QudJPLang/Languages.xml)。Language の一覧に「日本語」を出します |
| 日本語フォント | [QudJPLang/JapaneseFont.cs](QudJPLang/JapaneseFont.cs)。Windows 標準の日本語フォントを起動時に登録します。[SubMeshAlphaFix.cs](QudJPLang/SubMeshAlphaFix.cs) は、ツールチップで日本語が透明になる問題を直します |
| データの訳（アイテム・クリーチャー・変異・書物など） | [tools/build_ja.py](tools/build_ja.py) が、ゲームの雛形 `ExampleLanguage/*.example.xml` に沿って、手訳 `tools/data/<名前>.tsv` から `*.ja.xml` を作ります。手訳に無い項目は、UI 辞書を英文の完全一致で引いて埋めます（材料名や内部の識別名には辞書を当てません） |
| 文法 | [QudJPLang/TranslatorJapanese.cs](QudJPLang/TranslatorJapanese.cs)。ゲームが言語「日本語」のときに使う文法クラスです。冠詞を付けない、持ち主を「〇〇の」で前に付ける、列挙を「A、B、C」「AとB」にする、数を算用数字にする、日本語の文字の前後でも改行する、を受け持ちます。この文法クラスを通らない英語の規則（所有格の 's・不定冠詞 a/an・複数形の -s）は [GrammarPatches.cs](QudJPLang/GrammarPatches.cs) で、日本語のときだけ差し替えます。物の名前を組み立てるとき、日本語の語同士（「彫り刻まれた」＋「青銅の短剣」）の間には空白を入れません（`JapaneseDescriptionBuilder`）。文字数で折り返すときは、全角 1 文字を半角 1.7 文字分と数えます（英語版の 1.5 だと、行末の数文字が次の短い行に落ちていた） |
| プレイヤーの代名詞 | [QudJPLang/Localization/PronounSets.ja.xml](QudJPLang/Localization/PronounSets.ja.xml)。プレイヤーが主語の文で you → あなた になります |
| 会話 | [tools/conv/](tools/conv/) の自作訳を、`Strings.Conversations.ja.xml` にまとめます |
| DLC で増えたデータ | DLC 側のデータ（`StreamingAssets/DLC/Diaspora`）には雛形がありません。build_ja.py の `make_dlc_examples` が、Base の雛形から「どのタグのどの属性を訳すか」を読み取り、DLC の XML から雛形もどき（`tools/report/dlc-examples/DLC.<フォルダ>.<ファイル>.example.xml`）を作ります。訳は [tools/data/DLC.tsv](tools/data/DLC.tsv) の手訳で埋めます。雛形に乗らないもの（遺伝型の説明文・移動手段・スキル）は [QudJPLang/Localization/](QudJPLang/Localization/) に手訳の XML を置きます（例: [Skills.Diaspora.ja.xml](QudJPLang/Localization/Skills.Diaspora.ja.xml)、[Strings.Diaspora.ja.xml](QudJPLang/Localization/Strings.Diaspora.ja.xml)）。同じ名前の手訳 XML があれば、生成したものより優先します |
| クエストの経験値 | 訳の XML を読むとクエストの定義が読み直され、経験値などが消えます。[tools/fix_quests_xml.py](tools/fix_quests_xml.py) が、元の Quests.xml から訳さない属性を `Quests.ja.xml` に写します |
| アビリティ欄の能力名 | [QudJPLang/AbilityNamePatch.cs](QudJPLang/AbilityNamePatch.cs)。セーブに英語で保存された能力名を、表示のときだけ UI 辞書で訳します |
| 本の折り返し | [QudJPLang/BookWrap.cs](QudJPLang/BookWrap.cs)。ゲームは本の文章を空白でしか折り返さないので、日本語を含む段落にだけ、ページを作る前に 1 行の文字数で改行を入れます |
| マップに浮かぶ文字 | [QudJPLang/MapTextJa.cs](QudJPLang/MapTextJa.cs)。叫び声やダメージ表示など、マップ上に浮かぶ文字を日本語フォントで出します |
| 取りこぼし対策 | [QudJPLang/Fallback.cs](QudJPLang/Fallback.cs)。多言語対応を通らずコードで英語のまま組み立てられる文（行動のメッセージ・メニュー・ポップアップ・防具の耐性の行など）を、表示の直前に UI 辞書・メッセージのパターン（Data/ui-*.tsv）で訳します |
| コードの中の文（メニュー・メッセージ・ポップアップなど） | 文字列テーブル `Strings.ja.xml` を生成します（下記） |

#### 文字列テーブル（Strings.ja.xml）

ゲームのコードの中の英文は、文字列テーブルで訳します。訳す対象は、ゲームに入っている雛形 `StreamingAssets/Base/ExampleLanguage/Strings*.example.xml` の約5,400件です。[tools/build_strings_ja.py](tools/build_strings_ja.py) が、雛形の ID（英文）を次の順で引いて訳を埋めます。

1. [tools/strings/strings-ja-*.tsv](tools/strings/)：手訳（最優先）
2. [tools/overrides/*.xml](tools/overrides/)：早い時期に作った訳
3. UI 辞書：[tools/ui-overrides.tsv](tools/ui-overrides.tsv) と `tools/ui-dict-*.tsv`。数値・変数入りの文は、[tools/ui-templates*.tsv](tools/ui-templates.tsv) の型や [tools/ui-messages.tsv](tools/ui-messages.tsv) のパターンでも引きます

どれにもない文は英語のまま残り、[tools/strings/untranslated.tsv](tools/strings/untranslated.tsv) に一覧が出ます（配置のたびに作り直されます）。

その後、[tools/term_replace.py](tools/term_replace.py) で訳語をそろえ、[tools/finalize_xml.py](tools/finalize_xml.py) でタブの除去と `Lang="ja"` の付与をします。最後に [tools/check_strings_ja.py](tools/check_strings_ja.py) で検査します。訳に、原文にない変数（`=subject.T=` など）があると、配置はエラーで止まります。

### 訳の足し方

| ファイル | 中身 | 書き方 |
|---|---|---|
| `tools/strings/strings-ja-NN.tsv` | 文字列テーブルの手訳。`untranslated.tsv` の行をコピーして訳を書く | `英語の ID<TAB>訳`（改行は `\n`）。変数 `=...=` と色指定 `{{W|...}}` は原文のまま残す |
| `tools/conv/*.txt` | 会話の自作訳 | `### 会話ID \| 場所` / `> 英語原文` / 訳 |
| [tools/terms.tsv](tools/terms.tsv) | 全訳文の一括置換（訳語の統一） | `置換前<TAB>置換後` |
| [tools/ui-overrides.tsv](tools/ui-overrides.tsv) | UI 辞書の上書き（最優先） | `英語<TAB>訳` |
| `tools/data/<名前>.tsv` | データの手訳。`<名前>` は雛形のファイル名（`Books`・`Liquids`・`Manual` など）、DLC 分は `DLC` | `英語<TAB>訳`（改行は `\n`）。▶ と前後の空白を無視して引く |

訳の文体・用語集は [docs/translation-style.md](docs/translation-style.md) にあります。チュートリアルは「です・ます」、メッセージログは「だ・である」です。

#### 訳の集計と検査

配置のたびに、まだ英語の項目の一覧を `tools/strings/`（`coverage-data.tsv`・`untranslated.tsv`）に、原文と訳の比較表を `tools/report/compare.html` に書き出します。ゲームの配置を変えずに試すときは、`-ModsPath` に別のフォルダを指定します。

設定の選択肢（`Values="Fit|▶Fit,Cover|▶Cover"`）は、`値|表示名` の表示名だけを手訳で置き換えます（build_ja.py）。英語の名前の組み立てに使う語（ゾーンの地形の材料名 `stag`、冠詞、真偽値、操作メニューの `preferToHighlight` と同じ綴りの語など）は訳しません。

検査だけをやり直したいときは、次のように実行します。

```powershell
python tools/check_strings_ja.py "<Mods>\QudJPLang\Localization\Strings.ja.xml"          # 変数・色指定・英語の残り
python tools/check_strings_ja.py "<Mods>\QudJPLang\Localization\Strings.ja.xml" --short  # 短い UI 文の一覧（文脈なしで誤訳しやすい）
```

### 現在の状況と制約（2026-12 時点、ビルド 2.0.213.26）

- 訳の件数は、上の「翻訳の進み具合」にまとめています。`deploy.ps1` を実行したあと `python tools/coverage.py` を実行すると、README に貼る表が出ます。`--list` で未訳の一覧、`--keep` で英語のままでよいと判断したものの一覧が見られます。判断の規則は [tools/coverage.py](tools/coverage.py) の `KEEP` にあります
- **プレイヤー以外の代名詞は英語のまま**：he / she / it などはゲームの雛形に訳す場所がありません。訳文では代名詞の変数を使わずに書きます
- 比較や解析に使われる文字列（キー名・パーツ名など）は訳しません。訳すとゲームの動きが壊れます

---

## 手元にだけ置くもの

ゲーム本体のデータを含むため、次のものはリポジトリに入れていません（.gitignore 済み）。

| 場所 | 内容 |
|---|---|
| `reference/` | 公式の見本（ExampleLanguage）や会話の英語原文のコピー |
| `snapshots/` | 生成済みの MOD 一式など |
| `dist/` | release.ps1 で作る導入用の zip |
| `jp-localization-skill/` | 他から持ってきた翻訳用の skill |

---

## ライセンス・クレジット

- このリポジトリで自作したコードと訳文は [MIT License](LICENSE)（© 2026 humix2）です。著作権表示とライセンス文を残せば、改変や再配布は自由です
- **ゲームの英語原文・固有名・設定は MIT License の対象外です。** 権利は Freehold Games にあります。`tools/conv`・`tools/data` などに入っている英語原文は、訳と対応させるための見出しです。開発側が翻訳者向けに公開している [example language](https://github.com/gnarf/caves-of-qud-example-language) と、[公式 Wiki の翻訳の手引き](https://wiki.cavesofqud.com/wiki/Localization:Overview)の仕組みに沿って使っています（DLC の原文は example language に含まれていません）
- 2026-12-19 までのこの MOD（旧名 QudJP Lang）と、タグ `legacy-final` の QudJP Lite は、QudJP（Steam ワークショップ 3718988020、MIT License、© ToaruPen & Contributors）の翻訳データを使っていました。今の版には含まれていません
- [QudJPLang/MapTextJa.cs](QudJPLang/MapTextJa.cs)の考え方（浮かぶ文字のフォントの差し替え、タイル文字の粒子の出し直し）は、「ケイブス・オブ・クアド 日本語化パッチ」（髭匠さん、MIT License）を参考にしました。コードは書き直したもので、訳文は使っていません
- Caves of Qud は Freehold Games, LLC の作品です。このリポジトリは非公式の個人プロジェクトで、Freehold Games とは関係ありません
