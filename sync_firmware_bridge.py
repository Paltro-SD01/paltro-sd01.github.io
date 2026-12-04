#!/usr/bin/env python3
"""
Paltro-SD01 | Multi-Department Software <-> Firmware <-> OTA Sync Bridge

Cross-checks linked Software <-> Firmware releases in team_ecosystem.json against:
  1. Firmware Department Registry (team_ecosystem.json -> firmware_releases)
  2. Live LabVIEW OTA Manifests (releases/version.json -> required_firmware)
  3. Optional GitHub Releases / Tags API for Firmware Dept repos (when created)

Never modifies or deletes any repository files; outputs audit state into
team_ecosystem.json ('firmware_bridge_audit') and TEAM_ECOSYSTEM_AND_RELEASES.md.
"""
import os
import sys
import json
import argparse
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
IST_TZ = timezone(timedelta(hours=5, minutes=30))


def _gh_get_json(url, token=""):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Paltro-SD01-Firmware-Bridge/1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def query_github_firmware_repo(fw_repo, token=""):
    slug = (fw_repo or "").strip().strip("/")
    if not slug or "/" not in slug:
        return "UNCONFIGURED", ""
    try:
        rel = _gh_get_json(f"https://api.github.com/repos/{slug}/releases/latest", token=token)
        tag = str(rel.get("tag_name", "")).strip()
        if tag:
            return "LIVE_SYNCED", tag
    except urllib.error.HTTPError as he:
        if he.code == 404:
            # Try repository existence + tags fallback
            try:
                tags = _gh_get_json(f"https://api.github.com/repos/{slug}/tags?per_page=3", token=token)
                if isinstance(tags, list) and tags:
                    return "LIVE_SYNCED", str(tags[0].get("name", ""))
                return "REPO_EXISTS_NO_TAGS", ""
            except urllib.error.HTTPError as he2:
                if he2.code == 404:
                    return "PENDING_GITHUB_REPO", ""
        return f"HTTP_{he.code}", ""
    except Exception:
        return "LOCAL_REGISTRY", ""
    return "LOCAL_REGISTRY", ""


