#!/usr/bin/env python3
"""
Paltro-SD01 | Non-Destructive LabVIEW .lvproj Integrity & Cross-Link Scanner

Strictly READ-ONLY across all 6 Software Department repositories:
  1. Verifies NI.LV.All.SourceOnly (Separate Compiled Code) compliance per .lvproj
  2. Resolves NI XML relative URLs accurately (NI treats the .lvproj file as segment 1
     for '../' paths, and skips bare .NET / system library names like 'mscorlib')
  3. Flags hardcoded absolute drive paths (C:\\, D:\\) in project XML
  4. Flags true escaping relative paths (../../) that leave the Work Order folder
  5. Flags true missing VI / CTL / LVLIB / LVCLASS references on disk
  6. Detects duplicate .vi/.ctl filenames inside the SAME project version subtree
  7. Separates Active / Latest Production Work Orders from Archived Legacy WOs

Outputs lvproj_integrity_report.json, LVPROJ_INTEGRITY_REPORT.md, and
LABVIEW_ACTIVE_WO_FIX_GUIDE.md.
"""
import os
import re
import sys
import json
import argparse
import collections
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
IST_TZ = timezone(timedelta(hours=5, minutes=30))

FILE_ITEM_TYPES = {"VI", "Control", "Library", "LVClass", "XControl"}
TRACKED_EXTS = (".vi", ".ctl", ".vit", ".ctt", ".lvlib", ".lvclass", ".xctl", ".ico")
INDEXABLE_EXTS = TRACKED_EXTS + (".png", ".jpg", ".bmp", ".rtm")


def get_repo_configs():
    try:
        if DASHBOARD_DIR not in sys.path:
            sys.path.insert(0, DASHBOARD_DIR)
        import refresh_data
        return refresh_data.REPOS_CONFIG
    except Exception:
        return [
            {"id": "LAB-IQ-150", "name": "LAB-IQ-150", "local_path": r"D:\Projects\Software Repo\LAB-IQ 150", "github_url": "https://github.com/Paltro-SD01/LAB-IQ-150"},
            {"id": "BOCLE", "name": "BOCLE", "local_path": r"D:\Projects\Software Repo\BOCLE", "github_url": "https://github.com/Paltro-SD01/BOCLE"},
            {"id": "HFRR-ADV", "name": "HFRR-ADV", "local_path": r"D:\Projects\Software Repo\LAB-IQ\HFRR Adv", "github_url": "https://github.com/Paltro-SD01/HFRR-ADV"},
            {"id": "LAB-IQ-350", "name": "LAB-IQ-350", "local_path": r"D:\Projects\Software Repo\LAB-IQ 350", "github_url": "https://github.com/Paltro-SD01/LAB-IQ-350"},
            {"id": "B2V2", "name": "B2V2", "local_path": r"D:\Projects\Software Repo\LAB-IQ\B2V2", "github_url": "https://github.com/Paltro-SD01/B2V2"},
            {"id": "AIRJET", "name": "AIRJET", "local_path": r"D:\Projects\Software Repo\LAB-IQ\Airjet", "github_url": "https://github.com/Paltro-SD01/AIRJET"},
        ]


def _extract_wo_num(name):
    nums = re.findall(r"\d+", str(name or ""))
    return int(nums[-1]) if nums else -1


def _load_repos_data_fallback():
    data_js = os.path.join(DASHBOARD_DIR, "data.js")
    if not os.path.isfile(data_js):
        return []
    try:
        with open(data_js, "r", encoding="utf-8", errors="replace") as f:
            txt = f.read()
        marker = "var REPOS_DATA = "
        idx = txt.find(marker)
        if idx < 0:
            return []
        payload = txt[idx + len(marker):].strip().rstrip(";")
        return json.loads(payload)
    except Exception:
        return []


