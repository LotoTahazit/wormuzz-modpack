<#
  wormuZZ ModPack — сравнивает semver установленной сборки с текстом из RemoteSemverURL.
  Если в сети новее → предлагаем открыть страницу скачивания (wormuzz-modpack.org).

  Запуск: wormuZZ_check_update.cmd
#>

param(
  [Parameter(Mandatory = $false)]
  [string] $InstallerDir = ""
)

$ErrorActionPreference = "Continue"

try {
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
}
catch { }

Add-Type -AssemblyName System.Windows.Forms | Out-Null

function Parse-Ver([string]$s) {
  $t = ($s.Trim() -replace '^\s*v', '').Trim()
  if (-not $t) { throw "Пустая строка версии" }
  try { return [version]$t } catch { throw "Непонятная версия: $t" }
}

if (-not $InstallerDir) {
  $InstallerDir = Split-Path -Parent $MyInvocation.MyCommand.Path
}

$semverFile = Join-Path $InstallerDir "wormuzz_installed_pack_semver.txt"
$iniPath = Join-Path $InstallerDir "wormuzz_update_urls.ini"

if ((-not (Test-Path -LiteralPath $semverFile)) -or (-not (Test-Path -LiteralPath $iniPath))) {
  [void][System.Windows.Forms.MessageBox]::Show(
    "Не найдены файлы утилиты (wormuzz_installed_pack_semver или wormuzz_update_urls.ini).`r`n" +
      "Открой «Пуск» → «Проверка обновлений модпака…» после установки либо папку`r`n" +
      "…`\World of Tanks`\modpack_tools`\update_check",
    "wormuZZ ModPack",
    [System.Windows.Forms.MessageBoxButtons]::OK,
    [System.Windows.Forms.MessageBoxIcon]::Error)
  exit 2
}

$ini = @{ }
foreach ($ln in Get-Content -LiteralPath $iniPath -Encoding UTF8) {
  $m = [regex]::Match($ln, '^\s*([^#=;\s]+)\s*=\s*(.*)$')
  if ($m.Success) {
    $ini[$m.Groups[1].Value.Trim()] = $m.Groups[2].Value.Trim()
  }
}

$urlRemote = [string]$ini["RemoteSemverURL"]
$urlDown = [string]$ini["DownloadPageURL"]

if (-not $urlDown) {
  [void][System.Windows.Forms.MessageBox]::Show(
    "В конфигурации отсутствует DownloadPageURL.",
    "wormuZZ ModPack",
    [System.Windows.Forms.MessageBoxButtons]::OK,
    [System.Windows.Forms.MessageBoxIcon]::Error)
  exit 3
}

$loc = Parse-Ver (Get-Content -LiteralPath $semverFile -TotalCount 1 -Encoding UTF8)

if ([string]::IsNullOrWhiteSpace($urlRemote)) {
  $r = [System.Windows.Forms.MessageBox]::Show(
    ("Не настроена автопроверка (RemoteSemverURL). Локально: {0}`r`n`r`nОткрыть страницу скачивания модпака?" -f $loc),
    "wormuZZ ModPack",
    [System.Windows.Forms.MessageBoxButtons]::YesNo,
    [System.Windows.Forms.MessageBoxIcon]::Question)
  if ($r -eq [System.Windows.Forms.DialogResult]::Yes) { Start-Process $urlDown }
  exit 0
}

try {
  $wc = New-Object System.Net.WebClient
  $wc.Headers.Add("User-Agent", "wormuzz_modpack_updater/1")
  if ($urlRemote -match 'api\.github\.com/.*/releases/latest') {
    [void]$wc.Headers.Add("Accept", "application/vnd.github+json")
  }
  $raw = $wc.DownloadString($urlRemote)
  [void]$wc.Dispose()
}
catch {
  $r = [System.Windows.Forms.MessageBox]::Show(
    ("Не удалось получить файл версии из сети:`r`n{0}`r`n`r`nОткрыть страницу скачивания и проверить вручную?" -f $_.Exception.Message),
    "wormuZZ ModPack",
    [System.Windows.Forms.MessageBoxButtons]::YesNo,
    [System.Windows.Forms.MessageBoxIcon]::Warning)
  if ($r -eq [System.Windows.Forms.DialogResult]::Yes) { Start-Process $urlDown }
  exit 4
}

$line = $null
$t = $raw.Trim()
if (($urlRemote -match 'api\.github\.com/.*/releases/latest') -and ($t.StartsWith('{'))) {
  try {
    $j = ConvertFrom-Json $raw
    if ($j.tag_name) {
      $line = [string]$j.tag_name.TrimStart('v')
    }
  }
  catch { }
}
if (-not $line) {
  foreach ($fragment in (($raw.Trim() -split "[\r\n]+"))) {
    $tfrag = $fragment.Trim()
    if ($tfrag) {
      $line = $tfrag
      break
    }
  }
}
if (-not $line) { throw "Файл версии без строки semver" }

try {
  $rem = Parse-Ver $line
}
catch {
  $r = [System.Windows.Forms.MessageBox]::Show(
    ("Сервер вернул непонятную строку версии:`r`n{0}`r`n`r`n{1}`r`n`r`nОткрыть страницу скачивания и проверить вручную?" -f $line, $_),
    "wormuZZ ModPack",
    [System.Windows.Forms.MessageBoxButtons]::YesNo,
    [System.Windows.Forms.MessageBoxIcon]::Warning)
  if ($r -eq [System.Windows.Forms.DialogResult]::Yes) { Start-Process $urlDown }
  exit 6
}

if ($rem -gt $loc) {
  $r = [System.Windows.Forms.MessageBox]::Show(
    ("Доступна новая сборка модпака: {0}`r`nУстановлено сейчас: {1}`r`n`r`nОткрыть страницу скачивания?" -f $rem, $loc),
    "wormuZZ ModPack",
    [System.Windows.Forms.MessageBoxButtons]::YesNo,
    [System.Windows.Forms.MessageBoxIcon]::Information)
  if ($r -eq [System.Windows.Forms.DialogResult]::Yes) { Start-Process $urlDown }
}
# если $rem <= $loc — тихий выход, без окон

exit 0
