# Stage 5D: measure horizontal extent of bright/warm text pixels in given row bands of a screenshot (read-only).
#   -Png <file> -Bands "name:y0:y1;name:y0:y1"   -> prints left/right/center of warm pixels per band and the image centre
param([string]$Png, [string]$Bands)
Add-Type -AssemblyName System.Drawing
$b = [System.Drawing.Bitmap]::FromFile($Png)
"image {0}x{1} centre_x={2}" -f $b.Width, $b.Height, ($b.Width / 2)
foreach ($band in $Bands.Split(';')) {
  $p = $band.Split(':'); $y0 = [int]$p[1]; $y1 = [int]$p[2]; $L = 99999; $R = -1
  for ($y = $y0; $y -le $y1; $y++) { for ($x = 0; $x -lt $b.Width; $x++) {
      $c = $b.GetPixel($x, $y)
      if ($c.R -gt 200 -and $c.G -gt 120 -and $c.B -lt 170 -and ($c.R - $c.B) -gt 60) { if ($x -lt $L) { $L = $x }; if ($x -gt $R) { $R = $x } } } }
  "{0}: left={1} right={2} centre={3}" -f $p[0], $L, $R, (($L + $R) / 2)
}
$b.Dispose()
