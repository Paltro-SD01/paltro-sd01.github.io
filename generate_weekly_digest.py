#!/usr/bin/env python3
"""
Paltro-SD01 | Automated Monday Weekly Executive Engineering Digest

Generates WEEKLY_ENGINEERING_REPORT.md combining:
  - Last 7-day & 30-day engineering commit velocity (noise commits filtered)
  - 7-day Git Push Inactivity & Local WIP / Unpushed Commits Radar
  - Cross-Department Software <-> Firmware <-> OTA release alignment
  - LabVIEW .lvproj Source-Only & Reference Integrity snapshot
Optionally posts a crisp digest notification to ntfy.sh (--notify-ntfy).
"""
import os
import sys
import re
import json
import shutil
import argparse
import subprocess
import urllib.request
from datetime import datetime, timezone, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
IST_TZ = timezone(timedelta(hours=5, minutes=30))
NTFY_ALERT_TOPIC_URL = "https://ntfy.sh/paltro_sd01_push_alerts_84f29a1c"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if sys.platform == "win32" else 0


def load_json_safe(rel_path, default=None):
    fp = os.path.join(DASHBOARD_DIR, rel_path)
    if not os.path.isfile(fp):
        return {} if default is None else default
    try:
        with open(fp, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {} if default is None else default


def load_data_js():
    fp = os.path.join(DASHBOARD_DIR, "data.js")
    if not os.path.isfile(fp):
        return {}, []
    txt = open(fp, "r", encoding="utf-8", errors="ignore").read()
    meta, repos = {}, []
    for line in txt.splitlines():
        if line.startswith("var DATA_SYNC_META = "):
            try:
                meta = json.loads(line[len("var DATA_SYNC_META = "):].rstrip(";\n "))
            except Exception:
                pass
        elif line.startswith("var REPOS_DATA = "):
            try:
                repos = json.loads(line[len("var REPOS_DATA = "):].rstrip(";\n "))
            except Exception:
                pass
    return meta, repos


def collect_recent_commits(cfg, data_repo, cutoff_7d, cutoff_30d, is_noise_fn, parse_ts_fn):
    local_path = cfg.get("local_path", "")
    commits_7d, commits_30d = [], []
    git_bin = shutil.which("git") or shutil.which("git.exe") or "git"

    raw_items = []
    if local_path and os.path.isdir(os.path.join(local_path, ".git")):
        res = subprocess.run(
            [git_bin, "-C", local_path, "log", "-n", "120", "--format=%H|%h|%an|%at|%s"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW,
        )
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                parts = line.strip().split("|", 4)
                if len(parts) < 5 or not parts[3].isdigit():
                    continue
                ts = int(parts[3])
                dt_ist = datetime.fromtimestamp(ts, tz=IST_TZ).strftime("%Y-%m-%d %H:%M:%S")
                raw_items.append({
                    "hash": parts[0],
                    "short_hash": parts[1],
                    "author": parts[2],
                    "timestamp": ts,
                    "date": dt_ist,
                    "subject": parts[4].strip(),
                })
    elif data_repo:
        for c in (data_repo.get("commits") or [])[:120]:
            ts = parse_ts_fn(c.get("date", ""))
            raw_items.append({
                "hash": c.get("hash", ""),
                "short_hash": c.get("short_hash", ""),
                "author": c.get("author", "Paltro-SD01"),
                "timestamp": ts,
                "date": datetime.fromtimestamp(ts, tz=IST_TZ).strftime("%Y-%m-%d %H:%M:%S") if ts else c.get("date", ""),
                "subject": str(c.get("subject", "")).strip(),
            })

    for it in raw_items:
        if is_noise_fn(it["subject"]):
            continue
        ts = it["timestamp"]
        if ts >= cutoff_7d:
            commits_7d.append(it)
        if ts >= cutoff_30d:
            commits_30d.append(it)
    return commits_7d, commits_30d


def generate_weekly_digest(write_file=True):
    if DASHBOARD_DIR not in sys.path:
        sys.path.insert(0, DASHBOARD_DIR)
    import check_stale_repos

    now_dt = datetime.now(IST_TZ)
    now_epoch = now_dt.timestamp()
    cutoff_7d = now_epoch - (7 * 86400)
    cutoff_30d = now_epoch - (30 * 86400)
    start_str = (now_dt - timedelta(days=7)).strftime("%Y-%m-%d")
    end_str = now_dt.strftime("%Y-%m-%d")

    sync_meta, repos_list = load_data_js()
    repos_map = {r.get("id"): r for r in repos_list if isinstance(r, dict)}
    stale_report = check_stale_repos.build_push_monitor_report(threshold_days=7, repos_data=repos_list, write_files=False)
    stale_map = {r["id"]: r for r in stale_report.get("repos", [])}
    eco = load_json_safe("team_ecosystem.json", {})
    lv_rep = load_json_safe("lvproj_integrity_report.json", {})

    configs = check_stale_repos.get_repo_configs()
    repo_rows = []
    notable_commits = []

    for cfg in configs:
        rid = cfg["id"]
        data_repo = repos_map.get(rid, {})
        c7, c30 = collect_recent_commits(
            cfg, data_repo, cutoff_7d, cutoff_30d,
            check_stale_repos.is_noise_commit,
            check_stale_repos.parse_iso_timestamp,
        )
        pm = stale_map.get(rid, {})
        wip = data_repo.get("local_wip") or {}
        dirty_cnt = pm.get("dirty_files_count", wip.get("dirty_files_count", 0))
        unpushed_cnt = pm.get("unpushed_commits_count", wip.get("unpushed_commits_count", 0))

        wo_cnt = len(data_repo.get("work_orders", []) or cfg.get("work_order_folders", []) or [])
        repo_rows.append({
            "id": rid,
            "name": cfg.get("name", rid),
            "github_url": cfg.get("github_url", ""),
            "c7": len(c7),
            "c30": len(c30),
            "wo_count": wo_cnt,
            "badge": pm.get("badge", "-"),
            "status": pm.get("status", "UNKNOWN"),
            "days": pm.get("days_since_push", 0),
            "dirty_files": dirty_cnt,
            "unpushed_commits": unpushed_cnt,
            "last_hash": pm.get("last_eng_hash", "-"),
            "last_date": pm.get("last_eng_date", "-"),
            "last_author": pm.get("last_eng_author", "-"),
        })
        for c in c7[:10]:
            notable_commits.append({
                "repo": cfg.get("name", rid),
                "github_url": cfg.get("github_url", ""),
                **c,
            })

    notable_commits.sort(key=lambda x: x["timestamp"], reverse=True)
    total_7d = sum(r["c7"] for r in repo_rows)
    total_30d = sum(r["c30"] for r in repo_rows)
    total_wos = sync_meta.get("total_work_orders") or sum(r["wo_count"] for r in repo_rows)
    total_wip = sum(r["dirty_files"] for r in repo_rows)
    stale_cnt = stale_report.get("stale_count", 0)
    healthy_cnt = stale_report.get("healthy_count", 0)
    lv_sum = lv_rep.get("summary", {})
    lv_act = lv_rep.get("active_summary", {})
    lv_pct = lv_sum.get("source_only_compliance_pct", 100.0)
    fw_audit = eco.get("firmware_bridge_audit", {})
    start_badge = start_str.replace("-", "--")
    end_badge = end_str.replace("-", "--")

    md = [
        "<div align=\"center\">",
        "",
        "# 📊 Paltro-SD01 — Weekly Executive Engineering Digest",
        "",
        f"[![Window](https://img.shields.io/badge/Window-{start_badge}%20to%20{end_badge}-0A84FF?style=flat-square)](#) "
        f"[![Commits7d](https://img.shields.io/badge/7d%20Commits-{total_7d}-{'2EA043' if total_7d else '64748B'}?style=flat-square)](#) "
        f"[![ActiveRepos](https://img.shields.io/badge/Active%20Repos-{healthy_cnt}%2F{len(repo_rows)}-{'2EA043' if stale_cnt == 0 else 'F59E0B'}?style=flat-square)](#) "
        f"[![LocalWIP](https://img.shields.io/badge/Uncommitted%20WIP-{total_wip}%20files-{'F59E0B' if total_wip else '2EA043'}?style=flat-square)](#) "
        f"[![SourceOnly](https://img.shields.io/badge/LV%20Source--Only-{lv_pct}%25-2EA043?style=flat-square)](#)",
        "",
        "[🖥️ Live Dashboard](https://paltro-sd01.github.io) · [📱 Android App](https://paltro-sd01.github.io/app.html) · "
        "[🚨 Push Monitor](PUSH_ACTIVITY_MONITOR.md) · [🌐 Release Matrix](TEAM_ECOSYSTEM_AND_RELEASES.md) · [🔬 Integrity Audit](LVPROJ_INTEGRITY_REPORT.md)",
        "",
        "</div>",
        "",
        "---",
        "",
        "> [!NOTE]",
        f"> **Generated:** `{now_dt.strftime('%Y-%m-%d %H:%M:%S')} (IST)` · **Rolling Window:** `{start_str}` → `{end_str}` · "
        f"**30-Day Engineering Commits:** `{total_30d}` across `{total_wos}` Work Orders.",
        "",
        "## 1. Repository Weekly Velocity, Push Health & WIP Radar",
        "",
        "| Repository | 7d Commits | 30d Commits | WOs | Push Health | Local WIP / Unpushed | Last Engineering Commit (IST) | Author |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in repo_rows:
        h_link = f"[`{r['last_hash']}`]({r['github_url']}/commit/{r['last_hash']})" if r["last_hash"] != "-" else "-"
        wip_parts = []
        if r["dirty_files"] > 0:
            wip_parts.append(f"📝 {r['dirty_files']} WIP")
        if r["unpushed_commits"] > 0:
            wip_parts.append(f"⬆️ {r['unpushed_commits']} unpushed")
        wip_txt = " · ".join(wip_parts) if wip_parts else "✅ Clean"
        md.append(
            f"| [**{r['name']}**]({r['github_url']}) | **{r['c7']}** | {r['c30']} | `{r['wo_count']}` | "
            f"`{r['badge']}` | `{wip_txt}` | {h_link} ({r['last_date'][:10]}) | `@{r['last_author']}` |"
        )

    md.extend(["", "## 2. Notable Engineering Changes (Last 7 Days)", ""])
    if notable_commits:
        md.extend([
            "| Date (IST) | Rig | Commit | Engineering Summary | Author |",
            "| :---: | :---: | :---: | :--- | :---: |",
        ])
        for c in notable_commits[:30]:
            subj = c["subject"].replace("|", "\\|")
            h_link = f"[`{c['short_hash']}`]({c['github_url']}/commit/{c['hash']})"
            md.append(f"| `{c['date'][:16]}` | **{c['repo']}** | {h_link} | {subj} | `@{c['author']}` |")
    else:
        md.append("> ℹ️ *Zero non-automated engineering commits recorded in the last 7 days.*")

    md.extend(["", "## 3. Cross-Department Alignment & LabVIEW Project Health", ""])
    if fw_audit:
        md.append(
            f"- **Software ↔ Firmware ↔ OTA Bridge:** `{fw_audit.get('in_sync_count', 0)}/{fw_audit.get('total_links', 0)}` aligned · "
            f"`{fw_audit.get('drift_count', 0)}` drift notice(s) → [View Matrix](TEAM_ECOSYSTEM_AND_RELEASES.md)"
        )
    if lv_act:
        md.append(
            f"- **Active / Latest Production WOs:** `{lv_act.get('source_only_ok', 0)}/{lv_act.get('total_lvproj', 0)}` Source-Only "
            f"(`{lv_act.get('source_only_compliance_pct', 100.0)}%`) · `{lv_act.get('total_missing_refs', 0)}` missing · "
            f"`{lv_act.get('total_escaping_refs', 0)}` escaping · `{lv_act.get('total_dup_vi_clusters', 0)}` dup VI clusters → "
            f"[Active-WO Fix Guide](LABVIEW_ACTIVE_WO_FIX_GUIDE.md)"
        )
    if lv_sum:
        md.append(
            f"- **All Historical LabVIEW `.lvproj` Health:** `{lv_sum.get('source_only_ok', 0)}/{lv_sum.get('total_lvproj', 0)}` Separate Compiled Code (`{lv_pct}%`) · "
            f"`{lv_sum.get('total_missing_refs', 0)}` missing refs · `{lv_sum.get('total_dup_vi_clusters', 0)}` same-project duplicate VI clusters → [Full Audit](LVPROJ_INTEGRITY_REPORT.md)"
        )
    all_wos = [w for r in repos_list for w in r.get("work_orders", [])]
    reopened_wos = [w for w in all_wos if w.get("was_reopened") or w.get("currently_reopened")]
    currently_open_reopened = [w for w in reopened_wos if w.get("currently_reopened")]
    docs_count = sync_meta.get("docs_wos_count") or sum(1 for w in all_wos if w.get("docs_info"))
    vi_uniq = sync_meta.get("vi_unique_count", 0)
    md.append(
        f"- **WO Closure & Reopen Lifecycle Audit:** `{len(reopened_wos)}` Work Order(s) reopened post-closure "
        f"(`{len(currently_open_reopened)}` currently `REOPENED` pending re-closure) · `{docs_count}` WOs with linked Docs"
        + (f" · `{vi_uniq}` unique VIs indexed (`vi_catalog.json`)" if vi_uniq else "")
        + " → [Lifecycle Audit Log](LIFECYCLE_AUDIT_LOG.md)"
    )

    md.extend(["", "## 4. Priority Engineering Action Items", ""])
    actions = []
    wip_repos = [r for r in repo_rows if r["dirty_files"] > 0]
    if wip_repos:
        wip_str = ", ".join(f"{r['name']} ({r['dirty_files']} uncommitted)" for r in wip_repos)
        actions.append(f"- **Commit Pending Local WIP:** {wip_str} — push via Isolated Single-WO Automator to avoid binary `.vi` divergence.")
    stale_repos = [r for r in repo_rows if r["status"] == "STALE"]
    if stale_repos:
        st_str = ", ".join(f"{r['name']} ({r['days']}d)" for r in stale_repos)
        actions.append(f"- **Review Stale Repositories (>=7d):** {st_str}.")
    if fw_audit.get("drift_count", 0) > 0:
        actions.append(f"- **Align Firmware Releases:** {fw_audit['drift_count']} release link(s) differ between Cross-Dept Matrix and OTA manifests.")
    if not actions:
        actions.append("- ✅ All repositories, firmware links, and local workspaces are clean and active this week.")
    md.extend(actions)

    md.extend([
        "",
        "---",
        "<div align=\"center\">",
        "<sub>Auto-generated every Monday 09:00 IST by <code>generate_weekly_digest.py</code> · <a href=\"https://paltro-sd01.github.io\">Paltro-SD01 Command Center</a></sub>",
        "</div>",
        "",
    ])

    report_text = "\n".join(md)
    out_path = os.path.join(DASHBOARD_DIR, "WEEKLY_ENGINEERING_REPORT.md")
    if write_file:
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(report_text)

    return {
        "window": f"{start_str} to {end_str}",
        "total_7d": total_7d,
        "total_30d": total_30d,
        "stale_count": stale_cnt,
        "total_wip": total_wip,
        "source_only_pct": lv_pct,
        "out_path": out_path,
    }


def send_ntfy_digest(summary):
    lines = [
        f"Weekly Digest ({summary['window']}):",
        f"- 7d Engineering Commits: {summary['total_7d']} (30d: {summary['total_30d']})",
        f"- Stale Repos (>=7d): {summary['stale_count']} | Local WIP Files: {summary['total_wip']}",
        f"- LabVIEW Source-Only: {summary['source_only_pct']}%",
        "Report: https://github.com/Paltro-SD01/paltro-sd01.github.io/blob/main/WEEKLY_ENGINEERING_REPORT.md",
    ]
    req = urllib.request.Request(
        NTFY_ALERT_TOPIC_URL,
        data="\n".join(lines).encode("utf-8"),
        method="POST",
        headers={
            "Title": f"Paltro-SD01 Weekly Digest: {summary['total_7d']} commits | {summary['total_wip']} WIP",
            "Priority": "default",
            "Tags": "bar_chart,git",
            "Click": "https://paltro-sd01.github.io",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"[Weekly Digest] ntfy sent (HTTP {resp.status})")
    except Exception as exc:
        print(f"[Weekly Digest] ntfy warning: {exc}")


def main():
    parser = argparse.ArgumentParser(description="Generate Paltro-SD01 weekly executive engineering digest")
    parser.add_argument("--notify-ntfy", action="store_true", help="Send summary notification via ntfy.sh")
    args = parser.parse_args()
    summary = generate_weekly_digest(write_file=True)
    print(
        f"[Weekly Digest] Generated {summary['out_path']} | "
        f"7d={summary['total_7d']} | 30d={summary['total_30d']} | "
        f"Stale={summary['stale_count']} | WIP={summary['total_wip']}"
    )
    if args.notify_ntfy:
        send_ntfy_digest(summary)


if __name__ == "__main__":
    main()