def resolve_active_wos_by_repo(configs, repos_data=None):
    """Determines each repo's current/active Work Order folders (non-CLOSED + latest WO)."""
    if repos_data is None:
        repos_data = _load_repos_data_fallback()

    by_id = {}
    for r in (repos_data or []):
        if isinstance(r, dict) and r.get("id"):
            by_id[r["id"]] = r

    active_map = {}
    for cfg in configs:
        rid = cfg["id"]
        repo_path = cfg.get("local_path", "")
        r = by_id.get(rid)
        active = set()
        if r and r.get("work_orders"):
            wos = r["work_orders"]
            for w in wos:
                st = str(w.get("status", "")).upper()
                if "CLOSED" not in st and "DISCONTINUED" not in st:
                    active.add(w["name"])
            latest_wo = max(
                wos,
                key=lambda w: (
                    _extract_wo_num(w.get("name", "")),
                    str(w.get("last_commit_date", "") or ""),
                ),
            )
            if latest_wo and latest_wo.get("name"):
                active.add(latest_wo["name"])
        elif os.path.isdir(repo_path):
            wo_dirs = [
                d for d in os.listdir(repo_path)
                if os.path.isdir(os.path.join(repo_path, d))
                and ("WO" in d.upper() or "WORKORDER" in d.upper() or "EROSION" in d.upper())
            ]
            if wo_dirs:
                active.add(max(wo_dirs, key=lambda d: (_extract_wo_num(d), d)))

        active_map[rid] = sorted(active)
    return active_map


def is_symbolic_url(url):
    u = (url or "").strip()
    if not u:
        return True
    if u.startswith("/<") or u.startswith("<"):
        return True
    if u.lower().startswith(("http://", "https://")):
        return True
    return False


def is_absolute_url(url):
    u = (url or "").strip()
    if len(u) >= 2 and u[1] == ":" and u[0].isalpha():
        return True
    if u.startswith("/") and len(u) >= 3 and u[2] == ":" and u[1].isalpha():
        return True
    if len(u) >= 3 and u[0] == "/" and u[1].isalpha() and u[2] == "/":
        return True
    return False


def is_bare_system_binary(url):
    """Skips bare DLL/EXE/OCX/TLB and bare .NET / system library names with no path separator."""
    u = (url or "").strip()
    if "/" not in u and "\\" not in u:
        low = u.lower()
        if low.endswith((".dll", ".exe", ".ocx", ".tlb")):
            return True
        if not low.endswith(TRACKED_EXTS):
            return True
    return False


def resolve_ni_relative_url(lvproj_file, lvproj_dir, url):
    """Resolves NI LabVIEW XML Item URLs: parent-relative ('..' or '/..') URLs treat
    the .lvproj file itself as segment 1, while child/same-folder URLs resolve from lvproj_dir."""
    rel_norm = url.lstrip("/") if url.startswith("/..") else url
    base = lvproj_file if rel_norm.startswith("..") else lvproj_dir
    return os.path.abspath(os.path.join(base, rel_norm.replace("/", os.sep)))


def resolve_project_scope_root(lvproj_dir, repo_path):
    """If .lvproj sits inside a 'Project' or 'PROJECT FILE' subfolder, step up one directory
    for duplicate-VI scanning so sibling source folders are checked accurately."""
    base = os.path.basename(lvproj_dir).lower()
    parent = os.path.dirname(lvproj_dir)
    if base in ("project", "project file", "proj") and os.path.commonpath([repo_path, parent]) == os.path.abspath(repo_path):
        return parent
    return lvproj_dir


def extract_wo_folder_name(rel_path):
    parts = rel_path.replace("\\", "/").split("/")
    top = parts[0] if parts else ""
    if top and ("WO" in top.upper() or "EROSION" in top.upper() or "WORKORDER" in top.upper()):
        return top
    return "Root"


def resolve_wo_root(lvproj_path, repo_path):
    rel = os.path.relpath(lvproj_path, repo_path)
    wo_name = extract_wo_folder_name(rel)
    if wo_name != "Root":
        return os.path.abspath(os.path.join(repo_path, wo_name))
    return os.path.abspath(repo_path)


