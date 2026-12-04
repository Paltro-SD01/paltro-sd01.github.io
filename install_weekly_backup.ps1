# Non-destructive Weekly Scheduled Offline Git Bundle Backup Installer
# Registers a user-level Windows Scheduled Task running every Sunday at 22:00 IST.
# Never modifies or deletes any repository or previous backup snapshot folder.
param(
    [switch]$RunNow,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$TaskName = "Paltro-SD01-Weekly-Git-Backup"
$DashDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackupScript = Join-Path $DashDir "backup_all_repos.py"

if (-not (Test-Path $BackupScript)) {
    throw "Missing backup script at: $BackupScript"
}

if ($Uninstall) {
    $existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "[Weekly Backup] Scheduled task '$TaskName' unregistered (all backup snapshots preserved on disk)." -ForegroundColor Yellow
    } else {
        Write-Host "[Weekly Backup] Task '$TaskName' is not currently registered." -ForegroundColor Gray
    }
    exit 0
}

$PythonExe = $null
foreach ($cmdName in @("pythonw.exe", "python.exe", "python")) {
    $found = Get-Command $cmdName -ErrorAction SilentlyContinue
    if ($found) {
        $PythonExe = $found.Source
        break
    }
}
if (-not $PythonExe) {
    throw "Python executable not found on PATH."
}

$Action = New-ScheduledTaskAction -Execute $PythonExe -Argument "`"$BackupScript`"" -WorkingDirectory $DashDir
$Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At "22:00"
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Weekly verified offline git bundle backup of all 7 Paltro-SD01 repositories (D:\Projects\Paltro-Git-Backups)" -Force | Out-Null

Write-Host "[Weekly Backup Installed] Scheduled Task: $TaskName" -ForegroundColor Green
Write-Host "  Schedule : Every Sunday at 22:00 (StartWhenAvailable enabled)" -ForegroundColor Cyan
Write-Host "  Command  : `"$PythonExe`" `"$BackupScript`"" -ForegroundColor Cyan
Write-Host "  Output   : $(Split-Path -Parent $DashDir)\Paltro-Git-Backups\<timestamp>\" -ForegroundColor Cyan

if ($RunNow) {
    Start-ScheduledTask -TaskName $TaskName
    Write-Host "[Triggered] Running immediate verified backup snapshot..." -ForegroundColor Green
}
