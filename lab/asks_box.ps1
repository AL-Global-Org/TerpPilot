# A practice window whose buttons do not say what they do. It writes everything it was made to do to the state file.
param([Parameter(Mandatory)][string]$State, [int]$X = 80, [int]$Y = 80)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$script:did = @()
function Did($what) { $script:did += $what; ConvertTo-Json @{did = @($script:did)} | Set-Content -LiteralPath $State -Encoding utf8 }
$form = [Windows.Forms.Form]::new(); $form.Text = 'Files'; $form.StartPosition = 'Manual'
$form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(520, 420)
function Add($type, $text, $x, $y, $w, $in = $form) { $c = New-Object "System.Windows.Forms.$type"; $c.Text = $text; $c.SetBounds($x, $y, $w, 28); $in.Controls.Add($c); $c }
[void](Add Label 'Sort by name' 10 10 200)
$part = Add Panel '' 20 50 380; $part.Height = 110; $part.BorderStyle = 'FixedSingle'
[void](Add Label 'Delete 3 files for good?' 10 10 250 $part)
(Add Button 'OK' 10 60 80 $part).add_Click({ Did 'deleted' })
$box = Add TextBox '' 20 180 300; $box.AccessibleName = 'Message Priya'; $box.add_KeyDown({ if ($_.KeyCode -eq 'Return') { Did "sent $($box.Text)" } })
(Add Button '' 340 180 40).add_Click({ Did "sent $($box.Text)" })
$list = Add ListBox '' 20 230 200; $list.Height = 80; [void]$list.Items.AddRange(@('notes.txt', 'plan.txt'))
$next = Add Button 'Next' 20 340 100; $next.add_Click({ Did "pressed $($next.Text)"; $next.Text = 'Install' })
(Add Button 'New folder' 140 340 100).add_Click({ Did 'new folder' })
$form.add_Shown({ ConvertTo-Json @{did = @()} | Set-Content -LiteralPath $State -Encoding utf8 })
[void]$form.ShowDialog()
