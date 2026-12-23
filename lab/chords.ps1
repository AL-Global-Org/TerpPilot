# A practice window made with Windows Forms or WPF, for the shortcut tests. Writes what it was told to do and what is in its box to a file after every change.
param([Parameter(Mandatory)][string]$State, [string]$Kind = $env:CHORDS_KIND, [int]$X = 60, [int]$Y = 60)
$did = [Collections.ArrayList]::new()
if ($Kind -eq 'wpf') {
    Add-Type -AssemblyName PresentationFramework
    $form = [Windows.Markup.XamlReader]::Parse('<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" Title="Practice wpf" Width="500" Height="300"><DockPanel><Menu DockPanel.Dock="Top"><MenuItem Header="_File"><MenuItem Command="ApplicationCommands.Save"/></MenuItem></Menu><TextBox AcceptsReturn="True" AutomationProperties.Name="Text">hello</TextBox></DockPanel></Window>')
    $box = $form.Content.Children[1]
    function Save { [ordered]@{ text = $box.Text; marked = $box.SelectionLength; did = @($did) } | ConvertTo-Json | Set-Content -LiteralPath $State -Encoding utf8 }
    foreach ($pair in @(([Windows.Input.ApplicationCommands]::Save), 'Save'), @(([Windows.Input.ApplicationCommands]::Open), 'Open')) { $b = [Windows.Input.CommandBinding]::new($pair[0]); $what = $pair[1]; $b.add_Executed({ [void]$did.Add($what); Save }.GetNewClosure()); [void]$form.CommandBindings.Add($b) }
    $box.add_SelectionChanged({ Save }); $box.add_TextChanged({ Save }); $form.add_Loaded({ [void]$box.Focus(); Save }); [void]$form.ShowDialog(); exit
}
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$form = [Windows.Forms.Form]::new(); $form.Text = 'Practice forms'; $form.StartPosition = 'Manual'; $form.Location = [Drawing.Point]::new($X, $Y); $form.ClientSize = [Drawing.Size]::new(500, 260); $form.KeyPreview = $true
$menu = [Windows.Forms.MenuStrip]::new(); $file = [Windows.Forms.ToolStripMenuItem]::new('&File')
foreach ($e in @('&Save', 'Control,S', 'Save'), @('New &folder', 'Control,Shift,N', 'New folder')) { $i = [Windows.Forms.ToolStripMenuItem]::new($e[0]); $i.ShortcutKeys = $e[1]; $what = $e[2]; $i.add_Click({ [void]$did.Add($what); Save }.GetNewClosure()); [void]$file.DropDownItems.Add($i) }
[void]$menu.Items.Add($file); $form.MainMenuStrip = $menu
$box = [Windows.Forms.RichTextBox]::new(); $box.AccessibleName = 'Text'; $box.SetBounds(10, 40, 480, 200); $box.Text = 'hello'; $form.Controls.AddRange(@($box, $menu))
function global:Save { [ordered]@{ text = $box.Text; marked = $box.SelectionLength; did = @($did) } | ConvertTo-Json | Set-Content -LiteralPath $State -Encoding utf8 }
$form.add_KeyDown({ if ($_.Control -and $_.KeyCode -eq 'G') { [void]$did.Add('Go to'); Save } }); $box.add_TextChanged({ Save }); $box.add_SelectionChanged({ Save })
$form.add_Shown({ $form.Activate(); [void]$box.Focus(); Save }); [Windows.Forms.Application]::Run($form)
