$ErrorActionPreference = 'SilentlyContinue'
$paths = @(
  'C:\Python27\python.exe',
  'C:\Python27_64\python.exe',
  'C:\tools\python2\python.exe',
  'D:\Python27\python.exe',
  'E:\Python27\python.exe',
  'C:\Program Files\Python27\python.exe',
  'C:\Program Files (x86)\Python27\python.exe'
)
foreach ($p in $paths) {
  if (Test-Path -LiteralPath $p) {
    Write-Host ('FOUND: ' + $p)
    & $p --version 2>&1 | Out-Host
  }
}
Write-Host '---py launcher---'
py -2.7 -V 2>&1 | Out-Host
Write-Host '---python27.dll on disks (top 8)---'
$dlls = Get-ChildItem -Path 'D:\Igry\Tanki','E:\Programs\Wot' -Filter 'python27*.dll' -ErrorAction SilentlyContinue -Recurse -Depth 5 |
        Select-Object -First 8
foreach ($d in $dlls) { Write-Host $d.FullName }
