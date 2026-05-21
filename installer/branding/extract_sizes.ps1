param([string]$IcoPath = 'installer\branding\modpack.ico')
Add-Type -AssemblyName System.Drawing

$ico = (Resolve-Path $IcoPath).Path
$out = Split-Path -Parent $ico

foreach ($s in 16, 24, 32, 48, 64, 128, 256) {
    try {
        $i = New-Object System.Drawing.Icon($ico, $s, $s)
        $bmp = $i.ToBitmap()
        $dst = Join-Path $out ("preview_{0}.png" -f $s)
        $bmp.Save($dst, [System.Drawing.Imaging.ImageFormat]::Png)
        $bmp.Dispose(); $i.Dispose()
        Write-Host ("{0}x{0}: ok -> {1}" -f $s, (Split-Path -Leaf $dst))
    } catch {
        Write-Host ("{0}x{0}: FAIL {1}" -f $s, $_.Exception.Message)
    }
}