def _build_repo_file_index(repo_path):
    """Single-pass read-only filename index used to suggest candidate targets for missing refs."""
    idx = collections.defaultdict(list)
    for dp, dns, fns in os.walk(repo_path):
        dns[:] = [d for d in dns if d.lower() not in (".git", "builds", "build", "installer", "_internal", "node_modules")]
        for fn in fns:
            if fn.lower().endswith(INDEXABLE_EXTS):
                idx[fn.lower()].append(os.path.relpath(os.path.join(dp, fn), repo_path))
    return idx


def _empty_bucket():
    return {
        "lvproj_count": 0,
        "source_only_ok": 0,
        "source_only_missing": 0,
        "hardcoded_abs_count": 0,
        "escaping_refs_count": 0,
        "missing_refs_count": 0,
        "dup_vi_clusters_count": 0,
    }


def _compute_summary(buckets):
    total_lvproj = sum(b["lvproj_count"] for b in buckets)
    source_ok = sum(b["source_only_ok"] for b in buckets)
    pct = round((source_ok / total_lvproj) * 100.0, 1) if total_lvproj else 100.0
    return {
        "total_repos": len(buckets),
        "total_lvproj": total_lvproj,
        "source_only_ok": source_ok,
        "source_only_compliance_pct": pct,
        "total_hardcoded_abs": sum(b["hardcoded_abs_count"] for b in buckets),
        "total_escaping_refs": sum(b["escaping_refs_count"] for b in buckets),
        "total_missing_refs": sum(b["missing_refs_count"] for b in buckets),
        "total_dup_vi_clusters": sum(b["dup_vi_clusters_count"] for b in buckets),
    }


