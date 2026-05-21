param([string]$Path = 'installer\branding\modpack.ico')

$bytes = [System.IO.File]::ReadAllBytes($Path)
Write-Host ("File: {0} ({1} bytes)" -f $Path, $bytes.Length)
$reserved = [BitConverter]::ToUInt16($bytes, 0)
$type     = [BitConverter]::ToUInt16($bytes, 2)
$count    = [BitConverter]::ToUInt16($bytes, 4)
Write-Host ("ICONDIR: reserved={0} type={1} count={2}" -f $reserved, $type, $count)

for ($k = 0; $k -lt $count; $k++) {
    $b = 6 + 16 * $k
    $w = $bytes[$b];     if ($w -eq 0) { $w = 256 }
    $h = $bytes[$b + 1]; if ($h -eq 0) { $h = 256 }
    $bpp = [BitConverter]::ToUInt16($bytes, $b + 6)
    $sz  = [BitConverter]::ToUInt32($bytes, $b + 8)
    $off = [BitConverter]::ToUInt32($bytes, $b + 12)
    $magic = '{0:X2}{1:X2}{2:X2}{3:X2}' -f $bytes[$off], $bytes[$off+1], $bytes[$off+2], $bytes[$off+3]
    $kind  = if ($magic -eq '89504E47') { 'PNG' } elseif ($magic -eq '28000000') { 'DIB' } else { 'UNK ' + $magic }
    Write-Host ("[{0}] {1}x{2} bpp={3} size={4} off={5} -> {6}" -f $k, $w, $h, $bpp, $sz, $off, $kind)
}
