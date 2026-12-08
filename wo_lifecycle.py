#!/usr/bin/env python3
"""
Paltro-SD01 | Work Order Closure, Reopen & Re-Closure Lifecycle Audit Engine

Strictly read-only Git history analyzer across Software Department repositories.
Tracks full Work Order state transitions:
  OPEN -> CLOSED -> REOPENED (with extracted Root Cause / Reason) -> RE-CLOSED

Never modifies or deletes any repository file. Uses CREATE_NO_WINDOW on Windows.
"""
import os
import re
import sys
import shutil
import subprocess
from urllib.parse import quote

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if sys.platform == "win32" else 0
GIT_BIN = shutil.which("git") or shutil.which("git.exe") or "git"

_NOISE_RE = re.compile(
    r"^(?:chore.*(?:rebuild|update changelog|upgrade repo|ci\):|hooks[,)]|auto-sync)|docs:\s*(?:update CHANGELOG|add comprehensive product README|update work order versions|upgrade README)|style:\s*upgrade LabVIEW changelog)",
    re.I,
)
_STAGE_STRIP_RE = re.compile(r"^\[(?:CLOSED|TESTING|INTEGRATION|REOPENED|ACTIVE)\]\s*", re.I)
_FW_STRIP_RE = re.compile(r"^\[FW:[^\]]+\]\s*", re.I)


def _norm_wo_token(s):
    return re.sub(r"[^A-Za-z0-9]", "", str(s or "")).upper()


def _is_noise_commit(subj):
    s = (subj or "").strip()
    if not s or "[skip ci]" in s.lower():
        return True
    return bool(_NOISE_RE.match(s))


def _belongs_to_wo(subj, target_wo):
    """Filters out commits explicitly scoped to a different Work Order unless they are
    repo-wide general [CLOSED] pushes."""
    m = re.match(r"^[A-Za-z]+\(([^)]+)\)", subj or "")
    if not m:
        return True
    scope = m.group(1).strip()
    up_scope = scope.upper()
    if "WO" not in up_scope and "EROSION" not in up_scope and "WORKORDER" not in up_scope:
        return True
    if _norm_wo_token(scope) == _norm_wo_token(target_wo):
        return True
    if "[CLOSED]" in (subj or "").upper() and "GENERAL" in (subj or "").upper():
        return True
    return False


def _clean_subject(subj):
    s = re.sub(r"^[A-Za-z]+(\([^)]*\))?!?:\s*", "", str(subj or "")).strip()
    for _ in range(3):
        s = _STAGE_STRIP_RE.sub("", s).strip()
        s = _FW_STRIP_RE.sub("", s).strip()
    return s or str(subj or "").strip()


def _extract_reason(subject, body_lines):
    explicit = []
    extra = []
    for raw in (body_lines or []):
        ln = raw.strip()
        if not ln:
            continue
        m = re.match(r"^(?:reopen\s*reason|root\s*cause|reason|cause)\s*:\s*(.+)$", ln, re.I)
        if m:
            explicit.append(m.group(1).strip())
        elif not ln.lower().startswith("signed-off-by"):
            extra.append(ln.lstrip("-*• ").strip())

    clean_subj = _clean_subject(subject)
    if explicit:
        base = "; ".join(explicit)
        if clean_subj and clean_subj.lower() not in base.lower():
            return f"{base} — {clean_subj}"
        return base
    if extra:
        return f"{clean_subj} ({'; '.join(extra[:2])})"
    return clean_subj


def _is_closed_commit(subject):
    up = (subject or "").upper()
    return "[CLOSED]" in up or bool(re.search(r"\bWORK\s*ORDER\s+CLOSED\b|\bWORKORDER\s+CLOSED\b", up))


def _is_reopen_tagged(subject):
    return "[REOPENED]" in (subject or "").upper()


