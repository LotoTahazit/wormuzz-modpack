param()
Add-Type -AssemblyName System.Drawing

function Save-Png([System.Drawing.Bitmap]$bmp, [string]$path) {
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
}

function Crop-Resize([string]$src, [int]$tw, [int]$th) {
    $img = [System.Drawing.Image]::FromFile($src)
    $sw = $img.Width; $sh = $img.Height
    $sr = $sw / $sh; $tr = $tw / $th
    if ($sr -gt $tr) {
        $cw = [int]($sh * $tr); $ch = $sh
        $cx = [int](($sw - $cw) / 2); $cy = 0
    } else {
        $cw = $sw; $ch = [int]($sw / $tr)
        $cx = 0; $cy = [int](($sh - $ch) / 2)
    }
    $rect = New-Object System.Drawing.Rectangle($cx, $cy, $cw, $ch)
    $crop = New-Object System.Drawing.Bitmap($cw, $ch)
    $g = [System.Drawing.Graphics]::FromImage($crop)
    $g.DrawImage($img, (New-Object System.Drawing.Rectangle(0, 0, $cw, $ch)), $rect, [System.Drawing.GraphicsUnit]::Pixel)
    $g.Dispose()
    $resized = New-Object System.Drawing.Bitmap($crop, $tw, $th)
    $img.Dispose(); $crop.Dispose()
    return $resized
}

function Fit-OnCanvas([string]$src, [int]$tw, [int]$th, [double]$contentScale = 0.90, [string]$bgHex = '#1A1A1A') {
    $img = [System.Drawing.Image]::FromFile($src)
    $sw = $img.Width; $sh = $img.Height

    $cw = [int]([Math]::Round($tw * $contentScale))
    $ch = [int]([Math]::Round($th * $contentScale))
    $sr = $sw / $sh; $br = $cw / $ch
    if ($sr -gt $br) {
        $iw = $cw; $ih = [int]([Math]::Round($cw / $sr))
    } else {
        $ih = $ch; $iw = [int]([Math]::Round($ch * $sr))
    }
    $ix = [int](($tw - $iw) / 2)
    $iy = [int](($th - $ih) / 2)

    $canvas = New-Object System.Drawing.Bitmap($tw, $th, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($canvas)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.SmoothingMode      = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.PixelOffsetMode    = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $bg = [System.Drawing.ColorTranslator]::FromHtml($bgHex)
    $brush = New-Object System.Drawing.SolidBrush($bg)
    $g.FillRectangle($brush, 0, 0, $tw, $th)
    $brush.Dispose()
    $g.DrawImage($img, (New-Object System.Drawing.Rectangle($ix, $iy, $iw, $ih)),
                 (New-Object System.Drawing.Rectangle(0, 0, $sw, $sh)), [System.Drawing.GraphicsUnit]::Pixel)
    $g.Dispose(); $img.Dispose()
    return $canvas
}

function Convert-BmpFilesToPng([string]$dir) {
    foreach ($base in @('wizard_image', 'wizard_small')) {
        $b = Join-Path $dir ($base + '.bmp')
        $p = Join-Path $dir ($base + '.png')
        if (Test-Path $b) {
            $im = [System.Drawing.Image]::FromFile($b)
            try { $im.Save($p, [System.Drawing.Imaging.ImageFormat]::Png) }
            finally { $im.Dispose() }
            Write-Host "OK (bmp->png): $p"
        }
    }
}

# Обложка в списке модов (витрина): строго 302 x 170 px
function Export-ModListCover([string]$brandRoot, [string]$preferSrc) {
    $out = Join-Path $brandRoot 'mod_list_cover_302x170.png'
    $s = $null
    if ($preferSrc -and (Test-Path $preferSrc)) { $s = $preferSrc }
    elseif (Test-Path (Join-Path $brandRoot 'wizard_image.png')) { $s = Join-Path $brandRoot 'wizard_image.png' }
    elseif (Test-Path (Join-Path $brandRoot 'wizard_image.bmp')) { $s = Join-Path $brandRoot 'wizard_image.bmp' }
    if (!$s) { return }
    $b = Crop-Resize -src $s -tw 302 -th 170
    Save-Png $b $out
    $b.Dispose()
    Write-Host "OK: $out (302 x 170, mod list / store)"
}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$cursorAssets = Join-Path (Split-Path (Split-Path $root -Parent) -Parent) 'assets'
if (!(Test-Path $cursorAssets)) {
    $cursorAssets = 'C:\Users\wormu\.cursor\projects\e-Programs-Wot-mod-pak-ot-expromt-max-dlya-world-of-tanks\assets'
}
$srcA = Join-Path $cursorAssets 'wizard_image_src.png'
$srcB = Join-Path $cursorAssets 'wizard_small_src.png'
$dstA = Join-Path $root 'wizard_image.png'
$dstB = Join-Path $root 'wizard_small.png'

if ((Test-Path $srcA) -and (Test-Path $srcB)) {
    $panelBg = '#1A1A1A'
    $big   = Fit-OnCanvas -src $srcA -tw 328 -th 628 -contentScale 0.88 -bgHex $panelBg
    $small = Crop-Resize  -src $srcB -tw 110 -th 110
    Save-Png $big   $dstA
    Save-Png $small $dstB
    $big.Dispose(); $small.Dispose()
    Write-Host "OK: $dstA"
    Write-Host "OK: $dstB"
    Export-ModListCover $root $srcA
} else {
    Convert-BmpFilesToPng $root
    Export-ModListCover $root $srcA
    if (!(Test-Path $dstA) -or !(Test-Path $dstB)) {
        throw "No wizard_image/wizard_small sources in assets or branding folder. See comments in make_branding.ps1."
    }
}
