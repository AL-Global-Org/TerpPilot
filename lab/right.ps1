# A practice window with a counter and a play button that change their words when pressed. "dead": they do nothing. Writes its true state to a file, like order_desk.ps1.
param([Parameter(Mandatory)][string]$State, [string]$Kind = 'good')
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing, System.ComponentModel.Primitives, System.Windows.Forms.Primitives, System.Runtime, System.Drawing.Primitives -TypeDefinition @'
public class RightForm : System.Windows.Forms.Form { protected override bool ShowWithoutActivation { get { return true; } } }
'@
$s = @{ ok = $false; presses = 0 }
function Save-State { $s | ConvertTo-Json | Set-Content -LiteralPath $State -Encoding utf8 }
$form = [RightForm]::new(); $form.Text = 'Music Box'; $form.StartPosition = 'Manual'; $form.Location = [Drawing.Point]::new(80, 80); $form.ClientSize = [Drawing.Size]::new(420, 200)
function Add-Control($type, $x, $y, $w, $h, $text) { $c = New-Object "System.Windows.Forms.$type"; $c.SetBounds($x, $y, $w, $h); $c.Text = $text; $form.Controls.Add($c); $c }
$play = Add-Control Button 16 16 120 32 'Play'; $votes = Add-Control Button 150 16 120 32 'Votes (4)'; [void](Add-Control Label 16 70 380 20 'Autoplay is on. Pause between songs: 2 seconds.')
$play.add_Click({ $s.presses++; if ($Kind -ne 'dead') { $s.ok = $true; $play.Text = 'Pause' }; Save-State })
$votes.add_Click({ $s.presses++; if ($Kind -ne 'dead') { $s.ok = $true; $votes.Text = 'Votes (6)' }; Save-State })
$form.add_Shown({ Save-State }); [void]$form.ShowDialog()