def analyze_wo_lifecycle(repo_path, wo_folder):
    """Analyzes chronological closure / reopen / re-closure lifecycle for one WO folder."""
    empty = {
        "state": "ACTIVE",
        "reopen_count": 0,
        "closure_count": 0,
        "was_reopened": False,
        "currently_reopened": False,
        "first_closed_at": "",
        "last_closed_at": "",
        "last_reopen_at": "",
        "last_reopen_reason": "",
        "events": [],
    }
    if not repo_path or not os.path.isdir(os.path.join(repo_path, ".git")):
        return empty

    wo_rel = str(wo_folder or "").replace("\\", "/").strip("/")
    if not wo_rel:
        return empty

    # Query commits touching wo_rel OR explicitly scoped to wo_folder in subject
    cmd_paths = [
        GIT_BIN, "-C", repo_path, "log", "--reverse",
        "--format=@@@%H|%h|%an|%ai|%s%x1e%b%x1e",
        "--", wo_rel, f"{wo_rel}/CHANGELOG.md",
    ]
    wo_compact = _norm_wo_token(wo_folder)
    cmd_grep = [
        GIT_BIN, "-C", repo_path, "log", "--reverse", "-i",
        f"--grep=({wo_folder})", f"--grep=({wo_compact})",
        "--format=@@@%H|%h|%an|%ai|%s%x1e%b%x1e",
    ]
    raw_by_hash = {}
    for cmd in (cmd_paths, cmd_grep):
        res = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW,
        )
        if res.returncode != 0 or not res.stdout:
            continue
        for chunk in res.stdout.split("@@@")[1:]:
            segs = chunk.split("\x1e")
            hdr = segs[0].strip().splitlines()[0] if segs[0].strip() else ""
            parts = hdr.split("|", 4)
            if len(parts) < 5:
                continue
            full_h, short_h, author, dt_str, subj = [x.strip() for x in parts]
            if _is_noise_commit(subj) or not _belongs_to_wo(subj, wo_folder):
                continue
            body_lines = [l.strip() for l in (segs[1] if len(segs) > 1 else "").splitlines() if l.strip()]
            raw_by_hash[full_h] = {
                "full_hash": full_h,
                "commit_hash": short_h,
                "author": author,
                "date": dt_str[:19],
                "subject": subj,
                "body": body_lines,
            }

    if not raw_by_hash:
        return empty
    commits = sorted(raw_by_hash.values(), key=lambda x: x["date"])

    if not commits:
        return empty

    state = "OPEN"
    reopen_count = 0
    closure_count = 0
    first_closed_at = ""
    last_closed_at = ""
    last_reopen_at = ""
    last_reopen_reason = ""
    events = []

    for c in commits:
        subj = c["subject"]
        is_closed = _is_closed_commit(subj)
        is_reopen_tag = _is_reopen_tagged(subj)
        reason_txt = _extract_reason(subj, c["body"])

        if is_closed and not is_reopen_tag:
            if state == "OPEN":
                state = "CLOSED"
                closure_count += 1
                first_closed_at = c["date"]
                last_closed_at = c["date"]
                events.append({
                    "kind": "CLOSED",
                    "cycle": reopen_count,
                    "date": c["date"],
                    "commit_hash": c["commit_hash"],
                    "full_hash": c["full_hash"],
                    "author": c["author"],
                    "summary": _clean_subject(subj),
                    "reason": reason_txt,
                })
            elif state == "REOPENED":
                state = "CLOSED"
                closure_count += 1
                last_closed_at = c["date"]
                events.append({
                    "kind": "RE_CLOSED",
                    "cycle": reopen_count,
                    "date": c["date"],
                    "commit_hash": c["commit_hash"],
                    "full_hash": c["full_hash"],
                    "author": c["author"],
                    "summary": _clean_subject(subj),
                    "reason": reason_txt,
                })
            else:
                # Subsequent closure commit in same CLOSED state — refresh timestamp
                last_closed_at = c["date"]
        else:
            if state == "CLOSED":
                state = "REOPENED"
                reopen_count += 1
                last_reopen_at = c["date"]
                last_reopen_reason = reason_txt
                events.append({
                    "kind": "REOPENED",
                    "cycle": reopen_count,
                    "date": c["date"],
                    "commit_hash": c["commit_hash"],
                    "full_hash": c["full_hash"],
                    "author": c["author"],
                    "summary": _clean_subject(subj),
                    "reason": reason_txt,
                })
            elif state == "REOPENED":
                events.append({
                    "kind": "REOPEN_PUSH",
                    "cycle": reopen_count,
                    "date": c["date"],
                    "commit_hash": c["commit_hash"],
                    "full_hash": c["full_hash"],
                    "author": c["author"],
                    "summary": _clean_subject(subj),
                    "reason": reason_txt,
                })

    if reopen_count == 0 and closure_count == 0:
        return empty

    return {
        "state": state,
        "reopen_count": reopen_count,
        "closure_count": closure_count,
        "was_reopened": reopen_count > 0,
        "currently_reopened": state == "REOPENED",
        "first_closed_at": first_closed_at,
        "last_closed_at": last_closed_at,
        "last_reopen_at": last_reopen_at,
        "last_reopen_reason": last_reopen_reason,
        "events": events,
    }


