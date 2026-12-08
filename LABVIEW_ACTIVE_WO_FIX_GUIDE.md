<div align="center">

# 🛠️ LabVIEW Active-WO Health & Non-Destructive Triage Guide

[![Active Projects](https://img.shields.io/badge/Active%20.lvproj-11-06B6D4?style=flat-square)](#) [![SourceOnly](https://img.shields.io/badge/Source--Only-100.0%25-2EA043?style=flat-square)](#) [![Missing](https://img.shields.io/badge/True%20Missing-1-F59E0B?style=flat-square)](#) [![Escaping](https://img.shields.io/badge/Escaping-0-2EA043?style=flat-square)](#) [![DupVIs](https://img.shields.io/badge/Dup%20VI%20Clusters-7-8B5CF6?style=flat-square)](#)

**Non-destructive checklist for fixing cross-linking hazards and stale references in current production Work Orders without deleting any source files.**

[🖥️ Live Dashboard](https://paltro-sd01.github.io) · [🔬 Full Integrity Report](LVPROJ_INTEGRITY_REPORT.md)

</div>

---

> [!IMPORTANT]
> **Last Scanned:** `2026-12-08 21:45:12 (IST)` using NI XML relative-path resolution (`../` resolved from the `.lvproj` item node). **Zero-Deletion Rule:** Never `rm` duplicate VIs directly — archive unused copies into `_archive/` after checking **Find Callers** inside LabVIEW.

## 1. Active / Latest Work Orders Scorecard

| Repository (Active / Latest WO) | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Dup VI Clusters |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| [**LAB-IQ-150**](https://github.com/Paltro-SD01/LAB-IQ-150) (`WO 2489`) | `1` | `1/1` | `0` | `0` | `0` | `0` |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) (`WO 2485, WO 2492`) | `4` | `4/4` | `0` | `0` | `0` | `4` |
| [**HFRR-ADV**](https://github.com/Paltro-SD01/HFRR-ADV) (`WO 2491`) | `1` | `1/1` | `0` | `0` | `1` | `1` |
| [**LAB-IQ-350**](https://github.com/Paltro-SD01/LAB-IQ-350) (`WO 2494, WO 2495`) | `3` | `3/3` | `0` | `0` | `0` | `1` |
| [**B2V2**](https://github.com/Paltro-SD01/B2V2) (`WO 2470`) | `1` | `1/1` | `0` | `0` | `0` | `1` |
| [**AIRJET**](https://github.com/Paltro-SD01/AIRJET) (`Erosion Tester`) | `1` | `1/1` | `0` | `0` | `0` | `0` |

## 2. Same-Project Duplicate VIs to Triage (7 Active Cluster(s))

Duplicate `.vi`/`.ctl` filenames inside the same version tree risk silent LabVIEW cross-linking if one caller opens a backup subfolder copy.

**Safe 4-Step LabVIEW Fix Workflow:**
1. Open the Active `.lvproj` in NI LabVIEW.
2. Right-click the duplicate VI in **Project Explorer → Find → Callers** to verify which path is actually wired into `Main.vi`.
3. Move any unreferenced backup copy outside the active tree (or into `_archive/`) rather than deleting it, then re-save the `.lvproj`.
4. Commit changes cleanly via the Isolated Single-WO Automator.

| Rig | Active Subtree | Duplicate VI Copies Detected |
| :--- | :--- | :--- |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) | `WO 2485\v01` | `WO 2485\v01\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi`<br>`WO 2485\v01\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) | `WO 2485\v02` | `WO 2485\v02\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi`<br>`WO 2485\v02\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) | `WO 2485\v03` | `WO 2485\v03\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi`<br>`WO 2485\v03\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| [**BOCLE**](https://github.com/Paltro-SD01/BOCLE) | `WO 2492\v01` | `WO 2492\v01\MAIN SCREEN SUPPORT VI's\HEAVE UP AND DOWN.vi`<br>`WO 2492\v01\SERVICE CHECK\HEAVE UP AND DOWN.vi` |
| [**HFRR-ADV**](https://github.com/Paltro-SD01/HFRR-ADV) | `WO 2491` | `WO 2491\Instrument Folder\FILE PATH CREATION.vi`<br>`WO 2491\src\Support Vi\FILE PATH CREATION.vi` |
| [**LAB-IQ-350**](https://github.com/Paltro-SD01/LAB-IQ-350) | `WO 2494\v01` | `WO 2494\v01\Configuration Vi's\FACTORY RESET POP BOX RBFT.vi`<br>`WO 2494\v01\Main Screen VI's\FACTORY RESET POP BOX RBFT.vi` |
| [**B2V2**](https://github.com/Paltro-SD01/B2V2) | `WO 2470\v01` | `WO 2470\v01\Configuration Vi's\file check B2V2.vi`<br>`WO 2470\v01\Subvi\file check B2V2.vi` |

## 3. True Missing / Escaping / Hardcoded References (1 Active Item(s))

| Rig | Kind | `.lvproj` File | Referenced Path | Suggested Local Candidate(s) |
| :--- | :---: | :--- | :--- | :--- |
| [**HFRR-ADV**](https://github.com/Paltro-SD01/HFRR-ADV) | `MISSING_FILE_REF` | `WO 2491\Project File\HFRR adv.lvproj` | `VI: ../../HFRR ADV v02.vi` | `WO 2465\HFRR ADV v02.vi`<br>`WO 2465\WO 2465 NEW\WO 2472\HFRR ADV v02.vi` |

---
<div align="center">
<sub>Auto-generated strictly read-only by <code>check_lvproj_integrity.py</code> · <a href="https://paltro-sd01.github.io">Paltro-SD01 Command Center</a></sub>
</div>
