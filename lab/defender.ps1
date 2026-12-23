# For a PC that is thrown away afterwards, such as GitHub's: did Windows Defender object to anything while TerpPilot was installed?
#   lab\defender.ps1 on        before: switches on what GitHub has switched off, and fails if it does not come on. It never switches anything off
#   lab\defender.ps1 found     after: looks through the installed folder as well, and fails if anything was found or if Defender went off meanwhile
param([Parameter(Mandatory)][ValidateSet('on', 'found')][string]$What, [string]$Folder)
$ErrorActionPreference = $global:ErrorActionPreference = 'Continue'             # GitHub's own is Stop, and one setting that this Windows does not have is no reason to give up
if (-not $Folder) { $Folder = Split-Path $PSScriptRoot }
if (-not $env:GITHUB_ACTIONS) { Write-Host 'This changes how Windows Defender is set, so it runs only on GitHub''s throwaway PCs.'; exit 2 }
$since = Join-Path $env:RUNNER_TEMP 'defender-since.txt'

function Get-Status {                           # while it takes in new signatures it does not answer for a moment
    foreach ($n in 1..30) { try { $s = Get-MpComputerStatus -ErrorAction Stop; if ($s) { return $s } } catch { }; Start-Sleep 3 }
}

function Test-Watching {
    $s = Get-Status; $left = @((Get-MpPreference).ExclusionPath | Where-Object { $_ })
    $s | Format-List AMRunningMode, RealTimeProtectionEnabled, BehaviorMonitorEnabled, IoavProtectionEnabled, AntivirusSignatureLastUpdated | Out-Host
    if ($left) { Write-Host "Folders it does not look at: $($left -join ', ')" }
    $s.AMRunningMode -eq 'Normal' -and $s.RealTimeProtectionEnabled -and $s.BehaviorMonitorEnabled -and $s.IoavProtectionEnabled -and -not $left
}

if ($What -eq 'on') {
    foreach ($n in 'DisableRealtimeMonitoring', 'DisableBehaviorMonitoring', 'DisableIOAVProtection', 'DisableScriptScanning', 'DisableBlockAtFirstSeen') { $one = @{ $n = $false }; Set-MpPreference @one }
    Set-MpPreference -MAPSReporting Advanced            # its cloud too, as on a new PC: the alarm of 2026-12-22 was one of its guesses, not a known virus
    foreach ($p in (Get-MpPreference).ExclusionPath) { if ($p) { Remove-MpPreference -ExclusionPath $p } }
    foreach ($n in 1..3) { try { Update-MpSignature -ErrorAction Stop; break } catch { Write-Host "$($_.Exception.Message)"; Start-Sleep 10 } }
    foreach ($n in 1..30) { if ((Get-Status).RealTimeProtectionEnabled) { break }; Start-Sleep 2 }
    (Get-Date).ToString('o') | Set-Content $since
    if (Test-Watching) { Write-Host 'Defender is on.'; exit 0 }
    Write-Host '::error::Windows Defender did not come on, so this run says nothing about it.'; exit 1
}

if (-not (Test-Path $since)) { Write-Host '::error::Defender was not switched on before the install, so this run says nothing about it.'; exit 1 }
$from = [datetime]::Parse((Get-Content $since), $null, 'RoundtripKind')
Start-MpScan -ScanType CustomScan -ScanPath $Folder
$found = @(Get-MpThreatDetection | Where-Object { $_.InitialDetectionTime -ge $from })
foreach ($f in $found) { Write-Host "::error::Defender found $((Get-MpThreat -ThreatID $f.ThreatID).ThreatName) in $($f.Resources -join ', '), started by $($f.ProcessName)" }
$log = @(Get-WinEvent -FilterHashtable @{ LogName = 'Microsoft-Windows-Windows Defender/Operational'; Id = 1006, 1015, 1116, 5001; StartTime = $from } -ErrorAction SilentlyContinue)
foreach ($e in $log) { Write-Host "$($e.TimeCreated) $($e.Id) $($e.Message)" }        # 5001: protection was switched off
if ($found -or $log -or -not (Test-Watching)) { Write-Host '::error::Defender objected to something, or did not watch all the time. No install may tell people to switch it off.'; exit 1 }
Write-Host 'Defender watched the whole install and found nothing.'
