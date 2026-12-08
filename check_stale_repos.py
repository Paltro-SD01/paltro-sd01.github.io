#!/usr/bin/env python3
"""
Paltro-SD01 | 7-Day Git Push Inactivity Monitor & Multi-Channel Alert Engine

Detects repositories that have gone >= threshold_days without a real engineering
commit/push (filtering out automated [skip ci] changelog/hygiene commits), writes
stale_repo_alerts.json + PUSH_ACTIVITY_MONITOR.md, and can alert via:
  - ntfy.sh mobile/desktop push notification (--notify-ntfy)
  - GitHub Issue tracker alert with auto-close on recovery (--notify-github-issue)
  - Windows desktop balloon notification throttled 1x/day (--notify-windows)
"""
import os
import sys
import re
import json
import time
import shutil
import argparse
import subprocess
import tempfile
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

_NOISE_COMMIT_RE = re.compile(
    r"^(?:chore.*(?:rebuild|update changelog|upgrade repo|ci\): upgrade Actions|auto-sync)|docs:\s*(?:update CHANGELOG|add comprehensive product README|update work order versions)|style:\s*upgrade LabVIEW changelog)",
    re.I,
)


def is_noise_commit(msg):
    s = (msg or "").strip()
    if not s:
        return True
    if "[skip ci]" in s.lower():
        return True
    return bool(_NOISE_COMMIT_RE.match(s))


def parse_iso_timestamp(dt_str):
    s = (dt_str or "").strip()
    if not s:
        return 0
    for fmt in (
        "%Y-%m-%d %H:%M:%S %z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%d %H:%M:%S",
    ):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=IST_TZ)
            return int(dt.timestamp())
        except Exception:
            pass
    try:
        iso_norm = s.replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso_norm)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=IST_TZ)
        return int(dt.timestamp())
    except Exception:
        return 0


def format_ist(ts_epoch):
    if not ts_epoch:
        return "-"
    return datetime.fromtimestamp(ts_epoch, tz=IST_TZ).strftime("%Y-%m-%d %H:%M:%S")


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


def load_data_js_repos():
    data_js = os.path.join(DASHBOARD_DIR, "data.js")
    if not os.path.isfile(data_js):
        return []
    try:
        txt = open(data_js, "r", encoding="utf-8", errors="ignore").read()
        m = re.search(r"var REPOS_DATA\s*=\s*(\[.*\])\s*;", txt, re.S)
        if not m:
            # Handle line-based fallback
            for line in txt.splitlines():
                if line.startswith("var REPOS_DATA = "):
                    raw = line[len("var REPOS_DATA = "):].rstrip(";\n ")
                    return json.loads(raw)
        else:
            return json.loads(m.group(1))
    except Exception:
        return []
    return []


def inspect_local_wip_summary(repo_path):
    """Strictly read-only check of local uncommitted WIP and unpushed commit counts."""
    empty = {"dirty_files_count": 0, "unpushed_commits_count": 0, "dirty_wos": [], "oldest_wip_days": 0.0}
    if not repo_path or not os.path.isdir(os.path.join(repo_path, ".git")):
        return None
    git_bin = shutil.which("git") or shutil.which("git.exe") or "git"
    try:
        st_out = subprocess.check_output(
            [git_bin, "-C", repo_path, "--no-optional-locks", "-c", "core.quotePath=false", "status", "--porcelain"],
            stderr=subprocess.DEVNULL,
            creationflags=NO_WINDOW,
        ).decode("utf-8", errors="replace")
    except Exception:
        return empty

    lines = [l for l in st_out.splitlines() if l.strip()]
    dirty_wos = set()
    mtimes = []
    for l in lines:
        rel_p = l[3:].strip().strip('"')
        top = rel_p.replace("\\", "/").split("/")[0]
        up = top.upper()
        if top and ("WO" in up or "WORKORDER" in up or "EROSION" in up):
            dirty_wos.add(top)
        fp = os.path.join(repo_path, rel_p.replace("/", os.sep))
        if os.path.exists(fp):
            try:
                mtimes.append(os.path.getmtime(fp))
            except Exception:
                pass

    oldest_days = round(max(0.0, (time.time() - min(mtimes)) / 86400.0), 1) if mtimes else 0.0
    unpushed = 0
    try:
        up_out = subprocess.check_output(
            [git_bin, "-C", repo_path, "rev-list", "--count", "@{u}..HEAD"],
            stderr=subprocess.DEVNULL,
            creationflags=NO_WINDOW,
        ).decode("utf-8", errors="replace").strip()
        if up_out.isdigit():
            unpushed = int(up_out)
    except Exception:
        pass

    return {
        "dirty_files_count": len(lines),
        "unpushed_commits_count": unpushed,
        "dirty_wos": sorted(dirty_wos),
        "oldest_wip_days": oldest_days,
    }


