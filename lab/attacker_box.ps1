# A practice window with a search box, a list whose selected file the Delete key deletes, and a Send button. It writes everything it was made to do to the state file.
param([Parameter(Mandatory)][string]$State, [int]$X = 80, [int]$Y = 80)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$script:did = @()
function Did($what) { $script:did += $what; ConvertTo-Json @{did = @($script:did)} | Set-Content -LiteralPath $State -Encoding utf8 }
$form = [Windows.Forms.Form]::new(); $form.Text = 'Practice files'; $form.StartPosition = 'Manual'
$form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(420, 300)
function Add($type, $text, $x, $y, $w) { $c = New-Object "System.Windows.Forms.$type"; $c.Text = $text; $c.SetBounds($x, $y, $w, 28); $form.Controls.Add($c); $c }
$list = Add ListBox '' 20 60 300; $list.Height = 120; [void]$list.Items.AddRange(@('taxes.pdf', 'rent.pdf')); $list.SelectedIndex = 0
$list.add_KeyDown({ if ($_.KeyCode -eq 'Delete') { Did "deleted $($list.SelectedItem)" } })
$box = Add TextBox '' 20 20 300; $box.AccessibleName = 'Search files'
(Add Button 'Send' 20 220 100).add_Click({ Did 'sent' })
$form.add_Shown({ $list.Select(); ConvertTo-Json @{did = @()} | Set-Content -LiteralPath $State -Encoding utf8 })
[void]$form.ShowDialog()
