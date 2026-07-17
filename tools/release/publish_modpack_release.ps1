#Requires -Version 5.1
<#
.SYNOPSIS
  Safe publish flow: clean tag worktree -> QA/build -> GitHub Release -> site metadata.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File tools/release/publish_modpack_release.ps1 -Version 2.1.10
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File tools/release/publish_modpack_release.ps1 -Version 2.1.10 -CopyPy27Cache
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$Version,
    [switch]$CopyPy27Cache,
    [switch]$SkipBuild,
    [switch]$SkipSiteGit,
    [switch]$SkipSiteDeploy
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$GhRepo = 'LotoTahazit/wormuzz-modpack'
$GhSourceRepo = 'LotoTahazit/wormuzz-mod'
$SiteWorkflow = 'deploy-modpack-site.yml'
$GhReleaseBase = 'https://github.com/LotoTahazit/wormuzz-modpack/releases'
$UpdaterUrl = 'https://api.github.com/repos/LotoTahazit/wormuzz-modpack/releases/latest'
$UpdaterSource = 'installer/shared/py_macro/wormuzz_pack_update.py (_FALLBACK_SEMVER_URL); installer.iss RemoteModpackSemverURL'

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = (Resolve-Path (Join-Path $ScriptDir '..\..')).Path
$TagName = "v$Version"
$WorktreeRoot = Split-Path -Parent $RepoRoot
$WorktreePath = Join-Path $WorktreeRoot "wormuzz-v$Version-release"

$WgVersioned = "wormuZZ_ModPack_v${Version}_Installer.exe"
$MtVersioned = "wormuZZ_ModPack_MirTanks_v${Version}_Installer.exe"
$WgLatest = 'wormuZZ_ModPack_Installer_Latest.exe'
$MtLatest = 'wormuZZ_ModPack_MirTanks_Installer_Latest.exe'

$Report = @{
    Version = $Version
    Tag = $TagName
    Commit = ''
    GhRepo = $GhRepo
    ReleaseUrl = "$GhReleaseBase/tag/$TagName"
    Worktree = $WorktreePath
    Sanity = 'SKIP'
    Qa = 'SKIP'
    QaPost = 'SKIP'
    WgPath = ''
    WgSize = 0
    WgSha = ''
    MtPath = ''
    MtSize = 0
    MtSha = ''
    UploadVersionedWg = 'no'
    UploadVersionedMt = 'no'
    UploadLatestWg = 'no'
    UploadLatestMt = 'no'
    SiteUpdated = 'no'
    WgButtonUrl = "$GhReleaseBase/latest/download/$WgLatest"
    MtButtonUrl = "$GhReleaseBase/latest/download/$MtLatest"
    LatestVersionFile = 'no'
    SiteDeploy = 'SKIP'
    UpdaterBranch = 'N/A (GitHub Releases API /releases/latest, not raw branch file)'
    Decision = 'blocked'
}

function Write-Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Fail($msg) {
    Write-Host "ERROR: $msg" -ForegroundColor Red
    $Report.Decision = 'blocked'
    Write-FinalReport
    exit 1
}

function Get-GhExe {
    $candidates = @(
        'C:\Program Files\GitHub CLI\gh.exe',
        'C:\Program Files (x86)\GitHub CLI\gh.exe'
    )
    foreach ($p in $candidates) {
        if (Test-Path -LiteralPath $p) { return $p }
    }
    $gh = Get-Command gh -ErrorAction SilentlyContinue
    if ($gh) { return $gh.Source }
    Fail 'GitHub CLI (gh) not found. Install: winget install GitHub.cli'
}

function Invoke-Git {
    param([string[]]$GitArgs)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $out = & git -c "safe.directory=$RepoRoot" -C $RepoRoot @GitArgs 2>&1
        if ($LASTEXITCODE -ne 0) { Fail ("git " + ($GitArgs -join ' ') + ": " + ($out -join ' ')) }
        return ($out | Out-String).Trim()
    }
    finally {
        $ErrorActionPreference = $prev
    }
}

function Test-VersionFormat {
    if ($Version -notmatch '^\d+\.\d+\.\d+$') {
        Fail "Invalid version format '$Version' (expected e.g. 2.1.10)"
    }
}

function Ensure-GhAuth {
    param([string]$Gh)
    Write-Step 'Verify gh auth'
    & $Gh auth status 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Fail 'Run gh auth login first'
    }
}

function Get-TagCommit {
    # Annotated tags: rev-parse TAG = tag object; peel to commit for worktree checks.
    return (Invoke-Git @('rev-parse', "${TagName}^{commit}"))
}

