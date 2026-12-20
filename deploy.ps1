# QudJP Lang（DLC Diaspora 版向けの日本語言語パック）をゲームのローカル Mods フォルダへ配置する。
# ゲーム本体の多言語対応を使う: 翻訳 XML のルートに Lang="ja" を付け、言語「日本語」を選んだときだけ読ませる。
#   - データ・会話の訳: ゲームの雛形 ExampleLanguage に沿って、QudJP (MIT License) の訳と会話の自作訳（tools/conv）から生成
#   - コードの中の文: 文字列テーブル Strings.ja.xml（tools/strings の手訳 ＋ 旧 QudJA の訳 ＋ UI 辞書から生成）
# 実行には Python 3 が要る。出力は切らずに実行すること（| Select などで途中で切るとスクリプトごと止まる）。
param(
    [string]$QudJPPath = "D:\Program Files (x86)\Steam\steamapps\workshop\content\333640\3718988020",
    [string]$ModsPath  = "$env:USERPROFILE\AppData\LocalLow\Freehold Games\CavesOfQud\Mods",
    [string]$GamePath  = "D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud",
    [switch]$SkipCompileCheck,
    # QudJP の訳を使わず、自作の訳だけで組み立てる（自作でどこまで訳せているかを見る）。
    # 集計は tools/report/noqudjp/ に書き出し、tools/strings の集計は書き換えない。
    # 配置先も -ModsPath を指定しなければ tools/report/noqudjp/Mods にする（ゲームの配置を壊さない）
    [switch]$NoQudJP
)
$ErrorActionPreference = 'Stop'

$src   = Join-Path $PSScriptRoot 'QudJPLang'
$tools = Join-Path $PSScriptRoot 'tools'
$base  = Join-Path $GamePath 'CoQ_Data\StreamingAssets\Base'
$repDir = Join-Path $tools 'strings'
$compareHtml = Join-Path $tools 'report\compare.html'

if ($NoQudJP) {
    $repDir = Join-Path $tools 'report\noqudjp'
    $compareHtml = Join-Path $repDir 'compare.html'
    if (-not $PSBoundParameters.ContainsKey('ModsPath')) { $ModsPath = Join-Path $repDir 'Mods' }
    # 中身の無い QudJP の代わり（会話の自作訳を当てる土台として、空の会話ファイルだけ置く）
    $QudJPPath = Join-Path ([IO.Path]::GetTempPath()) 'qudjplang-noqudjp'
    if (Test-Path $QudJPPath) { Remove-Item $QudJPPath -Recurse -Force }
    $stubLoc = Join-Path $QudJPPath 'Localization'
    New-Item -ItemType Directory -Force $stubLoc, $repDir | Out-Null
    foreach ($n in 'Conversations.jp.xml', 'HiddenConversations.jp.xml') {
        [IO.File]::WriteAllText((Join-Path $stubLoc $n), "<conversations />`n")
    }
}
$dest  = Join-Path $ModsPath 'QudJPLang'

if (-not (Test-Path (Join-Path $QudJPPath 'Localization'))) {
    throw "QudJP の翻訳データが見つかりません: $QudJPPath`nワークショップで QudJP をサブスクライブしたままにしてください（ゲーム内では無効で OK）。"
}
if (-not (Test-Path (Join-Path $base 'ExampleLanguage'))) {
    throw "ゲームに ExampleLanguage がありません: $base`nDLC Diaspora 以降のブランチで実行してください（通常版では legacy/deploy-lite.ps1 を使う）。"
}

function Invoke-Py {
    param([string]$What)
    python -I @args
    if ($LASTEXITCODE -ne 0) { throw "$What に失敗しました" }
}

