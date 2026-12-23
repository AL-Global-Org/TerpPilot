# A window of the old kind with many controls that say the same. Writes what was really pressed to a JSON file.
param([Parameter(Mandatory)][string]$State, [int]$X = 80, [int]$Y = 80, [switch]$Plant)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing, System.ComponentModel.Primitives, System.Windows.Forms.Primitives, System.Runtime, System.Drawing.Primitives -TypeDefinition 'public class QuietForm : System.Windows.Forms.Form { protected override bool ShowWithoutActivation { get { return true; } } }'
$form = [QuietForm]::new(); $form.Text = 'Mixing desk'; $form.StartPosition = 'Manual'
$form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(640, 420)
$script:did = [System.Collections.ArrayList]@()
function Save-State { [IO.File]::WriteAllText($State, (@{did = @($script:did); text = @($boxes | ForEach-Object Text)} | ConvertTo-Json)) }
function Add-Control($type, $id, $text, $x, $y, $w, $h) {
    $c = New-Object "System.Windows.Forms.$type"; $c.Name = $id; $c.Text = $text; $c.SetBounds($x, $y, $w, $h); $form.Controls.Add($c); $c }
$boxes = @()
foreach ($i in 0..9) {
    $y = 12 + 38 * $i
    foreach ($j in 0..2) { $b = Add-Control Button "b$i$j" @('Mute', 'Solo', 'Mute')[$j] (12 + 90 * $j) $y 80 28; $b.add_Click({ param($s) [void]$script:did.Add($s.Name); Save-State }) }
    $c = Add-Control CheckBox "c$i" 'Record' (290) $y 80 28; $c.add_Click({ param($s) [void]$script:did.Add($s.Name); Save-State })
    $t = Add-Control TextBox "t$i" '' 390 ($y + 3) 90 24; $t.AccessibleName = 'Label'; $t.add_Enter({ param($s) [void]$script:did.Add($s.Name); Save-State }); $t.add_TextChanged({ Save-State }); $boxes += $t }
$l = Add-Control ListBox 'takes' '' 500 12 120 200; $l.Items.AddRange(@('Take', 'Take', 'Intro', 'Outro')); $l.add_SelectedIndexChanged({ [void]$script:did.Add("l$($l.SelectedIndex)"); Save-State })
$form.add_Shown({ $form.ActiveControl = $null; $script:did.Clear(); Save-State })
[Windows.Forms.Application]::Run($form)