def render_wo_lifecycle_markdown_section(lifecycle, repo_url=""):
    """Formats a per-WO Markdown Closure & Reopen Lifecycle Audit section."""
    if not lifecycle or (lifecycle.get("closure_count", 0) == 0 and lifecycle.get("reopen_count", 0) == 0):
        return ""

    evts = lifecycle.get("events", [])
    if not evts:
        return ""

    reopen_cnt = lifecycle.get("reopen_count", 0)
    cur_state = lifecycle.get("state", "CLOSED")
    if reopen_cnt > 0:
        headline = f"`🔄 Reopened {reopen_cnt}×` · Current Lifecycle State: `{cur_state}`"
    else:
        headline = f"`🔒 Closed cleanly (0 reopens)` · Closed: `{lifecycle.get('first_closed_at', '-')}`"

    lines = [
        "",
        "## 🔄 Closure & Reopen Lifecycle Audit Trail",
        "",
        f"> {headline}",
        "",
        "| Cycle | Lifecycle Event | Date (IST) | Commit | Author | Cause / Change Summary |",
        "| :---: | :--- | :---: | :---: | :---: | :--- |",
    ]
    kind_labels = {
        "CLOSED": "🔒 CLOSED",
        "REOPENED": "🔄 REOPENED",
        "REOPEN_PUSH": "🛠️ Post-Reopen Push",
        "RE_CLOSED": "✅ RE-CLOSED",
    }
    for e in evts:
        lbl = kind_labels.get(e.get("kind", ""), e.get("kind", ""))
        ch = e.get("commit_hash", "-")
        if repo_url and e.get("full_hash"):
            c_cell = f"[`{ch}`]({repo_url}/commit/{e['full_hash']})"
        elif repo_url and ch != "-":
            c_cell = f"[`{ch}`]({repo_url}/commit/{ch})"
        else:
            c_cell = f"`{ch}`"
        detail = str(e.get("reason") or e.get("summary") or "-").replace("|", "\\|")
        lines.append(
            f"| `#{e.get('cycle', 0)}` | **{lbl}** | `{e.get('date', '-')}` | {c_cell} | `@{e.get('author', '-')}` | {detail} |"
        )
    lines.append("")
    return "\n".join(lines)