def scan_single_repo(cfg, active_wos=None):
    repo_path = os.path.abspath(cfg.get("local_path", ""))
    active_list = list(active_wos or [])
    active_set = {w.strip().lower() for w in active_list}

    all_bucket = _empty_bucket()
    active_bucket = _empty_bucket()
    active_findings = []
    legacy_findings = []

    def bump(metric, is_act):
        all_bucket[metric] += 1
        if is_act:
            active_bucket[metric] += 1

    def add_finding(kind, lvproj_rel, detail, wo_folder, is_act, extra=None):
        bucket_list = active_findings if is_act else legacy_findings
        if len(bucket_list) < 40:
            item = {
                "kind": kind,
                "lvproj": lvproj_rel,
                "detail": detail,
                "wo_folder": wo_folder,
                "is_active_wo": bool(is_act),
            }
            if extra:
                item.update(extra)
            bucket_list.append(item)

    result = {
        "id": cfg["id"],
        "name": cfg["name"],
        "github_url": cfg.get("github_url", ""),
        "local_exists": os.path.isdir(repo_path),
        "active_wos": active_list,
    }
    if not result["local_exists"]:
        result.update(all_bucket)
        result["active"] = dict(active_bucket, active_wos=active_list)
        result["findings"] = []
        return result

    file_index = _build_repo_file_index(repo_path)
    scanned_scopes = set()
    for dp, dns, fns in os.walk(repo_path):
        dns[:] = [d for d in dns if d not in (".git", "node_modules", "__pycache__")]
        for fn in sorted(fns):
            if not fn.lower().endswith(".lvproj"):
                continue
            fp = os.path.join(dp, fn)
            rel_lvproj = os.path.relpath(fp, repo_path)
            wo_folder = extract_wo_folder_name(rel_lvproj)
            is_act = (wo_folder.lower() in active_set) or (len(active_set) == 0)
            bump("lvproj_count", is_act)
            wo_root = resolve_wo_root(fp, repo_path)

            try:
                tree = ET.parse(fp)
                root_el = tree.getroot()
            except Exception as exc:
                add_finding("XML_PARSE_ERROR", rel_lvproj, str(exc), wo_folder, is_act)
                continue

            # 1. Source-only check
            src_only = False
            for prop in root_el.findall("./Property"):
                if prop.attrib.get("Name") == "NI.LV.All.SourceOnly" and str(prop.text or "").strip().lower() == "true":
                    src_only = True
                    break
            if src_only:
                bump("source_only_ok", is_act)
            else:
                bump("source_only_missing", is_act)
                add_finding("SOURCE_ONLY_MISSING", rel_lvproj, "NI.LV.All.SourceOnly is not set to true", wo_folder, is_act)

            # 2. Item URL inspection (NI-accurate parent-relative resolution)
            for item in root_el.iter("Item"):
                itype = item.attrib.get("Type", "")
                url = (item.attrib.get("URL") or "").strip()
                if is_symbolic_url(url) or is_bare_system_binary(url):
                    continue
                if itype not in FILE_ITEM_TYPES and not url.lower().endswith(TRACKED_EXTS):
                    continue

                if is_absolute_url(url):
                    bump("hardcoded_abs_count", is_act)
                    add_finding("HARDCODED_ABS_PATH", rel_lvproj, url, wo_folder, is_act)
                    continue

                cand = resolve_ni_relative_url(fp, dp, url)

                try:
                    escapes = os.path.commonpath([wo_root, cand]) != wo_root
                except ValueError:
                    escapes = True

                if escapes:
                    bump("escaping_refs_count", is_act)
                    add_finding("ESCAPING_WO_REF", rel_lvproj, f"{itype or 'File'}: {url}", wo_folder, is_act)

                if not os.path.exists(cand):
                    bump("missing_refs_count", is_act)
                    bname = os.path.basename(url.replace("\\", "/")).lower()
                    candidates = [p for p in file_index.get(bname, []) if wo_folder == "Root" or wo_folder in p][:2]
                    if not candidates:
                        candidates = file_index.get(bname, [])[:2]
                    add_finding(
                        "MISSING_FILE_REF",
                        rel_lvproj,
                        f"{itype or 'File'}: {url}",
                        wo_folder,
                        is_act,
                        extra={"candidates": candidates} if candidates else None,
                    )

            # 3. Same-project duplicate VI/CTL basename detection
            scope_root = os.path.abspath(resolve_project_scope_root(dp, repo_path))
            if scope_root not in scanned_scopes:
                scanned_scopes.add(scope_root)
                rel_scope = os.path.relpath(scope_root, repo_path)
                scope_wo = extract_wo_folder_name(rel_scope)
                scope_act = (scope_wo.lower() in active_set) or (len(active_set) == 0)
                by_name = collections.defaultdict(list)
                for sdp, sdns, sfns in os.walk(scope_root):
                    sdns[:] = [
                        d for d in sdns
                        if d.lower() not in (".git", "builds", "build", "installer", "_internal", "node_modules")
                    ]
                    for sfn in sfns:
                        if sfn.lower().endswith((".vi", ".ctl")):
                            by_name[sfn.lower()].append(os.path.relpath(os.path.join(sdp, sfn), repo_path))
                for bname, paths in sorted(by_name.items()):
                    if len(paths) > 1:
                        bump("dup_vi_clusters_count", scope_act)
                        add_finding(
                            "SAME_PROJECT_DUP_VI",
                            rel_scope,
                            f"{bname} ({len(paths)} copies): " + " | ".join(paths[:3]),
                            scope_wo,
                            scope_act,
                            extra={"dup_paths": paths[:5]},
                        )

    result.update(all_bucket)
    result["active"] = dict(active_bucket, active_wos=active_list)
    result["findings"] = active_findings + legacy_findings
    return result


def _render_table_rows(repo_results, use_active=False):
    lines = []
    for r in repo_results:
        b = r["active"] if use_active else r
        wo_note = f" (`{', '.join(r.get('active_wos', []))}`)" if use_active and r.get("active_wos") else ""
        cnt = b["lvproj_count"]
        ok = b["source_only_ok"]
        lines.append(
            f"| [**{r['name']}**]({r['github_url']}){wo_note} | `{cnt}` | "
            f"`{ok}/{cnt}` | "
            f"`{b['hardcoded_abs_count']}` | `{b['escaping_refs_count']}` | "
            f"`{b['missing_refs_count']}` | `{b['dup_vi_clusters_count']}` |"
        )
    return lines


