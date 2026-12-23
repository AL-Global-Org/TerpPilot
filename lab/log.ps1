# A practice window with one long read-only box in it, like a build log. -Say shows a small error box over it instead.
param([string]$File, [string]$Title = "Build log", [string]$Say = "")
Add-Type -AssemblyName System.Windows.Forms
if ($Say) { [System.Windows.Forms.MessageBox]::Show($Say, $Title, 'OK', 'Error') | Out-Null; exit }
$f = New-Object Windows.Forms.Form -Property @{ Text = $Title; Width = 900; Height = 600; StartPosition = 'Manual'; Left = 200; Top = 200; ShowInTaskbar = $false }
$t = New-Object Windows.Forms.TextBox -Property @{ Multiline = $true; ReadOnly = $true; Dock = 'Fill'; ScrollBars = 'Vertical'; MaxLength = 0; Name = 'log' }
$f.Controls.Add($t)
$script:was = $null
$go = { $new = [IO.File]::ReadAllText($File); if ($new -ne $script:was) { $script:was = $new; $t.Text = $new; $t.Select(0, 0) } }     # the box follows its file, so a test can change it
& $go
$tick = New-Object Windows.Forms.Timer -Property @{ Interval = 150 }; $tick.add_Tick($go); $tick.Start()
$f.ShowDialog() | Out-Null
