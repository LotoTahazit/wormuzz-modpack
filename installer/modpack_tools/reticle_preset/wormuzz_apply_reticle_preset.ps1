# Применяет reticle_preset_*.xml в preferences.xml (игра должна быть закрыта).
param(
    [ValidateSet('WG', 'Lesta')][string]$Client = 'Lesta',
    [Parameter(Mandatory = $true)][string]$PresetDir,
    [switch]$Install
)

$ErrorActionPreference = 'Stop'
$tags = @(
    'arcade', 'sniper', 'contour', 'contourPenetrableZone', 'contourImpenetrableZone',
    'armorFlashlightEnabled', 'armorFlashlightColorSchema', 'armorFlashlightOpacity',
    'armorFlashlightFill', 'armorFlashlightResolutionScaling'
)
$presetName = if ($Client -eq 'WG') { 'reticle_preset_wg.xml' } else { 'reticle_preset_lesta.xml' }
$presetPath = Join-Path $PresetDir $presetName
if (-not (Test-Path -LiteralPath $presetPath)) { exit 0 }

[xml]$presetDoc = Get-Content -LiteralPath $presetPath -Encoding UTF8
$preset = @{}
foreach ($tag in $tags) {
    $n = $presetDoc.SelectSingleNode("//replayPrefs/$tag")
    if ($n -and $n.InnerText.Trim()) { $preset[$tag] = $n.InnerText.Trim() }
}
if (-not $preset.Count) { exit 0 }

$appData = [Environment]::GetFolderPath('ApplicationData')
if ($Client -eq 'WG') {
    $candidates = @(
        'WorldOfTanks.eu', 'WorldOfTanks', 'World_of_Tanks_EU'
    ) | ForEach-Object { Join-Path (Join-Path (Join-Path $appData 'Wargaming.net') $_) 'preferences.xml' }
} else {
    $candidates = @('MirTankov', 'WorldOfTanks', 'Tanki') | ForEach-Object {
        Join-Path (Join-Path (Join-Path $appData 'Lesta') $_) 'preferences.xml'
    }
}
$prefsPath = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $prefsPath) { exit 0 }

[xml]$doc = Get-Content -LiteralPath $prefsPath -Encoding UTF8
$scripts = $doc.SelectSingleNode('/root/scriptsPreferences')
if (-not $scripts) { exit 0 }
$replay = $scripts.SelectSingleNode('replayPrefs')
if (-not $replay) {
    $replay = $doc.CreateElement('replayPrefs')
    [void]$scripts.AppendChild($replay)
}

function Get-ReplayVal([string]$tag) {
    $n = $replay.SelectSingleNode($tag)
    if (-not $n -or -not $n.InnerText.Trim()) { return $null }
    return $n.InnerText.Trim()
}

function Test-MatchesPreset {
    foreach ($kv in $preset.GetEnumerator()) {
        if ((Get-ReplayVal $kv.Key) -ne $kv.Value) { return $false }
    }
    return $true
}

$marker = Join-Path (Split-Path -Parent $prefsPath) 'wormuzz_reticle_modpack_applied.txt'
if (Test-MatchesPreset) {
    if (-not (Test-Path -LiteralPath $marker)) { Set-Content -LiteralPath $marker -Value '1' -Encoding ASCII }
    exit 0
}
# Леста сама пишет заводской arcade/sniper — не путать с ручной настройкой.
# Если маркер есть и значения уже не совпадают с пресетом — пользователь менял прицел.
if ((-not $Install) -and (Test-Path -LiteralPath $marker)) { exit 0 }

foreach ($kv in $preset.GetEnumerator()) {
    $el = $replay.SelectSingleNode($kv.Key)
    if (-not $el) {
        $el = $doc.CreateElement($kv.Key)
        [void]$replay.AppendChild($el)
    }
    $el.InnerText = ' ' + $kv.Value + ' '
}
$tmp = $prefsPath + '.wormuzz_reticle_tmp'
$doc.Save($tmp)
Move-Item -LiteralPath $tmp -Destination $prefsPath -Force
Set-Content -LiteralPath $marker -Value '1' -Encoding ASCII
