param()
Add-Type -AssemblyName System.Drawing

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$src  = 'C:\Users\wormu\.cursor\projects\e-Programs-Wot-mod-pak-ot-expromt-max-dlya-world-of-tanks\assets\wizard_small_src.png'
$dst  = Join-Path $root 'modpack.ico'
if (!(Test-Path $src)) { throw "Not found: $src" }

# Center-crop to square so the emblem fills the icon, no letterbox.
$img = [System.Drawing.Image]::FromFile($src)
$sw = $img.Width; $sh = $img.Height
$side = [Math]::Min($sw, $sh)
$cx = [int](($sw - $side) / 2); $cy = [int](($sh - $side) / 2)
$square = New-Object System.Drawing.Bitmap($side, $side, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($square)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.SmoothingMode      = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
$g.PixelOffsetMode    = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$g.DrawImage($img,
    (New-Object System.Drawing.Rectangle(0, 0, $side, $side)),
    (New-Object System.Drawing.Rectangle($cx, $cy, $side, $side)),
    [System.Drawing.GraphicsUnit]::Pixel)
$g.Dispose(); $img.Dispose()

function Resize-Square([System.Drawing.Bitmap]$srcBmp, [int]$size, [double]$zoom = 1.0) {
    # zoom > 1.0 crops a centered subregion of the source before resizing,
    # making small-size icons readable (skull stays large enough to recognize).
    $sw = $srcBmp.Width
    $cropSide = [int]([Math]::Round($sw / $zoom))
    if ($cropSide -lt 1)   { $cropSide = 1 }
    if ($cropSide -gt $sw) { $cropSide = $sw }
    $cx = [int](($sw - $cropSide) / 2)
    $b = New-Object System.Drawing.Bitmap($size, $size, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $gr = [System.Drawing.Graphics]::FromImage($b)
    $gr.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $gr.SmoothingMode      = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $gr.PixelOffsetMode    = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $gr.DrawImage($srcBmp,
        (New-Object System.Drawing.Rectangle(0, 0, $size, $size)),
        (New-Object System.Drawing.Rectangle($cx, $cx, $cropSide, $cropSide)),
        [System.Drawing.GraphicsUnit]::Pixel)
    $gr.Dispose()
    return $b
}

# DIB encoding: BITMAPINFOHEADER + XOR mask (32bpp BGRA, bottom-up) + AND mask (1bpp, all zeros).
function Get-DibBytes([System.Drawing.Bitmap]$bmp) {
    $w = $bmp.Width; $h = $bmp.Height
    $rect = New-Object System.Drawing.Rectangle(0, 0, $w, $h)
    $data = $bmp.LockBits($rect, [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $stride = $data.Stride
    $bytes = New-Object byte[] ($stride * $h)
    [System.Runtime.InteropServices.Marshal]::Copy($data.Scan0, $bytes, 0, $bytes.Length)
    $bmp.UnlockBits($data)
    $ms = New-Object System.IO.MemoryStream
    $bw = New-Object System.IO.BinaryWriter($ms)
    $bw.Write([UInt32]40)
    $bw.Write([Int32]$w)
    $bw.Write([Int32](2 * $h))
    $bw.Write([UInt16]1)
    $bw.Write([UInt16]32)
    $bw.Write([UInt32]0)
    $bw.Write([UInt32]0)
    $bw.Write([Int32]0)
    $bw.Write([Int32]0)
    $bw.Write([UInt32]0)
    $bw.Write([UInt32]0)
    for ($y = $h - 1; $y -ge 0; $y--) {
        $bw.Write($bytes, $y * $stride, $stride)
    }
    $maskRow = (($w + 31) -shr 5) * 4
    $zero = New-Object byte[] $maskRow
    for ($y = 0; $y -lt $h; $y++) { $bw.Write($zero, 0, $maskRow) }
    $bw.Flush()
    $out = $ms.ToArray()
    $bw.Close(); $ms.Close()
    return ,$out
}

function Get-PngBytes([System.Drawing.Bitmap]$bmp) {
    $ms = New-Object System.IO.MemoryStream
    $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
    $b = $ms.ToArray()
    $ms.Dispose()
    return ,$b
}

# DIB for 16..128 (broad shell compatibility), PNG for 256.
# zoom: tighter crops for small sizes so the skull stays readable at 16x16 / 24x24.
$entries = @(
    @{ size = 16;  format = 'dib'; zoom = 1.55 },
    @{ size = 24;  format = 'dib'; zoom = 1.45 },
    @{ size = 32;  format = 'dib'; zoom = 1.30 },
    @{ size = 48;  format = 'dib'; zoom = 1.15 },
    @{ size = 64;  format = 'dib'; zoom = 1.00 },
    @{ size = 128; format = 'dib'; zoom = 1.00 },
    @{ size = 256; format = 'png'; zoom = 1.00 }
)

$payloads = @()
foreach ($e in $entries) {
    $bmp = Resize-Square -srcBmp $square -size $e.size -zoom $e.zoom
    if ($e.format -eq 'dib') {
        $payloads += ,(Get-DibBytes $bmp)
    } else {
        $payloads += ,(Get-PngBytes $bmp)
    }
    $bmp.Dispose()
}
$square.Dispose()

# Assemble ICO: ICONDIR + N x ICONDIRENTRY + payloads.
$fs = [System.IO.File]::Open($dst, [System.IO.FileMode]::Create)
$bw = New-Object System.IO.BinaryWriter($fs)
$bw.Write([UInt16]0)
$bw.Write([UInt16]1)
$bw.Write([UInt16]$entries.Count)

$offset = 6 + ($entries.Count * 16)
for ($i = 0; $i -lt $entries.Count; $i++) {
    $s = [int]$entries[$i].size
    $len = $payloads[$i].Length
    $w = if ($s -ge 256) { 0 } else { $s }
    $h = if ($s -ge 256) { 0 } else { $s }
    $bw.Write([byte]$w)
    $bw.Write([byte]$h)
    $bw.Write([byte]0)
    $bw.Write([byte]0)
    $bw.Write([UInt16]1)
    $bw.Write([UInt16]32)
    $bw.Write([UInt32]$len)
    $bw.Write([UInt32]$offset)
    $offset += $len
}
foreach ($p in $payloads) { $bw.Write($p) }
$bw.Flush(); $bw.Close(); $fs.Close()

Write-Host ("OK: {0} ({1} bytes)" -f $dst, (Get-Item $dst).Length)

# Self-check: load via System.Drawing.Icon (parses small entries, validates DIB).
try {
    $check = New-Object System.Drawing.Icon($dst)
    Write-Host ("Loaded OK: {0}x{1}" -f $check.Width, $check.Height)
    $check.Dispose()
} catch {
    Write-Host ("Self-check FAIL: " + $_.Exception.Message)
}
