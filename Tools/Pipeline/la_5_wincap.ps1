# Stage 5 window capture (OS level, NOT Slate): finds the floating PIE window ("... Preview ...") and captures its
# client area with user32 PrintWindow(PW_RENDERFULLCONTENT). Read-only for the editor; it only reads window pixels.
#   powershell -File la_5_wincap.ps1 -Out <png> [-Title "Preview"]
param([string]$Out, [string]$Title = "Preview")
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Text;
public static class W32 {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
}
"@
$found = @()
[W32]::EnumWindows({ param($h, $l) $sb = New-Object System.Text.StringBuilder 512; [void][W32]::GetWindowText($h, $sb, 512)
    if ([W32]::IsWindowVisible($h) -and $sb.ToString() -like "*$Title*") { $script:found += ,@($h, $sb.ToString()) }; return $true }, [IntPtr]::Zero) | Out-Null
if ($found.Count -eq 0) { Write-Output "NOWINDOW"; exit 2 }
$h = $found[0][0]
$wr = New-Object W32+RECT; [void][W32]::GetWindowRect($h, [ref]$wr)
$cr = New-Object W32+RECT; [void][W32]::GetClientRect($h, [ref]$cr)
$pt = New-Object W32+POINT; [void][W32]::ClientToScreen($h, [ref]$pt)
$ww = $wr.R - $wr.L; $wh = $wr.B - $wr.T
$bmp = New-Object System.Drawing.Bitmap $ww, $wh
$g = [System.Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc()
$ok = [W32]::PrintWindow($h, $dc, 2)
$g.ReleaseHdc($dc); $g.Dispose()
# crop to client area
$ox = $pt.X - $wr.L; $oy = $pt.Y - $wr.T; $cw = $cr.R - $cr.L; $ch = $cr.B - $cr.T
$crop = $bmp.Clone((New-Object System.Drawing.Rectangle $ox, $oy, $cw, $ch), $bmp.PixelFormat)
$crop.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
# simple sanity: fraction of near-black pixels (a failed DX capture is all black)
$dark = 0; $n = 0
for ($y = 0; $y -lt $ch; $y += 16) { for ($x = 0; $x -lt $cw; $x += 16) { $c = $crop.GetPixel($x, $y); $n++; if (($c.R + $c.G + $c.B) -lt 12) { $dark++ } } }
Write-Output ("OK title=""{0}"" client={1}x{2} printwindow={3} dark={4:P0}" -f $found[0][1], $cw, $ch, $ok, ($dark / [math]::Max($n, 1)))
$crop.Dispose(); $bmp.Dispose()
