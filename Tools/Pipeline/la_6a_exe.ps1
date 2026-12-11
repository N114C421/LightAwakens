# Stage 6A packaged-EXE test tool (Windows only, no engine code). Works only on the game's own window:
#   launch            start Deliverables/_Build/Windows/LightAwakens.exe windowed 1280x720 (-Exe to override)
#   info              process + window title/size
#   shot -Out x.png   PrintWindow capture of the game window client area (no screen grab, no foreground change)
#   key -Key D [-Hold ms]   post WM_KEYDOWN/WM_KEYUP to the game window (no foreground change)
#   click -X x -Y y   client coords: posts mouse move/down/up to the game window (cursor briefly moved there, then restored)
#   peak [-Seconds s] max audio peak of the game's Windows audio session (Core Audio IAudioMeterInformation)
#   activate          post WM_ACTIVATEAPP/WM_ACTIVATE/WM_SETFOCUS to the game window (tells the game it is active; real foreground unchanged)
#   quit              close the game window (WM_CLOSE), then kill after 5 s if still running
param([string]$Cmd = "info", [string]$Out = "", [string]$Key = "", [int]$Hold = 120, [int]$X = 0, [int]$Y = 0, [double]$Seconds = 2,
      [string]$Map = "", [string]$Exe = "C:\Users\USER\Downloads\LightAwakens\Deliverables\_Build\Windows\LightAwakens.exe")
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices; using System.Text; using System.Diagnostics;
public static class G {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc f, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint c, uint t);
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  public static IntPtr MainWindow(int[] pids) { IntPtr best = IntPtr.Zero; int area = 0;
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p);
      if (IsWindowVisible(h) && Array.IndexOf(pids, (int)p) >= 0) { RECT r; GetWindowRect(h, out r); int a = (r.R - r.L) * (r.B - r.T); if (a > area) { area = a; best = h; } }
      return true; }, IntPtr.Zero); return best; }
  public static void Key(IntPtr h, uint vk, bool up) {
    uint sc = MapVirtualKey(vk, 0); long l = 1 | (sc << 16); if (up) l |= (3L << 30);
    PostMessage(h, up ? 0x101u : 0x100u, (IntPtr)vk, (IntPtr)l); }
}
[ComImport, Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDeviceEnumerator { int NotImpl1(); [PreserveSig] int GetDefaultAudioEndpoint(int dataFlow, int role, out IMMDevice ppDevice); }
[ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDevice { [PreserveSig] int Activate(ref Guid iid, int dwClsCtx, IntPtr pActivationParams, [MarshalAs(UnmanagedType.IUnknown)] out object ppInterface); }
[ComImport, Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IAudioSessionManager2 { int NotImpl1(); int NotImpl2(); [PreserveSig] int GetSessionEnumerator(out IAudioSessionEnumerator e); }
[ComImport, Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IAudioSessionEnumerator { [PreserveSig] int GetCount(out int c); [PreserveSig] int GetSession(int i, out IAudioSessionControl2 s); }
[ComImport, Guid("bfb7ff88-7239-4fc9-8fa2-07c950be9c6d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IAudioSessionControl2 { int a1(); int a2(); int a3(); int a4(); int a5(); int a6(); int a7(); int a8(); int a9(); int b1(); int b2();
  [PreserveSig] int GetProcessId(out uint pid); }
[ComImport, Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IAudioMeterInformation { [PreserveSig] int GetPeakValue(out float p); }
[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMDeviceEnumeratorCo { }
public static class AudioPeak {
  public static float Peak(int[] pids, out int sessions) {
    sessions = 0; float best = 0;
    var en = (IMMDeviceEnumerator)(new MMDeviceEnumeratorCo()); IMMDevice dev; en.GetDefaultAudioEndpoint(0, 1, out dev);
    Guid iid = typeof(IAudioSessionManager2).GUID; object o; dev.Activate(ref iid, 23, IntPtr.Zero, out o);
    var mgr = (IAudioSessionManager2)o; IAudioSessionEnumerator se; mgr.GetSessionEnumerator(out se); int n; se.GetCount(out n);
    for (int i = 0; i < n; i++) { IAudioSessionControl2 s; se.GetSession(i, out s); uint pid; s.GetProcessId(out pid);
      if (Array.IndexOf(pids, (int)pid) >= 0) { sessions++; float p; ((IAudioMeterInformation)s).GetPeakValue(out p); if (p > best) best = p; } }
    return best; }
}
"@
function Get-GamePids { @((Get-Process -Name "LightAwakens", "LightAwakens-Win64-Shipping" -ErrorAction SilentlyContinue).Id) }
$pids = [int[]](Get-GamePids)
switch ($Cmd) {
  "launch" {
    if ($pids.Count) { "ALREADY RUNNING $pids"; break }
    $al = @("-windowed", "-ResX=1280", "-ResY=720"); if ($Map) { $al = @($Map) + $al }
    $p = Start-Process -FilePath $Exe -ArgumentList $al -PassThru
    "LAUNCHED pid=$($p.Id)"
  }
  default {
    if (-not $pids.Count) { "NOT RUNNING"; exit 3 }
    $h = [G]::MainWindow($pids)
    if ($h -eq [IntPtr]::Zero -and $Cmd -ne "peak") { "NO WINDOW pids=$pids"; exit 4 }
    switch ($Cmd) {
      "info" { $sb = New-Object System.Text.StringBuilder 512; [void][G]::GetWindowText($h, $sb, 512); $cr = New-Object G+RECT; [void][G]::GetClientRect($h, [ref]$cr)
               $procs = Get-Process -Id $pids | ForEach-Object { "$($_.ProcessName)#$($_.Id) mem=$([math]::Round($_.WorkingSet64/1MB))MB" }
               "WINDOW title=""$($sb.ToString())"" client=$($cr.R - $cr.L)x$($cr.B - $cr.T) procs=$($procs -join ', ')" }
      "shot" { $wr = New-Object G+RECT; [void][G]::GetWindowRect($h, [ref]$wr); $cr = New-Object G+RECT; [void][G]::GetClientRect($h, [ref]$cr)
               $pt = New-Object G+POINT; [void][G]::ClientToScreen($h, [ref]$pt)
               $bmp = New-Object System.Drawing.Bitmap ($wr.R - $wr.L), ($wr.B - $wr.T); $g = [System.Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc()
               $ok = [G]::PrintWindow($h, $dc, 2); $g.ReleaseHdc($dc); $g.Dispose()
               $crop = $bmp.Clone((New-Object System.Drawing.Rectangle ($pt.X - $wr.L), ($pt.Y - $wr.T), ($cr.R - $cr.L), ($cr.B - $cr.T)), $bmp.PixelFormat)
               $crop.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png); "SHOT $Out $($crop.Width)x$($crop.Height) ok=$ok"; $crop.Dispose(); $bmp.Dispose() }
      "key"  { $vk = switch ($Key) { "Esc" { 0x1B } "Space" { 0x20 } "Enter" { 0x0D } "Left" { 0x25 } "Right" { 0x27 } "Tab" { 0x09 } default { [int][char]$Key.ToUpper() } }
               [G]::Key($h, [uint32]$vk, $false); Start-Sleep -Milliseconds $Hold; [G]::Key($h, [uint32]$vk, $true); "KEY $Key vk=$vk hold=$Hold" }
      "activate" { [void][G]::PostMessage($h, 0x1C, [IntPtr]1, [IntPtr]0); [void][G]::PostMessage($h, 0x06, [IntPtr]1, [IntPtr]0); [void][G]::PostMessage($h, 0x07, [IntPtr]0, [IntPtr]0); "ACTIVATE posted" }
      "click" { $pt = New-Object G+POINT; $pt.X = $X; $pt.Y = $Y; [void][G]::ClientToScreen($h, [ref]$pt)
               $old = New-Object G+POINT; [void][G]::GetCursorPos([ref]$old); $l = [IntPtr](($Y -shl 16) -bor ($X -band 0xFFFF))
               [void][G]::SetCursorPos($pt.X, $pt.Y); [void][G]::PostMessage($h, 0x200, [IntPtr]0, $l); Start-Sleep -Milliseconds 60
               [void][G]::PostMessage($h, 0x201, [IntPtr]1, $l); Start-Sleep -Milliseconds 60; [void][G]::PostMessage($h, 0x202, [IntPtr]0, $l); Start-Sleep -Milliseconds 80
               [void][G]::SetCursorPos($old.X, $old.Y); "CLICK client=($X,$Y) screen=($($pt.X),$($pt.Y))" }
      "peak" { $best = 0; $n = 0; $t = [DateTime]::Now; $samples = 0; $nz = 0
               while (([DateTime]::Now - $t).TotalSeconds -lt $Seconds) { $s = 0; $p = [AudioPeak]::Peak($pids, [ref]$s); $n = [math]::Max($n, $s); $samples++; if ($p -gt 0.0005) { $nz++ }; if ($p -gt $best) { $best = $p }; Start-Sleep -Milliseconds 50 }
               "PEAK max={0:N4} nonzero={1}/{2} sessions={3}" -f $best, $nz, $samples, $n }
      "quit" { [void][G]::PostMessage($h, 0x10, [IntPtr]0, [IntPtr]0); Start-Sleep 5; $left = Get-GamePids
               if ($left.Count) { Stop-Process -Id $left -Force; "KILLED $left" } else { "CLOSED" } }
    }
  }
}
