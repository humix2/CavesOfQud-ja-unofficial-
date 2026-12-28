# Caves of Qud 日本語化（Diaspora 版）（言語パック QudJPLang）をゲームのローカル Mods フォルダへ配置する。
# ゲーム本体の多言語対応を使う: 翻訳 XML のルートに Lang="ja" を付け、言語「日本語」を選んだときだけ読ませる。
#   - データ・会話の訳: ゲームの雛形 ExampleLanguage に沿って、自作の訳（tools/data・tools/conv）から生成
#   - コードの中の文: 文字列テーブル Strings.ja.xml（tools/strings の手訳 ＋ 早い時期の訳 ＋ UI 辞書から生成）
# 実行には Python 3 が要る。出力は切らずに実行すること（| Select などで途中で切るとスクリプトごと止まる）。
param(
    [string]$ModsPath  = "$env:USERPROFILE\AppData\LocalLow\Freehold Games\CavesOfQud\Mods",
    [string]$GamePath  = "D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud",
    [switch]$SkipCompileCheck
)
$ErrorActionPreference = 'Stop'

$src   = Join-Path $PSScriptRoot 'QudJPLang'
$tools = Join-Path $PSScriptRoot 'tools'
$base  = Join-Path $GamePath 'CoQ_Data\StreamingAssets\Base'
$repDir = Join-Path $tools 'strings'
$compareHtml = Join-Path $tools 'report\compare.html'

$dest  = Join-Path $ModsPath 'QudJPLang'

