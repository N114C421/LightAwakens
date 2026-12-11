# Stage 6A2 copy (adds down:KEY / up:KEY / burst:name:n:ms; held keys are released on every exit). Stage 6A guarded real-input test of the packaged game (the game only accepts real input while it is the foreground window).
# Brings the game window to the front, checks it is STILL the foreground window before every input (aborts otherwise, so
# no keystroke can reach another program), then restores the previous foreground window and cursor.
#   powershell -File la_6a_exeplay.ps1 -Steps "click:640:477; wait:4; shot:EXE_02_Forest; peak:2; hold:D:1200; tap:Space" -ShotDir <dir> -Log <file>
# Steps: click:x:y (client px) | tap:KEY | hold:KEY:ms | wait:s | shot:name | peak:s
param([string]$Steps, [string]$ShotDir, [string]$Log)
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices; using System.Text;
public static class F {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc f, IntPtr l);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint c, uint t);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  public static IntPtr MainWindow(int[] pids) { IntPtr best = IntPtr.Zero; int area = 0;
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p);
      if (IsWindowVisible(h) && Array.IndexOf(pids, (int)p) >= 0) { RECT r; GetWindowRect(h, out r); int a = (r.R - r.L) * (r.B - r.T); if (a > area) { area = a; best = h; } }
      return true; }, IntPtr.Zero); return best; }
  public static bool Focus(IntPtr h) {
    IntPtr fg = GetForegroundWindow(); uint d; uint fgT = GetWindowThreadProcessId(fg, out d); uint me = GetCurrentThreadId();
    AttachThreadInput(me, fgT, true); keybd_event(0x12, 0, 0, UIntPtr.Zero); keybd_event(0x12, 0, 2, UIntPtr.Zero);
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h); AttachThreadInput(me, fgT, false);
    return GetForegroundWindow() == h; }
  public static void Key(byte vk, bool up) { keybd_event(vk, (byte)MapVirtualKey(vk, 0), up ? 2u : 0u, UIntPtr.Zero); }
}
"@
. "$PSScriptRoot\la_6a_audiopeak.ps1"
function L($s) { $line = "{0:HH:mm:ss.fff}  {1}" -f (Get-Date), $s; Write-Output $line; Add-Content -Path $Log -Value $line -Encoding utf8 }
[void][F]::SetProcessDPIAware()   # physical pixels, so client coords match the game window under display scaling
$pids = [int[]]@((Get-Process -Name "LightAwakens-Win64-Shipping", "LightAwakens" -ErrorAction SilentlyContinue).Id)
if (-not $pids.Count) { L "NOT RUNNING"; exit 3 }
$h = [F]::MainWindow($pids); if ($h -eq [IntPtr]::Zero) { L "NO WINDOW"; exit 4 }
$prevFg = [F]::GetForegroundWindow(); $prevCur = New-Object F+POINT; [void][F]::GetCursorPos([ref]$prevCur)
function VK($k) { switch ($k) { "Esc" { 0x1B } "Space" { 0x20 } "Enter" { 0x0D } "Tab" { 0x09 } default { [int][char]$k.ToUpper() } } }
function Guard { if ([F]::GetForegroundWindow() -ne $h) { if (-not [F]::Focus($h)) { L "ABORT: game is not the foreground window (no input sent)"; Restore; exit 5 } } }
function Restore { foreach ($k in @($script:held)) { [F]::Key((VK $k), $true) }; $script:held = @(); if ($prevFg -ne [IntPtr]::Zero -and $prevFg -ne $h) { [void][F]::Focus($prevFg) }; [void][F]::SetCursorPos($prevCur.X, $prevCur.Y) }
function Shot($name) {
  $wr = New-Object F+RECT; [void][F]::GetWindowRect($h, [ref]$wr); $cr = New-Object F+RECT; [void][F]::GetClientRect($h, [ref]$cr)
  $pt = New-Object F+POINT; [void][F]::ClientToScreen($h, [ref]$pt)
  $bmp = New-Object System.Drawing.Bitmap ($wr.R - $wr.L), ($wr.B - $wr.T); $g = [System.Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc()
  [void][F]::PrintWindow($h, $dc, 2); $g.ReleaseHdc($dc); $g.Dispose()
  $crop = $bmp.Clone((New-Object System.Drawing.Rectangle ($pt.X - $wr.L), ($pt.Y - $wr.T), ($cr.R - $cr.L), ($cr.B - $cr.T)), $bmp.PixelFormat)
  $p = Join-Path $ShotDir "$name.png"; $crop.Save($p, [System.Drawing.Imaging.ImageFormat]::Png); $crop.Dispose(); $bmp.Dispose(); L "shot $p" }
$script:held = @()
$ok = [F]::Focus($h); Start-Sleep -Milliseconds 1500; $ok = $ok -and ([F]::GetForegroundWindow() -eq $h); L "focus game: $ok"
if (-not $ok) { L "ABORT: could not bring the game to the foreground (no input sent)"; Restore; exit 5 }
foreach ($raw in ($Steps -split ";")) {
  $s = $raw.Trim(); if (-not $s) { continue }; $a = $s -split ":"
  switch ($a[0]) {
    "wait"  { Start-Sleep -Milliseconds ([double]$a[1] * 1000) }
    "shot"  { Shot $a[1] }
    "peak"  { $r = Get-GamePeak $pids ([double]$a[1]); L "peak($($a[1])s) $r" }
    "tap"   { Guard; $v = VK $a[1]; [F]::Key($v, $false); Start-Sleep -Milliseconds 90; [F]::Key($v, $true); L "tap $($a[1])" }
    "hold"  { Guard; $v = VK $a[1]; [F]::Key($v, $false); Start-Sleep -Milliseconds ([int]$a[2]); [F]::Key($v, $true); L "hold $($a[1]) $($a[2])ms" }
    "down"  { Guard; $v = VK $a[1]; [F]::Key($v, $false); $script:held += $a[1]; L "down $($a[1])" }
    "up"    { $v = VK $a[1]; [F]::Key($v, $true); $script:held = @($script:held | Where-Object { $_ -ne $a[1] }); L "up $($a[1])" }
    "burst" { for ($i = 1; $i -le [int]$a[2]; $i++) { Shot ("{0}_{1:D2}" -f $a[1], $i); Start-Sleep -Milliseconds ([int]$a[3]) } }
    "click" { Guard; $pt = New-Object F+POINT; $pt.X = [int]$a[1]; $pt.Y = [int]$a[2]; [void][F]::ClientToScreen($h, [ref]$pt)
              [void][F]::SetCursorPos($pt.X - 3, $pt.Y); Start-Sleep -Milliseconds 150; [void][F]::SetCursorPos($pt.X, $pt.Y); [F]::mouse_event(1, 1, 0, 0, [UIntPtr]::Zero); [F]::mouse_event(1, -1, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 250; Guard
              [F]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 70; [F]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero); L "click ($($a[1]),$($a[2]))" }
  }
}
Restore; L "restored previous foreground window and cursor"