def render_ecosystem_markdown(eco):
    now_str = eco.get("updated_at") or datetime.now(IST_TZ).strftime("%Y-%m-%d %H:%M:%S")
    audit = eco.get("firmware_bridge_audit", {})
    md = [
        "<div align=\"center\">",
        "",
        "# 🌐 Paltro-SD01 — Multi-PC Team Roster & Cross-Department Release Matrix",
        "",
        f"[![Links](https://img.shields.io/badge/Linked%20Releases-{len(eco.get('release_links', []))}-0A84FF?style=flat-square)](#) "
        f"[![Firmware Alignment](https://img.shields.io/badge/In%20Sync-{audit.get('in_sync_count', 0)}/{audit.get('total_links', 0)}-{'2EA043' if audit.get('drift_count', 0) == 0 else 'F59E0B'}?style=flat-square)](#) "
        f"[![Roster](https://img.shields.io/badge/Engineers-{len(eco.get('team_roster', []))}-8B5CF6?style=flat-square)](https://paltro-sd01.github.io)",
        "",
        "**Departments Covered:** Software Dept (`SW`) · Firmware Dept (`FW`) · Electronics/Hardware (`HW`) · Rig QA (`QA`)",
        "",
        "</div>",
        "",
        "---",
        "",
        f"> [!NOTE]",
        f"> **Last Updated:** `{now_str} (IST)` · **Bridge Audit:** `{audit.get('in_sync_count', 0)}` aligned · `{audit.get('drift_count', 0)}` FW/OTA drift notice(s).",
        "",
        "## 👨‍💻 Active Engineering Team & Workstation Roster",
        "",
        "| ID | Engineer Name | Role | Department | Workstation PC | Local Repo Root | Active Repo / WO | Status |",
        "| :---: | :--- | :--- | :---: | :---: | :--- | :---: | :---: |",
    ]
    for m in eco.get("team_roster", []):
        md.append(
            f"| `{m.get('id','-')}` | **{m.get('name','-')}** | {m.get('role','-')} | `{m.get('department','-')}` | "
            f"`{m.get('pc_name','-')}` | `{m.get('repo_root','-')}` | `{m.get('active_repo','-')} / {m.get('active_wo','-')}` | `{m.get('status','ONLINE')}` |"
        )

    md.extend([
        "",
        "## 🔗 Cross-Department Linked Release Matrix (Software Release ↔ Firmware Release)",
        "",
        "| Link ID | Rig / Platform | Software Work Order | SW Version | Linked Firmware Repo | Firmware Version | HW / PCB Rev | Compatibility | Verified By | Notes |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |",
    ])
    for l in eco.get("release_links", []):
        md.append(
            f"| `{l.get('link_id','-')}` | **{l.get('rig','-')}** | `{l.get('sw_wo','-')}` | `{l.get('sw_version','-')}` | "
            f"`{l.get('fw_id','-')}` | **`{l.get('fw_version','-')}`** | `{l.get('hw_revision','-')}` | "
            f"`{l.get('compatibility','VERIFIED')}` | {l.get('verified_by','-')} | {l.get('notes','-')} |"
        )

    if audit.get("items"):
        md.extend([
            "",
            "## 🧭 Software ↔ Firmware ↔ OTA Alignment Audit",
            "",
            "| Link ID | Rig | SW Work Order | Matrix FW | Registry Latest FW | OTA Required FW | Alignment Status | Notes |",
            "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        ])
        for it in audit["items"]:
            st_lbl = "✅ IN SYNC" if it["status"] == "IN_SYNC" else "⚠️ FW DRIFT"
            md.append(
                f"| `{it['link_id']}` | **{it['rig']}** | `{it['sw_wo']}` ({it['sw_version']}) | "
                f"`{it['linked_fw']}` | `{it['registry_fw'] or '-'}` | `{it['ota_fw'] or '-'}` | "
                f"`{st_lbl}` | {it['note']} |"
            )

    md.extend([
        "",
        "## 🔌 Firmware Department Releases Registry",
        "",
        "| Firmware ID | Target Rig | MCU / Controller | Firmware Version | GitHub Repo / Sync | Protocol | Checksum | Status | Release Notes |",
        "| :---: | :---: | :--- | :---: | :--- | :--- | :---: | :---: | :--- |",
    ])
    for fw in eco.get("firmware_releases", []):
        gh_state = fw.get("github_sync_status") or "LOCAL_REGISTRY"
        gh_repo = fw.get("fw_repo") or "-"
        md.append(
            f"| `{fw.get('id','-')}` | **{fw.get('rig','-')}** | {fw.get('mcu_target','-')} | **`{fw.get('version','-')}`** | "
            f"`{gh_repo}` (`{gh_state}`) | `{fw.get('protocol','-')}` | `{fw.get('checksum','-')}` | "
            f"`{fw.get('status','RELEASED')}` | {fw.get('notes','-')} |"
        )

    return "\n".join(md) + "\n"


def run_firmware_bridge(write_files=True, eco_dict=None, check_github=True):
    eco_path = os.path.join(DASHBOARD_DIR, "team_ecosystem.json")
    ota_path = os.path.join(DASHBOARD_DIR, "releases", "version.json")

    if eco_dict is not None:
        eco = eco_dict
    else:
        with open(eco_path, "r", encoding="utf-8") as ef:
            eco = json.load(ef)

    try:
        with open(ota_path, "r", encoding="utf-8") as of:
            ota = json.load(of)
    except Exception:
        ota = {"rigs": {}}

    token = (os.environ.get("PALTRO_SYNC_PAT") or os.environ.get("GH_TOKEN") or "").strip()
    ota_rigs = ota.get("rigs", {}) if isinstance(ota, dict) else {}

    fw_by_rig = {}
    fw_by_id = {}
    for fw in eco.get("firmware_releases", []):
        if check_github and fw.get("fw_repo"):
            sync_st, live_tag = query_github_firmware_repo(fw["fw_repo"], token=token)
            fw["github_sync_status"] = sync_st
            if live_tag:
                fw["latest_github_tag"] = live_tag
        elif "github_sync_status" not in fw:
            fw["github_sync_status"] = "LOCAL_REGISTRY"
        fw_by_rig[fw.get("rig", "")] = fw
        fw_by_id[fw.get("id", "")] = fw

    audit_items = []
    in_sync_count = 0
    drift_count = 0
    for lnk in eco.get("release_links", []):
        rig = lnk.get("rig", "")
        linked_fw = str(lnk.get("fw_version", "")).strip()
        reg_fw_obj = fw_by_id.get(lnk.get("fw_id", "")) or fw_by_rig.get(rig) or {}
        registry_fw = str(reg_fw_obj.get("version", "")).strip()
        ota_obj = ota_rigs.get(rig, {})
        ota_fw = str(ota_obj.get("required_firmware", "")).strip()
        ota_wo = str(ota_obj.get("work_order", "")).strip()

        notes = []
        reg_ok = (not registry_fw) or (linked_fw == registry_fw)
        if not reg_ok:
            notes.append(f"Registry has {registry_fw}")

        # Compare OTA required_firmware if link matches OTA Work Order, OR always surface rig-level mismatch clearly
        ota_ok = (not ota_fw) or (linked_fw == ota_fw)
        if not ota_ok:
            wo_tag = f" ({ota_wo})" if ota_wo else ""
            notes.append(f"OTA manifest{wo_tag} requires {ota_fw}")

        is_ok = reg_ok and ota_ok
        if is_ok:
            in_sync_count += 1
            note_txt = "Aligned across Matrix, Firmware Registry & OTA manifest"
        else:
            drift_count += 1
            note_txt = "; ".join(notes)

        status = "IN_SYNC" if is_ok else "FW_DRIFT"
        lnk["ota_sync_status"] = status
        lnk["ota_required_fw"] = ota_fw
        audit_items.append({
            "link_id": lnk.get("link_id", ""),
            "rig": rig,
            "sw_wo": lnk.get("sw_wo", ""),
            "sw_version": lnk.get("sw_version", ""),
            "linked_fw": linked_fw,
            "registry_fw": registry_fw,
            "ota_fw": ota_fw,
            "ota_wo": ota_wo,
            "status": status,
            "note": note_txt,
        })

    prev_audit = eco.get("firmware_bridge_audit") if isinstance(eco.get("firmware_bridge_audit"), dict) else {}
    same_items = (
        prev_audit.get("items") == audit_items
        and prev_audit.get("in_sync_count") == in_sync_count
        and prev_audit.get("drift_count") == drift_count
        and prev_audit.get("checked_at")
    )
    checked_at = prev_audit["checked_at"] if same_items else datetime.now(IST_TZ).strftime("%Y-%m-%d %H:%M:%S")

    eco["firmware_bridge_audit"] = {
        "checked_at": checked_at,
        "timezone": "Asia/Kolkata",
        "total_links": len(audit_items),
        "in_sync_count": in_sync_count,
        "drift_count": drift_count,
        "items": audit_items,
    }

    if write_files:
        with open(eco_path, "w", encoding="utf-8", newline="\n") as ef:
            json.dump(eco, ef, indent=2, ensure_ascii=False)
        md_txt = render_ecosystem_markdown(eco)
        with open(os.path.join(DASHBOARD_DIR, "TEAM_ECOSYSTEM_AND_RELEASES.md"), "w", encoding="utf-8", newline="\n") as mf:
            mf.write(md_txt)

    return eco


def main():
    parser = argparse.ArgumentParser(description="Sync Software <-> Firmware <-> OTA alignment")
    parser.add_argument("--no-github", action="store_true", help="Skip GitHub API checks for Firmware repos")
    args = parser.parse_args()
    eco = run_firmware_bridge(write_files=True, check_github=not args.no_github)
    a = eco["firmware_bridge_audit"]
    print(f"[Firmware Bridge] Links={a['total_links']} | In Sync={a['in_sync_count']} | Drift={a['drift_count']}")


if __name__ == "__main__":
    main()