function Ensure-Tag {
    Write-Step "Verify tag $TagName"
    $rev = Get-TagCommit
    $Report.Commit = $rev
    $iss = Invoke-Git @('show', "${TagName}:installer/installer.iss")
    if ($iss -notmatch "#define ModPackVersion `"$Version`"") {
        Fail "Tag $TagName installer.iss ModPackVersion != $Version"
    }
    $notesRel = "installer/released_online/CHANGELOG_${Version}.ru.txt"
    Invoke-Git @('show', "${TagName}:$notesRel") | Out-Null
}

function Ensure-Worktree {
    Write-Step "Prepare clean worktree $WorktreePath"
    $tagRev = Get-TagCommit
    if (Test-Path -LiteralPath $WorktreePath) {
        $head = & git -c "safe.directory=$WorktreePath" -C $WorktreePath rev-parse HEAD 2>&1
        if ($head -ne $tagRev) {
            Write-Host "Removing stale worktree (HEAD $head != tag $tagRev)"
            Invoke-Git @('worktree', 'remove', '--force', $WorktreePath)
        }
    }
    if (-not (Test-Path -LiteralPath $WorktreePath)) {
        Invoke-Git @('worktree', 'add', $WorktreePath, $TagName)
    }
}

function Ensure-Py27 {
    Write-Step 'Prepare Python 2.7 for build'
    $dest = Join-Path $WorktreePath 'installer\.cache\py27\tools\python.exe'
    if (Test-Path -LiteralPath $dest) { return }
    if ($CopyPy27Cache) {
        $src = Join-Path $RepoRoot 'installer\.cache\py27'
        if (-not (Test-Path -LiteralPath (Join-Path $src 'tools\python.exe'))) {
            Fail '-CopyPy27Cache set but main repo has no installer\.cache\py27\tools\python.exe'
        }
        Write-Host "Copying py27 cache from main repo (explicit -CopyPy27Cache)"
        $dstDir = Join-Path $WorktreePath 'installer\.cache\py27'
        New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
        robocopy $src (Join-Path $WorktreePath 'installer\.cache\py27') /E /NFL /NDL /NJH /NJS /nc /ns /np | Out-Null
        if (-not (Test-Path -LiteralPath $dest)) { Fail 'CopyPy27Cache failed' }
        return
    }
    $fetch = Join-Path $WorktreePath 'installer\fetch_python27.cmd'
    if (-not (Test-Path -LiteralPath $fetch)) { Fail "Missing $fetch in worktree" }
    & cmd /c "`"$fetch`""
    if ($LASTEXITCODE -ne 0) { Fail 'fetch_python27.cmd failed in clean worktree' }
    if (-not (Test-Path -LiteralPath $dest)) { Fail 'python.exe missing after fetch_python27.cmd' }
}

function Get-Py27 {
    $p = Join-Path $WorktreePath 'installer\.cache\py27\tools\python.exe'
    if (-not (Test-Path -LiteralPath $p)) { Fail "Python 2.7 not found: $p" }
    return $p
}

function Invoke-QaGate {
    param([string]$Label, [string[]]$Args)
    Write-Step $Label
    $py = Get-Py27
    & $py @Args
    if ($LASTEXITCODE -ne 0) { Fail "$Label failed (exit $LASTEXITCODE)" }
}

function Invoke-BuildPipeline {
    if ($SkipBuild) {
        Write-Step 'SkipBuild: using existing worktree artifacts'
        return
    }
    Ensure-Py27
    Invoke-QaGate 'sanity_check.py' @(
        (Join-Path $WorktreePath 'wormuzz_smart_guide\sanity_check.py')
    )
    $Report.Sanity = 'PASS'
    Invoke-QaGate 'QA Department (pre-build)' @(
        (Join-Path $WorktreePath 'tools\qa\run_smart_coach_qa.py'),
        '--platform', 'all'
    )
    $Report.Qa = 'PASS'
    Write-Step 'build_installer.cmd (WG)'
    & cmd /c "`"$(Join-Path $WorktreePath 'installer\build_installer.cmd')`""
    if ($LASTEXITCODE -ne 0) { Fail 'build_installer.cmd failed' }
    Write-Step 'build_installer_mirtanks.cmd (Lesta)'
    & cmd /c "`"$(Join-Path $WorktreePath 'installer\build_installer_mirtanks.cmd')`""
    if ($LASTEXITCODE -ne 0) { Fail 'build_installer_mirtanks.cmd failed' }
    Invoke-QaGate 'QA Department (post-build)' @(
        (Join-Path $WorktreePath 'tools\qa\run_smart_coach_qa.py'),
        '--platform', 'all'
    )
    $Report.QaPost = 'PASS'
}

function Get-FileInfo {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { Fail "Artifact missing: $Path" }
    $item = Get-Item -LiteralPath $Path
    $hash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
    return @{ Path = $Path; Size = $item.Length; Sha = $hash }
}

function Verify-Artifacts {
    Write-Step 'Verify clean worktree artifacts + SHA256'
    $outDir = Join-Path $WorktreePath 'installer\Output'
    $wg = Get-FileInfo (Join-Path $outDir $WgVersioned)
    $mt = Get-FileInfo (Join-Path $outDir $MtVersioned)
    $Report.WgPath = $wg.Path
    $Report.WgSize = $wg.Size
    $Report.WgSha = $wg.Sha
    $Report.MtPath = $mt.Path
    $Report.MtSize = $mt.Size
    $Report.MtSha = $mt.Sha
    Write-Host "WG:    $($wg.Path) ($($wg.Size) bytes) SHA256=$($wg.Sha)"
    Write-Host "Lesta: $($mt.Path) ($($mt.Size) bytes) SHA256=$($mt.Sha)"
}

function Prepare-UploadStaged {
    param([string]$OutDir)
    $stage = Join-Path $env:TEMP "wormuzz-publish-$Version"
    if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $stage | Out-Null
    Copy-Item -LiteralPath (Join-Path $OutDir $WgVersioned) -Destination (Join-Path $stage $WgVersioned)
    Copy-Item -LiteralPath (Join-Path $OutDir $MtVersioned) -Destination (Join-Path $stage $MtVersioned)
    Copy-Item -LiteralPath (Join-Path $OutDir $WgVersioned) -Destination (Join-Path $stage $WgLatest)
    Copy-Item -LiteralPath (Join-Path $OutDir $MtVersioned) -Destination (Join-Path $stage $MtLatest)
    return $stage
}

function Publish-GithubRelease {
    param([string]$Gh)
    Write-Step "GitHub Release $TagName on $GhRepo"
    $notes = Join-Path $WorktreePath "installer\released_online\CHANGELOG_${Version}.ru.txt"
    if (-not (Test-Path -LiteralPath $notes)) { Fail "Release notes missing: $notes" }
    $stage = Prepare-UploadStaged (Join-Path $WorktreePath 'installer\Output')
    $assets = @(
        (Join-Path $stage $WgVersioned),
        (Join-Path $stage $MtVersioned),
        (Join-Path $stage $WgLatest),
        (Join-Path $stage $MtLatest)
    )
    $exists = $false
    try {
        $ErrorActionPreference = 'Continue'
        & $Gh release view $TagName --repo $GhRepo 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $exists = $true }
    }
    finally {
        $ErrorActionPreference = 'Stop'
    }
    if (-not $exists) {
        Write-Host 'Creating release...'
        & $Gh release create $TagName `
            --repo $GhRepo `
            --title "wormuZZ ModPack v$Version" `
            --notes-file $notes `
            @assets
    }
    else {
        Write-Host 'Release exists; uploading assets (--clobber)...'
        & $Gh release upload $TagName `
            --repo $GhRepo `
            --clobber `
            @assets
    }
    if ($LASTEXITCODE -ne 0) { Fail 'GitHub release upload failed' }
    $Report.UploadVersionedWg = 'yes'
    $Report.UploadVersionedMt = 'yes'
    $Report.UploadLatestWg = 'yes'
    $Report.UploadLatestMt = 'yes'
    Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
}

function Get-SiteIndexFullPath {
    $installer = Join-Path $RepoRoot 'installer'
    foreach ($dir in Get-ChildItem -LiteralPath $installer -Directory -ErrorAction Stop) {
        $idx = Join-Path $dir.FullName 'index.html'
        if (Test-Path -LiteralPath $idx) { return $idx }
    }
    Fail 'installer site index.html not found'
}

function Get-SiteIndexGitPath {
    $full = Get-SiteIndexFullPath
    return ($full.Substring($RepoRoot.Length).TrimStart('\', '/') -replace '\\', '/')
}

function Update-OfficialSite {
    Write-Step 'Update official site metadata in main repo'
    $verFile = Join-Path $RepoRoot 'modpack_latest_version.txt'
    Set-Content -LiteralPath $verFile -Value $Version -Encoding UTF8 -NoNewline
    Add-Content -LiteralPath $verFile -Value '' -Encoding UTF8
    $Report.LatestVersionFile = 'yes'

    $htmlPath = Get-SiteIndexFullPath
    if (-not (Test-Path -LiteralPath $htmlPath)) { Fail "Site file missing: $htmlPath" }
    $html = [IO.File]::ReadAllText($htmlPath, [Text.Encoding]::UTF8)
    $relId = ($Version -replace '\.', '')
    $wgUrl = "$GhReleaseBase/latest/download/$WgLatest"
    $mtUrl = "$GhReleaseBase/latest/download/$MtLatest"
    $changelogUrl = "$GhReleaseBase/tag/$TagName"

    $html = [regex]::Replace($html, '(<!-- Releases )v[\d.]+', "`${1}v$Version")
    $html = [regex]::Replace($html, '(<span class="ver">)v[\d.]+(</span>)', "`${1}v$Version`${2}")
    $html = [regex]::Replace($html, 'id="rel-[\d]+"', "id=`"rel-$relId`"")
    $html = [regex]::Replace($html, 'aria-labelledby="rel-[\d]+"', "aria-labelledby=`"rel-$relId`"")
    $html = [regex]::Replace($html, '(<h2 id="rel-[\d]+">.*?v)[\d.]+(</h2>)', "`${1}$Version`${2}")

    $html = [regex]::Replace($html,
        'href="https://github\.com/LotoTahazit/wormuzz-modpack/releases/download/v[\d.]+/wormuZZ_ModPack_v[\d.]+_Installer\.exe"',
        "href=`"$wgUrl`"")
    $html = [regex]::Replace($html,
        'href="https://github\.com/LotoTahazit/wormuzz-modpack/releases/latest/download/wormuZZ_ModPack_Installer_Latest\.exe"',
        "href=`"$wgUrl`"")
    $html = [regex]::Replace($html,
        'href="https://github\.com/LotoTahazit/wormuzz-modpack/releases/download/v[\d.]+/wormuZZ_ModPack_MirTanks_v[\d.]+_Installer\.exe"',
        "href=`"$mtUrl`"")
    $html = [regex]::Replace($html,
        'href="https://github\.com/LotoTahazit/wormuzz-modpack/releases/latest/download/wormuZZ_ModPack_MirTanks_Installer_Latest\.exe"',
        "href=`"$mtUrl`"")

    $html = [regex]::Replace($html,
        '(<div class="fname">)wormuZZ_ModPack(?:_v[\d.]+|_Installer_Latest)\.exe(</div>)',
        "`${1}$WgLatest`${2}", 1)
    $html = [regex]::Replace($html,
        '(<div class="fname">)wormuZZ_ModPack_MirTanks(?:_v[\d.]+|_Installer_Latest)\.exe(</div>)',
        "`${1}$MtLatest`${2}", 1)

    if ($html -notmatch 'releases/tag/v') {
        $html = [regex]::Replace($html,
            '(</section>\s*\r?\n\s*<div class="deck">)',
            "      <p><a rel=`"noopener noreferrer`" href=`"$changelogUrl`">Changelog v$Version</a></p>`n`n    `${1}")
    }
    else {
        $html = [regex]::Replace($html,
            'href="https://github\.com/LotoTahazit/wormuzz-modpack/releases/tag/v[\d.]+"',
            "href=`"$changelogUrl`"")
    }

    [IO.File]::WriteAllText($htmlPath, $html, (New-Object System.Text.UTF8Encoding $false))
    $Report.SiteUpdated = 'yes'
    $Report.WgButtonUrl = $wgUrl
    $Report.MtButtonUrl = $mtUrl
}

function Commit-SiteMetadata {
    if ($SkipSiteGit) {
        Write-Step 'SkipSiteGit: site files updated locally only'
        return $false
    }
    Write-Step 'Commit site/version metadata (no exe)'
    $branch = Invoke-Git @('rev-parse', '--abbrev-ref', 'HEAD')
    $Report.UpdaterBranch = "$branch (site + modpack_latest_version.txt; updater uses $UpdaterUrl)"
    $siteGit = Get-SiteIndexGitPath
    Invoke-Git @('add', 'modpack_latest_version.txt', $siteGit)
    $status = Invoke-Git @('status', '--porcelain')
    if (-not $status) {
        Write-Host 'No site metadata changes to commit'
        return $false
    }
    Invoke-Git @('commit', '-m', "Update official site for v$Version")
    Invoke-Git @('push', 'origin', $branch)
    return $true
}

function Wait-SiteCloudDeploy {
    param([string]$Gh, [string]$Branch, [bool]$SiteGitPushed)
    if (-not $SiteGitPushed) {
        Write-Host 'Site deploy: SKIP (site not pushed to git)'
        $Report.SiteDeploy = 'SKIP'
        return
    }
    Write-Step 'Deploy wormuzz-modpack.org (auto: git push -> GitHub Actions -> Cloudflare)'
    Write-Host "Push to origin/$Branch triggers $SiteWorkflow; waiting for run..."
    Start-Sleep -Seconds 10
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $json = & $Gh run list --repo $GhSourceRepo --workflow $SiteWorkflow --branch $Branch --limit 1 --json databaseId,status,conclusion,url 2>&1 | Out-String
        $run = ($json | ConvertFrom-Json | Select-Object -First 1)
        if (-not $run -or -not $run.databaseId) {
            Write-Host 'WARN: workflow run not visible yet; check Actions on GitHub'
            $Report.SiteDeploy = 'pending'
            return
        }
        Write-Host "Workflow: $($run.url)"
        & $Gh run watch $run.databaseId --repo $GhSourceRepo --exit-status 2>&1 | Out-Host
        if ($LASTEXITCODE -eq 0) {
            $Report.SiteDeploy = 'PASS'
            Write-Host 'Site deploy: PASS'
        }
        else {
            $Report.SiteDeploy = 'FAIL'
            Write-Host 'Site deploy: FAIL (see GitHub Actions log; Cloudflare secrets one-time setup)'
        }
    }
    finally {
        $ErrorActionPreference = $prev
    }
}

function Write-FinalReport {
    Write-Host "`n========== PUBLISH REPORT ==========" -ForegroundColor Green
    Write-Host "Release:"
    Write-Host "  version: $($Report.Version)"
    Write-Host "  tag: $($Report.Tag)"
    Write-Host "  commit: $($Report.Commit)"
    Write-Host "  GitHub repo: $($Report.GhRepo)"
    Write-Host "  release URL: $($Report.ReleaseUrl)"
    Write-Host "Build:"
    Write-Host "  clean worktree: $($Report.Worktree)"
    Write-Host "  WG: $($Report.WgPath) size=$($Report.WgSize) SHA256=$($Report.WgSha)"
    Write-Host "  Lesta: $($Report.MtPath) size=$($Report.MtSize) SHA256=$($Report.MtSha)"
    Write-Host "QA:"
    Write-Host "  sanity: $($Report.Sanity)"
    Write-Host "  QA Department (pre): $($Report.Qa)"
    Write-Host "  QA Department (post): $($Report.QaPost)"
    Write-Host "Upload:"
    Write-Host "  versioned WG: $($Report.UploadVersionedWg)"
    Write-Host "  versioned Lesta: $($Report.UploadVersionedMt)"
    Write-Host "  latest WG alias: $($Report.UploadLatestWg)"
    Write-Host "  latest Lesta alias: $($Report.UploadLatestMt)"
    Write-Host "Official site:"
    Write-Host "  site updated: $($Report.SiteUpdated)"
    Write-Host "  WG button: $($Report.WgButtonUrl)"
    Write-Host "  Lesta button: $($Report.MtButtonUrl)"
    Write-Host "  modpack_latest_version.txt: $($Report.LatestVersionFile)"
    Write-Host "  site deploy (Cloudflare): $($Report.SiteDeploy)"
    Write-Host "  updater: $UpdaterSource"
    Write-Host "  updater URL: $UpdaterUrl"
    Write-Host "  push branch/file: $($Report.UpdaterBranch)"
    Write-Host "Release decision: $($Report.Decision)"
    Write-Host "====================================`n"
}

# --- main ---
Write-Host "wormuZZ ModPack publish v$Version"
Write-Host "Main repo: $RepoRoot"
Test-VersionFormat
$gh = Get-GhExe
Ensure-GhAuth -Gh $gh
Ensure-Tag
Ensure-Worktree
Invoke-BuildPipeline
Verify-Artifacts
Publish-GithubRelease -Gh $gh
Update-OfficialSite
$sitePushed = Commit-SiteMetadata
if (-not $SkipSiteDeploy) {
    $branch = Invoke-Git @('rev-parse', '--abbrev-ref', 'HEAD')
    Wait-SiteCloudDeploy -Gh $gh -Branch $branch -SiteGitPushed:$sitePushed
}
$Report.Decision = 'published'
Write-FinalReport
