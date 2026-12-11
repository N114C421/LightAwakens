# Decode an MCP Slate Screenshot tool-result file (JSON with base64 "data") into a PNG. usage: decode_shot.ps1 <result.txt> <out.png>
param([string]$In, [string]$Out)
$t = [IO.File]::ReadAllText($In)
$m = [regex]::Match($t, '"data"\s*:\s*"([A-Za-z0-9+/=]+)"')
if (-not $m.Success) { throw "no base64 data in $In" }
[IO.File]::WriteAllBytes($Out, [Convert]::FromBase64String($m.Groups[1].Value))
Add-Type -AssemblyName System.Drawing; $b = [Drawing.Image]::FromFile($Out); "$Out $($b.Width)x$($b.Height)"; $b.Dispose()
