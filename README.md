# Paltro-SD01 Engineering & Git Operations Command Center

<div align="center">

[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-paltro--sd01.github.io-0A84FF?style=for-the-badge)](https://paltro-sd01.github.io)
[![Android App](https://img.shields.io/badge/Android%20App-app.html-30D158?style=for-the-badge)](https://paltro-sd01.github.io/app.html)
[![LabVIEW OTA](https://img.shields.io/badge/LabVIEW%20OTA-releases%2Fversion.json-64D2FF?style=for-the-badge)](https://paltro-sd01.github.io/releases/version.json)
[![Multi-PC Ecosystem](https://img.shields.io/badge/Team%20%26%20Depts-Release%20Matrix-BF5AF2?style=for-the-badge)](TEAM_ECOSYSTEM_AND_RELEASES.md)

**Interactive Engineering Command Center, Isolated Work-Order Release Suite, Multi-PC Team Hub, Android App & LabVIEW OTA Release Server for all 6 industrial rig repositories under [`github.com/Paltro-SD01`](https://github.com/Paltro-SD01).**

</div>

---

## 🔗 Quick Navigation & Core Endpoints

| Module | Link / Endpoint | Purpose |
| :--- | :--- | :--- |
| **🖥️ Web Dashboard** | [`https://paltro-sd01.github.io`](https://paltro-sd01.github.io) | Full Work Order Registry, Commit Stream, EXE Builder, Setup Guides & Automator |
| **📱 Android Phone App** | [`https://paltro-sd01.github.io/app.html`](https://paltro-sd01.github.io/app.html) | Mobile-native PWA & real-time telemetry viewer |
| **🌐 Team & Dept Releases** | [`TEAM_ECOSYSTEM_AND_RELEASES.md`](TEAM_ECOSYSTEM_AND_RELEASES.md) | 5–6 PC Engineer Roster & Software ↔ Firmware ↔ Hardware Linked Release Matrix |
| **🔐 Device Access Audit Log** | [`DEVICE_ACCESS_LOG.md`](DEVICE_ACCESS_LOG.md) | Automated device sync verification across workstations & mobile devices |
| **🔄 LabVIEW OTA Manifests** | [`releases/version.json`](releases/version.json) | Public HTTPS JSON manifests (`releases/<RIG>.json`) for LabVIEW Check+Updater |
| **🚨 7-Day Push Activity Monitor** | [`PUSH_ACTIVITY_MONITOR.md`](PUSH_ACTIVITY_MONITOR.md) | Daily inactivity alerts (`ntfy`: `paltro_sd01_push_alerts_84f29a1c` + GitHub Issue + desktop) |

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

## 💻 New Team PC Setup & Local Server

- **Onboard a new engineering PC (1 command in PowerShell):**
  ```powershell
  irm https://paltro-sd01.github.io/paltro_team_setup.txt | iex
  ```
  *(Automatically clones/syncs all 6 repos, configures path-independent changelog scripts, enables `.githooks` commit & binary guardrails, and registers NI `LVCompare` / `LVMerge` visual diff tools.)*
- **Enable 100% Cloud Auto-Rebuild on any teammate push (optional PAT secret setup):**
  ```powershell
  .\setup_cloud_pat.ps1
  ```
- **Audit LabVIEW Separate Compiled Code compliance across all `.lvproj` files:**
  ```powershell
  python "D:\Projects\paltro-sd01.github.io\audit_labview_projects.py"
  ```
- **Local testing server:**
  ```powershell
  python "D:\Projects\paltro-sd01.github.io\serve.py"
  ```