# 配置前のコンパイル確認（文法クラス・フォント登録の C#）。エラーがあれば配置しない（壊れた MOD を Mods フォルダに入れないため）
$managed = Join-Path $GamePath 'CoQ_Data\Managed'
$checkProj = Join-Path $tools 'compile-check\QudJPLang.Check.csproj'
if ($SkipCompileCheck) {
    Write-Warning "コンパイル確認を省略しました (-SkipCompileCheck)"
} elseif (-not (Get-Command dotnet -ErrorAction SilentlyContinue)) {
    Write-Warning "dotnet が見つからないため、コンパイル確認を省略しました（.NET SDK を入れると配置前に確認できます）"
} else {
    $out = & dotnet build $checkProj -v q -nologo "-p:GameManaged=$managed" 2>&1
    if ($LASTEXITCODE -ne 0) {
        $out | Select-String 'error' | Select-Object -First 20 | ForEach-Object { Write-Host $_.Line -ForegroundColor Red }
        throw "コンパイルエラーがあるため配置を中止しました（今の配置はそのまま残っています）。"
    }
    Write-Host "コンパイル確認: OK"
}

# 古い配置を消してから作り直す（このフォルダは本スクリプト専用）
if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
New-Item -ItemType Directory -Force $dest | Out-Null

# MOD 本体（manifest・言語の登録・日本語フォントの登録・文法クラス・プレイヤーの代名詞の訳）
Copy-Item (Join-Path $src '*') $dest -Recurse

$env:PYTHONIOENCODING = 'utf-8'
$work = Join-Path ([IO.Path]::GetTempPath()) 'qudjplang-build'
if (Test-Path $work) { Remove-Item $work -Recurse -Force }
New-Item -ItemType Directory -Force $work | Out-Null
$locDest = Join-Path $dest 'Localization'
New-Item -ItemType Directory -Force $locDest | Out-Null

# UI 辞書（QudJP の辞書＋自作分）・メッセージのパターン（自作のみ）・数値入りの文の型。
# データ XML・文字列テーブルの生成に使い、実行時の取りこぼし対策（Fallback.cs）用に Data/ にも置く
Invoke-Py 'UI辞書の生成' (Join-Path $tools 'build_lite_dict.py') $QudJPPath (Join-Path $work 'ui-dictionary.tsv')
Invoke-Py 'メッセージのパターンの生成' (Join-Path $tools 'build_message_patterns.py') $QudJPPath (Join-Path $work 'ui-messages.tsv')
$tpl = Get-ChildItem $tools -Filter 'ui-templates*.tsv' | Sort-Object Name | ForEach-Object { [IO.File]::ReadAllText($_.FullName, [Text.Encoding]::UTF8) }
[IO.File]::WriteAllText((Join-Path $work 'ui-templates.tsv'), ($tpl -join "`n"), (New-Object Text.UTF8Encoding $false))
$dataDest = Join-Path $dest 'Data'
New-Item -ItemType Directory -Force $dataDest | Out-Null
foreach ($n in 'ui-dictionary.tsv','ui-messages.tsv','ui-templates.tsv') { Copy-Item (Join-Path $work $n) (Join-Path $dataDest $n) }

# QudJP の翻訳 XML は通常版向けの「データ定義を丸ごと上書きする」形式なので、そのまま置かない
# （Lang="ja" で読ませると、DLC 版では開始地点や遺伝型が壊れてワールド生成が止まる）。
# 作業用にコピーして会話の自作訳（tools/conv）を適用し、ゲームの雛形（ExampleLanguage）に沿って訳の部分だけを取り出す。
$locSrc = Join-Path $QudJPPath 'Localization'
$qudjpWork = Join-Path $work 'qudjp'
foreach ($f in Get-ChildItem $locSrc -Recurse -Filter *.xml) {
    $to = Join-Path $qudjpWork $f.FullName.Substring($locSrc.Length + 1)
    New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null
    Copy-Item $f.FullName $to
}
Invoke-Py '会話の自作訳の適用' (Join-Path $tools 'conv_tool.py') apply (Join-Path $base 'Conversations.xml') (Join-Path $qudjpWork 'Conversations.jp.xml') (Join-Path $tools 'conv')
# 隠し会話（レシェフ・終盤のバラサラムなど。HiddenConversations.xml）の自作訳は tools/conv/hidden に分けて置く
Invoke-Py '隠し会話の自作訳の適用' (Join-Path $tools 'conv_tool.py') apply (Join-Path $base 'HiddenConversations.xml') (Join-Path $qudjpWork 'HiddenConversations.jp.xml') (Join-Path $tools 'conv\hidden')
Invoke-Py 'データ XML・会話の生成' (Join-Path $tools 'build_ja.py') --game $base --qudjp $QudJPPath --pack-in $qudjpWork --pack-out $locDest --pack-report (Join-Path $repDir 'coverage-data.tsv') --pack-ui-dict (Join-Path $work 'ui-dictionary.tsv')
# 文字列テーブル。ゲームの雛形 ExampleLanguage/Strings*.example.xml の ID（英文）を、次の順で引く:
#   tools/strings/strings-ja-*.tsv（手訳） > tools/overrides/*.xml（旧 QudJA の訳） > UI 辞書（QudJP の辞書＋ui-overrides）
$dicts = @(Get-ChildItem (Join-Path $tools 'strings') -Filter 'strings-ja-*.tsv' | Sort-Object Name | ForEach-Object FullName) +
         @(Get-ChildItem (Join-Path $tools 'overrides') -Filter '*.xml' | Sort-Object Name | ForEach-Object FullName) +
         @(Join-Path $work 'ui-dictionary.tsv')
