# A practice window with the buttons Zoom shows in its own window, for lab/meetings_test.py. Writes what was pressed to a file.
param([Parameter(Mandatory)][string]$State, [int]$X = 700, [int]$Y = 80, [switch]$Desk)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$form = [Windows.Forms.Form]::new(); $form.Text = $(if ($Desk) { 'Notes' } else { 'Zoom Meeting' }); $form.StartPosition = 'Manual'; $form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(520, 260)
$script:mic = $true; $script:cam = $true; $script:did = @()
function Save { @{ mic = $script:mic; cam = $script:cam; did = @($script:did); open = $form.Visible } | ConvertTo-Json | Set-Content -LiteralPath $State -Encoding utf8 }
function Named($b, $name) { $b.AccessibleName = $name; $b.Text = ($name -split ',')[0] }
if ($Desk) { $t = [Windows.Forms.TextBox]::new(); $t.Multiline = $true; $t.AccessibleName = 'Notes'; $t.Dock = 'Fill'; $form.Controls.Add($t) }
else {
    $names = @{ mic = @('Unmute, currently muted, Alt+A', 'Mute, currently unmuted, Alt+A'); cam = @('Start Video, Alt+V', 'Stop Video, Alt+V') }
    $m = [Windows.Forms.Button]::new(); $m.SetBounds(10, 200, 110, 40); Named $m $names.mic[1]
    $m.add_Click({ $script:did += 'mic'; $script:mic = -not $script:mic; Named $m $names.mic[[int]$script:mic]; Save })
    $c = [Windows.Forms.Button]::new(); $c.SetBounds(130, 200, 110, 40); Named $c $names.cam[1]
    $c.add_Click({ $script:did += 'cam'; $script:cam = -not $script:cam; Named $c $names.cam[[int]$script:cam]; Save })
    # in the list of people there is a "Mute" for somebody else
    $o = [Windows.Forms.Button]::new(); $o.SetBounds(380, 20, 110, 30); Named $o 'Mute'; $o.add_Click({ $script:did += 'WRONG'; Save })
    $l = [Windows.Forms.Button]::new(); $l.SetBounds(380, 200, 110, 40); Named $l 'Leave, Alt+Q'
    $l.add_Click({
        $script:did += 'asked'; Save
        $p = [Windows.Forms.Form]::new(); $p.FormBorderStyle = 'None'; $p.ShowInTaskbar = $false; $p.StartPosition = 'Manual'; $p.Location = [Drawing.Point]::new($X + 300, $Y + 120); $p.ClientSize = [Drawing.Size]::new(180, 60)
        $y1 = [Windows.Forms.Button]::new(); $y1.SetBounds(10, 10, 160, 40); Named $y1 'Leave Meeting'; $y1.add_Click({ $script:did += 'left'; Save; $form.Close() }); $p.Controls.Add($y1); $p.Show($form)
    })
    $form.Controls.AddRange(@($m, $c, $o, $l))
}
$form.add_Shown({ Save }); $form.add_FormClosed({ Save }); [Windows.Forms.Application]::Run($form)
