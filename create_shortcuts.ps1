# Cria atalhos na Área de Trabalho para abrir o Blue Media Down SEM terminal.
# Execute:  powershell -ExecutionPolicy Bypass -File .\create_shortcuts.ps1

$ErrorActionPreference = "Stop"

$base = Split-Path -Parent $MyInvocation.MyCommand.Path
$venv = Join-Path $base ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $venv)) { $venv = "pythonw.exe" }
$app = Join-Path $base "bluemedia.py"
$icon = Join-Path $base "assets\icon.ico"
$desktop = [Environment]::GetFolderPath("Desktop")
$ws = New-Object -ComObject WScript.Shell

function New-Shortcut($name, $arguments) {
    $lnk = Join-Path $desktop $name
    $s = $ws.CreateShortcut($lnk)
    $s.TargetPath = $venv
    $s.Arguments = "`"$app`" $arguments"
    $s.WorkingDirectory = $base
    $s.IconLocation = $icon
    $s.WindowStyle = 1
    $s.Save()
}

New-Shortcut "Blue Media Down.lnk" ""
New-Shortcut "Blue Media Down (Bandeja).lnk" "--tray"

Write-Host "Atalhos criados na Area de Trabalho."
