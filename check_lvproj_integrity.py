#!/usr/bin/env python3
"""
Paltro-SD01 | Non-Destructive LabVIEW .lvproj Integrity & Cross-Link Scanner

Strictly READ-ONLY across all 6 Software Department repositories:
  1. Verifies NI.LV.All.SourceOnly (Separate Compiled Code) compliance per .lvproj
  2. Flags hardcoded absolute drive paths (C:\, D:\) in project XML
  3. Flags escaping relative paths (../../) that leave the Work Order folder
  4. Flags missing VI / CTL / LVLIB / LVCLASS references on disk
  5. Detects duplicate .vi/.ctl filenames inside the SAME project version subtree
     (classic LabVIEW cross-linking hazard)

Outputs lvproj_integrity_report.json and LVPROJ_INTEGRITY_REPORT.md.
"""
import os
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
        # e.g. /C/Users/...
        return True
    return False


def is_bare_system_binary(url):
    u = (url or "").strip()
    if "/" not in u and "\\" not in u and u.lower().endswith((".dll", ".exe", ".ocx", ".tlb")):
        return True
    return False


def resolve_project_scope_root(lvproj_dir, repo_path):
    """If .lvproj sits inside a 'Project' or 'PROJECT FILE' subfolder, step up one directory
    for duplicate-VI scanning so sibling source folders are checked accurately."""
    base = os.path.basename(lvproj_dir).lower()
    parent = os.path.dirname(lvproj_dir)
    if base in ("project", "project file", "proj") and os.path.commonpath([repo_path, parent]) == os.path.abspath(repo_path):
        return parent
    return lvproj_dir


def resolve_wo_root(lvproj_path, repo_path):
    rel = os.path.relpath(lvproj_path, repo_path)
    top = rel.split(os.sep)[0] if rel else ""
    if top and ("WO" in top.upper() or "EROSION" in top.upper() or "WORKORDER" in top.upper()):
        return os.path.abspath(os.path.join(repo_path, top))
    return os.path.abspath(repo_path)


def scan_single_repo(cfg):
    repo_path = os.path.abspath(cfg.get("local_path", ""))
    result = {
        "id": cfg["id"],
        "name": cfg["name"],
        "github_url": cfg.get("github_url", ""),
        "local_exists": os.path.isdir(repo_path),
        "lvproj_count": 0,
        "source_only_ok": 0,
        "source_only_missing": 0,
        "hardcoded_abs_count": 0,
        "escaping_refs_count": 0,
        "missing_refs_count": 0,
        "dup_vi_clusters_count": 0,
        "findings": [],
    }
    if not result["local_exists"]:
        return result

    scanned_scopes = set()
    for dp, dns, fns in os.walk(repo_path):
        dns[:] = [d for d in dns if d not in (".git", "node_modules", "__pycache__")]
        for fn in sorted(fns):
            if not fn.lower().endswith(".lvproj"):
                continue
            fp = os.path.join(dp, fn)
            rel_lvproj = os.path.relpath(fp, repo_path)
            result["lvproj_count"] += 1
            wo_root = resolve_wo_root(fp, repo_path)

            try:
                tree = ET.parse(fp)
                root_el = tree.getroot()
            except Exception as exc:
                result["findings"].append({
                    "kind": "XML_PARSE_ERROR",
                    "lvproj": rel_lvproj,
                    "detail": str(exc),
                })
                continue

            # 1. Source-only check
            src_only = False
            for prop in root_el.findall("./Property"):
                if prop.attrib.get("Name") == "NI.LV.All.SourceOnly" and str(prop.text or "").strip().lower() == "true":
                    src_only = True
                    break
            if src_only:
                result["source_only_ok"] += 1
            else:
                result["source_only_missing"] += 1
                result["findings"].append({
                    "kind": "SOURCE_ONLY_MISSING",
                    "lvproj": rel_lvproj,
                    "detail": "NI.LV.All.SourceOnly is not set to true",
                })

            # 2. Item URL inspection (absolute paths, escaping relative paths, missing refs)
            for item in root_el.iter("Item"):
                itype = item.attrib.get("Type", "")
                url = (item.attrib.get("URL") or "").strip()
                if is_symbolic_url(url) or is_bare_system_binary(url):
                    continue
                if itype not in FILE_ITEM_TYPES and not url.lower().endswith(TRACKED_EXTS):
                    continue

                if is_absolute_url(url):
                    result["hardcoded_abs_count"] += 1
                    if len(result["findings"]) < 60:
                        result["findings"].append({
                            "kind": "HARDCODED_ABS_PATH",
                            "lvproj": rel_lvproj,
                            "detail": url,
                        })
                    continue

                rel_norm = url.lstrip("/") if url.startswith("/..") else url
                cand = os.path.abspath(os.path.join(dp, rel_norm.replace("/", os.sep)))

                # Check if path escapes the enclosing Work Order root
                try:
                    escapes = os.path.commonpath([wo_root, cand]) != wo_root
                except ValueError:
                    escapes = True

                if escapes:
                    result["escaping_refs_count"] += 1
                    if len(result["findings"]) < 60:
                        result["findings"].append({
                            "kind": "ESCAPING_WO_REF",
                            "lvproj": rel_lvproj,
                            "detail": f"{itype or 'File'}: {url}",
                        })

                if not os.path.exists(cand):
                    result["missing_refs_count"] += 1
                    if len(result["findings"]) < 60:
                        result["findings"].append({
                            "kind": "MISSING_FILE_REF",
                            "lvproj": rel_lvproj,
                            "detail": f"{itype or 'File'}: {url}",
                        })

            # 3. Same-project duplicate VI/CTL basename detection
            scope_root = os.path.abspath(resolve_project_scope_root(dp, repo_path))
            if scope_root not in scanned_scopes:
                scanned_scopes.add(scope_root)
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
                        result["dup_vi_clusters_count"] += 1
                        if len(result["findings"]) < 60:
                            result["findings"].append({
                                "kind": "SAME_PROJECT_DUP_VI",
                                "lvproj": os.path.relpath(scope_root, repo_path),
                                "detail": f"{bname} ({len(paths)} copies): " + " | ".join(paths[:3]),
                            })

    return result


