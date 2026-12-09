# Paltro-SD01 Native Windows System Tray Monitor & Auto-Sync Controller
# Zero external dependencies - uses built-in .NET System.Windows.Forms.NotifyIcon

$DashDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$createdNew = $false
$mutex = New-Object System.Threading.Mutex($true, "Global\PaltroSD01TrayMonitor", [ref]$createdNew)
if (-not $createdNew) {
    exit 0
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

function Ensure-AutoSyncDaemon {
    $pidFile = Join-Path $DashDir ".daemon.pid"
    $running = $false
    if (Test-Path $pidFile) {
        $rawPid = (Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
        if ($rawPid -match '^\d+$') {
            $proc = Get-Process -Id ([int]$rawPid) -ErrorAction SilentlyContinue
            if ($proc -and $proc.ProcessName -match 'python') { $running = $true }
        }
    }
    if (-not $running) {
        $liveDaemon = Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'auto_sync_daemon\.py' } | Select-Object -First 1
        if ($liveDaemon) { $running = $true }
    }
    if (-not $running) {
        $daemonScript = Join-Path $DashDir "auto_sync_daemon.py"
        if (Test-Path $daemonScript) {
            Start-Process -FilePath "pythonw" -ArgumentList "`"$daemonScript`"" -WindowStyle Hidden -ErrorAction SilentlyContinue
        }
    }
}

$notify = New-Object System.Windows.Forms.NotifyIcon
$notify.Icon = [System.Drawing.SystemIcons]::Shield
$notify.Visible = $true
$notify.Text = "Paltro-SD01 Engineering Monitor"

$menu = New-Object System.Windows.Forms.ContextMenuStrip

$miDash = $menu.Items.Add("Open Live Dashboard (Web)")
$miDash.Add_Click({ Start-Process "https://paltro-sd01.github.io" })

$miLocalDash = $menu.Items.Add("Open Local Direct-Push Dashboard (127.0.0.1:8765)")
$miLocalDash.Add_Click({
    Ensure-AutoSyncDaemon
    Start-Sleep -Milliseconds 300
    Start-Process "http://127.0.0.1:8765/?view=desktop"
})

$miRefresh = $menu.Items.Add("Sync & Refresh Dashboard Now")
$miRefresh.Add_Click({
    $script = Join-Path $DashDir "refresh_data.py"
    Start-Process -FilePath "python" -ArgumentList "`"$script`"" -WorkingDirectory $DashDir
})

$miRestartBridge = $menu.Items.Add("Restart Auto-Sync & Direct Push Bridge")
$miRestartBridge.Add_Click({
    Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match 'auto_sync_daemon\.py' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Milliseconds 500
    Ensure-AutoSyncDaemon
})

$miPush = $menu.Items.Add("Check 7-Day Push & WIP Alerts")
$miPush.Add_Click({
    $script = Join-Path $DashDir "check_stale_repos.py"
    Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "python `"$script`"" -WorkingDirectory $DashDir
})

$miAudit = $menu.Items.Add("Run LabVIEW .lvproj Integrity Audit")
$miAudit.Add_Click({
    $script = Join-Path $DashDir "check_lvproj_integrity.py"
    Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "python `"$script`"" -WorkingDirectory $DashDir
})

$miBackup = $menu.Items.Add("Run Offline Git Bundle Backup")
$miBackup.Add_Click({
    $script = Join-Path $DashDir "backup_all_repos.py"
    Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "python `"$script`"" -WorkingDirectory $DashDir
})

$miFolder = $menu.Items.Add("Open Software Repo Folder")
$miFolder.Add_Click({
    $root = if ($env:PALTRO_REPO_ROOT -and (Test-Path $env:PALTRO_REPO_ROOT)) { $env:PALTRO_REPO_ROOT } else { Join-Path (Split-Path -Parent $DashDir) "Software Repo" }
    if (Test-Path $root) { Start-Process "explorer.exe" $root }
})

$menu.Items.Add("-") | Out-Null
$miExit = $menu.Items.Add("Exit Tray Monitor")
$miExit.Add_Click({
    $notify.Visible = $false
    $notify.Dispose()
    [System.Windows.Forms.Application]::Exit()
})

$notify.ContextMenuStrip = $menu
$notify.Add_DoubleClick({ Start-Process "https://paltro-sd01.github.io" })

function Update-TrayStatus {
    Ensure-AutoSyncDaemon
    $alertJson = Join-Path $DashDir "stale_repo_alerts.json"
    if (Test-Path $alertJson) {
        try {
            $data = Get-Content $alertJson -Raw -Encoding UTF8 | ConvertFrom-Json
            $stale = [int]$data.stale_count
            $wip = [int]$data.total_dirty_files
            $tip = "Paltro-SD01: $stale Stale | $wip WIP"
            if ($tip.Length -gt 63) { $tip = $tip.Substring(0, 63) }
            $notify.Text = $tip
            $notify.Icon = if ($stale -gt 0) { [System.Drawing.SystemIcons]::Warning } else { [System.Drawing.SystemIcons]::Information }
        } catch {}
    }
}

Update-TrayStatus
$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 60000
$timer.Add_Tick({ Update-TrayStatus })
$timer.Start()

try {
    [System.Windows.Forms.Application]::Run()
} finally {
    $timer.Stop()
    $notify.Visible = $false
    $notify.Dispose()
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
