<div align="center">

# 🔬 LabVIEW `.lvproj` Integrity & Cross-Link Audit Report

[![Projects](https://img.shields.io/badge/Projects%20Scanned-47-0A84FF?style=flat-square)](#) [![SourceOnly](https://img.shields.io/badge/Source--Only-100.0%25-2EA043?style=flat-square)](#) [![Missing](https://img.shields.io/badge/Missing%20Refs-1159-F59E0B?style=flat-square)](#) [![Escaping](https://img.shields.io/badge/Escaping%20Paths-69-F59E0B?style=flat-square)](#) [![DupVIs](https://img.shields.io/badge/Dup%20VI%20Clusters-81-8B5CF6?style=flat-square)](#)

**Strict read-only static audit detecting broken relative references, escaping `../../` dependencies, hardcoded drive paths, and same-project duplicate VIs.**

</div>

---

> [!NOTE]
> **Last Scanned:** `2026-12-04 13:10:46 (IST)` · Zero files were modified or deleted in any LabVIEW repository.

| Repository | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Same-Project Dup VIs |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| [**LAB-IQ-150**](https://github.com/Paltro-SD01/LAB-IQ-150) | `10` | `10/10` | `0` | `0` | `27` | `2` |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) | `24` | `24/24` | `8` | `44` | `1101` | `36` |
| [**HFRR-ADV**](https://github.com/Paltro-SD01/HFRR-ADV) | `6` | `6/6` | `0` | `20` | `24` | `41` |
| [**LAB-IQ-350**](https://github.com/Paltro-SD01/LAB-IQ-350) | `4` | `4/4` | `0` | `2` | `2` | `1` |
| [**B2V2**](https://github.com/Paltro-SD01/B2V2) | `2` | `2/2` | `0` | `0` | `2` | `1` |
| [**AIRJET**](https://github.com/Paltro-SD01/AIRJET) | `1` | `1/1` | `0` | `3` | `3` | `0` |

## 🔎 Detailed Findings by Repository

<details>
<summary>📁 <b>LAB-IQ-150</b> — 29 sampled finding(s) (27 missing refs, 0 escaping refs, 2 dup VI clusters)</summary>

| Kind | Project / Scope | Detail |
| :--- | :--- | :--- |
| `MISSING_FILE_REF` | `WO 2476\v01\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v01\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v01\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v01.2.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2476\v01` | `unitest main v01.2.vi (2 copies): WO 2476\v01\UNITEST MAIN v01.2.vi \| WO 2476\v01\BACKUP\UNITEST MAIN v01.2.vi` |
| `MISSING_FILE_REF` | `WO 2476\v02\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v02\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v02\Project\Unitest.lvproj` | `VI: ../../trial tdms.vi` |
| `MISSING_FILE_REF` | `WO 2476\v02\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `MISSING_FILE_REF` | `WO 2476\v03\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v03\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v03\Project\Unitest.lvproj` | `VI: ../../trial tdms.vi` |
| `MISSING_FILE_REF` | `WO 2476\v03\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `MISSING_FILE_REF` | `WO 2476\v04\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v04\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v04\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `MISSING_FILE_REF` | `WO 2476\v05\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v05\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v05\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `MISSING_FILE_REF` | `WO 2476\v06\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v06\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v06\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `MISSING_FILE_REF` | `WO 2476\v07\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v07\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `MISSING_FILE_REF` | `WO 2476\v07\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2487\v01` | `acquisition message loop for load cell.vi (2 copies): WO 2487\v01\Acquisition\LOAD CELL ACQUISTION LOOPS\Acquisition Message Loop FOR LOAD CELL.vi \| WO 2487\v01\Acquisition\ROV ACQUISTION LOOPS\Acquisition Message Loop FOR LOAD CELL.vi` |
| `MISSING_FILE_REF` | `WO 2487\v02\Project\ROV PROJECT.lvproj` | `VI: ../../ROV Main.vi` |
| `MISSING_FILE_REF` | `WO 2489\v01\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `MISSING_FILE_REF` | `WO 2489\v01\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `MISSING_FILE_REF` | `WO 2489\v01\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |

</details>

<details>
<summary>📁 <b>BOCLE</b> — 60 sampled finding(s) (1101 missing refs, 44 escaping refs, 36 dup VI clusters)</summary>

| Kind | Project / Scope | Detail |
| :--- | :--- | :--- |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `Document: ../../Images/BOCLE - UT 150.167 50_50.ico` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Main.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../ANALYSIS LOOP VI's/ANALYSIS LOOP VI.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../support/Check Loop Error.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Configuration screen vi's/CONFIG FILE DATA SAVE.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Configuration screen vi's/Config file enum.ctl` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Configuration screen vi's/Config file fgv.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Configuration screen vi's/custom_standard_parameter.vi` |
| `ESCAPING_WO_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR HUMIDITY SAMPLING.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR HUMIDITY SAMPLING.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Program Loop VI's/ELAPSED TIMER VI FOR RECALIBRATION.vi` |
| `ESCAPING_WO_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR REPORT LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR REPORT LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Program Loop VI's/ELAPSED TIMER VI.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../support/Error Handler - Event Handling Loop.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../support/Error Handler - Message Handling Loop.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../MAIN SCREEN SUPPORT VI's/file check.vi` |
| `HARDCODED_ABS_PATH` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `/D/Bharat/Current Task/UT 350 App Project/Source Code/UT 350 Tester App V0R13a/Sub VIs/FILE PATH CREATION.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE COMMAND SEND.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE communication fgv enum.ctl` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE DOWN MOVEMENT PLATFORM SCREEN.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE fgv.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../SWAY vi's/HEAVE PULSE CALCULATION.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE PULSE RESTRICT.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE UP MOVEMENT PLATFORM SCREEN.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HUMIDITY VI's/Humidity COMMAND SEND.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HUMIDITY VI's/HUMIDITY communication fgv enum.ctl` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HUMIDITY VI's/HUMIDITY fgv.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../REPORT VI's/MAIN BST FILE DATA SAVE LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Type Def/Main Ref.ctl` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Program Loop VI's/MAIN TEST RUN LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../ANALYSIS LOOP VI's/MESSAGE HANDLING LOOP FOR ANALYSIS LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HUMIDITY VI's/MESSAGE HANDLING LOOP FOR HUMIDITY LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../MOTOR VI's/MESSAGE HANDLING LOOP FOR MOTOR LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Program Loop VI's/MESSAGE HANDLING LOOP FOR PROGRAM LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../RELAY AND WATER LOOP/MESSAGE HANDLING LOOP FOR RELAY AND WATER LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../REPORT VI's/MESSAGE HANDLING LOOP FOR REPORT LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../TEMPERATURE VI's/MESSAGE HANDLING LOOP FOR TEMPERATURE LOOP.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/MESSAGE HANDLING LOOP HEAVE.vi` |
| `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../SWAY vi's/MESSAGE HANDLING LOOP SWAY.vi` |

</details>

<details>
<summary>📁 <b>HFRR-ADV</b> — 60 sampled finding(s) (24 missing refs, 20 escaping refs, 41 dup VI clusters)</summary>

| Kind | Project / Scope | Detail |
| :--- | :--- | :--- |
| `MISSING_FILE_REF` | `DEMO CODE\Project File\HFRR adv.lvproj` | `Document: ../../icon file/02-FR5.12.ico` |
| `MISSING_FILE_REF` | `DEMO CODE\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v01.vi` |
| `SAME_PROJECT_DUP_VI` | `DEMO CODE` | `file path creation.vi (2 copies): DEMO CODE\Instrument Folder\FILE PATH CREATION.vi \| DEMO CODE\src\Support Vi\FILE PATH CREATION.vi` |
| `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v05.vi` |
| `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v05.vi` |
| `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v06.vi` |
| `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v06.vi` |
| `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v07.vi` |
| `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v07.vi` |
| `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v08.vi` |
| `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v08.vi` |
| `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v09.vi` |
| `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v09.vi` |
| `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v10.vi` |
| `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v10.vi` |
| `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v12.vi` |
| `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v12.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `auto start enum.ctl (2 copies): WO 2465\src\Support Vi\Auto Start enum.ctl \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\Auto Start enum.ctl` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `camera kive feed trial.vi (2 copies): WO 2465\src\CAMERA CODE\camera kive feed trial.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\camera kive feed trial.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `camera live feed enum.ctl (2 copies): WO 2465\src\CAMERA CODE\CAMERA LIVE FEED ENUM.ctl \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\CAMERA LIVE FEED ENUM.ctl` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `camera live feed fgv.vi (2 copies): WO 2465\src\CAMERA CODE\CAMERA LIVE FEED FGV.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\CAMERA LIVE FEED FGV.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `camera roi.vi (2 copies): WO 2465\src\CAMERA CODE\CAMERA ROI.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\CAMERA ROI.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `close connection.vi (2 copies): WO 2465\src\Support Vi\CLOSE CONNECTION.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\CLOSE CONNECTION.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `detection report for manual.vi (2 copies): WO 2465\src\Support Vi\DETECTION REPORT for manual.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\DETECTION REPORT for manual.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `dialog box.vi (2 copies): WO 2465\src\Support Vi\dialog box.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\dialog box.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `duf file read.vi (2 copies): WO 2465\src\CAMERA CODE\duf file read.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\duf file read.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `edge detction.vi (2 copies): WO 2465\src\CAMERA CODE\EDGE DETCTION.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\EDGE DETCTION.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `edge detection report.vi (2 copies): WO 2465\src\CAMERA CODE\EDGE DETECTION REPORT.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\EDGE DETECTION REPORT.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `elapsed timer vi - abort test.vi (2 copies): WO 2465\src\Support Vi\ELAPSED TIMER VI - abort test.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\ELAPSED TIMER VI - abort test.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `elapsed timer vi - uno.vi (2 copies): WO 2465\src\Support Vi\ELAPSED TIMER VI - uno.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\ELAPSED TIMER VI - uno.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `elapsed timer vi.vi (2 copies): WO 2465\src\Support Vi\ELAPSED TIMER VI.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\ELAPSED TIMER VI.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `elapsed timmer vi.vi (2 copies): WO 2465\Instrument Folder\ELAPSED TIMMER VI.vi \| WO 2465\WO 2465 NEW\WO 2472\Instrument Folder\ELAPSED TIMMER VI.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `event log.vi (2 copies): WO 2465\Sub vi\Event Log.vi \| WO 2465\WO 2465 NEW\WO 2472\Sub vi\Event Log.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `file check.vi (2 copies): WO 2465\src\Support Vi\file check.vi \| WO 2465\WO 2465 NEW\WO 2472\src\Support Vi\file check.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `file path creation.vi (4 copies): WO 2465\Instrument Folder\FILE PATH CREATION.vi \| WO 2465\src\Support Vi\FILE PATH CREATION.vi \| WO 2465\WO 2465 NEW\WO 2472\Instrument Folder\FILE PATH CREATION.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `grap display.vi (2 copies): WO 2465\src\CAMERA CODE\grap display.vi \| WO 2465\WO 2465 NEW\WO 2472\src\CAMERA CODE\grap display.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v01.vi (2 copies): WO 2465\HFRR ADV v01.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v01.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v013 new software.vi (2 copies): WO 2465\HFRR ADV v013 new software.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v013 new software.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v02.vi (2 copies): WO 2465\HFRR ADV v02.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v02.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2465` | `hfrr adv v03.vi (2 copies): WO 2465\HFRR ADV v03.vi \| WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v03.vi` |

</details>

<details>
<summary>📁 <b>LAB-IQ-350</b> — 5 sampled finding(s) (2 missing refs, 2 escaping refs, 1 dup VI clusters)</summary>

| Kind | Project / Scope | Detail |
| :--- | :--- | :--- |
| `ESCAPING_WO_REF` | `WO 2203\Project File\UT350.lvproj` | `VI: ../../WinDucom RBFT WO 2203 v4.1` |
| `MISSING_FILE_REF` | `WO 2203\Project File\UT350.lvproj` | `VI: ../../WinDucom RBFT WO 2203 v4.1` |
| `ESCAPING_WO_REF` | `WO 2394\Project File\LAB-IQ 350.lvproj` | `VI: ../../WinDucom RBFT WO 2394 v01 New.vi` |
| `MISSING_FILE_REF` | `WO 2394\Project File\LAB-IQ 350.lvproj` | `VI: ../../WinDucom RBFT WO 2394 v01 New.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2494\v01` | `factory reset pop box rbft.vi (2 copies): WO 2494\v01\Configuration Vi's\FACTORY RESET POP BOX RBFT.vi \| WO 2494\v01\Main Screen VI's\FACTORY RESET POP BOX RBFT.vi` |

</details>

<details>
<summary>📁 <b>B2V2</b> — 3 sampled finding(s) (2 missing refs, 0 escaping refs, 1 dup VI clusters)</summary>

| Kind | Project / Scope | Detail |
| :--- | :--- | :--- |
| `MISSING_FILE_REF` | `Trial Code\Main Code - V3.lvproj` | `VI: ../Main Code - V3.vi` |
| `MISSING_FILE_REF` | `WO 2470\v01\Project\B2V2 Project.lvproj` | `VI: ../../B2V2 NEW UI FULL LOGIC 01.vi` |
| `SAME_PROJECT_DUP_VI` | `WO 2470\v01` | `file check b2v2.vi (2 copies): WO 2470\v01\Configuration Vi's\file check B2V2.vi \| WO 2470\v01\Subvi\file check B2V2.vi` |

</details>

<details>
<summary>📁 <b>AIRJET</b> — 6 sampled finding(s) (3 missing refs, 3 escaping refs, 0 dup VI clusters)</summary>

| Kind | Project / Scope | Detail |
| :--- | :--- | :--- |
| `ESCAPING_WO_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v22 new.vi` |
| `MISSING_FILE_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v22 new.vi` |
| `ESCAPING_WO_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v23 new.vi` |
| `MISSING_FILE_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v23 new.vi` |
| `ESCAPING_WO_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v24 new.vi` |
| `MISSING_FILE_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v24 new.vi` |

</details>

---
<div align="center">
<sub>Generated strictly read-only by <code>check_lvproj_integrity.py</code> · <a href="https://paltro-sd01.github.io">Paltro-SD01 Command Center</a></sub>
</div>