def build_integrity_report(write_files=True):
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

    repo_results = [scan_single_repo(cfg) for cfg in configs]
    total_lvproj = sum(r["lvproj_count"] for r in repo_results)
    source_ok = sum(r["source_only_ok"] for r in repo_results)
    pct = round((source_ok / total_lvproj) * 100.0, 1) if total_lvproj else 100.0

    summary = {
        "total_repos": len(repo_results),
        "total_lvproj": total_lvproj,
        "source_only_ok": source_ok,
        "source_only_compliance_pct": pct,
        "total_hardcoded_abs": sum(r["hardcoded_abs_count"] for r in repo_results),
        "total_escaping_refs": sum(r["escaping_refs_count"] for r in repo_results),
        "total_missing_refs": sum(r["missing_refs_count"] for r in repo_results),
        "total_dup_vi_clusters": sum(r["dup_vi_clusters_count"] for r in repo_results),
    }

    report = {
        "checked_at": checked_at,
        "timezone": "Asia/Kolkata",
        "summary": summary,
        "repos": repo_results,
    }

    if write_files:
        with open(json_path, "w", encoding="utf-8", newline="\n") as jf:
            json.dump(report, jf, indent=2, ensure_ascii=False)

        md_path = os.path.join(DASHBOARD_DIR, "LVPROJ_INTEGRITY_REPORT.md")
        md = [
            "<div align=\"center\">",
            "",
            "# 🔬 LabVIEW `.lvproj` Integrity & Cross-Link Audit Report",
            "",
            f"[![Projects](https://img.shields.io/badge/Projects%20Scanned-{total_lvproj}-0A84FF?style=flat-square)](#) "
            f"[![SourceOnly](https://img.shields.io/badge/Source--Only-{pct}%25-2EA043?style=flat-square)](#) "
            f"[![Missing](https://img.shields.io/badge/Missing%20Refs-{summary['total_missing_refs']}-{'F59E0B' if summary['total_missing_refs'] else '2EA043'}?style=flat-square)](#) "
            f"[![Escaping](https://img.shields.io/badge/Escaping%20Paths-{summary['total_escaping_refs']}-{'F59E0B' if summary['total_escaping_refs'] else '2EA043'}?style=flat-square)](#) "
            f"[![DupVIs](https://img.shields.io/badge/Dup%20VI%20Clusters-{summary['total_dup_vi_clusters']}-8B5CF6?style=flat-square)](#)",
            "",
            "**Strict read-only static audit detecting broken relative references, escaping `../../` dependencies, hardcoded drive paths, and same-project duplicate VIs.**",
            "",
            "</div>",
            "",
            "---",
            "",
            f"> [!NOTE]",
            f"> **Last Scanned:** `{checked_at} (IST)` · Zero files were modified or deleted in any LabVIEW repository.",
            "",
            "| Repository | `.lvproj` Count | Source-Only OK | Hardcoded Paths | Escaping `../` Refs | Missing File Refs | Same-Project Dup VIs |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        for r in repo_results:
            md.append(
                f"| [**{r['name']}**]({r['github_url']}) | `{r['lvproj_count']}` | "
                f"`{r['source_only_ok']}/{r['lvproj_count']}` | "
                f"`{r['hardcoded_abs_count']}` | `{r['escaping_refs_count']}` | "
                f"`{r['missing_refs_count']}` | `{r['dup_vi_clusters_count']}` |"
            )

        md.append("")
        md.append("## 🔎 Detailed Findings by Repository")
        md.append("")
        for r in repo_results:
            if not r["findings"]:
                md.append(f"- ✅ **{r['name']}** — Zero structural `.lvproj` issues detected.")
                continue
            md.extend([
                "<details>",
                f"<summary>📁 <b>{r['name']}</b> — {len(r['findings'])} sampled finding(s) ({r['missing_refs_count']} missing refs, {r['escaping_refs_count']} escaping refs, {r['dup_vi_clusters_count']} dup VI clusters)</summary>",
                "",
                "| Kind | Project / Scope | Detail |",
                "| :--- | :--- | :--- |",
            ])
            for fd in r["findings"][:40]:
                det = str(fd.get("detail", "")).replace("|", "\\|")
                lvp = str(fd.get("lvproj", "")).replace("|", "\\|")
                md.append(f"| `{fd.get('kind','')}` | `{lvp}` | `{det}` |")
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

    return report


def main():
    parser = argparse.ArgumentParser(description="Read-only LabVIEW .lvproj integrity scanner")
    parser.add_argument("--no-write", action="store_true", help="Do not write JSON/Markdown report files")
    args = parser.parse_args()
    rep = build_integrity_report(write_files=not args.no_write)
    s = rep["summary"]
    print(
        f"[Integrity Audit] Scanned {s['total_lvproj']} .lvproj across {s['total_repos']} repos | "
        f"Source-Only: {s['source_only_ok']}/{s['total_lvproj']} ({s['source_only_compliance_pct']}%) | "
        f"Missing Refs: {s['total_missing_refs']} | Escaping: {s['total_escaping_refs']} | "
        f"Dup VI Clusters: {s['total_dup_vi_clusters']}"
    )


if __name__ == "__main__":
    main()
