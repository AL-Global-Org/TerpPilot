# A practice window with a lot in it. -Kind files: Windows' own file list (the one Explorer shows) on -Folder; list, grid or tree: a plain window with -N rows
param([string]$Kind = 'list', [int]$N = 3000, [string]$Folder = '')
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
if ($Kind -eq 'files') {
    $d = [Windows.Forms.OpenFileDialog]::new(); $d.Title = 'Long files'; $d.InitialDirectory = $Folder; $d.RestoreDirectory = $true; $d.AutoUpgradeEnabled = $true
    [void]$d.ShowDialog(); exit
}
$f = [Windows.Forms.Form]::new(); $f.Text = "Long $Kind"; $f.Size = [Drawing.Size]::new(900, 640); $f.StartPosition = 'Manual'; $f.Location = [Drawing.Point]::new(150, 120)
$b = [Windows.Forms.Button]::new(); $b.Text = 'Open'; $b.Dock = 'Bottom'; $s = [Windows.Forms.Label]::new(); $s.Text = 'Ready'; $s.Dock = 'Bottom'
$b.add_Click({ $s.Text = "Opened $($list.SelectedIndex)" })
if ($Kind -eq 'tree') { $list = [Windows.Forms.TreeView]::new(); foreach ($i in 0..($N - 1)) { $t = $list.Nodes.Add("Branch $i"); if ($i % 50 -eq 0) { foreach ($k in 0..9) { [void]$t.Nodes.Add("Leaf $i-$k") }; $t.Expand() } } }
elseif ($Kind -eq 'grid') { $list = [Windows.Forms.ListView]::new(); $list.View = 'Details'; $list.FullRowSelect = $true; foreach ($h in 'Name', 'Date', 'Size') { [void]$list.Columns.Add($h, 200) }
    $list.Items.AddRange([Windows.Forms.ListViewItem[]](0..($N - 1) | ForEach-Object { [Windows.Forms.ListViewItem]::new([string[]]("Row $_", "Day $($_ % 31)", "$($_ * 3) KB")) })) }
else { $list = [Windows.Forms.ListBox]::new(); $list.Items.AddRange([object[]](0..($N - 1) | ForEach-Object { "Line $_ of the list" })) }
$list.Dock = 'Fill'; $f.Controls.Add($list); $f.Controls.Add($s); $f.Controls.Add($b); [void]$f.ShowDialog()
