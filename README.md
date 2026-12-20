# Caves of Qud 日本語化（非公式）

Caves of Qud を日本語で遊ぶための MOD「QudJP Lang」と、それを作るツール一式です。個人で作っている非公式のものです。

## 導入方法（遊ぶ人向け）

**必要なもの:** Windows 版の Caves of Qud（DLC「Diaspora」以降の、メインメニューに **Language** があるビルド）。ほかの日本語化 MOD は要りません。

1. [Releases](https://github.com/humix2/CavesOfQud-ja-unofficial-/releases) から `QudJPLang-v○○.zip` をダウンロードして展開する
2. ゲームを終了し、エクスプローラーのアドレス欄に `%USERPROFILE%\AppData\LocalLow\Freehold Games\CavesOfQud` を貼り付けて開く
3. `QudJPLang` フォルダを丸ごと `Mods` フォルダの中に置く（`Mods` が無ければ作る。`Mods\QudJPLang\manifest.json` がある形になれば正解）
4. ゲームを起動し、Mods 画面で「QudJP Lang」を有効にする（ほかの日本語化 MOD は無効にする）
5. メインメニューの **Language** で「日本語」を選ぶ

- **更新するとき:** 古い `QudJPLang` フォルダを消してから、新しいものを置いてください。上書きだと古いファイルが残ります
- **やめるとき:** Language を英語に戻し、`QudJPLang` フォルダを消してください
- **英語のままのところ:** 村のクエストの依頼文、三人称の代名詞などは英語のままです。`QUIT` など、確認のために打ち込む言葉もわざと英語のままにしています
- **途中のセーブで使うとき:** 村や歴史の文は世界を作るときに決まるので、新しく始めたゲームから日本語になります

## 翻訳の進み具合

v0.1.0（2026-12-20、ゲームのビルド 2.0.213.26）の時点で、22,145 件のうち 20,571 件（**約 92%**）が訳済みです。

| 種類 | 訳済み | 全体 | 割合 |
|---|---:|---:|---:|
| 会話 | 4,535 | 4,572 | 99.1% |
| メニュー・メッセージなど、コードの中の文 | 5,566 | 5,661 | 98.3% |
| アイテム・食べ物・改造 | 2,377 | 2,594 | 91.6% |
| 生き物・派閥 | 2,130 | 2,407 | 88.4% |
| 家具・壁・隠しオブジェクト | 1,687 | 1,962 | 85.9% |
| 変異・スキル・能力 | 1,141 | 1,142 | 99.9% |
| 本 | 251 | 263 | 95.4% |
| クエスト | 218 | 256 | 85.1% |
| 地名・地形 | 720 | 937 | 76.8% |
| 設定・操作メニュー | 589 | 847 | 69.5% |
| DLC「Diaspora」のデータ | 395 | 408 | 96.8% |
| その他のデータ | 962 | 1,096 | 87.7% |
| **合計** | **20,571** | **22,145** | **92.8%** |

100% にならないのは、訳さないほうがよいものも件数に入っているためです。残りの大半は、冠詞（the / some）、設定値（true / false）、内部の識別名、英雄の肩書きと照らし合わせる語（訳すと能力や装備が付かなくなる）、開発用の仮の文です。

**これから訳すもの**

- [ ] 村のクエストの依頼文、好かれる・嫌われる理由、墓碑の文（文を組み立てる英語の語句、約 350 個。上の表には入っていません）
- [ ] 生き物の子どもの鳴き声、村人が物を欲しがる理由（約 45 件）
- [ ] 「現れる」「消える」などの既定の動詞（約 20 件）

**訳せないもの:** he / she / it などの三人称の代名詞は、ゲーム側に訳す場所がないため英語のままです。

ここから下は、訳を直したり自分で組み立てたりする人向けの説明です。

---

## このリポジトリの中身

DLC「Diaspora」以降のゲーム本体には、公式の多言語対応が入りました。翻訳は XML で渡します。このリポジトリでは、その仕組みを使う日本語言語パック **QudJP Lang** を主に作っています。

| 版 | 対象 | 状態 | 場所 |
|---|---|---|---|
| **QudJP Lang** | DLC Diaspora 以降のブランチ | **主力・作業中** | [QudJPLang/](QudJPLang/)、[deploy.ps1](deploy.ps1)、[tools/](tools/) |
| QudJP Lite | 通常版（多言語対応のないビルド） | 保守のみ | [legacy/](legacy/) |
| QudJA | 旧 `lang-experimental` ブランチ | 終了（記録用） | [legacy/](legacy/) |

QudJP Lang の訳はすべて自作で、ほかの MOD は要りません（2026-12-20 から）。通常版用の QudJP Lite だけは、今もワークショップの日本語化 MOD「QudJP」（MIT License）の翻訳データを使います。

---

## QudJP Lang（DLC 版・日本語言語パック）

### 自分で組み立てる

1. PowerShell で `./deploy.ps1` を実行する（Python 3 が必要）
   - ゲームのインストール先が既定と違う場合は、引数で指定します

     ```powershell
     ./deploy.ps1 -GamePath "<steamapps>\common\Caves of Qud"
     ```

   - 出力を `| Select-Object` などで途中で切らないでください。スクリプトごと止まります
   - .NET SDK（`dotnet`）があれば、配置の前に C# のコンパイル確認をします（[tools/compile-check/](tools/compile-check/)）。エラーがあれば配置しません
2. ゲームを起動し、Mods 画面で「QudJP Lang」を有効にする（「QudJP Lite」「QudJP」は無効）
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
| 本の折り返し | [QudJPLang/BookWrap.cs](QudJPLang/BookWrap.cs)。ゲームは本の文章を空白でしか折り返さないので、日本語を含む段落にだけ、ページを作る前に 1 行の文字数で改行を入れます（QudJP Lite から移植） |
| マップに浮かぶ文字 | [QudJPLang/MapTextJa.cs](QudJPLang/MapTextJa.cs)。叫び声やダメージ表示など、マップ上に浮かぶ文字を日本語フォントで出します |
| 取りこぼし対策 | [QudJPLang/Fallback.cs](QudJPLang/Fallback.cs)。多言語対応を通らずコードで英語のまま組み立てられる文（行動のメッセージ・メニュー・ポップアップ・防具の耐性の行など）を、表示の直前に UI 辞書・メッセージのパターン（Data/ui-*.tsv）で訳します。QudJP Lite から移植したものです |
| コードの中の文（メニュー・メッセージ・ポップアップなど） | 文字列テーブル `Strings.ja.xml` を生成します（下記） |

#### 文字列テーブル（Strings.ja.xml）

ゲームのコードの中の英文は、文字列テーブルで訳します。訳す対象は、ゲームに入っている雛形 `StreamingAssets/Base/ExampleLanguage/Strings*.example.xml` の約5,400件です。[tools/build_strings_ja.py](tools/build_strings_ja.py) が、雛形の ID（英文）を次の順で引いて訳を埋めます。

1. [tools/strings/strings-ja-*.tsv](tools/strings/)：手訳（最優先）
2. [tools/overrides/*.xml](tools/overrides/)：旧 QudJA で作った訳
3. UI 辞書：[tools/ui-overrides.tsv](tools/ui-overrides.tsv) と `tools/ui-dict-*.tsv`。数値・変数入りの文は、[tools/ui-templates*.tsv](tools/ui-templates.tsv) の型や [tools/ui-messages.tsv](tools/ui-messages.tsv) のパターンでも引きます

どれにもない文は英語のまま残り、[tools/strings/untranslated.tsv](tools/strings/untranslated.tsv) に一覧が出ます（配置のたびに作り直されます）。

その後、[tools/term_replace.py](tools/term_replace.py) で訳語をそろえ、[tools/finalize_xml.py](tools/finalize_xml.py) でタブの除去と `Lang="ja"` の付与をします。最後に [tools/check_strings_ja.py](tools/check_strings_ja.py) で検査します。訳に、原文にない変数（`=subject.T=` など）があると、配置はエラーで止まります。

### 訳の足し方

| ファイル | 中身 | 書き方 |
|---|---|---|
| `tools/strings/strings-ja-NN.tsv` | 文字列テーブルの手訳。`untranslated.tsv` の行をコピーして訳を書く | `英語の ID<TAB>訳`（改行は `\n`）。変数 `=...=` と色指定 `{{W|...}}` は原文のまま残す |
| `tools/conv/*.txt` | 会話の自作訳 | `### 会話ID \| 場所` / `> 英語原文` / 訳 |
| [tools/terms.tsv](tools/terms.tsv) | 全訳文の一括置換（訳語の統一） | `置換前<TAB>置換後` |
| [tools/ui-overrides.tsv](tools/ui-overrides.tsv) | UI 辞書の上書き（Lite と共用） | `英語<TAB>訳` |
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

- 訳の件数は、上の「翻訳の進み具合」にまとめています。新しい版を出すときは、`tools/strings/` の `coverage-data.tsv`・`untranslated.tsv` と配置時の表示を見て更新します
- **プレイヤー以外の代名詞は英語のまま**：he / she / it などはゲームの雛形に訳す場所がありません。訳文では代名詞の変数を使わずに書きます
- 比較や解析に使われる文字列（キー名・パーツ名など）は訳しません。訳すとゲームの動きが壊れます

---

## legacy/（通常版用・旧版）

DLC 版の言語パックに直接関わらないものは [legacy/](legacy/) に移しました。

| 場所 | 内容 |
|---|---|
| [legacy/QudJPLite/](legacy/QudJPLite/)、[legacy/deploy-lite.ps1](legacy/deploy-lite.ps1) | **QudJP Lite**：多言語対応のない通常版用の日本語化 MOD。Harmony で UI の文字列を差し替えます。DLC 版でもコンパイルは通りますが、DLC 版では QudJP Lang を使ってください |
| [legacy/tools/](legacy/tools/) | Lite 専用の訳データ（名前の部品 `name-words.tsv`、料理 `cooking-words.tsv`、会話のコード `conv-code.tsv`）と、QudJA の生成スクリプト |
| [legacy/compile-check/](legacy/compile-check/) | Lite のコンパイル確認用プロジェクト |
| [legacy/QudJA/](legacy/QudJA/)、[legacy/deploy-qudja.ps1](legacy/deploy-qudja.ps1) | **QudJA**：旧 `lang-experimental` ブランチ用の言語パック（終了。訳は tools/overrides に引き継ぎ） |

### QudJP Lite の使い方（通常版）

1. QudJP（3718988020）をサブスクライブし、ゲーム内では無効にする（翻訳データの取得元。サブスクライブをやめると Lite は作り直せません）
2. `./legacy/deploy-lite.ps1` を実行する（Steam の場所が違うときは `-QudJPPath` と `-GamePath` で指定）
3. Mods 画面で「QudJP Lite」を有効にして再起動する（QudJP Lang は無効）

Lite は、共用の訳データ（`tools/conv`、`tools/ui-*.tsv`、`tools/terms.tsv`）をリポジトリ直下の tools から読みます。表示のたびに走る処理は、辞書引きと、覚えておいた結果の再利用だけです。正規表現は、メッセージやポップアップが出る瞬間に1回だけ使います。

---

## 手元にだけ置くもの

ゲーム本体のデータを含むため、次のものはリポジトリに入れていません（.gitignore 済み）。

| 場所 | 内容 |
|---|---|
| `reference/` | 公式の見本（ExampleLanguage）や会話の英語原文のコピー |
| `snapshots/` | 生成済みの MOD 一式など |
| `dist/` | release.ps1 で作る導入用の zip、legacy/tools/build_ja.py の出力 |
| `jp-localization-skill/` | 他から持ってきた翻訳用の skill |

---

## ライセンス・クレジット

- このリポジトリで自作したコードと訳文は [MIT License](LICENSE)（© 2026 humix2）です。著作権表示とライセンス文を残せば、改変や再配布は自由です
- **ゲームの英語原文・固有名・設定は MIT License の対象外です。** 権利は Freehold Games にあります。`tools/conv`・`tools/data` などに入っている英語原文は、訳と対応させるための見出しです。開発側が翻訳者向けに公開している [example language](https://github.com/gnarf/caves-of-qud-example-language) と、[公式 Wiki の翻訳の手引き](https://wiki.cavesofqud.com/wiki/Localization:Overview)の仕組みに沿って使っています（DLC の原文は example language に含まれていません）
- QudJP Lite は、QudJP（Steam ワークショップ 3718988020、MIT License、© ToaruPen & Contributors）の翻訳データを使います。配置時に `LICENSE-QudJP.txt` を同梱します。QudJP Lang も 2026-12-19 までは同じデータを使っていました
- [QudJPLang/MapTextJa.cs](QudJPLang/MapTextJa.cs)の考え方（浮かぶ文字のフォントの差し替え、タイル文字の粒子の出し直し）は、「ケイブス・オブ・クアド 日本語化パッチ」（髭匠さん、MIT License）を参考にしました。コードは書き直したもので、訳文は使っていません
- Caves of Qud は Freehold Games, LLC の作品です。このリポジトリは非公式の個人プロジェクトで、Freehold Games とは関係ありません