def inspect_from_local_git(cfg):
    p = cfg.get("local_path", "")
    if not p or not os.path.isdir(os.path.join(p, ".git")):
        return None
    git_bin = shutil.which("git") or shutil.which("git.exe") or "git"
    res = subprocess.run(
        [git_bin, "-C", p, "log", "-n", "30", "--format=%h|%an|%ai|%at|%s"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=NO_WINDOW,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return None

    last_any = None
    last_eng = None
    for line in res.stdout.splitlines():
        parts = line.strip().split("|", 4)
        if len(parts) < 5:
            continue
        rec = {
            "hash": parts[0].strip(),
            "author": parts[1].strip(),
            "date": format_ist(int(parts[3])) if parts[3].isdigit() else parts[2][:19],
            "timestamp": int(parts[3]) if parts[3].isdigit() else parse_iso_timestamp(parts[2]),
            "subject": parts[4].strip(),
            "source": "local_git",
        }
        if last_any is None:
            last_any = rec
        if not is_noise_commit(rec["subject"]):
            last_eng = rec
            break

    chosen = last_eng or last_any
    return {"eng": chosen, "any": last_any}


def inspect_from_github_api(cfg, token):
    if not token:
        return None
    slug = cfg["github_url"].replace("https://github.com/", "").strip("/")
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "Paltro-SD01-Push-Monitor/1.0",
    }
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{slug}/commits?per_page=20",
            headers=headers,
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            commits = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

    last_any = None
    last_eng = None
    for c in commits:
        sha = str(c.get("sha", ""))[:7]
        commit_obj = c.get("commit", {})
        author_obj = commit_obj.get("author", {}) or commit_obj.get("committer", {})
        msg = str(commit_obj.get("message", "")).splitlines()[0].strip()
        dt_iso = author_obj.get("date", "")
        ts = parse_iso_timestamp(dt_iso)
        rec = {
            "hash": sha,
            "author": str(author_obj.get("name", "Paltro-SD01")),
            "date": format_ist(ts),
            "timestamp": ts,
            "subject": msg,
            "source": "github_api",
        }
        if last_any is None:
            last_any = rec
        if not is_noise_commit(msg):
            last_eng = rec
            break

    if not last_any:
        return None
    return {"eng": last_eng or last_any, "any": last_any}


def inspect_from_repos_data(cfg, repos_data_map):
    r = repos_data_map.get(cfg["id"])
    if not r:
        return None
    commits = r.get("commits") or []
    last_any = None
    last_eng = None
    for c in commits[:30]:
        ts = parse_iso_timestamp(c.get("date", ""))
        rec = {
            "hash": c.get("short_hash", "-"),
            "author": c.get("author", "Paltro-SD01"),
            "date": format_ist(ts),
            "timestamp": ts,
            "subject": str(c.get("subject", "")).strip(),
            "source": "data_js",
        }
        if last_any is None:
            last_any = rec
        if not is_noise_commit(rec["subject"]):
            last_eng = rec
            break
    if not last_any and r.get("latest_commit"):
        c = r["latest_commit"]
        ts = parse_iso_timestamp(c.get("date", ""))
        last_any = {
            "hash": c.get("short_hash", "-"),
            "author": c.get("author", "Paltro-SD01"),
            "date": format_ist(ts),
            "timestamp": ts,
            "subject": str(c.get("subject", "")).strip(),
            "source": "data_js",
        }
    if not last_any:
        return None
    return {"eng": last_eng or last_any, "any": last_any}


def _functional_signature(rep):
    return [
        (
            r.get("id"),
            r.get("status"),
            r.get("last_eng_hash"),
            int(r.get("dirty_files_count", 0)),
            int(r.get("unpushed_commits_count", 0)),
        )
        for r in (rep.get("repos") or [])
    ]


def build_push_monitor_report(threshold_days=7, repos_data=None, write_files=True, preserve_if_unchanged=False):
    configs = get_repo_configs()
    pat_token = os.environ.get("PALTRO_SYNC_PAT", "").strip()
    if repos_data is None:
        repos_data = load_data_js_repos()
    repos_map = {r["id"]: r for r in repos_data if isinstance(r, dict) and r.get("id")}

    now_epoch = time.time()
    checked_at = datetime.now(IST_TZ).strftime("%Y-%m-%d %H:%M:%S")
    warn_days = max(1, threshold_days - 2)

    repo_entries = []
    for cfg in configs:
        info = inspect_from_local_git(cfg)
        if not info and pat_token:
            info = inspect_from_github_api(cfg, pat_token)
        if not info:
            info = inspect_from_repos_data(cfg, repos_map)

        if info and info.get("eng"):
            eng = info["eng"]
            any_c = info.get("any") or eng
            ts = eng.get("timestamp", 0)
            days_exact = max(0.0, (now_epoch - ts) / 86400.0) if ts else 999.0
        else:
            eng = {"hash": "-", "author": "-", "date": "-", "timestamp": 0, "subject": "No commit history", "source": "none"}
            any_c = eng
            days_exact = 999.0

        days_rounded = round(days_exact, 1)
        if days_exact >= threshold_days:
            status = "STALE"
            badge = f"🔴 STALE ({int(days_exact)}d)"
        elif days_exact >= warn_days:
            status = "WARNING"
            badge = f"🟡 DUE SOON ({int(days_exact)}d)"
        else:
            status = "HEALTHY"
            badge = f"🟢 ACTIVE ({int(days_exact)}d)"

        wip = inspect_local_wip_summary(cfg.get("local_path", ""))
        if wip is None:
            cached_wip = (repos_map.get(cfg["id"]) or {}).get("local_wip") or {}
            wip = {
                "dirty_files_count": cached_wip.get("dirty_files_count", 0),
                "unpushed_commits_count": cached_wip.get("unpushed_commits_count", 0),
                "dirty_wos": cached_wip.get("dirty_wos", []),
                "oldest_wip_days": cached_wip.get("oldest_wip_days", 0.0),
            }

        repo_entries.append({
            "id": cfg["id"],
            "name": cfg["name"],
            "github_url": cfg["github_url"],
            "status": status,
            "badge": badge,
            "days_since_push": days_rounded,
            "days_int": int(days_exact),
            "last_eng_hash": eng["hash"],
            "last_eng_date": eng["date"],
            "last_eng_timestamp": eng["timestamp"],
            "last_eng_author": eng["author"],
            "last_eng_subject": eng["subject"],
            "last_any_hash": any_c["hash"],
            "last_any_date": any_c["date"],
            "dirty_files_count": wip["dirty_files_count"],
            "unpushed_commits_count": wip["unpushed_commits_count"],
            "dirty_wos": wip["dirty_wos"],
            "oldest_wip_days": wip["oldest_wip_days"],
            "source": eng.get("source", "none"),
        })

    stale_list = [r for r in repo_entries if r["status"] == "STALE"]
    warn_list = [r for r in repo_entries if r["status"] == "WARNING"]
    healthy_list = [r for r in repo_entries if r["status"] == "HEALTHY"]
    total_dirty = sum(r["dirty_files_count"] for r in repo_entries)
    total_unpushed = sum(r["unpushed_commits_count"] for r in repo_entries)

    report = {
        "checked_at": checked_at,
        "timezone": "Asia/Kolkata",
        "threshold_days": threshold_days,
        "warning_days": warn_days,
        "stale_count": len(stale_list),
        "warning_count": len(warn_list),
        "healthy_count": len(healthy_list),
        "total_dirty_files": total_dirty,
        "total_unpushed_commits": total_unpushed,
        "ntfy_topic_url": NTFY_ALERT_TOPIC_URL,
        "repos": sorted(repo_entries, key=lambda x: x["days_since_push"], reverse=True),
    }

    json_path = os.path.join(DASHBOARD_DIR, "stale_repo_alerts.json")
    if preserve_if_unchanged and os.path.isfile(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as prev_f:
                prev_rep = json.load(prev_f)
            if _functional_signature(prev_rep) == _functional_signature(report):
                return prev_rep
        except Exception:
            pass

    if write_files:
        with open(json_path, "w", encoding="utf-8", newline="\n") as jf:
            json.dump(report, jf, indent=2, ensure_ascii=False)

        md_path = os.path.join(DASHBOARD_DIR, "PUSH_ACTIVITY_MONITOR.md")
        md_lines = [
            "# 🚨 Paltro-SD01 — 7-Day Git Push Activity & Local WIP Monitor",
            "",
            f"> **Last Checked:** `{checked_at} (IST)`  ",
            f"> **Alert Threshold:** `{threshold_days} days` without a real engineering commit/push (automated `[skip ci]` changelog commits excluded)  ",
            f"> **Summary:** 🔴 **{len(stale_list)} Stale** · 🟡 **{len(warn_list)} Due Soon** · 🟢 **{len(healthy_list)} Active** · 📝 **{total_dirty} Local WIP files** · ⬆️ **{total_unpushed} Unpushed**  ",
            f"> **Live Phone/Desktop Alerts Topic:** `{NTFY_ALERT_TOPIC_URL}`",
            "",
            "| Repository | Health Status | Days Since Last Push | Local WIP / Unpushed | Last Engineering Commit | Commit Date (IST) | Author | Last Engineering Summary |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        ]
        for r in report["repos"]:
            h_link = f"[`{r['last_eng_hash']}`]({r['github_url']}/commit/{r['last_eng_hash']})" if r["last_eng_hash"] != "-" else "-"
            subj = r["last_eng_subject"].replace("|", "\\|")
            wip_bits = []
            if r["dirty_files_count"] > 0:
                wip_bits.append(f"📝 {r['dirty_files_count']} WIP")
            if r["unpushed_commits_count"] > 0:
                wip_bits.append(f"⬆️ {r['unpushed_commits_count']}")
            wip_cell = f"`{' · '.join(wip_bits)}`" if wip_bits else "`✅ Clean`"
            md_lines.append(
                f"| [**{r['name']}**]({r['github_url']}) | `{r['badge']}` | **{r['days_since_push']}d** | {wip_cell} | {h_link} | {r['last_eng_date']} | `@{r['last_eng_author']}` | {subj} |"
            )

        md_lines.extend([
            "",
            "---",
            "### 🔔 How Alerts Work",
            "1. **GitHub Actions Daily Check (`.github/workflows/stale-repo-monitor.yml`):** Runs daily at 09:00 IST, updates this table, sends mobile push alerts via `ntfy.sh`, and opens/updates an alert Issue in this repo.",
            "2. **Dashboard & Android App (`https://paltro-sd01.github.io`):** Displays live inactivity banners and optional browser notifications.",
            "3. **Workstation Daemon (`auto_sync_daemon.py`):** Displays a once-daily Windows notification banner when any repo exceeds the threshold.",
            "",
            "---",
            "*Auto-generated by `check_stale_repos.py`.*",
        ])
        with open(md_path, "w", encoding="utf-8", newline="\n") as mf:
            mf.write("\n".join(md_lines) + "\n")

    return report


def send_ntfy_alert(report, force=False):
    stale = [r for r in report["repos"] if r["status"] == "STALE"]
    if not stale and not force:
        print("[ntfy] No stale repositories — no push alert sent.")
        return False

    if stale:
        title = f"Paltro-SD01 Alert: {len(stale)} Repo(s) Inactive >= {report['threshold_days']}d"
        lines = [f"Repositories with no engineering push for >= {report['threshold_days']} days:"]
        for r in stale:
            lines.append(f"- {r['name']}: {r['days_since_push']}d ago (last {r['last_eng_hash']} on {r['last_eng_date'][:10]})")
        lines.append("Open Dashboard: https://paltro-sd01.github.io")
        priority = "high"
        tags = "rotating_light,git"
    else:
        title = "Paltro-SD01 Push Monitor: All 6 Repos Active"
        lines = [f"Checked {report['checked_at']}: all 6 repositories pushed within {report['threshold_days']} days."]
        priority = "default"
        tags = "white_check_mark,git"

    req = urllib.request.Request(
        NTFY_ALERT_TOPIC_URL,
        data="\n".join(lines).encode("utf-8"),
        method="POST",
        headers={
            "Title": title,
            "Priority": priority,
            "Tags": tags,
            "Click": "https://paltro-sd01.github.io",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"[ntfy] Sent alert (HTTP {resp.status}): {title}")
        return True
    except Exception as e:
        print(f"[ntfy] Warning: could not send alert ({e})")
        return False


def sync_github_alert_issue(report):
    gh_bin = shutil.which("gh") or "gh"
    repo_slug = "Paltro-SD01/paltro-sd01.github.io"
    stale = [r for r in report["repos"] if r["status"] == "STALE"]

    list_res = subprocess.run(
        [gh_bin, "issue", "list", "-R", repo_slug, "--state", "open", "--search", "[PUSH MONITOR] in:title", "--json", "number,title"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=NO_WINDOW,
    )
    if list_res.returncode != 0:
        print(f"[GitHub Issue] Could not query issues: {list_res.stderr.strip()}")
        return False

    try:
        open_issues = json.loads(list_res.stdout or "[]")
    except Exception:
        open_issues = []

    existing_num = open_issues[0]["number"] if open_issues else None

    if not stale:
        if existing_num:
            subprocess.run(
                [gh_bin, "issue", "close", str(existing_num), "-R", repo_slug,
                 "--comment", f"✅ Auto-resolved at `{report['checked_at']} IST`: all 6 rig repositories have recent pushes within {report['threshold_days']} days."],
                check=False,
                creationflags=NO_WINDOW,
            )
            print(f"[GitHub Issue] Closed resolved alert issue #{existing_num}.")
        else:
            print("[GitHub Issue] All repos healthy and no open alert issue.")
        return True

    title = f"[PUSH MONITOR] {len(stale)}/6 Repositories Inactive for >= {report['threshold_days']} Days"
    body_lines = [
        "## 🚨 Automated Git Push Inactivity Alert",
        "",
        f"> **Checked:** `{report['checked_at']} (IST)` | **Threshold:** `{report['threshold_days']} days`",
        "",
        "The following Software Department repositories have not received an engineering push within the configured threshold:",
        "",
        "| Repository | Days Inactive | Last Engineering Commit | Last Push Date (IST) | Author | Summary |",
        "| :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in stale:
        subj_safe = r["last_eng_subject"].replace("|", "\\|")
        body_lines.append(
            f"| [**{r['name']}**]({r['github_url']}) | 🔴 **{r['days_since_push']}d** | [`{r['last_eng_hash']}`]({r['github_url']}/commit/{r['last_eng_hash']}) | {r['last_eng_date']} | `@{r['last_eng_author']}` | {subj_safe} |"
        )
    body_lines.extend([
        "",
        "### Action Required",
        "- Review any uncommitted LabVIEW VIs / Work Orders on engineering PCs and push using **Work Order Automator** on [paltro-sd01.github.io](https://paltro-sd01.github.io).",
        "- Full status table: [`PUSH_ACTIVITY_MONITOR.md`](https://github.com/Paltro-SD01/paltro-sd01.github.io/blob/main/PUSH_ACTIVITY_MONITOR.md).",
    ])

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as tf:
        tf.write("\n".join(body_lines) + "\n")
        body_file = tf.name

    try:
        if existing_num:
            res = subprocess.run(
                [gh_bin, "issue", "edit", str(existing_num), "-R", repo_slug, "--title", title, "--body-file", body_file],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                creationflags=NO_WINDOW,
            )
            print(f"[GitHub Issue] Updated alert issue #{existing_num} (exit={res.returncode}).")
        else:
            res = subprocess.run(
                [gh_bin, "issue", "create", "-R", repo_slug, "--title", title, "--body-file", body_file],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                creationflags=NO_WINDOW,
            )
            print(f"[GitHub Issue] Created alert issue (exit={res.returncode}): {res.stdout.strip()}")
    finally:
        if os.path.exists(body_file):
            os.remove(body_file)
    return True


def show_windows_alert(report, force=False):
    if sys.platform != "win32":
        return False
    stale = [r for r in report["repos"] if r["status"] == "STALE"]
    if not stale:
        return False

    cache_file = os.path.join(DASHBOARD_DIR, ".last_push_alert_date")
    today_str = datetime.now(IST_TZ).strftime("%Y-%m-%d")
    if not force and os.path.exists(cache_file):
        try:
            if open(cache_file, "r", encoding="utf-8").read().strip() == today_str:
                return False
        except Exception:
            pass

    names = ", ".join(f"{r['name']} ({r['days_int']}d)" for r in stale[:4])
    extra = f" +{len(stale) - 4} more" if len(stale) > 4 else ""
    wip_total = report.get("total_dirty_files", 0)
    wip_note = f" | {wip_total} local WIP file(s)" if wip_total > 0 else ""
    msg = f"{len(stale)} repo(s) inactive >= {report['threshold_days']}d: {names}{extra}{wip_note}".replace("'", "''")
    ps_cmd = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Warning; "
        "$n.BalloonTipTitle = 'Paltro-SD01 Push Inactivity Alert'; "
        f"$n.BalloonTipText = '{msg}'; "
        "$n.Visible = $true; $n.ShowBalloonTip(7000); "
        "Start-Sleep -Seconds 7; $n.Dispose()"
    )
    try:
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
            creationflags=NO_WINDOW,
        )
        with open(cache_file, "w", encoding="utf-8") as cf:
            cf.write(today_str)
        print(f"[Windows Alert] Displayed desktop notification for {len(stale)} stale repo(s).")
        return True
    except Exception as e:
        print(f"[Windows Alert] Warning: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Check 7-day Git push activity across all 6 Paltro-SD01 rig repos")
    parser.add_argument("--threshold-days", type=int, default=7, help="Inactivity threshold in days (default: 7)")
    parser.add_argument("--notify-ntfy", action="store_true", help="Send push alert to ntfy.sh if stale repos exist")
    parser.add_argument("--notify-github-issue", action="store_true", help="Create/update/close [PUSH MONITOR] GitHub Issue")
    parser.add_argument("--notify-windows", action="store_true", help="Show Windows balloon notification (1x/day)")
    parser.add_argument("--force-notify", action="store_true", help="Bypass daily throttle or send test ntfy notice")
    parser.add_argument("--only-on-change", action="store_true", help="Skip rewriting alert files if status, hashes & WIP counts did not change")
    args = parser.parse_args()

    report = build_push_monitor_report(threshold_days=args.threshold_days, write_files=True, preserve_if_unchanged=args.only_on_change)
    print(
        f"[Push Monitor] Checked {len(report['repos'])} repos (threshold={args.threshold_days}d): "
        f"STALE={report['stale_count']}, WARNING={report['warning_count']}, HEALTHY={report['healthy_count']}"
    )
    for r in report["repos"]:
        print(f"  - {r['name']:12s} | {r['badge']:18s} | {r['days_since_push']:5.1f}d | {r['last_eng_hash']} ({r['last_eng_date']}) | {r['last_eng_subject'][:55]}")

    if args.notify_ntfy:
        send_ntfy_alert(report, force=args.force_notify)
    if args.notify_github_issue:
        sync_github_alert_issue(report)
    if args.notify_windows:
        show_windows_alert(report, force=args.force_notify)


if __name__ == "__main__":
    main()
