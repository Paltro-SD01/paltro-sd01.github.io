<div align="center">

# 🔬 LabVIEW `.lvproj` Integrity & Cross-Link Audit Report

[![Projects](https://img.shields.io/badge/All%20Projects-47-0A84FF?style=flat-square)](#) [![Active Projects](https://img.shields.io/badge/Active%20WOs-9-06B6D4?style=flat-square)](#) [![SourceOnly](https://img.shields.io/badge/Source--Only-100.0%25-2EA043?style=flat-square)](#) [![Missing](https://img.shields.io/badge/Active%20Missing%20Refs-13-F59E0B?style=flat-square)](#) [![DupVIs](https://img.shields.io/badge/Active%20Dup%20VIs-5-8B5CF6?style=flat-square)](#)

**Strict read-only static audit detecting broken relative references, escaping `../../` dependencies, hardcoded drive paths, and same-project duplicate VIs.**

</div>

---

> [!NOTE]
> **Last Scanned:** `2026-12-04 16:48:51 (IST)` · Zero files were modified or deleted in any LabVIEW repository.

## 🎯 Active / Latest Production Work Orders (9 `.lvproj`, 100.0% Source-Only)

| Repository (Active / Latest WO) | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Same-Project Dup VIs |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| [**LAB-IQ-150**](https://github.com/Paltro-SD01/LAB-IQ-150) (`WO 2487, WO 2489`) | `3` | `3/3` | `0` | `0` | `4` | `1` |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) (`WO 2492`) | `1` | `1/1` | `0` | `0` | `2` | `1` |
| [**HFRR-ADV**](https://github.com/Paltro-SD01/HFRR-ADV) (`WO 2486`) | `1` | `1/1` | `0` | `3` | `3` | `1` |
| [**LAB-IQ-350**](https://github.com/Paltro-SD01/LAB-IQ-350) (`WO 2494`) | `2` | `2/2` | `0` | `0` | `0` | `1` |
| [**B2V2**](https://github.com/Paltro-SD01/B2V2) (`WO 2470`) | `1` | `1/1` | `0` | `0` | `1` | `1` |
| [**AIRJET**](https://github.com/Paltro-SD01/AIRJET) (`Erosion Tester`) | `1` | `1/1` | `0` | `3` | `3` | `0` |

## 📦 Full Repository Scope — All 47 Projects (100.0% Source-Only)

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
<summary>📁 <b>LAB-IQ-150</b> — 29 sampled finding(s) (5 in Active/Latest WOs | total: 27 missing, 0 escaping, 2 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2487\v01` | `acquisition message loop for load cell.vi (2 copies): WO 2487\v01\Acquisition\LOAD CELL ACQUISTION LOOPS\Acquisition Message Loop FOR LOAD CELL.vi \| WO 2487\v01\Acquisition\ROV ACQUISTION LOOPS\Acquisition Message Loop FOR LOAD CELL.vi` |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2487\v02\Project\ROV PROJECT.lvproj` | `VI: ../../ROV Main.vi` |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2489\v01\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2489\v01\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2489\v01\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v01\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v01\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v01\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v01.2.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `WO 2476\v01` | `unitest main v01.2.vi (2 copies): WO 2476\v01\UNITEST MAIN v01.2.vi \| WO 2476\v01\BACKUP\UNITEST MAIN v01.2.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v02\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v02\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v02\Project\Unitest.lvproj` | `VI: ../../trial tdms.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v02\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v03\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v03\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v03\Project\Unitest.lvproj` | `VI: ../../trial tdms.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v03\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v04\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v04\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v04\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v05\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v05\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v05\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v06\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v06\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v06\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v07\Project\Unitest.lvproj` | `Library: ../../support/Message Queue/LAB-IQ Message Queue.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v07\Project\Unitest.lvproj` | `Library: ../../support/User Event - Stop/LAB-IQ User Event - Stop.lvlib` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2476\v07\Project\Unitest.lvproj` | `VI: ../../UNITEST MAIN v2.0.vi` |

</details>

<details>
<summary>📁 <b>BOCLE</b> — 43 sampled finding(s) (3 in Active/Latest WOs | total: 1101 missing, 44 escaping, 36 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2492\v01\PROJECT FILE\BOCLE PROJECT.lvproj` | `Document: ../../BOCLE_1.ico` |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2492\v01\PROJECT FILE\BOCLE PROJECT.lvproj` | `VI: ../../Main.vi` |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2492\v01` | `heave up and down.vi (2 copies): WO 2492\v01\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi \| WO 2492\v01\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `Document: ../../Images/BOCLE - UT 150.167 50_50.ico` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Main.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../ANALYSIS LOOP VI's/ANALYSIS LOOP VI.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../support/Check Loop Error.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Configuration screen vi's/CONFIG FILE DATA SAVE.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Configuration screen vi's/Config file enum.ctl` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Configuration screen vi's/Config file fgv.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Configuration screen vi's/custom_standard_parameter.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR HUMIDITY SAMPLING.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR HUMIDITY SAMPLING.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Program Loop VI's/ELAPSED TIMER VI FOR RECALIBRATION.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR REPORT LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../../../WO 2427/BOCLE - v01/REPORT VI's/ELAPSED TIMER VI FOR REPORT LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Program Loop VI's/ELAPSED TIMER VI.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../support/Error Handler - Event Handling Loop.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../support/Error Handler - Message Handling Loop.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../MAIN SCREEN SUPPORT VI's/file check.vi` |
| `LEGACY` | `HARDCODED_ABS_PATH` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `/D/Bharat/Current Task/UT 350 App Project/Source Code/UT 350 Tester App V0R13a/Sub VIs/FILE PATH CREATION.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE COMMAND SEND.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE communication fgv enum.ctl` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE DOWN MOVEMENT PLATFORM SCREEN.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE fgv.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../SWAY vi's/HEAVE PULSE CALCULATION.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE PULSE RESTRICT.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/HEAVE UP MOVEMENT PLATFORM SCREEN.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HUMIDITY VI's/Humidity COMMAND SEND.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HUMIDITY VI's/HUMIDITY communication fgv enum.ctl` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HUMIDITY VI's/HUMIDITY fgv.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../REPORT VI's/MAIN BST FILE DATA SAVE LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Type Def/Main Ref.ctl` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Program Loop VI's/MAIN TEST RUN LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../ANALYSIS LOOP VI's/MESSAGE HANDLING LOOP FOR ANALYSIS LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HUMIDITY VI's/MESSAGE HANDLING LOOP FOR HUMIDITY LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../MOTOR VI's/MESSAGE HANDLING LOOP FOR MOTOR LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../Program Loop VI's/MESSAGE HANDLING LOOP FOR PROGRAM LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../RELAY AND WATER LOOP/MESSAGE HANDLING LOOP FOR RELAY AND WATER LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../REPORT VI's/MESSAGE HANDLING LOOP FOR REPORT LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../TEMPERATURE VI's/MESSAGE HANDLING LOOP FOR TEMPERATURE LOOP.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../HEAVE vi's/MESSAGE HANDLING LOOP HEAVE.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2411\BOCLE - v02 - Report - Brazil\PROJECT FILE\BOCLE 1.lvproj` | `VI: ../../SWAY vi's/MESSAGE HANDLING LOOP SWAY.vi` |

</details>

<details>
<summary>📁 <b>HFRR-ADV</b> — 47 sampled finding(s) (7 in Active/Latest WOs | total: 24 missing, 20 escaping, 41 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `ESCAPING_WO_REF` | `WO 2486\Project File\HFRR adv.lvproj` | `Document: ../../icon file/02-FR5.12.ico` |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2486\Project File\HFRR adv.lvproj` | `Document: ../../icon file/02-FR5.12.ico` |
| `ACTIVE` | `ESCAPING_WO_REF` | `WO 2486\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v01.vi` |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2486\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v01.vi` |
| `ACTIVE` | `ESCAPING_WO_REF` | `WO 2486\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v02.vi` |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2486\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v02.vi` |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2486` | `file path creation.vi (2 copies): WO 2486\Instrument Folder\FILE PATH CREATION.vi \| WO 2486\src\Support Vi\FILE PATH CREATION.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `DEMO CODE\Project File\HFRR adv.lvproj` | `Document: ../../icon file/02-FR5.12.ico` |
| `LEGACY` | `MISSING_FILE_REF` | `DEMO CODE\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v01.vi` |
| `LEGACY` | `SAME_PROJECT_DUP_VI` | `DEMO CODE` | `file path creation.vi (2 copies): DEMO CODE\Instrument Folder\FILE PATH CREATION.vi \| DEMO CODE\src\Support Vi\FILE PATH CREATION.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v05.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v05.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v06.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v06.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v07.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v07.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v08.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v08.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v09.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v09.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v10.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v10.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v12.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2465\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v12.vi` |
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

</details>

<details>
<summary>📁 <b>LAB-IQ-350</b> — 5 sampled finding(s) (1 in Active/Latest WOs | total: 2 missing, 2 escaping, 1 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2494\v01` | `factory reset pop box rbft.vi (2 copies): WO 2494\v01\Configuration Vi's\FACTORY RESET POP BOX RBFT.vi \| WO 2494\v01\Main Screen VI's\FACTORY RESET POP BOX RBFT.vi` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2203\Project File\UT350.lvproj` | `VI: ../../WinDucom RBFT WO 2203 v4.1` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2203\Project File\UT350.lvproj` | `VI: ../../WinDucom RBFT WO 2203 v4.1` |
| `LEGACY` | `ESCAPING_WO_REF` | `WO 2394\Project File\LAB-IQ 350.lvproj` | `VI: ../../WinDucom RBFT WO 2394 v01 New.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `WO 2394\Project File\LAB-IQ 350.lvproj` | `VI: ../../WinDucom RBFT WO 2394 v01 New.vi` |

</details>

<details>
<summary>📁 <b>B2V2</b> — 3 sampled finding(s) (2 in Active/Latest WOs | total: 2 missing, 0 escaping, 1 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `MISSING_FILE_REF` | `WO 2470\v01\Project\B2V2 Project.lvproj` | `VI: ../../B2V2 NEW UI FULL LOGIC 01.vi` |
| `ACTIVE` | `SAME_PROJECT_DUP_VI` | `WO 2470\v01` | `file check b2v2.vi (2 copies): WO 2470\v01\Configuration Vi's\file check B2V2.vi \| WO 2470\v01\Subvi\file check B2V2.vi` |
| `LEGACY` | `MISSING_FILE_REF` | `Trial Code\Main Code - V3.lvproj` | `VI: ../Main Code - V3.vi` |

</details>

<details>
<summary>📁 <b>AIRJET</b> — 6 sampled finding(s) (6 in Active/Latest WOs | total: 3 missing, 3 escaping, 0 dup VI clusters)</summary>

| Scope | Kind | Project / Subtree | Detail |
| :---: | :--- | :--- | :--- |
| `ACTIVE` | `ESCAPING_WO_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v22 new.vi` |
| `ACTIVE` | `MISSING_FILE_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v22 new.vi` |
| `ACTIVE` | `ESCAPING_WO_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v23 new.vi` |
| `ACTIVE` | `MISSING_FILE_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v23 new.vi` |
| `ACTIVE` | `ESCAPING_WO_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v24 new.vi` |
| `ACTIVE` | `MISSING_FILE_REF` | `Erosion Tester\Projects\Erosion Tester.lvproj` | `VI: ../../ErosionTester v24 new.vi` |

</details>

---
<div align="center">
<sub>Generated strictly read-only by <code>check_lvproj_integrity.py</code> · <a href="https://paltro-sd01.github.io">Paltro-SD01 Command Center</a></sub>
</div>
