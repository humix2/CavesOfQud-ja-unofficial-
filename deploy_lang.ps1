# QudJP Lang（DLC Diaspora 版向けの日本語言語パック）をゲームのローカル Mods フォルダへ配置する。
# ゲーム本体の多言語対応を使う: 翻訳 XML のルートに Lang="ja" を付け、言語「日本語」を選んだときだけ読ませる。
# 翻訳 XML はワークショップの QudJP (MIT License) から毎回コピーする（QudJP Lite と同じ）。
param(
    [string]$QudJPPath = "D:\Program Files (x86)\Steam\steamapps\workshop\content\333640\3718988020",
    [string]$ModsPath  = "$env:USERPROFILE\AppData\LocalLow\Freehold Games\CavesOfQud\Mods",
    [string]$GamePath  = "D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud"
)
$ErrorActionPreference = 'Stop'

$src  = Join-Path $PSScriptRoot 'QudJPLang'
$lite = Join-Path $PSScriptRoot 'QudJPLite'
$dest = Join-Path $ModsPath 'QudJPLang'

if (-not (Test-Path (Join-Path $QudJPPath 'Localization'))) {
    throw "QudJP の翻訳データが見つかりません: $QudJPPath`nワークショップで QudJP をサブスクライブしたままにしてください（ゲーム内では無効で OK）。"
}

# 古い配置を消してから作り直す（このフォルダは本スクリプト専用）
if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
New-Item -ItemType Directory -Force $dest | Out-Null

# MOD 本体（manifest と言語の登録）
Copy-Item (Join-Path $src '*') $dest -Recurse

# 日本語フォントの登録は QudJP Lite と共通（Harmony を使わない部分だけ持ってくる）
foreach ($cs in 'JapaneseFont.cs', 'SubMeshAlphaFix.cs') {
    Copy-Item (Join-Path $lite $cs) (Join-Path $dest $cs)
}

# 翻訳 XML
$locSrc  = Join-Path $QudJPPath 'Localization'
$locDest = Join-Path $dest 'Localization'
$xmls = Get-ChildItem $locSrc -Recurse -Filter *.xml
foreach ($f in $xmls) {
    $rel = $f.FullName.Substring($locSrc.Length + 1)
    $to  = Join-Path $locDest $rel
    New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null
    Copy-Item $f.FullName $to
}

$env:PYTHONIOENCODING = 'utf-8'

# 会話の自作訳（tools/conv/*.txt）で QudJP の会話の文を差し替える
$baseConv = Join-Path $GamePath 'CoQ_Data\StreamingAssets\Base\Conversations.xml'
python -I (Join-Path $PSScriptRoot 'tools\conv_tool.py') apply $baseConv (Join-Path $locDest 'Conversations.jp.xml') (Join-Path $PSScriptRoot 'tools\conv')
if ($LASTEXITCODE -ne 0) { throw "会話の自作訳の適用に失敗しました" }

# 文字列テーブル（コードの中の文。ゲームの雛形 Strings.example.xml の ID を QudJP Lite の訳資産で引く）
$exDir = Join-Path $GamePath 'CoQ_Data\StreamingAssets\Base\ExampleLanguage'
$work = Join-Path ([IO.Path]::GetTempPath()) 'qudjplang-build'
New-Item -ItemType Directory -Force $work | Out-Null
python -I (Join-Path $PSScriptRoot 'tools\build_lite_dict.py') $QudJPPath (Join-Path $work 'ui-dictionary.tsv')
if ($LASTEXITCODE -ne 0) { throw "UI辞書の生成に失敗しました" }
python -I (Join-Path $PSScriptRoot 'tools\build_message_patterns.py') $QudJPPath (Join-Path $work 'ui-messages.tsv')
if ($LASTEXITCODE -ne 0) { throw "メッセージのパターンの生成に失敗しました" }
$tpl = Get-ChildItem (Join-Path $PSScriptRoot 'tools') -Filter 'ui-templates*.tsv' | Sort-Object Name | ForEach-Object { [IO.File]::ReadAllText($_.FullName, [Text.Encoding]::UTF8) }
[IO.File]::WriteAllText((Join-Path $work 'ui-templates.tsv'), ($tpl -join "`n"), (New-Object Text.UTF8Encoding $false))
$dicts = (Join-Path $PSScriptRoot 'tools\strings-ja.tsv') + ';' + (Join-Path $work 'ui-dictionary.tsv')
python -I (Join-Path $PSScriptRoot 'tools\build_strings_ja.py') $exDir $dicts (Join-Path $work 'ui-messages.tsv') (Join-Path $work 'ui-templates.tsv') (Join-Path $locDest 'Strings.ja.xml') (Join-Path $PSScriptRoot 'tools\strings-untranslated.tsv')
if ($LASTEXITCODE -ne 0) { throw "文字列テーブルの生成に失敗しました" }

# 訳語の一括置換（tools/terms.tsv）。QudJP の訳と自作訳で呼び名をそろえる（文字列テーブルも対象）
python -I (Join-Path $PSScriptRoot 'tools\term_replace.py') (Join-Path $PSScriptRoot 'tools\terms.tsv') $locDest
if ($LASTEXITCODE -ne 0) { throw "訳語の一括置換に失敗しました" }

# 仕上げ（全 XML）:
#  - タブを除く。DLC 版は説明文の行頭の空白を削らず、タブが CP437 の 9 番（○）に見えるため
#  - ルート要素に Lang="ja" を付ける。日本語を選んだときだけ、ベースの XML の後に読み込まれる
$utf8 = New-Object Text.UTF8Encoding $false
$rootRe = [regex]'<(?![?!])([A-Za-z_][\w.-]*)'
$tagged = 0
foreach ($f in Get-ChildItem $locDest -Recurse -Filter *.xml) {
    $text = [IO.File]::ReadAllText($f.FullName)
    $text = [regex]::Replace($text, '(?m)^\t+', '').Replace("`t", ' ')
    # コメントの中の "<tag" に当たらないよう、コメントの範囲は飛ばす
    $comments = [regex]::Matches($text, '<!--.*?-->', 'Singleline')
    $m = $rootRe.Match($text)
    while ($m.Success -and ($comments | Where-Object { $m.Index -gt $_.Index -and $m.Index -lt $_.Index + $_.Length })) {
        $m = $m.NextMatch()
    }
    if (-not $m.Success) { throw "ルート要素が見つかりません: $($f.FullName)" }
    $end = $text.IndexOf('>', $m.Index)
    if ($text.Substring($m.Index, $end - $m.Index) -notmatch '\sLang=') {
        $text = $text.Insert($m.Index + $m.Length, ' Lang="ja"')
        $tagged++
    }
    [IO.File]::WriteAllText($f.FullName, $text, $utf8)
}

# ライセンス表記（QudJP は MIT License）
Copy-Item (Join-Path $QudJPPath 'LICENSE') (Join-Path $dest 'LICENSE-QudJP.txt')

$ver = (Get-Content (Join-Path $QudJPPath 'manifest.json') -Raw | ConvertFrom-Json).Version
Write-Host "配置完了: $dest"
Write-Host "  翻訳 XML: $($xmls.Count) ファイル (QudJP $ver より、Lang=`"ja`" を付けたもの $tagged)"
Write-Host "ゲームの Mods 画面で 'QudJP Lang' を有効にし、'QudJP Lite' は無効にしてください。"
Write-Host "そのあとメインメニューの Language で「日本語」を選びます。"