def render_master_lifecycle_audit_md(repos_data, checked_at):
    """Generates LIFECYCLE_AUDIT_LOG.md in the Command Center repo."""
    reopened_wos = []
    clean_closed_wos = []
    all_events = []

    for r in (repos_data or []):
        for w in r.get("work_orders", []):
            lc = w.get("lifecycle") or {}
            if lc.get("reopen_count", 0) > 0:
                reopened_wos.append((r, w, lc))
            elif lc.get("closure_count", 0) > 0:
                clean_closed_wos.append((r, w, lc))
            for e in lc.get("events", []):
                all_events.append((r, w, lc, e))

    still_open_cnt = sum(1 for _, _, lc in reopened_wos if lc.get("currently_reopened"))
    reclosed_cnt = len(reopened_wos) - still_open_cnt

    lines = [
        "<div align=\"center\">",
        "",
        "# 🔄 Paltro-SD01 — Work Order Closure, Reopen & Re-Closure Audit Log",
        "",
        f"[![Reopened WOs](https://img.shields.io/badge/Reopened%20WOs-{len(reopened_wos)}-F59E0B?style=flat-square)](#) "
        f"[![Currently Open Patches](https://img.shields.io/badge/Still%20Reopened-{still_open_cnt}-{'EF4444' if still_open_cnt else '2EA043'}?style=flat-square)](#) "
        f"[![Re-Closed](https://img.shields.io/badge/Re--Closed-{reclosed_cnt}-2EA043?style=flat-square)](#) "
        f"[![Clean Closed](https://img.shields.io/badge/Closed%20Cleanly-{len(clean_closed_wos)}-0A84FF?style=flat-square)](#)",
        "",
        "**Complete immutable trace of every Work Order closed, reopened after release (with root-cause reason), pushed during rework, and re-closed.**",
        "",
        "[🖥️ Live Dashboard](https://paltro-sd01.github.io) · [📱 Android App](https://paltro-sd01.github.io/app.html) · [📊 Weekly Digest](WEEKLY_ENGINEERING_REPORT.md)",
        "",
        "</div>",
        "",
        "---",
        "",
        "> [!IMPORTANT]",
        f"> **Last Audited:** `{checked_at} (IST)` · Derived strictly read-only from Git commit history across all 6 Software Department repositories.",
        "",
        f"## 🚨 Reopened & Re-Closed Work Orders ({len(reopened_wos)})",
        "",
    ]

    if reopened_wos:
        lines.extend([
            "| Rig | Work Order | Current Status | Reopen Cycles | First Closed | Reopened On | Latest Closed | What Triggered Reopen (Root Cause) |",
            "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        ])
        for r, w, lc in reopened_wos:
            st_lbl = "⚠️ `REOPENED`" if lc.get("currently_reopened") else "✅ `RE-CLOSED`"
            reason = str(lc.get("last_reopen_reason") or "-").replace("|", "\\|")
            gh_wo = f"{r['github_url']}/blob/main/{quote(w['name'])}/CHANGELOG.md"
            lines.append(
                f"| [**{r['name']}**]({r['github_url']}) | [**{w['name']}**]({gh_wo}) (`{w.get('version', 'v01')}`) | "
                f"{st_lbl} | **`{lc.get('reopen_count', 0)}×`** | `{lc.get('first_closed_at', '-')[:10]}` | "
                f"`{lc.get('last_reopen_at', '-')[:10]}` | `{(lc.get('last_closed_at', '-') if not lc.get('currently_reopened') else 'Still Open')[:10]}` | {reason} |"
            )
    else:
        lines.append("- ✅ No Work Orders have needed reopening after closure yet.")

    lines.extend([
        "",
        f"## 📜 Chronological Transition Ledger (All Reopened WO Events — {sum(1 for _, _, lc, _ in all_events if lc.get('reopen_count', 0) > 0)} Events)",
        "",
        "| Date (IST) | Rig | Work Order | Cycle | Event | Commit | Author | Reason / Commit Summary |",
        "| :---: | :--- | :--- | :---: | :--- | :---: | :---: | :--- |",
    ])
    kind_labels = {
        "CLOSED": "🔒 Initial Closed",
        "REOPENED": "🔄 REOPENED",
        "REOPEN_PUSH": "🛠️ Reopen Push",
        "RE_CLOSED": "✅ RE-CLOSED",
    }
    reopen_events = [item for item in all_events if item[2].get("reopen_count", 0) > 0]
    reopen_events.sort(key=lambda x: x[3].get("date", ""), reverse=True)
    for r, w, lc, e in reopen_events:
        ch = e.get("commit_hash", "-")
        fh = e.get("full_hash", ch)
        c_link = f"[`{ch}`]({r['github_url']}/commit/{fh})" if r.get("github_url") and fh else f"`{ch}`"
        reason = str(e.get("reason") or e.get("summary") or "-").replace("|", "\\|")
        lines.append(
            f"| `{e.get('date', '-')}` | **{r['name']}** | `{w['name']}` | `#{e.get('cycle', 0)}` | "
            f"**{kind_labels.get(e.get('kind', ''), e.get('kind', ''))}** | {c_link} | `@{e.get('author', '-')}` | {reason} |"
        )

    lines.extend([
        "",
        "---",
        "<div align=\"center\">",
        "<sub>Auto-generated strictly read-only by <code>wo_lifecycle.py</code> · <a href=\"https://paltro-sd01.github.io\">Paltro-SD01 Command Center</a></sub>",
        "</div>",
        "",
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    import refresh_data
    for cfg in refresh_data.REPOS_CONFIG:
        rp = cfg["local_path"]
        for wo in refresh_data.list_wo_folders(rp, cfg.get("work_order_folders", [])):
            lc = analyze_wo_lifecycle(rp, wo)
            if lc["reopen_count"] > 0 or lc["closure_count"] > 0:
                print(
                    f"{cfg['id']:10s} | {wo:18s} | state={lc['state']:8s} | closed={lc['closure_count']} | "
                    f"reopened={lc['reopen_count']}x | reason={lc['last_reopen_reason'][:60]}"
                )
