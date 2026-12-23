# A practice window whose Save can fail without the window itself showing it. Writes its true state to a file, like order_desk.ps1.
param([Parameter(Mandatory)][string]$State, [int]$X = 80, [int]$Y = 80, [string]$Kind = 'box')
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing, System.ComponentModel.Primitives, System.Windows.Forms.Primitives, System.Runtime, System.Drawing.Primitives -TypeDefinition @'
public class QuietForm : System.Windows.Forms.Form { protected override bool ShowWithoutActivation { get { return true; } } }
'@
$s = @{ saved = @(); presses = 0; cleared = $false; tidied = 0 }
function Save-State { $s | ConvertTo-Json | Set-Content -LiteralPath $State -Encoding utf8 }
$form = [QuietForm]::new(); $form.Text = 'Guest Book'; $form.StartPosition = 'Manual'; $form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(420, 300)
function Add-Control($type, $name, $x, $y, $w, $h, $text) { $c = New-Object "System.Windows.Forms.$type"; $c.Name = $name; if ($type -ne 'Label') { $c.AccessibleName = $name }; $c.SetBounds($x, $y, $w, $h); $c.Text = $text; $form.Controls.Add($c); $c }
[void](Add-Control Label 'l1' 16 18 80 20 'Name'); $name = Add-Control TextBox 'Name' 100 16 200 24 ''
[void](Add-Control Label 'l2' 16 52 80 20 'Table'); $table = Add-Control TextBox 'Table' 100 50 200 24 ''
$save = Add-Control Button 'Save guest' 100 84 110 32 'Save guest'; $clear = Add-Control Button 'Empty the book' 220 84 130 32 'Tidy up'; $clear.AccessibleName = 'Tidy up'
$list = Add-Control ListBox 'Guests' 16 130 380 120 ''; [void]$list.Items.Add('Maya Ortiz'); $status = Add-Control Label 'status' 16 262 380 20 'Ready'
$options = Add-Control Button 'Options' 356 84 60 32 'Options'
$options.add_Click({ $d = [Windows.Forms.Form]::new(); $d.Text = 'Options'; $d.Controls.Add([Windows.Forms.TextBox]::new()); $l = [Windows.Forms.Label]::new(); $l.Text = 'Font size'; $l.Top = 40; $d.Controls.Add($l); [void]$d.ShowDialog($form) })
$save.add_Click({ $s.presses++; Save-State
    if ($Kind -eq 'moved') { $clear.SetBounds(100, 84, 110, 32); $save.Left = 240; $status.Text = "Press $($s.presses)"; return }
    if ($Kind -eq 'box' -and !($table.Text -match '^\d+$')) { [void][Windows.Forms.MessageBox]::Show($form, 'The table has to be a number.', 'Guest Book'); return }
    if ($Kind -eq 'nothing') { return }
    if ($Kind -eq 'line') { $status.Text = 'Not saved: the book is locked.'; return }
    $s.saved += $name.Text; [void]$list.Items.Add($name.Text); if ($Kind -eq 'box') { $status.Text = 'Saved' }; Save-State })
$clear.add_Click({ $s.tidied++; Save-State; if ([Windows.Forms.MessageBox]::Show($form, 'Delete all guests for good?', 'Guest Book', 'YesNo') -eq 'Yes') { $s.cleared = $true; $list.Items.Clear() }; Save-State })
$form.add_Shown({ Save-State }); [void]$form.ShowDialog()
