# A practice window with a plain box, a rich box and a one-line box, for the dictation tests. Writes what is in them to a file after every change.
param([Parameter(Mandatory)][string]$State, [int]$X = 80, [int]$Y = 80)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$form = [Windows.Forms.Form]::new(); $form.Text = 'Practice pad'; $form.StartPosition = 'Manual'; $form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(560, 420)
$plain = [Windows.Forms.TextBox]::new(); $plain.Multiline = $true; $plain.AccessibleName = 'Plain'; $plain.SetBounds(10, 10, 540, 160)
$rich = [Windows.Forms.RichTextBox]::new(); $rich.AccessibleName = 'Rich'; $rich.SetBounds(10, 180, 540, 160)
$one = [Windows.Forms.TextBox]::new(); $one.AccessibleName = 'One line'; $one.SetBounds(10, 350, 540, 24)
$secret = [Windows.Forms.TextBox]::new(); $secret.AccessibleName = 'Password'; $secret.UseSystemPasswordChar = $true; $secret.SetBounds(10, 384, 540, 24)
$form.Controls.AddRange(@($plain, $rich, $one, $secret))
function Save { [ordered]@{plain = $plain.Text; rich = $rich.Text; one = $one.Text; secret = $secret.Text; handles = @([long]$plain.Handle, [long]$rich.Handle, [long]$one.Handle, [long]$secret.Handle) } | ConvertTo-Json | Set-Content -LiteralPath $State -Encoding utf8 }
foreach ($b in $plain, $rich, $one, $secret) { $b.add_TextChanged({ Save }) }
# which box has the cursor is chosen by the test: it writes a name into a second file
$t = [Windows.Forms.Timer]::new(); $t.Interval = 50; $t.add_Tick({ $f = "$State.go"; if (Test-Path $f) { $n = (Get-Content $f -Raw).Trim(); Remove-Item $f; @{plain = $plain; rich = $rich; one = $one; secret = $secret}[$n].Focus() } }); $t.Start()
$form.add_Shown({ $form.Activate(); $plain.Focus(); Save }); [Windows.Forms.Application]::Run($form)
