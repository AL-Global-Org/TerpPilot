# Windows' own "what is playing" controls, kept warm. One request per line in, one line of JSON out.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$as = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Op($op, [type]$type) { $t = $as.MakeGenericMethod($type).Invoke($null, @($op)); if (-not $t.Wait(2500)) { throw 'no answer' }; $t.Result }
$M = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType = WindowsRuntime]
$P = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties, Windows.Media.Control, ContentType = WindowsRuntime]
$manager = Wait-Op ($M::RequestAsync()) $M
function Get-Player { $all = @($manager.GetSessions()); $on = @($all | Where-Object { [int]$_.GetPlaybackInfo().PlaybackStatus -eq 4 }); if ($on) { $on[0] } elseif ($manager.GetCurrentSession()) { $manager.GetCurrentSession() } elseif ($all) { $all[0] } }
function Get-Now($s) { if (-not $s) { return @{} }; $i = Wait-Op ($s.TryGetMediaPropertiesAsync()) $P; @{ title = $i.Title; by = $i.Artist; playing = ([int]$s.GetPlaybackInfo().PlaybackStatus -eq 4) } }
while ($null -ne ($line = [Console]::In.ReadLine())) {
  try {
    $s = Get-Player
    if ($line -ne 'now') {
      if (-not $s) { throw 'nothing is playing' }
      $was = (Get-Now $s).title
      $op = switch ($line) { 'play' { $s.TryPlayAsync() } 'pause' { $s.TryPauseAsync() } 'next' { $s.TrySkipNextAsync() } 'previous' { $s.TrySkipPreviousAsync() } }
      [void](Wait-Op $op ([bool]))
      $done = $false
      for ($n = 0; $n -lt 30 -and -not $done; $n++) {
        Start-Sleep -Milliseconds 60
        $now = Get-Now $s
        $done = switch ($line) { 'play' { $now.playing } 'pause' { -not $now.playing } default { $now.title -ne $was } }
      }
      if (-not $done -and $line -ne 'previous') { throw "the player did not react to $line" }
    }
    $r = Get-Now $s; $r.ok = $true
  } catch { $r = @{ ok = $false; why = "$($_.Exception.Message)" } }
  [Console]::Out.WriteLine((ConvertTo-Json $r -Compress)); [Console]::Out.Flush()
}
