# Non-destructive Windows Startup Auto-Start Installer for Paltro-SD01 Monitor
# Adds a Windows Startup shortcut (zero UAC required, no existing shortcuts modified/deleted).
param(
    [switch]$LaunchNow
)

$DashDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VbsPath = Join-Path $DashDir "Launch-Tray-Monitor.vbs"
$StartupDir = [Environment]::GetFolderPath("Startup")
$ShortcutPath = Join-Path $StartupDir "Paltro-SD01-Monitor.lnk"

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "$env:WINDIR\System32\wscript.exe"
$Shortcut.Arguments = "`"$VbsPath`""
$Shortcut.WorkingDirectory = $DashDir
$Shortcut.Description = "Paltro-SD01 Engineering Auto-Sync & Tray Monitor"
$Shortcut.IconLocation = "$env:WINDIR\System32\SHELL32.dll,44"
$Shortcut.Save()

Write-Host "[Auto-Start Installed] Created Windows Startup shortcut:" -ForegroundColor Green
Write-Host "  $ShortcutPath -> wscript.exe `"$VbsPath`"" -ForegroundColor Cyan

if ($LaunchNow) {
    Start-Process -FilePath "wscript.exe" -ArgumentList "`"$VbsPath`"" -WorkingDirectory $DashDir
    Write-Host "[Launched] Tray Monitor + Auto-Sync Daemon started in background." -ForegroundColor Green
}
