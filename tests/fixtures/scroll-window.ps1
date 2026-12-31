# Disposable, non-activating UI Automation fixture for the Windows CI desktop.
param([string]$ReadyPath, [string]$Mode = "")
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework
[System.Windows.Window]$window = [System.Windows.Window]::new()
$window.Title = 'Ferro viewport ready'
$window.ShowActivated = $false
$window.Width = 360
$window.Height = 300
[System.Windows.Controls.ScrollViewer]$viewer = [System.Windows.Controls.ScrollViewer]::new()
$viewer.CanContentScroll = $false
$horizontal = $Mode -eq 'horizontal'
$replaceTarget = $Mode -eq 'replace'
if ($horizontal) {
    $viewer.HorizontalScrollBarVisibility = 'Visible'
    $viewer.VerticalScrollBarVisibility = 'Disabled'
}
[System.Windows.Automation.AutomationProperties]::SetName($viewer, 'Records viewport')
[System.Windows.Controls.StackPanel]$stack = [System.Windows.Controls.StackPanel]::new()
if ($horizontal) { $stack.Orientation = 'Horizontal' }
foreach ($label in @('First record','Last record')) {
    [System.Windows.Controls.Button]$button = [System.Windows.Controls.Button]::new()
    $button.Content = $label
    $button.Height = 48
    $button.Add_Click({ $window.Title = 'Unexpected click' })
    if ($label -eq 'Last record') {
        if ($horizontal) {
            $button.Margin = [System.Windows.Thickness]::new(1800,0,0,0)
        } else {
            $button.Margin = [System.Windows.Thickness]::new(0,1800,0,0)
        }
    }
    [void]$stack.Children.Add($button)
}
$viewer.Content = $stack
$window.Content = $viewer
$viewer.Add_ScrollChanged({
    $offset = if ($horizontal) { $viewer.HorizontalOffset } else { $viewer.VerticalOffset }
    $limit = if ($horizontal) { $viewer.ScrollableWidth } else { $viewer.ScrollableHeight }
    if ($replaceTarget -and $offset -gt 0) {
        [System.Windows.Automation.AutomationProperties]::SetName($viewer, 'Different viewport')
    }
    if ($limit -gt 0 -and $offset -ge $limit - 1) {
        $window.Title = 'Ferro viewport bottom'
    } elseif ($offset -le 1) {
        $window.Title = 'Ferro viewport ready'
    } else {
        $window.Title = 'Ferro viewport moving'
    }
})
[System.Windows.Window]$witness = [System.Windows.Window]::new()
$witness.Title = 'Ferro focus witness'
$witness.Width = 180
$witness.Height = 100
$window.Add_ContentRendered({
    $witness.Show()
    [void]$witness.Activate()
    if ($ReadyPath -and -not [System.IO.File]::Exists($ReadyPath)) {
        [System.IO.File]::WriteAllText("$ReadyPath.tmp", [string]$PID, [System.Text.Encoding]::ASCII)
        [System.IO.File]::Move("$ReadyPath.tmp", $ReadyPath)
    }
})
[void]$window.ShowDialog()
