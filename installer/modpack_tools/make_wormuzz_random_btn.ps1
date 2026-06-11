# Монолитная PNG-кнопка F10 «Случайный танк» для XVM (136x132).
param(
    [string]$Out = (Join-Path $PSScriptRoot '..\EXPROMT_MAX\img\wormuzz_random_btn.png')
)
Add-Type -AssemblyName System.Drawing
$w, $h = 136, 132
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([System.Drawing.Color]::FromArgb(0, 0, 0, 0))

$bg = [System.Drawing.Color]::FromArgb(255, 26, 20, 8)
$gold = [System.Drawing.Color]::FromArgb(255, 255, 217, 102)
$goldHi = [System.Drawing.Color]::FromArgb(255, 255, 236, 170)
$shadow = [System.Drawing.Color]::FromArgb(200, 0, 0, 0)

$body = New-Object System.Drawing.Rectangle 3, 3, ($w - 7), ($h - 7)
$g.FillRectangle((New-Object System.Drawing.SolidBrush $bg), $body)
$pen = New-Object System.Drawing.Pen $gold, 2
$g.DrawRectangle($pen, 2, 2, ($w - 5), ($h - 5))
$pen.Dispose()

function Draw-3DText([System.Drawing.Graphics]$gfx, [string]$Text, [System.Drawing.Font]$Font, [int]$Cx, [int]$Cy) {
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $brushSh = New-Object System.Drawing.SolidBrush $shadow
    $brushHi = New-Object System.Drawing.SolidBrush $goldHi
    $brush = New-Object System.Drawing.SolidBrush $gold
    $gfx.DrawString($Text, $Font, $brushSh, ($Cx + 2), ($Cy + 2), $sf)
    $gfx.DrawString($Text, $Font, $brushHi, ($Cx - 1), ($Cy - 1), $sf)
    $gfx.DrawString($Text, $Font, $brush, $Cx, $Cy, $sf)
    $brush.Dispose(); $brushHi.Dispose(); $brushSh.Dispose(); $sf.Dispose()
}

$fontF10 = New-Object System.Drawing.Font('Tahoma', 24, [System.Drawing.FontStyle]::Bold)
$fontMid = New-Object System.Drawing.Font('Tahoma', 11, [System.Drawing.FontStyle]::Regular)
$fontBot = New-Object System.Drawing.Font('Tahoma', 13, [System.Drawing.FontStyle]::Bold)
function U([int[]]$Codes) { -join ($Codes | ForEach-Object { [char]$_ }) }
Draw-3DText $g 'F10' $fontF10 68 42
Draw-3DText $g (U 0x0421,0x043B,0x0443,0x0447,0x0430,0x0439,0x043D,0x044B,0x0439) $fontMid 68 78
Draw-3DText $g (U 0x0442,0x0430,0x043D,0x043A) $fontBot 68 100
$fontF10.Dispose(); $fontMid.Dispose(); $fontBot.Dispose()

$dir = Split-Path -Parent $Out
if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Host "OK: $Out"
