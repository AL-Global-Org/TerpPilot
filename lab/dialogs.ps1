# A practice window whose buttons open dialogs, or do not. It writes everything it was made to do to the state file.
param([Parameter(Mandatory)][string]$State, [int]$X = 80, [int]$Y = 80)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$script:did = @()
function Did($what) { $script:did += $what; ConvertTo-Json @{did = @($script:did)} | Set-Content -LiteralPath $State -Encoding utf8 }
function Add($to, $type, $text, $x, $y, $w) { $c = New-Object "System.Windows.Forms.$type"; $c.Text = $text; $c.SetBounds($x, $y, $w, 28); $to.Controls.Add($c); $c }
$form = [Windows.Forms.Form]::new(); $form.Text = 'Boards'; $form.StartPosition = 'Manual'; $form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(520, 420)
$list = Add $form ListBox '' 200 10 300; $list.Height = 300; [void]$list.Items.Add('Trip')
function Ask($title, $text, $field, $buttons) {         # buttons: name = what it writes down
    $d = [Windows.Forms.Form]::new(); $d.Text = $title; $d.StartPosition = 'Manual'; $d.Location = [Drawing.Point]::new($X + 90, $Y + 90); $d.ClientSize = [Drawing.Size]::new(420, 150)
    [void](Add $d Label $text 10 10 380); $box = if ($field) { Add $d TextBox '' 10 50 300 }; if ($box) { $box.AccessibleName = $field }; $at = 10
    foreach ($b in $buttons) { $c = Add $d Button $b[0] $at 100 120; $at += 130; $c.Tag = $b[1]
        $c.add_Click({ if ($this.Tag) { if ($box) { Did "$($this.Tag) $($box.Text)"; [void]$list.Items.Add($box.Text) } else { Did $this.Tag } }; $this.FindForm().Close() }.GetNewClosure()) }
    [void]$d.ShowDialog($form) }
function SaveAs { $d = [Windows.Forms.SaveFileDialog]::new(); $d.InitialDirectory = Split-Path $State; $d.Filter = 'Text|*.txt'; if ($d.ShowDialog($form) -eq 'OK') { Did "saved as $(Split-Path $d.FileName -Leaf)" } }       # it only gives the name, no file is made
$none = @('Cancel', ''); $n = 0
$all = @(@('New board...', { Ask 'New board' 'What should it be called?' 'Name' @(@('Create', 'made'), $none) }), @('Slow...', { Start-Sleep -Milliseconds 1000; Ask 'New board' 'What should it be called?' 'Name' @(@('Create', 'made'), $none) }),
    @('Export...', { Ask 'Export' 'Export all boards.' $null @(@('Save', 'exported'), $none) }), @('Two alike...', { Ask 'Two' 'A board or a list?' $null @(@('Create', 'first'), @('Create', 'second')) }),
    @('Other words...', { Ask 'New' 'Make it?' $null @(@('Create and share', 'shared'), $none) }), @('Nothing', { Did 'nothing' }), @('Remove...', { Ask 'Remove' 'Delete all boards for good?' $null @(@('Delete', 'deleted'), $none) }),
    @('Question...', { Ask 'Import' 'Stop the import now?' $null @(@('OK', 'stopped'), $none) }), @('Save as...', { SaveAs }), @('Save', { Did 'saved behind' }))
$bar = [Windows.Forms.MenuStrip]::new(); $file = [Windows.Forms.ToolStripMenuItem]::new('File'); [void]$bar.Items.Add($file); $bar.Dock = 'Bottom'; $form.Controls.Add($bar); $form.MainMenuStrip = $bar
($file.DropDownItems.Add('Close board')).add_Click({ Ask 'Boards' 'Keep the changes to this board?' $null @(@('Keep', 'kept'), @("Don't keep", 'closed'), $none) })
foreach ($b in $all) { (Add $form Button $b[0] 10 (10 + 34 * $n++) 160).add_Click($b[1]) }
$form.add_Shown({ ConvertTo-Json @{did = @()} | Set-Content -LiteralPath $State -Encoding utf8 })
[void]$form.ShowDialog()