$strings = Join-Path $locDest 'Strings.ja.xml'
Invoke-Py '文字列テーブルの生成' (Join-Path $tools 'build_strings_ja.py') (Join-Path $base 'ExampleLanguage') ($dicts -join ';') (Join-Path $work 'ui-messages.tsv') (Join-Path $work 'ui-templates.tsv') $strings (Join-Path $repDir 'untranslated.tsv')

# 訳語の一括置換（tools/terms.tsv）。QudJP の訳と自作訳で呼び名をそろえる（文字列テーブルも対象）
Invoke-Py '訳語の一括置換' (Join-Path $tools 'term_replace.py') (Join-Path $tools 'terms.tsv') $locDest

# クエストは読み直すとステップが作り直されるので、元の XP などの属性と抜けたステップを補う
Invoke-Py 'クエストの属性の補完' (Join-Path $tools 'fix_quests_xml.py') (Join-Path $locDest 'Quests.ja.xml') (Join-Path $base 'Quests.xml')

# 仕上げ: タブの除去と Lang="ja" の付与（全 XML）
Invoke-Py '翻訳 XML の仕上げ' (Join-Path $tools 'finalize_xml.py') $locDest

# 文字列テーブルの検査（訳に ID に無い変数があればエラーで止める）
python -I (Join-Path $tools 'check_strings_ja.py') $strings > (Join-Path $work 'check.tsv')
if ($LASTEXITCODE -ne 0) {
    Get-Content (Join-Path $work 'check.tsv') -Encoding utf8 | Select-String '^UNKNOWN_VAR' | ForEach-Object { Write-Host $_.Line -ForegroundColor Red }
    throw "文字列テーブルの訳に、ID に無い変数があります（上の一覧）"
}

# 原文と訳の比較表（tools/report/compare.html。未訳・英語のままの項目を見比べる）
Invoke-Py '比較表の作成' (Join-Path $tools 'compare_xml.py') (Join-Path $base 'ExampleLanguage') $locDest $compareHtml

if ($NoQudJP) {
    Write-Host "配置完了（QudJP なし・自作の訳だけ）: $dest"
    Write-Host "集計: $repDir（coverage-data.tsv・untranslated.tsv・compare.html）"
    return
}

# ライセンス表記（QudJP は MIT License）
Copy-Item (Join-Path $QudJPPath 'LICENSE') (Join-Path $dest 'LICENSE-QudJP.txt')

$ver = (Get-Content (Join-Path $QudJPPath 'manifest.json') -Raw | ConvertFrom-Json).Version
Write-Host "配置完了: $dest（翻訳 XML $((Get-ChildItem $locDest -Filter *.xml).Count) ファイル、QudJP $ver の訳より）"
Write-Host "Mods 画面で 'QudJP Lang' を有効にし（'QudJP Lite' は無効）、メインメニューの Language で「日本語」を選んでください。"
