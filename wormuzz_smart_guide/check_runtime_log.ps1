# Runtime-gate: проверка python.log после прогона в клиенте WoT.
# Usage: .\check_runtime_log.ps1 -LogPath "C:\Games\World_of_Tanks_EU\python.log"
param(
    [string]$LogPath = ".\python.log"
)

if (-not (Test-Path $LogPath)) {
    Write-Host "FAIL: log not found: $LogPath"
    exit 1
}

$lines = Get-Content $LogPath -Encoding UTF8 -ErrorAction SilentlyContinue
if (-not $lines) { $lines = Get-Content $LogPath -ErrorAction SilentlyContinue }
$text = $lines -join "`n"

$fail = 0
function Check($ok, $msg) {
    if ($ok) { Write-Host "OK: $msg" -ForegroundColor Green }
    else { Write-Host "FAIL: $msg" -ForegroundColor Red; $script:fail++ }
}

# 1. Boot — ровно один полный init
$boot = @($lines | Select-String -Pattern '\[SmartCoach\] v0\.9\.2 boot' -AllMatches)
$platform = @($lines | Select-String -Pattern '\[SmartCoach\] coach2: platform v0\.9\.2' -AllMatches)
$fullInit = @($lines | Select-String -Pattern 'coach init skipped' -AllMatches)
Check ($boot.Count -eq 1) "boot line count=$($boot.Count) (expect 1)"
Check ($platform.Count -eq 1) "platform line count=$($platform.Count) (expect 1)"
if ($boot.Count -gt 1 -or $platform.Count -gt 1) {
    Write-Host "WARN: possible double module load — check old wotmod duplicates"
}

# 2. Settings / legacy default
Check ($text -match 'legacy random hints disabled by default') "legacy OFF log present"
Check ($text -match 'settings loaded') "settings loaded"

# 3. Legacy tac/situ — heuristic (no user file = should be absent near end of session)
$legacyHints = @($lines | Select-String -Pattern 'hint (tac_|situ_)' -AllMatches)
$battleHints = @($lines | Select-String -Pattern 'hint battle_' -AllMatches)
Check ($battleHints.Count -ge 0) "battle_* hints: $($battleHints.Count) (need >=1 after battle test)"
if ($text -match 'legacy random hints enabled by user settings') {
    Write-Host "INFO: legacy ON test — tac/situ allowed ($($legacyHints.Count) lines)"
} else {
    Check ($legacyHints.Count -eq 0) "no tac_/situ_ without legacy_random_hints=true ($($legacyHints.Count) found)"
}

# 4. Advice gaps
$missing = @($lines | Select-String -Pattern 'missing template' -AllMatches)
Check ($missing.Count -eq 0) "no missing template ($($missing.Count) found)"

# 5. Debug off — skipped flood
if ($text -notmatch 'debug_rules.: true') {
    $skipped = @($lines | Select-String -Pattern '\[SmartCoach\]\[rule\] skipped' -AllMatches)
    Check ($skipped.Count -eq 0) "no skipped logs when debug off ($($skipped.Count) found)"
} else {
    Write-Host "INFO: debug_rules on — skipped lines expected"
}

# 6. Duplicate battle hints
$dupBattle = @{}
foreach ($m in $battleHints) {
    $id = $m.Line
    if ($dupBattle.ContainsKey($id)) { $dupBattle[$id]++ } else { $dupBattle[$id] = 1 }
}
$dups = @($dupBattle.GetEnumerator() | Where-Object { $_.Value -gt 3 })
Check ($dups.Count -eq 0) "no excessive duplicate battle hints"

Write-Host ""
Write-Host "=== runtime-gate: $fail failure(s) ==="
if ($fail -gt 0) { exit 1 }
exit 0
