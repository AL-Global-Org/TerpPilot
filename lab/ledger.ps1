# Practice window for work across windows: a native table that can be typed into. Writes its state to a JSON file after every change.
param([Parameter(Mandatory)][string]$State, [int]$X = 80, [int]$Y = 80, [switch]$Plant)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing, System.ComponentModel.Primitives, System.Windows.Forms.Primitives, System.Runtime, System.Drawing.Primitives -TypeDefinition @'
public class QuietForm : System.Windows.Forms.Form {
    protected override bool ShowWithoutActivation { get { return true; } }
}
'@
$form = [QuietForm]::new(); $form.Text = 'Budget 2026 - Ledger'; $form.StartPosition = 'Manual'
$form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(560, 420)
$grid = [Windows.Forms.DataGridView]::new(); $grid.Dock = 'Fill'; $grid.AccessibleName = 'Budget'; $form.Controls.Add($grid)
foreach ($c in 'Month', 'Amount', 'Note') { [void]$grid.Columns.Add($c, $c) }
foreach ($r in @(('January','$1,240.10',''), ('February','$980.55',''), ('March','$1,310.42','checked'), ('April','$1,077.89',''))) { [void]$grid.Rows.Add($r) }
function Save-State { $rows = @(foreach ($r in $grid.Rows) { if (!$r.IsNewRow) { ,@(foreach ($c in $r.Cells) { "$($c.Value)" }) } })
    [ordered]@{rows=$rows} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $State -Encoding utf8 }
$grid.add_CellValueChanged({ Save-State }); $form.add_Shown({ Save-State })
[void]$form.ShowDialog()
