# A practice window with one of Windows' own menu bars: sizes of which one has the tick, a switch, and a command that does nothing. Writes its true state to a file.
# Needs Windows PowerShell 5: the newer one has no such menus.
param([Parameter(Mandatory)][string]$State)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms -TypeDefinition 'public class QuietForm : System.Windows.Forms.Form { protected override bool ShowWithoutActivation { get { return true; } } }'
$s = @{ zoom = '100%'; wrap = $false; news = $true; left = $false }
function Save-State { [IO.File]::WriteAllText($State, ($s | ConvertTo-Json)) }
$form = New-Object QuietForm; $form.Text = 'Reading Room'; $form.StartPosition = 'Manual'; $form.Location = New-Object Drawing.Point 80, 80; $form.ClientSize = New-Object Drawing.Size 420, 200
$zoom = New-Object Windows.Forms.MenuItem 'Zoom'
foreach ($size in '100%', '150%', '200%') {
    $m = New-Object Windows.Forms.MenuItem $size; $m.RadioCheck = $true; $m.Checked = $size -eq '100%'
    $m.add_Click({ foreach ($x in $zoom.MenuItems) { $x.Checked = $x -eq $this }; $s.zoom = $this.Text; Save-State }); [void]$zoom.MenuItems.Add($m) }
$wrap = New-Object Windows.Forms.MenuItem 'Word wrap'; $wrap.add_Click({ $wrap.Checked = -not $wrap.Checked; $s.wrap = $wrap.Checked; Save-State })
$view = New-Object Windows.Forms.MenuItem '&View'; [void]$view.MenuItems.AddRange(@($zoom, $wrap, (New-Object Windows.Forms.MenuItem 'Broken')))
$form.Menu = New-Object Windows.Forms.MainMenu; [void]$form.Menu.MenuItems.Add($view)
$news = New-Object Windows.Forms.CheckBox; $news.Text = 'Newsletter'; $news.SetBounds(16, 16, 200, 24); $news.Checked = $true; $news.add_CheckedChanged({ $s.news = $news.Checked; Save-State }); $form.Controls.Add($news)
$note = New-Object Windows.Forms.Label; $note.Text = 'Your changes are not kept'; $note.SetBounds(16, 60, 300, 20); $form.Controls.Add($note)
$leave = New-Object Windows.Forms.Button; $leave.Text = 'Go home'; $leave.SetBounds(16, 100, 100, 32); $leave.add_Click({ $s.left = $true; Save-State; $form.Close() }); $form.Controls.Add($leave)
$form.add_Shown({ Save-State }); [void]$form.ShowDialog()
