# GitHub の Release に置く導入用の zip を作る（dist/QudJPLang-v<版>.zip）。ゲームの配置は変えない。
# 版は QudJPLang/manifest.json の Version。公開する前に上げておく。
# zip の中身: QudJPLang フォルダ（Mods フォルダにそのまま置ける形）（LICENSE.txt 入り）と 導入方法.txt
param(
    [string]$GamePath = "D:\Program Files (x86)\Steam\steamapps\common\Caves of Qud"
)
$ErrorActionPreference = 'Stop'

$version = (Get-Content (Join-Path $PSScriptRoot 'QudJPLang\manifest.json') -Raw -Encoding utf8 | ConvertFrom-Json).Version
$dist  = Join-Path $PSScriptRoot 'dist'
$stage = Join-Path $dist 'release'
$zip   = Join-Path $dist "QudJPLang-v$version.zip"
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Force $stage | Out-Null

& (Join-Path $PSScriptRoot 'deploy.ps1') -ModsPath $stage -GamePath $GamePath
Copy-Item (Join-Path $PSScriptRoot 'docs\導入方法.txt') $stage
Copy-Item (Join-Path $PSScriptRoot 'LICENSE') (Join-Path $stage 'QudJPLang\LICENSE.txt')

if (Test-Path $zip) { Remove-Item $zip -Force }
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($stage, $zip, [IO.Compression.CompressionLevel]::Optimal, $false, [Text.Encoding]::UTF8)
Write-Host "導入用の zip: $zip（$([math]::Round((Get-Item $zip).Length / 1MB, 1)) MB）"