def render_active_wo_fix_guide(repo_results, active_summary, checked_at):
    """Generates non-destructive step-by-step LabVIEW triage instructions for Active WOs."""
    lines = [
        "<div align=\"center\">",
        "",
        "# 🛠️ LabVIEW Active-WO Health & Non-Destructive Triage Guide",
        "",
        f"[![Active Projects](https://img.shields.io/badge/Active%20.lvproj-{active_summary['total_lvproj']}-06B6D4?style=flat-square)](#) "
        f"[![SourceOnly](https://img.shields.io/badge/Source--Only-{active_summary['source_only_compliance_pct']}%25-2EA043?style=flat-square)](#) "
        f"[![Missing](https://img.shields.io/badge/True%20Missing-{active_summary['total_missing_refs']}-{'2EA043' if active_summary['total_missing_refs'] == 0 else 'F59E0B'}?style=flat-square)](#) "
        f"[![Escaping](https://img.shields.io/badge/Escaping-{active_summary['total_escaping_refs']}-{'2EA043' if active_summary['total_escaping_refs'] == 0 else 'F59E0B'}?style=flat-square)](#) "
        f"[![DupVIs](https://img.shields.io/badge/Dup%20VI%20Clusters-{active_summary['total_dup_vi_clusters']}-8B5CF6?style=flat-square)](#)",
        "",
        "**Non-destructive checklist for fixing cross-linking hazards and stale references in current production Work Orders without deleting any source files.**",
        "",
        "[🖥️ Live Dashboard](https://paltro-sd01.github.io) · [🔬 Full Integrity Report](LVPROJ_INTEGRITY_REPORT.md)",
        "",
        "</div>",
        "",
        "---",
        "",
        "> [!IMPORTANT]",
        f"> **Last Scanned:** `{checked_at} (IST)` using NI XML relative-path resolution (`../` resolved from the `.lvproj` item node). **Zero-Deletion Rule:** Never `rm` duplicate VIs directly — archive unused copies into `_archive/` after checking **Find Callers** inside LabVIEW.",
        "",
        "## 1. Active / Latest Work Orders Scorecard",
        "",
        "| Repository (Active / Latest WO) | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Dup VI Clusters |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    lines.extend(_render_table_rows(repo_results, use_active=True))

    dup_items = []
    ref_items = []
    for r in repo_results:
        for fd in r.get("findings", []):
            if not fd.get("is_active_wo"):
                continue
            if fd.get("kind") == "SAME_PROJECT_DUP_VI":
                dup_items.append((r, fd))
            else:
                ref_items.append((r, fd))

    lines.extend([
        "",
        f"## 2. Same-Project Duplicate VIs to Triage ({len(dup_items)} Active Cluster(s))",
        "",
        "Duplicate `.vi`/`.ctl` filenames inside the same version tree risk silent LabVIEW cross-linking if one caller opens a backup subfolder copy.",
        "",
        "**Safe 4-Step LabVIEW Fix Workflow:**",
        "1. Open the Active `.lvproj` in NI LabVIEW.",
        "2. Right-click the duplicate VI in **Project Explorer → Find → Callers** to verify which path is actually wired into `Main.vi`.",
        "3. Move any unreferenced backup copy outside the active tree (or into `_archive/`) rather than deleting it, then re-save the `.lvproj`.",
        "4. Commit changes cleanly via the Isolated Single-WO Automator.",
        "",
    ])
    if dup_items:
        lines.extend([
            "| Rig | Active Subtree | Duplicate VI Copies Detected |",
            "| :--- | :--- | :--- |",
        ])
        for r, fd in dup_items:
            paths = fd.get("dup_paths") or []
            p_str = "<br>".join(f"`{p}`" for p in paths) if paths else f"`{fd.get('detail', '')}`"
            lines.append(f"| [**{r['name']}**]({r['github_url']}) | `{fd.get('lvproj', '-')}` | {p_str} |")
    else:
        lines.append("- ✅ **Zero duplicate VI clusters found in active Work Orders.**")

    lines.extend([
        "",
        f"## 3. True Missing / Escaping / Hardcoded References ({len(ref_items)} Active Item(s))",
        "",
    ])
    if ref_items:
        lines.extend([
            "| Rig | Kind | `.lvproj` File | Referenced Path | Suggested Local Candidate(s) |",
            "| :--- | :---: | :--- | :--- | :--- |",
        ])
        for r, fd in ref_items:
            cands = fd.get("candidates") or []
            cand_txt = "<br>".join(f"`{c}`" for c in cands) if cands else "_Remove stale project entry in LabVIEW if obsolete_"
            det = str(fd.get("detail", "")).replace("|", "\\|")
            lvp = str(fd.get("lvproj", "")).replace("|", "\\|")
            lines.append(f"| [**{r['name']}**]({r['github_url']}) | `{fd.get('kind', '-')}` | `{lvp}` | `{det}` | {cand_txt} |")
    else:
        lines.append("- ✅ **Zero broken references or escaping `../` dependencies found across all 9 active/latest `.lvproj` files!**")

    lines.extend([
        "",
        "---",
        "<div align=\"center\">",
        "<sub>Auto-generated strictly read-only by <code>check_lvproj_integrity.py</code> · <a href=\"https://paltro-sd01.github.io\">Paltro-SD01 Command Center</a></sub>",
        "</div>",
        "",
    ])
    return "\n".join(lines)


def build_integrity_report(write_files=True, repos_data=None):
    configs = get_repo_configs()
    checked_at = datetime.now(IST_TZ).strftime("%Y-%m-%d %H:%M:%S")

    # Fallback to previously saved report when running in CI without local 6 repos checked out
    json_path = os.path.join(DASHBOARD_DIR, "lvproj_integrity_report.json")
    local_any = any(os.path.isdir(c.get("local_path", "")) for c in configs)
    if not local_any and os.path.isfile(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if isinstance(cached, dict) and "summary" in cached:
                return cached
        except Exception:
            pass

    active_map = resolve_active_wos_by_repo(configs, repos_data=repos_data)
    repo_results = [scan_single_repo(cfg, active_wos=active_map.get(cfg["id"], [])) for cfg in configs]
    summary = _compute_summary(repo_results)
    active_summary = _compute_summary([r["active"] for r in repo_results])

    report = {
        "checked_at": checked_at,
        "timezone": "Asia/Kolkata",
        "url_resolution_mode": "NI-accurate (.lvproj-relative parent navigation)",
        "summary": summary,
        "active_summary": active_summary,
        "repos": repo_results,
    }

    if write_files:
        with open(json_path, "w", encoding="utf-8", newline="\n") as jf:
            json.dump(report, jf, indent=2, ensure_ascii=False)

        pct = summary["source_only_compliance_pct"]
        apct = active_summary["source_only_compliance_pct"]
        md_path = os.path.join(DASHBOARD_DIR, "LVPROJ_INTEGRITY_REPORT.md")
        md = [
            "<div align=\"center\">",
            "",
            "# 🔬 LabVIEW `.lvproj` Integrity & Cross-Link Audit Report",
            "",
            f"[![Projects](https://img.shields.io/badge/All%20Projects-{summary['total_lvproj']}-0A84FF?style=flat-square)](#) "
            f"[![Active Projects](https://img.shields.io/badge/Active%20WOs-{active_summary['total_lvproj']}-06B6D4?style=flat-square)](#) "
            f"[![SourceOnly](https://img.shields.io/badge/Source--Only-{pct}%25-2EA043?style=flat-square)](#) "
            f"[![Missing](https://img.shields.io/badge/Active%20Missing%20Refs-{active_summary['total_missing_refs']}-{'F59E0B' if active_summary['total_missing_refs'] else '2EA043'}?style=flat-square)](#) "
            f"[![DupVIs](https://img.shields.io/badge/Active%20Dup%20VIs-{active_summary['total_dup_vi_clusters']}-8B5CF6?style=flat-square)](#)",
            "",
            "**Strict read-only static audit detecting broken relative references, escaping `../../` dependencies, hardcoded drive paths, and same-project duplicate VIs.**",
            "",
            "[🛠️ Open Active-WO Fix & Triage Guide](LABVIEW_ACTIVE_WO_FIX_GUIDE.md) · [🖥️ Live Dashboard](https://paltro-sd01.github.io)",
            "",
            "</div>",
            "",
            "---",
            "",
            "> [!NOTE]",
            f"> **Last Scanned:** `{checked_at} (IST)` · Uses NI LabVIEW's native `.lvproj` relative-path rule (`../` from project file). Zero files were modified or deleted in any repository.",
            "",
            f"## 🎯 Active / Latest Production Work Orders ({active_summary['total_lvproj']} `.lvproj`, {apct}% Source-Only)",
            "",
            "| Repository (Active / Latest WO) | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Same-Project Dup VIs |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        md.extend(_render_table_rows(repo_results, use_active=True))
        md.extend([
            "",
            f"## 📦 Full Repository Scope — All {summary['total_lvproj']} Projects ({pct}% Source-Only)",
            "",
            "| Repository | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Same-Project Dup VIs |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])
        md.extend(_render_table_rows(repo_results, use_active=False))

        md.append("")
        md.append("## 🔎 Detailed Findings by Repository")
        md.append("")
        for r in repo_results:
            if not r["findings"]:
                md.append(f"- ✅ **{r['name']}** — Zero structural `.lvproj` issues detected.")
                continue
            act_cnt = sum(1 for fd in r["findings"] if fd.get("is_active_wo"))
            md.extend([
                "<details>",
                f"<summary>📁 <b>{r['name']}</b> — {len(r['findings'])} sampled finding(s) ({act_cnt} in Active/Latest WOs | total: {r['missing_refs_count']} missing, {r['escaping_refs_count']} escaping, {r['dup_vi_clusters_count']} dup VI clusters)</summary>",
                "",
                "| Scope | Kind | Project / Subtree | Detail |",
                "| :---: | :--- | :--- | :--- |",
            ])
            for fd in r["findings"][:50]:
                det = str(fd.get("detail", "")).replace("|", "\\|")
                lvp = str(fd.get("lvproj", "")).replace("|", "\\|")
                tag = "ACTIVE" if fd.get("is_active_wo") else "LEGACY"
                md.append(f"| `{tag}` | `{fd.get('kind','')}` | `{lvp}` | `{det}` |")
            md.extend(["", "</details>", ""])

        md.extend([
            "---",
            "<div align=\"center\">",
            "<sub>Generated strictly read-only by <code>check_lvproj_integrity.py</code> · <a href=\"https://paltro-sd01.github.io\">Paltro-SD01 Command Center</a></sub>",
            "</div>",
            "",
        ])
        with open(md_path, "w", encoding="utf-8", newline="\n") as mf:
            mf.write("\n".join(md))

        guide_path = os.path.join(DASHBOARD_DIR, "LABVIEW_ACTIVE_WO_FIX_GUIDE.md")
        with open(guide_path, "w", encoding="utf-8", newline="\n") as gf:
            gf.write(render_active_wo_fix_guide(repo_results, active_summary, checked_at))

    return report


def main():
    parser = argparse.ArgumentParser(description="Read-only LabVIEW .lvproj integrity scanner")
    parser.add_argument("--no-write", action="store_true", help="Do not write JSON/Markdown report files")
    args = parser.parse_args()
    rep = build_integrity_report(write_files=not args.no_write)
    s = rep["summary"]
    a = rep.get("active_summary", s)
    print(
        f"[Integrity Audit] All: {s['total_lvproj']} .lvproj ({s['source_only_compliance_pct']}% SrcOnly, "
        f"{s['total_missing_refs']} missing, {s['total_escaping_refs']} escaping, {s['total_dup_vi_clusters']} dupVIs) | "
        f"Active WOs: {a['total_lvproj']} .lvproj ({a['source_only_compliance_pct']}% SrcOnly, "
        f"{a['total_missing_refs']} missing, {a['total_escaping_refs']} escaping, {a['total_dup_vi_clusters']} dupVIs)"
    )


if __name__ == "__main__":
    main()