if (-not (Test-Path (Join-Path $base 'ExampleLanguage'))) {
    throw "ゲームに ExampleLanguage がありません: $base`nDLC Diaspora 以降のブランチで実行してください。"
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

# ワークショップの作品情報（作品番号の入った workshop.json と紹介画像）は、ゲームが配置先のフォルダに書く。
# 消すと次の更新が別の作品になってしまうので、先に workshop/ へ控えておき、組み立てたあとで戻す。
# ゲームの Mods フォルダに置くときだけ行う（release.ps1 の zip や試しの組み立てには入れない）
$workshop = Join-Path $PSScriptRoot 'workshop'
$gameMods = "$env:USERPROFILE\AppData\LocalLow\Freehold Games\CavesOfQud\Mods"
$forGame = [IO.Path]::GetFullPath($ModsPath).TrimEnd('\') -eq [IO.Path]::GetFullPath($gameMods).TrimEnd('\')
if ($forGame) {
    foreach ($n in 'workshop.json', 'preview.png') {
        $f = Join-Path $dest $n
        if (Test-Path $f) { Copy-Item $f (Join-Path $workshop $n) -Force }
    }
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
$convWork = Join-Path $work 'conv'
$locDest = Join-Path $dest 'Localization'
New-Item -ItemType Directory -Force $locDest | Out-Null

# UI 辞書・メッセージのパターン・数値入りの文の型（どれも自作）。
# データ XML・文字列テーブルの生成に使い、実行時の取りこぼし対策（Fallback.cs）用に Data/ にも置く
Invoke-Py 'UI辞書の生成' (Join-Path $tools 'build_ui_dict.py') (Join-Path $work 'ui-dictionary.tsv')
Invoke-Py 'メッセージのパターンの生成' (Join-Path $tools 'build_message_patterns.py') (Join-Path $work 'ui-messages.tsv')
$tpl = Get-ChildItem $tools -Filter 'ui-templates*.tsv' | Sort-Object Name | ForEach-Object { [IO.File]::ReadAllText($_.FullName, [Text.Encoding]::UTF8) }
[IO.File]::WriteAllText((Join-Path $work 'ui-templates.tsv'), ($tpl -join "`n"), (New-Object Text.UTF8Encoding $false))
$dataDest = Join-Path $dest 'Data'
New-Item -ItemType Directory -Force $dataDest | Out-Null
foreach ($n in 'ui-dictionary.tsv','ui-messages.tsv','ui-templates.tsv') { Copy-Item (Join-Path $work $n) (Join-Path $dataDest $n) }
# 生き物の名前の対応（英語で遊んだころの冒険の記録に残る名前を訳すため）。色指定は外す
$names = foreach ($f in 'Creatures.tsv','Data.tsv') {
    [IO.File]::ReadAllLines((Join-Path $tools "data\$f")) | ForEach-Object { $_ -replace '\{\{[^|{}]+\||\}\}', '' } |
        Where-Object { $_ -match "^[A-Za-z][A-Za-z ,'-]{2,50}\t[^\t=]+$" }
}
[IO.File]::WriteAllText((Join-Path $dataDest 'creature-names.tsv'), (((@($names) + "Elder Irudad`tイルーダッド長老", "Warden Indrix, Goatfolk Pariah`t監視官インドリクス、ヤギ人のはぐれ者") | Select-Object -Unique) -join "`n") + "`n", (New-Object Text.UTF8Encoding $false))

# 会話の自作訳（tools/conv）を当てる土台。空の会話ファイルに、訳のある文だけを足していく
New-Item -ItemType Directory -Force $convWork | Out-Null
foreach ($n in 'Conversations.jp.xml', 'HiddenConversations.jp.xml') {
    [IO.File]::WriteAllText((Join-Path $convWork $n), "<conversations />`n")
}
Invoke-Py '会話の自作訳の適用' (Join-Path $tools 'conv_tool.py') apply (Join-Path $base 'Conversations.xml') (Join-Path $convWork 'Conversations.jp.xml') (Join-Path $tools 'conv')
# 隠し会話（レシェフ・終盤のバラサラムなど。HiddenConversations.xml）の自作訳は tools/conv/hidden に分けて置く
Invoke-Py '隠し会話の自作訳の適用' (Join-Path $tools 'conv_tool.py') apply (Join-Path $base 'HiddenConversations.xml') (Join-Path $convWork 'HiddenConversations.jp.xml') (Join-Path $tools 'conv\hidden')
Invoke-Py 'データ XML・会話の生成' (Join-Path $tools 'build_ja.py') --game $base --pack-in $convWork --pack-out $locDest --pack-report (Join-Path $repDir 'coverage-data.tsv') --pack-ui-dict (Join-Path $work 'ui-dictionary.tsv')
# 文字列テーブル。ゲームの雛形 ExampleLanguage/Strings*.example.xml の ID（英文）を、次の順で引く:
#   tools/strings/strings-ja-*.tsv（手訳） > tools/overrides/*.xml（早い時期の訳） > UI 辞書（ui-overrides・ui-dict-*）
$dicts = @(Get-ChildItem (Join-Path $tools 'strings') -Filter 'strings-ja-*.tsv' | Sort-Object Name | ForEach-Object FullName) +
         @(Get-ChildItem (Join-Path $tools 'overrides') -Filter '*.xml' | Sort-Object Name | ForEach-Object FullName) +
         @(Join-Path $work 'ui-dictionary.tsv')
$strings = Join-Path $locDest 'Strings.ja.xml'
Invoke-Py '文字列テーブルの生成' (Join-Path $tools 'build_strings_ja.py') (Join-Path $base 'ExampleLanguage') ($dicts -join ';') (Join-Path $work 'ui-messages.tsv') (Join-Path $work 'ui-templates.tsv') $strings (Join-Path $repDir 'untranslated.tsv')

# 訳語の一括置換（tools/terms.tsv）。呼び名のゆれをそろえる（文字列テーブルも対象）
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

# キャラクター作成の説明行に訳の抜けがないか（DLC の分は手書きの表で訳すので、ほかの集計に出ない）
Invoke-Py 'キャラクター作成の説明行の検査' (Join-Path $tools 'check_chargen.py') (Join-Path $GamePath 'CoQ_Data\StreamingAssets') $locDest

# 操作の割り当て画面の名前に訳の抜けがないか（多言語対応を通らないので、ほかの集計に出ない）
Invoke-Py '操作の割り当ての名前の検査' (Join-Path $tools 'check_commands.py') (Join-Path $GamePath 'CoQ_Data\StreamingAssets') (Join-Path $dataDest 'commands.tsv')

# 原文と訳の比較表（tools/report/compare.html。未訳・英語のままの項目を見比べる）
Invoke-Py '比較表の作成' (Join-Path $tools 'compare_xml.py') (Join-Path $base 'ExampleLanguage') $locDest $compareHtml

# 控えておいた作品情報を戻す。題名・説明は workshop/ の title.txt・description.txt が正（ゲーム画面で直しても上書きする）
if ($forGame) {
    Copy-Item (Join-Path $PSScriptRoot 'LICENSE') (Join-Path $dest 'LICENSE.txt')
    $image = Join-Path $workshop 'preview.png'
    if (Test-Path $image) { Copy-Item $image $dest }
    $info = Join-Path $workshop 'workshop.json'
    if (Test-Path $info) {
        # ゲームは前より短い内容を書くとき、古い末尾を残す（File.OpenWrite）。最初の {…} だけを読む
        $w = [regex]::Match([IO.File]::ReadAllText($info), '(?s)^\s*\{.*?\n\}').Value | ConvertFrom-Json -AsHashtable
        if (-not $w['WorkshopId']) { throw "workshop/workshop.json に作品番号（WorkshopId）がありません" }
        $w['Title'] = [IO.File]::ReadAllText((Join-Path $workshop 'title.txt')).Trim()
        $w['Description'] = [IO.File]::ReadAllText((Join-Path $workshop 'description.txt')).Replace("`r`n", "`n").Trim()
        if (-not $w['Tags']) { $w['Tags'] = 'Localization,Japanese' }
        if (-not $w['Visibility']) { $w['Visibility'] = '0' }   # 0 = 非公開（初めは非公開で上げて確かめる）
        if (Test-Path $image) { $w['ImagePath'] = 'preview.png' }
        $json = ($w | ConvertTo-Json) + "`n"
        foreach ($p in $info, (Join-Path $dest 'workshop.json')) { [IO.File]::WriteAllText($p, $json, (New-Object Text.UTF8Encoding $false)) }
        Write-Host "ワークショップの作品情報を戻しました（作品番号 $($w['WorkshopId'])）"
    }
}

Write-Host "配置完了: $dest（翻訳 XML $((Get-ChildItem $locDest -Filter *.xml).Count) ファイル、すべて自作の訳）"
Write-Host "Mods 画面で 「Caves of Qud 日本語化（Diaspora 版）」を有効にし（ほかの日本語化 MOD は無効）、メインメニューの Language で「日本語」を選んでください。"
