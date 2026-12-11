# Stage 6A: list visible top-level windows of a process (default UnrealEditor) with handle, size and title.
param([string]$Proc = "UnrealEditor")
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Text; using System.Collections.Generic;
public static class WL {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc f, IntPtr l);
  [DllImport("user32.dll")] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  public static List<string> List(uint[] pids) {
    var o = new List<string>();
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p);
      if (IsWindowVisible(h) && Array.IndexOf(pids, p) >= 0) { var sb = new StringBuilder(512); GetWindowText(h, sb, 512); RECT r; GetWindowRect(h, out r);
        o.Add(String.Format("{0} | pid {1} | {2}x{3} @({4},{5}) | {6}", h, p, r.R - r.L, r.B - r.T, r.L, r.T, sb)); }
      return true; }, IntPtr.Zero);
    return o; }
}
"@
$pids = [uint32[]]@((Get-Process $Proc -ErrorAction SilentlyContinue).Id)
if ($pids.Count -eq 0) { "NOPROCESS"; exit 2 }
[WL]::List($pids)
