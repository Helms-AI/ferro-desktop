# Disposable, non-activating UI Automation fixture for the Windows CI desktop.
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
[System.Windows.Automation.AutomationProperties]::SetName($viewer, 'Records viewport')
[System.Windows.Controls.StackPanel]$stack = [System.Windows.Controls.StackPanel]::new()
foreach ($label in @('First record','Last record')) {
    [System.Windows.Controls.Button]$button = [System.Windows.Controls.Button]::new()
    $button.Content = $label
    $button.Height = 48
    $button.Add_Click({ $window.Title = 'Unexpected click' })
    if ($label -eq 'Last record') {
        $button.Margin = [System.Windows.Thickness]::new(0,1800,0,0)
    }
    [void]$stack.Children.Add($button)
}
$viewer.Content = $stack
$window.Content = $viewer
$viewer.Add_ScrollChanged({
    if ($viewer.ScrollableHeight -gt 0 -and $viewer.VerticalOffset -ge $viewer.ScrollableHeight - 1) {
        $window.Title = 'Ferro viewport bottom'
    } elseif ($viewer.VerticalOffset -le 1) {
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
})
[void]$window.ShowDialog()
