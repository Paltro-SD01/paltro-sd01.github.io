# Paltro-SD01 Engineering & Git Operations Command Center

<div align="center">

[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-paltro--sd01.github.io-0A84FF?style=flat-square)](https://paltro-sd01.github.io)
[![Android App](https://img.shields.io/badge/Android%20App-app.html-2EA043?style=flat-square)](https://paltro-sd01.github.io/app.html)
[![LabVIEW OTA](https://img.shields.io/badge/LabVIEW%20OTA-releases%2Fversion.json-0EA5E9?style=flat-square)](https://paltro-sd01.github.io/releases/version.json)
[![Multi-PC Ecosystem](https://img.shields.io/badge/Team%20%26%20Depts-Release%20Matrix-8B5CF6?style=flat-square)](TEAM_ECOSYSTEM_AND_RELEASES.md)
[![Weekly Digest](https://img.shields.io/badge/Weekly%20Digest-Monday%2009%3A00%20IST-F59E0B?style=flat-square)](WEEKLY_ENGINEERING_REPORT.md)
[![LV Integrity](https://img.shields.io/badge/LV%20Source--Only-100%25%20Verified-2EA043?style=flat-square)](LVPROJ_INTEGRITY_REPORT.md)
[![Lifecycle Audit](https://img.shields.io/badge/Lifecycle%20Audit-Reopen%20Tracker-F59E0B?style=flat-square)](LIFECYCLE_AUDIT_LOG.md)

**Interactive Engineering Command Center, Isolated Work-Order Release Suite, Multi-PC Team Hub, Android App, Push/WIP Radar & LabVIEW OTA Release Server for all 6 industrial rig repositories under [`github.com/Paltro-SD01`](https://github.com/Paltro-SD01).**

</div>

---

## 🔗 Quick Navigation & Core Endpoints

| Module | Link / Endpoint | Purpose |
| :--- | :--- | :--- |
| **🖥️ Web Dashboard** | [`https://paltro-sd01.github.io`](https://paltro-sd01.github.io) | Full Work Order Registry, **1-Click Direct Push (`127.0.0.1:8765`)**, `🔍 VI / SubVI Finder` (`vi_catalog.json`), Auto `📖 Docs` Links, 5-Sheet Excel & PDF Export & WIP Radar |
| **📱 Android Phone App** | [`https://paltro-sd01.github.io/app.html`](https://paltro-sd01.github.io/app.html) | Mobile-native PWA (`sw.js v10` offline cache) with Direct Push Bridge support, Lifecycle Audit, Docs links, VI Finder & [Direct APK](https://github.com/Paltro-SD01/paltro-sd01.github.io/releases/download/android-app-latest/Paltro-SD01-Android-App.apk) |
| **🔄 Closure & Reopen Audit** | [`LIFECYCLE_AUDIT_LOG.md`](LIFECYCLE_AUDIT_LOG.md) | Automated `CLOSED -> REOPENED (Root Cause) -> RE-CLOSED` lifecycle audit log across all 6 rigs & per-WO changelogs |
| **🌐 Team & Dept Releases** | [`TEAM_ECOSYSTEM_AND_RELEASES.md`](TEAM_ECOSYSTEM_AND_RELEASES.md) | 5–6 PC Engineer Roster & Software ↔ Firmware ↔ OTA Alignment Bridge (`6/6 In Sync`) |
| **📊 Weekly Executive Digest** | [`WEEKLY_ENGINEERING_REPORT.md`](WEEKLY_ENGINEERING_REPORT.md) | Automated Monday 09:00 IST commit velocity, WIP & alignment summary |
| **🔬 LabVIEW Integrity Audit** | [`LVPROJ_INTEGRITY_REPORT.md`](LVPROJ_INTEGRITY_REPORT.md) | NI-accurate `.lvproj` scanner with Active-WO filter (`0` missing/escaping in Active WOs) |
| **🛠️ Active-WO Triage Guide** | [`LABVIEW_ACTIVE_WO_FIX_GUIDE.md`](LABVIEW_ACTIVE_WO_FIX_GUIDE.md) | Step-by-step non-destructive checklist for active duplicate VIs & references |
| **🚨 Push & Local WIP Monitor** | [`PUSH_ACTIVITY_MONITOR.md`](PUSH_ACTIVITY_MONITOR.md) | Daily 7-day inactivity & local WIP alerts (`ntfy` + GitHub Issue + Tray) |
| **🔐 Device Access Audit Log** | [`DEVICE_ACCESS_LOG.md`](DEVICE_ACCESS_LOG.md) | Automated device sync verification across workstations & mobile devices |
| **🔄 LabVIEW OTA Manifests** | [`releases/version.json`](releases/version.json) | Public HTTPS JSON manifests (`releases/<RIG>.json`) for LabVIEW Check+Updater |

### Managed Software Department Repositories
- [`BOCLE`](https://github.com/Paltro-SD01/BOCLE) — Ball-on-Cylinder Lubricity Evaluator (ASTM D5001)
- [`HFRR-ADV`](https://github.com/Paltro-SD01/HFRR-ADV) — High Frequency Reciprocating Rig Advanced (ASTM D6079 / ISO 12156-1)
- [`LAB-IQ-150`](https://github.com/Paltro-SD01/LAB-IQ-150) — UniTest 150 Multi-Axis Tribology Rig
- [`LAB-IQ-350`](https://github.com/Paltro-SD01/LAB-IQ-350) — UniTest 350 Rotating Bending Fatigue Tester
- [`B2V2`](https://github.com/Paltro-SD01/B2V2) — Multi-Axis Motion & Pressure Control Suite
- [`AIRJET`](https://github.com/Paltro-SD01/AIRJET) — Solid Particle Air-Jet Erosion Tester (ASTM G76)

---

## 🛠️ Workstation Usage & Syncing New Commits

Whenever you push new code or close work orders in your LabVIEW rigs, update and republish the dashboard:

```powershell
# 1. Navigate to the dashboard repository
Set-Location "D:\Projects\paltro-sd01.github.io"

# 2. Rescan all 6 local rig repos and regenerate data.js
python refresh_data.py

# 3. Commit and push the updated telemetry to GitHub Pages
git add -- data.js team_ecosystem.json TEAM_ECOSYSTEM_AND_RELEASES.md device_access_log.json DEVICE_ACCESS_LOG.md releases/
git commit -m "chore: sync latest repo commits and work orders [skip ci]"
git push origin main
git push origin main:gh-pages --force
```

Your live dashboard at `https://paltro-sd01.github.io` updates automatically within 30 seconds.

---

- **1-Click Direct Push from HTML UI (`http://127.0.0.1:8765`):**
  The Web Dashboard Automator & Tray Monitor auto-host [`local_git_bridge.py`](local_git_bridge.py) inside [`auto_sync_daemon.py`](auto_sync_daemon.py) so you can commit only the selected Work Order, rebuild changelogs, tag `[CLOSED]` releases, push directly to GitHub, and refresh telemetry in 1 click without copying PowerShell commands.

## 💻 New Team PC Setup & Local Server

- **Onboard a new engineering PC (1 command in PowerShell):**
  ```powershell
  irm https://paltro-sd01.github.io/paltro_team_setup.txt | iex
  ```
  *(Automatically clones/syncs all 6 repos, configures path-independent changelog scripts, enables `.githooks` commit, binary, test-data bloat (`>10` files under `Data/*` / `*.bst`) & `pre-push` branch-protection guardrails, and registers NI `LVCompare` / `LVMerge` visual diff tools.)*
- **Enable 100% Cloud Auto-Rebuild on any teammate push (optional PAT secret setup):**
  ```powershell
  .\setup_cloud_pat.ps1
  ```
- **Audit LabVIEW Separate Compiled Code & `.lvproj` reference integrity:**
  ```powershell
  python "D:\Projects\paltro-sd01.github.io\check_lvproj_integrity.py"
  ```
- **Sync Cross-Department Firmware ↔ OTA Alignment Bridge:**
  ```powershell
  python "D:\Projects\paltro-sd01.github.io\sync_firmware_bridge.py"
  ```
- **Install Windows Startup Auto-Sync & System Tray Monitor (non-destructive, zero UAC):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File "D:\Projects\paltro-sd01.github.io\install_autostart.ps1" -LaunchNow
  ```
- **Create verified offline `git bundle` disaster-recovery backups of all 7 repositories:**
  ```powershell
  python "D:\Projects\paltro-sd01.github.io\backup_all_repos.py"
  ```
- **Schedule automatic weekly Sunday 22:00 offline backups (Windows Task Scheduler):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File "D:\Projects\paltro-sd01.github.io\install_weekly_backup.ps1"
  ```
- **Publish a validated LabVIEW `.exe` OTA release (real SHA-256 + GitHub Release + Firmware check):**
  ```powershell
  python "D:\Projects\paltro-sd01.github.io\publish_labview_release.py" --rig HFRR-ADV --wo "WO 2472" --version "44.0.0" --tag "v44" --fw "FW-v3.2.0" --exe "D:\Paltro\HFRR-ADV.exe"
  ```
- **Scaffold a new Firmware Department Git repository (or preview/provision all 6 `FW-*` repos):**
  ```powershell
  python "D:\Projects\paltro-sd01.github.io\init_firmware_repo.py" --rig HFRR-ADV --mcu STM32F4 --init-git
  python "D:\Projects\paltro-sd01.github.io\bootstrap_firmware_fleet.py" --dry-run
  ```
- **Local testing server:**
  ```powershell
  python "D:\Projects\paltro-sd01.github.io\serve.py"
  ```
