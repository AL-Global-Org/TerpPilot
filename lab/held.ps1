# A practice window for presses that are more than a click: a button that measures how long it was held, a table and a list where several rows can be picked, a double click
# that opens, a middle click, and keys. Writes what happened to a JSON file.
param([Parameter(Mandatory)][string]$State, [int]$X = 80, [int]$Y = 80, [switch]$Plant)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms, System.ComponentModel.Primitives, System.Windows.Forms.Primitives -TypeDefinition @'
public class HeldForm : System.Windows.Forms.Form { protected override bool ShowWithoutActivation { get { return true; } } }
'@
$form = [HeldForm]::new(); $form.Text = 'Held Room'; $form.StartPosition = 'Manual'; $form.KeyPreview = $true
$form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(700, 520)
$script:did = [System.Collections.ArrayList]@(); $script:keys = [System.Collections.ArrayList]@(); $script:held = @{}
function Add-Control($type, $name, $x, $y, $w, $h) { $c = New-Object "System.Windows.Forms.$type"; $c.Name = $name; $c.AccessibleName = $name; $c.SetBounds($x, $y, $w, $h); $form.Controls.Add($c); $c }
function Note($what) { [void]$script:did.Add($what); $status.Text = $what; Save-State }
$status = Add-Control Label 'Status' 16 490 600 22; $status.AccessibleName = $null; $status.Text = 'Ready'
$n = 0; foreach ($name in 'Record', 'Hold to delete everything', 'Quiet button') { $b = Add-Control Button $name (16 + 190 * $n) 16 180 34; $b.Text = $name; $n++
    if ($name -ne 'Quiet button') { $b.add_MouseDown({ param($s, $e) $script:held[$s.Name] = [Diagnostics.Stopwatch]::StartNew(); [void]$script:did.Add("down $($s.Name)"); Save-State })
        $b.add_MouseUp({ param($s, $e) Note ("{0} held {1:0.0} s" -f $s.Name, $script:held[$s.Name].Elapsed.TotalSeconds) }) } }
$orders = Add-Control ListView 'Orders' 16 66 320 200; $orders.View = 'Details'; $orders.FullRowSelect = $true; $orders.HideSelection = $false
[void]$orders.Columns.Add('Name', 160); [void]$orders.Columns.Add('Total', 100)
foreach ($p in 'Ada', 'Bo', 'Cleo', 'Dan', 'Edda', 'Finn', 'Gus', 'Hana', 'Ivo', 'Jo', 'Kai', 'Lena', 'Moe', 'Nora', 'Otto') { [void]$orders.Items.Add([Windows.Forms.ListViewItem]::new([string[]]@($p, '10'))) }
$orders.add_DoubleClick({ Note "Opened $($orders.SelectedItems[0].Text)" }); $orders.add_SelectedIndexChanged({ Save-State })
$files = Add-Control ListBox 'Files' 360 66 200 200; $files.SelectionMode = 'MultiExtended'; $files.Items.AddRange(@('a.txt', 'b.txt', 'c.txt', 'd.txt', 'e.txt')); $files.add_SelectedIndexChanged({ Save-State }); $files.add_DoubleClick({ Note "Opened $($files.SelectedItem)" })
$pad = Add-Control Panel 'Pad' 16 290 320 160; $pad.BackColor = 'LightGray'; $pad.add_MouseClick({ param($s, $e) Note "Pad $($e.Button)" })
$copies = Add-Control NumericUpDown 'Copies' 360 290 120 24; $copies.Maximum = 500; $copies.add_ValueChanged({ Save-State })
$form.add_KeyDown({ param($s, $e) [void]$script:keys.Add("down $($e.KeyCode)"); if ($script:keys.Count -lt 3) { $status.Text = "$($e.KeyCode) down" }; Save-State }); $form.add_KeyUp({ param($s, $e) [void]$script:keys.Add("up $($e.KeyCode)"); $status.Text = "$($e.KeyCode) up"; Save-State })
function Save-State { if ($script:up) { [ordered]@{did = @($script:did); keys = @($script:keys); orders = @($orders.SelectedItems | ForEach-Object { $_.Text }); files = @($files.SelectedItems); copies = [int]$copies.Value
        down = [string][Windows.Forms.Control]::MouseButtons; mods = [string][Windows.Forms.Control]::ModifierKeys } | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $State -Encoding utf8 } }
$form.add_Shown({ $script:up = $true; Save-State })
[void]$form.ShowDialog()
