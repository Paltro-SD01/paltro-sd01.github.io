<div align="center">

# 🔬 LabVIEW `.lvproj` Integrity & Cross-Link Audit Report

[![Projects](https://img.shields.io/badge/All%20Projects-50-0A84FF?style=flat-square)](#) [![Active Projects](https://img.shields.io/badge/Active%20WOs-11-06B6D4?style=flat-square)](#) [![SourceOnly](https://img.shields.io/badge/Source--Only-100.0%25-2EA043?style=flat-square)](#) [![Missing](https://img.shields.io/badge/Active%20Missing%20Refs-1-F59E0B?style=flat-square)](#) [![DupVIs](https://img.shields.io/badge/Active%20Dup%20VIs-7-8B5CF6?style=flat-square)](#)

**Strict read-only static audit detecting broken relative references, escaping `../../` dependencies, hardcoded drive paths, and same-project duplicate VIs.**

[🛠️ Open Active-WO Fix & Triage Guide](LABVIEW_ACTIVE_WO_FIX_GUIDE.md) · [🖥️ Live Dashboard](https://paltro-sd01.github.io)

</div>

---

> [!NOTE]
> **Last Scanned:** `2026-12-08 21:34:52 (IST)` · Uses NI LabVIEW's native `.lvproj` relative-path rule (`../` from project file). Zero files were modified or deleted in any repository.

## 🎯 Active / Latest Production Work Orders (11 `.lvproj`, 100.0% Source-Only)

| Repository (Active / Latest WO) | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Same-Project Dup VIs |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| [**LAB-IQ-150**](https://github.com/Paltro-SD01/LAB-IQ-150) (`WO 2489`) | `1` | `1/1` | `0` | `0` | `0` | `0` |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) (`WO 2485, WO 2492`) | `4` | `4/4` | `0` | `0` | `0` | `4` |
| [**HFRR-ADV**](https://github.com/Paltro-SD01/HFRR-ADV) (`WO 2491`) | `1` | `1/1` | `0` | `0` | `1` | `1` |
| [**LAB-IQ-350**](https://github.com/Paltro-SD01/LAB-IQ-350) (`WO 2494, WO 2495`) | `3` | `3/3` | `0` | `0` | `0` | `1` |
| [**B2V2**](https://github.com/Paltro-SD01/B2V2) (`WO 2470`) | `1` | `1/1` | `0` | `0` | `0` | `1` |
| [**AIRJET**](https://github.com/Paltro-SD01/AIRJET) (`Erosion Tester`) | `1` | `1/1` | `0` | `0` | `0` | `0` |

## 📦 Full Repository Scope — All 50 Projects (100.0% Source-Only)

| Repository | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Same-Project Dup VIs |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| [**LAB-IQ-150**](https://github.com/Paltro-SD01/LAB-IQ-150) | `11` | `11/11` | `0` | `0` | `0` | `2` |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) | `24` | `24/24` | `8` | `40` | `47` | `36` |
| [**HFRR-ADV**](https://github.com/Paltro-SD01/HFRR-ADV) | `7` | `7/7` | `0` | `0` | `1` | `42` |
| [**LAB-IQ-350**](https://github.com/Paltro-SD01/LAB-IQ-350) | `5` | `5/5` | `0` | `0` | `0` | `1` |
| [**B2V2**](https://github.com/Paltro-SD01/B2V2) | `2` | `2/2` | `0` | `0` | `0` | `1` |
| [**AIRJET**](https://github.com/Paltro-SD01/AIRJET) | `1` | `1/1` | `0` | `0` | `0` | `0` |

## 🔎 Detailed Findings by Repository

<details>
<summary>📁 <b>LAB-IQ-150</b> — 2 sampled finding(s) (0 in Active/Latest WOs | total: 0 missing, 0 escaping, 2 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2476\v01` | `unitest main v01.2.vi (2 copies): WO 2476\v01\UNITEST MAIN v01.2.vi \| WO 2476\v01\BACKUP\UNITEST MAIN v01.2.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2487\v01` | `acquisition message loop for load cell.vi (2 copies): WO 2487\v01\Acquisition\LOAD CELL ACQUISTION LOOPS\Acquisition Message Loop FOR LOAD CELL.vi \| WO 2487\v01\Acquisition\ROV ACQUISTION LOOPS\Acquisition Message Loop FOR LOAD CELL.vi` |

</details>

<details>
<summary>📁 <b>BOCLE</b> — 44 sampled finding(s) (4 in Active/Latest WOs | total: 47 missing, 40 escaping, 36 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2485\v01` | `heave up and down.vi (2 copies): WO 2485\v01\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi \| WO 2485\v01\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2485\v02` | `heave up and down.vi (2 copies): WO 2485\v02\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi \| WO 2485\v02\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2485\v03` | `heave up and down.vi (2 copies): WO 2485\v03\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi \| WO 2485\v03\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2492\v01` | `heave up and down.vi (2 copies): WO 2492\v01\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi \| WO 2492\v01\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR HUMIDITY SAMPLING.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR HUMIDITY SAMPLING.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR REPORT LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR REPORT LOOP.vi` |
| `LEGACY` | `HARDCODED_ABS_PATH` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `/D/Bharat/Current Task/UT 350 App Project/Source Code/UT 350 Tester App V0R13a/Sub VIs/FILE PATH CREATION.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `Library: ../../../../WO 2427/BOCLE - v01/support/Message Queue/Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `Library: ../../../../WO 2427/BOCLE - v01/support/Message Queue/Message Queue.lvlib` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `Library: ../../../../WO 2427/BOCLE - v01/support/User Event - Stop/User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `Library: ../../../../WO 2427/BOCLE - v01/support/User Event - Stop/User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE.lvproj` | `Library: ../support/Message Queue/Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE.lvproj` | `Library: ../support/User Event - Stop/User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE.lvproj` | `VI: ../support/Check Loop Error.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE.lvproj` | `VI: ../support/Error Handler - Event Handling Loop.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE.lvproj` | `VI: ../support/Error Handler - Message Handling Loop.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE.lvproj` | `VI: ../controls/UI Data.ctl` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE.lvproj` | `VI: ../Main.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR HUMIDITY SAMPLING.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR HUMIDITY SAMPLING.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR REPORT LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR REPORT LOOP.vi` |
| `LEGACY` | `HARDCODED_ABS_PATH` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `/D/Bharat/Current Task/UT 350 App Project/Source Code/UT 350 Tester App V0R13a/Sub VIs/FILE PATH CREATION.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `Library: ../../../../WO 2427/BOCLE - v01/support/Message Queue/Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `Library: ../../../../WO 2427/BOCLE - v01/support/Message Queue/Message Queue.lvlib` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `Library: ../../../../WO 2427/BOCLE - v01/support/User Event - Stop/User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE 1.lvproj` | `Library: ../../../../WO 2427/BOCLE - v01/support/User Event - Stop/User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE.lvproj` | `Library: ../support/Message Queue/Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE.lvproj` | `Library: ../support/User Event - Stop/User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE.lvproj` | `VI: ../support/Check Loop Error.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE.lvproj` | `VI: ../support/Error Handler - Event Handling Loop.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE.lvproj` | `VI: ../support/Error Handler - Message Handling Loop.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE.lvproj` | `VI: ../controls/UI Data.ctl` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2414\BOCLE - v05\PROJECT FILE\BOCLE.lvproj` | `VI: ../Main.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2418 & 2419\BOCLE - v07\PROJECT FILE\BOCLE 1.lvproj` | `Document: ../../Images/BOCLE - UT 150.167 50_50.ico` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2418 & 2419\BOCLE - v07\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2411/BOCLE - v01 - Report - Brazil/Program Loop VI's/ELAPSED TIMER VI FOR RECALIBRATION.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2418 & 2419\BOCLE - v07\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2411/BOCLE - v01 - Report - Brazil/Program Loop VI's/ELAPSED TIMER VI FOR RECALIBRATION.vi` |
| `LEGACY` | `HARDCODED_ABS_PATH` | `WO 2418 & 2419\BOCLE - v07\PROJECT FILE\BOCLE 1.lvproj` | `/D/Bharat/Current Task/UT 350 App Project/Source Code/UT 350 Tester App V0R13a/Sub VIs/FILE PATH CREATION.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2418 & 2419\BOCLE - v07 - Demo\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2411/BOCLE - v01 - Report - Brazil/Program Loop VI's/ELAPSED TIMER VI FOR RECALIBRATION.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2418 & 2419\BOCLE - v07 - Demo\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2411/BOCLE - v01 - Report - Brazil/Program Loop VI's/ELAPSED TIMER VI FOR RECALIBRATION.vi` |
| `LEGACY` | `HARDCODED_ABS_PATH` | `WO 2418 & 2419\BOCLE - v07 - Demo\PROJECT FILE\BOCLE 1.lvproj` | `/D/Bharat/Current Task/UT 350 App Project/Source Code/UT 350 Tester App V0R13a/Sub VIs/FILE PATH CREATION.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2427\BOCLE - v03\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2411/BOCLE - v01 - Report - Brazil/Program Loop VI's/ELAPSED TIMER VI FOR RECALIBRATION.vi` |

</details>

<details>
<summary>📁 <b>HFRR-ADV</b> — 42 sampled finding(s) (2 in Active/Latest WOs | total: 1 missing, 0 escaping, 42 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2491\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v01.vi` |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2491` | `file path creation.vi (2 copies): WO 2491\Instrument Folder\FILE PATH CREATION.vi \| WO 2491\src\Support Vi\FILE PATH CREATION.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `DEMO CODE` | `file path creation.vi (2 copies): DEMO CODE\Instrument Folder\FILE PATH CREATION.vi \| DEMO CODE\src\Support Vi\FILE PATH CREATION.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `auto start enum.ctl (2 copies): WO 2465\src\Support Vi\Auto Start enum.ctl \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\Auto Start enum.ctl` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `camera kive feed trial.vi (2 copies): WO 2465\src\CAMERA CODE\camera kive feed trial.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\camera kive feed trial.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `camera live feed enum.ctl (2 copies): WO 2465\src\CAMERA CODE\CAMERA LIVE FEED ENUM.ctl \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\CAMERA LIVE FEED ENUM.ctl` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `camera live feed fgv.vi (2 copies): WO 2465\src\CAMERA CODE\CAMERA LIVE FEED FGV.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\CAMERA LIVE FEED FGV.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `camera roi.vi (2 copies): WO 2465\src\CAMERA CODE\CAMERA ROI.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\CAMERA ROI.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `close connection.vi (2 copies): WO 2465\src\Support Vi\CLOSE CONNECTION.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\CLOSE CONNECTION.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `detection report for manual.vi (2 copies): WO 2465\src\Support Vi\DETECTION REPORT for manual.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\DETECTION REPORT for manual.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `dialog box.vi (2 copies): WO 2465\src\Support Vi\dialog box.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\dialog box.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `duf file read.vi (2 copies): WO 2465\src\CAMERA CODE\duf file read.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\duf file read.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `edge detction.vi (2 copies): WO 2465\src\CAMERA CODE\EDGE DETCTION.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\EDGE DETCTION.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `edge detection report.vi (2 copies): WO 2465\src\CAMERA CODE\EDGE DETECTION REPORT.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\EDGE DETECTION REPORT.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `elapsed timer vi - abort test.vi (2 copies): WO 2465\src\Support Vi\ELAPSED TIMER VI - abort test.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\ELAPSED TIMER VI - abort test.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `elapsed timer vi - uno.vi (2 copies): WO 2465\src\Support Vi\ELAPSED TIMER VI - uno.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\ELAPSED TIMER VI - uno.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `elapsed timer vi.vi (2 copies): WO 2465\src\Support Vi\ELAPSED TIMER VI.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\ELAPSED TIMER VI.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `elapsed timmer vi.vi (2 copies): WO 2465\Instrument Folder\ELAPSED TIMMER VI.vi \| WO 2465\WO 2465 NEW\WO 2472\Instrument Folder\ELAPSED TIMMER VI.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `event log.vi (2 copies): WO 2465\Sub vi\Event Log.vi \| WO 2465\WO 2465 NEW\WO 2472\Sub vi\Event Log.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `file check.vi (2 copies): WO 2465\src\Support Vi\file check.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\file check.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `file path creation.vi (4 copies): WO 2465\Instrument Folder\FILE PATH CREATION.vi \| WO 2465\src\Support Vi\FILE PATH CREATION.vi \| WO 2465\WO 2465 NEW\WO 2472\Instrument Folder\FILE PATH CREATION.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `grap display.vi (2 copies): WO 2465\src\CAMERA CODE\grap display.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\grap display.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v01.vi (2 copies): WO 2465\HFRR ADV v01.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v01.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v013 new software.vi (2 copies): WO 2465\HFRR ADV v013 new software.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v013 new software.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v02.vi (2 copies): WO 2465\HFRR ADV v02.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v02.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v03.vi (2 copies): WO 2465\HFRR ADV v03.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v03.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v04.vi (2 copies): WO 2465\HFRR ADV v04.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v04.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v05.vi (2 copies): WO 2465\HFRR ADV v05.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v05.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v06.vi (2 copies): WO 2465\HFRR ADV v06.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v06.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v07.vi (2 copies): WO 2465\HFRR ADV v07.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v07.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `image analysis.vi (2 copies): WO 2465\src\CAMERA CODE\IMAGE ANALYSIS.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\IMAGE ANALYSIS.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `image path creation py.vi (2 copies): WO 2465\src\Support Vi\IMAGE PATH CREATION PY.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\IMAGE PATH CREATION PY.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `instrument fgv.vi (2 copies): WO 2465\Instrument Folder\Instrument fgv.vi \| WO 2465\WO 2465 NEW\WO 2472\Instrument Folder\Instrument fgv.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `list file names.vi (2 copies): WO 2465\src\Support Vi\LIST FILE NAMES.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\LIST FILE NAMES.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `post analysis enum.ctl (2 copies): WO 2465\src\CAMERA CODE\POST ANALYSIS ENUM.ctl \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\POST ANALYSIS ENUM.ctl` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `pythone code run for live scar detection.vi (2 copies): WO 2465\src\Support Vi\pythone code run for live scar detection.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\pythone code run for live scar detection.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `scar trial with tcp server.vi (2 copies): WO 2465\src\Support Vi\SCAR TRIAL WITH TCP SERVER.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\SCAR TRIAL WITH TCP SERVER.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `status.vi (2 copies): WO 2465\src\Support Vi\status.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\status.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465` | `trial file path check.vi (2 copies): WO 2465\src\Support Vi\trial file path check.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\trial file path check.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2465\WO 2465 NEW\WO 2472` | `file path creation.vi (2 copies): WO 2465\WO 2465 NEW\WO 2472\Instrument Folder\FILE PATH CREATION.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\FILE PATH CREATION.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2472` | `file path creation.vi (2 copies): WO 2472\Instrument Folder\FILE PATH CREATION.vi \| WO 2472\src\Support Vi\FILE PATH CREATION.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2480` | `file path creation.vi (2 copies): WO 2480\Instrument Folder\FILE PATH CREATION.vi \| WO 2480\src\Support Vi\FILE PATH CREATION.vi` |

</details>

<details>
<summary>📁 <b>LAB-IQ-350</b> — 1 sampled finding(s) (1 in Active/Latest WOs | total: 0 missing, 0 escaping, 1 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2494\v01` | `factory reset pop box rbft.vi (2 copies): WO 2494\v01\Configuration Vi's\FACTORY RESET POP BOX RBFT.vi \| WO 2494\v01\Main Screen VI's\FACTORY RESET POP BOX RBFT.vi` |

</details>

<details>
<summary>📁 <b>B2V2</b> — 1 sampled finding(s) (1 in Active/Latest WOs | total: 0 missing, 0 escaping, 1 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2470\v01` | `file check b2v2.vi (2 copies): WO 2470\v01\Configuration Vi's\file check B2V2.vi \| WO 2470\v01\Subvi\file check B2V2.vi` |

</details>

- ✅ **AIRJET** — Zero structural `.lvproj` issues detected.
---
<div align="center">
<sub>Generated strictly read-only by <code>check_lvproj_integrity.py</code> · <a href="https://paltro-sd01.github.io">Paltro-SD01 Command Center</a></sub>
</div>
