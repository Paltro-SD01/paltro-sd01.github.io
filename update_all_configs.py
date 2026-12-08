import os
import subprocess
import sys
import shutil
import re
from urllib.parse import quote

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

import glob
import json
import tempfile
from datetime import datetime, timezone, timedelta

IST_TZ = timezone(timedelta(hours=5, minutes=30))

def find_git_cliff():
    which_bin = shutil.which("git-cliff") or shutil.which("git-cliff.exe")
    if which_bin:
        return which_bin
    local_app = os.environ.get("LOCALAPPDATA", r"C:\Users\Admin\AppData\Local")
    matches = glob.glob(os.path.join(local_app, "Microsoft", "WinGet", "Packages", "*git-cliff*", "**", "git-cliff.exe"), recursive=True)
    if matches:
        return matches[0]
    fallback = r"C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\orhun.git-cliff_Microsoft.Winget.Source_8wekyb3d8bbwe\git-cliff-2.14.1\git-cliff.exe"
    return fallback if os.path.exists(fallback) else "git-cliff"

GIT_CLIFF_BIN = find_git_cliff()
GIT_BIN = shutil.which("git") or shutil.which("git.exe") or "git.exe"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if sys.platform == "win32" else 0

import argparse

def parse_cli_args():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--repo", "-r", default=None, help="Target only a single repository path")
    parser.add_argument("--wo", "-w", default=None, help="Target only a single Work Order folder inside the repo")
    args, unknown = parser.parse_known_args()
    if not args.repo and len(unknown) >= 1 and not unknown[0].startswith("-"):
        args.repo = unknown[0]
    if not args.wo and len(unknown) >= 2 and not unknown[1].startswith("-"):
        args.wo = unknown[1]
    return args

CLI_ARGS = parse_cli_args()

def resolve_repositories():
    """Auto-discovers the 6 Software Department repositories on ANY team PC, or targets ONLY --repo if specified."""
    if CLI_ARGS.repo:
        arg_path = os.path.abspath(CLI_ARGS.repo)
        if os.path.isdir(os.path.join(arg_path, ".git")):
            return [arg_path]
        if os.path.isdir(arg_path):
            root_candidates = [arg_path]
        else:
            root_candidates = []
    else:
        root_candidates = []

    env_root = os.environ.get("PALTRO_REPO_ROOT")
    if env_root:
        root_candidates.append(env_root)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    for cfg_candidate in [
        os.path.join(script_dir, "team_local_config.json"),
        os.path.join(script_dir, "paltro-sd01.github.io", "team_local_config.json"),
    ]:
        if os.path.exists(cfg_candidate):
            try:
                with open(cfg_candidate, "r", encoding="utf-8") as cf:
                    c = json.load(cf)
                    if c.get("repo_root"):
                        root_candidates.append(c["repo_root"])
            except Exception:
                pass

    root_candidates.extend([
        os.path.join(script_dir, "Software Repo"),
        os.path.join(os.path.dirname(script_dir), "Software Repo"),
        r"D:\Projects\Software Repo",
        r"C:\Projects\Software Repo",
    ])

    rel_Layouts = [
        ["BOCLE", "LAB-IQ 150", os.path.join("LAB-IQ", "Airjet"), os.path.join("LAB-IQ", "B2V2"), os.path.join("LAB-IQ", "HFRR Adv"), "LAB-IQ 350"],
        ["BOCLE", "LAB-IQ-150", "AIRJET", "B2V2", "HFRR-ADV", "LAB-IQ-350"],
    ]

    for root in root_candidates:
        if not root or not os.path.isdir(root):
            continue
        found = []
        for layout in rel_Layouts:
            for sub in layout:
                p = os.path.join(root, sub)
                if os.path.isdir(p) and p not in found:
                    found.append(p)
        if found:
            return found

    return [
        r"D:\Projects\Software Repo\BOCLE",
        r"D:\Projects\Software Repo\LAB-IQ 150",
        r"D:\Projects\Software Repo\LAB-IQ\Airjet",
        r"D:\Projects\Software Repo\LAB-IQ\B2V2",
        r"D:\Projects\Software Repo\LAB-IQ\HFRR Adv",
        r"D:\Projects\Software Repo\LAB-IQ 350",
    ]

REPOSITORIES = resolve_repositories()

# ---------------------------------------------------------------------------
# Change categories. Each entry: (commit prefix, changelog group title).
# The SAME list drives git-cliff grouping here and the "Category of Change"
# drop-down in the dashboard's Work Order Automator (keep both in sync).
# ---------------------------------------------------------------------------
CATEGORY_GROUPS = [
    ("fix",      "🐛 Bug Fixes"),
    ("ui",       "🖥️ UI & Front Panel Fixes"),
    ("logic",    "⚙️ Core VI Logic & Loop Updates"),
    ("feat",     "🚀 Features & Initial Build"),
    ("hw",       "🔌 Hardware, DAQ & Motor Communication"),
    ("calib",    "🎯 Calibration & PID Tuning"),
    ("report",   "📄 Reports, PDF & Data Logging"),
    ("config",   "🛠️ Config, INI & Settings"),
    ("perf",     "🚄 Performance & Optimization"),
    ("refactor", "♻️ Refactor & Code Cleanup"),
    ("safety",   "🛡️ Safety, Trips & Interlocks"),
    ("test",     "🧫 Test Validation & Verification"),
    ("build",    "📦 Build, EXE & Installer"),
    ("docs",     "📚 Documentation"),
    ("revert",   "⏪ Reverts & Rollbacks"),
]
MISC_GROUP = "📌 Miscellaneous Updates & Modifications"

README_START = "<!-- WO-STATUS:START (auto-generated by update_all_configs.py - do not edit) -->"
README_END = "<!-- WO-STATUS:END -->"


def list_wo_folders(repo_path):
    """Auto-discovers every Work Order folder that exists in the repository."""
    found = []
    for entry in os.listdir(repo_path):
        full_path = os.path.join(repo_path, entry)
        up = entry.upper()
        if os.path.isdir(full_path) and ("WO" in up or "WORKORDER" in up or "EROSION" in up):
            found.append(entry)
    found.sort()
    return found


def get_commit_body(repo_path, commit_hash):
    """Returns the extra lines (body) of a commit message as a list of non-empty lines."""
    res = subprocess.run([GIT_BIN, "log", "-1", "--format=%b", commit_hash], cwd=repo_path,
                         capture_output=True, text=True, encoding='utf-8', errors='replace',
                         creationflags=NO_WINDOW)
    if res.returncode != 0:
        return []
    return [l.strip() for l in res.stdout.splitlines() if l.strip()]


def strip_commit_prefix(subject):
    """'fix(WO 2485): [CLOSED] text' -> '[CLOSED] text'."""
    return re.sub(r"^[A-Za-z]+(\([^)]*\))?!?:\s*", "", subject).strip()


def md_cell(text):
    return text.replace("|", "\\|")


def is_md_table_separator(line):
    """Returns True for Markdown table separator rows such as '| :--- | :---: |'."""
    return bool(re.match(r"^\|[\s:|-]+\|$", (line or "").strip()))


def get_github_repo_url(repo_path):
    """Resolves the clean HTTPS GitHub repository URL from env or 'origin' remote."""
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    if gh_repo and "/" in gh_repo:
        return f"https://github.com/{gh_repo.strip('/')}"
    res = subprocess.run([GIT_BIN, "remote", "get-url", "origin"], cwd=repo_path,
                         capture_output=True, text=True, encoding="utf-8", errors="replace",
                         creationflags=NO_WINDOW)
    if res.returncode != 0:
        return ""
    raw = res.stdout.strip()
    if not raw:
        return ""
    if raw.startswith("git@github.com:"):
        raw = "https://github.com/" + raw[len("git@github.com:"):]
    if raw.endswith(".git"):
        raw = raw[:-4]
    return raw.rstrip("/") if raw.startswith("http") else ""


def get_latest_tag(repo_path):
    """Returns the most recent Git tag in the repository, or '' if none exist."""
    res = subprocess.run([GIT_BIN, "tag", "--sort=-creatordate"], cwd=repo_path,
                         capture_output=True, text=True, encoding="utf-8", errors="replace",
                         creationflags=NO_WINDOW)
    if res.returncode != 0:
        return ""
    for line in res.stdout.splitlines():
        t = line.strip()
        if t:
            return t
    return ""


def get_latest_wo_tag(repo_path, wo_name):
    """Returns the latest Git tag matching a Work Order folder, or '' if none."""
    res = subprocess.run([GIT_BIN, "tag", "--sort=-creatordate"], cwd=repo_path,
                         capture_output=True, text=True, encoding="utf-8", errors="replace",
                         creationflags=NO_WINDOW)
    if res.returncode != 0:
        return ""
    wo_compact = re.sub(r"[^A-Za-z0-9]", "", wo_name or "").upper()
    if not wo_compact:
        return ""
    for line in res.stdout.splitlines():
        t = line.strip()
        if t and re.sub(r"[^A-Za-z0-9]", "", t).upper().startswith(wo_compact):
            return t
    return ""


_NOISE_COMMIT_RE = re.compile(
    r"^(?:chore.*(?:rebuild|update changelog|upgrade repo)|docs:\s*(?:update CHANGELOG|add comprehensive product README|update work order versions)|style:\s*upgrade LabVIEW changelog)",
    re.I,
)


def is_noise_commit(msg):
    """Returns True for automated changelog/repo-hygiene commits that shouldn't shadow engineering work."""
    s = (msg or "").strip()
    if not s:
        return True
    if "[skip ci]" in s.lower():
        return True
    return bool(_NOISE_COMMIT_RE.match(s))


def extract_change_items(raw_subject, body_lines=None):
    """Splits a commit message (subject + optional body lines, pipe-separated items,
    or numbered '1. ... 2. ...' items) into a clean list of individual change strings."""
    subj = strip_commit_prefix(raw_subject or "")
    stage_prefix = ""
    m_stage = re.match(r"^(\[(?:CLOSED|TESTING|INTEGRATION|REOPENED|IN-DEV|DEV)\])\s*(.*)$", subj, re.I)
    if m_stage:
        stage_prefix = m_stage.group(1).upper() + " "
        subj = m_stage.group(2).strip()

    items = []
    # 1. Pipe-separated changes in subject (e.g. "Change A | Change B | Change C")
    if " | " in subj:
        parts = [p.strip() for p in subj.split(" | ") if p.strip()]
    # 2. Numbered list in subject (e.g. "1. First change 2. Second change 3. Third change")
    elif re.search(r"(?:^|\s)1[\.\)]\s+.+\s+2[\.\)]\s+", subj):
        parts = [p.strip() for p in re.split(r"\s+(?=\d+[\.\)]\s+)", subj) if p.strip()]
    else:
        parts = [subj] if subj else []

    for idx, p in enumerate(parts):
        clean_p = re.sub(r"^[-•*]\s*", "", p).strip()
        if not clean_p:
            continue
        if idx == 0 and stage_prefix and not clean_p.upper().startswith(stage_prefix.strip()):
            clean_p = stage_prefix + clean_p
        items.append(clean_p)

    seen = {re.sub(r"^\d+[\.\)]\s*", "", it).lower().strip() for it in items}
    for b in (body_lines or []):
        for sub_b in (b.split(" | ") if " | " in b else [b]):
            clean_b = re.sub(r"^[-•*]\s*", "", sub_b.strip()).strip()
            if not clean_b or re.match(r"(?i)^co-authored-by:", clean_b):
                continue
            norm = re.sub(r"^\d+[\.\)]\s*", "", clean_b).lower().strip()
            if norm and norm not in seen:
                seen.add(norm)
                items.append(clean_b)

    return items if items else [raw_subject or "Updated work order files"]


def format_items_for_md(items):
    """Formats a list of change items for a Markdown table cell."""
    if not items:
        return "-"
    if len(items) == 1:
        return f"**{md_cell(items[0])}**"
    head = f"**{md_cell(items[0])}**"
    bullets = "".join(f"<br>• {md_cell(it)}" for it in items[1:])
    return head + bullets


def shield_encode(text):
    """Encodes arbitrary badge labels/values cleanly for shields.io URLs."""
    return quote(str(text or "").replace("-", "--").replace("_", "__"), safe="")


def get_repo_display_name(repo_path, repo_url=""):
    """Returns canonical repository display name (e.g. 'BOCLE', 'HFRR-ADV')."""
    if repo_url:
        slug = repo_url.rstrip("/").split("/")[-1].strip()
        if slug:
            return slug
    return os.path.basename(os.path.abspath(repo_path))


def strip_leading_stage_tag(text):
    """Removes redundant leading [CLOSED]/[TESTING]/[INTEGRATION]/[REOPENED]/[IN-DEV] tag
    when a dedicated Status column is already rendered next to the summary."""
    s = str(text or "").strip()
    cleaned = re.sub(r"^\[(?:CLOSED|TESTING|INTEGRATION|REOPENED|IN-DEV|DEV)\]\s*", "", s, flags=re.I).strip()
    return cleaned if cleaned else s


def extract_wo_sort_key(row):
    """Sort active/testing/integration Work Orders first, then closed/archived;
    within each tier sort by newest Work Order number descending."""
    status_up = str(row.get("status", "ACTIVE")).upper()
    folder = str(row.get("folder", ""))
    is_closed = 1 if ("CLOSED" in status_up or "DISCONTINUED" in status_up or "DISCONTINUED" in folder.upper()) else 0
    m = re.search(r"(\d+)", folder)
    wo_num = int(m.group(1)) if m else 0
    return (is_closed, -wo_num, folder.lower())


def sort_wo_rows(rows):
    return sorted(rows, key=extract_wo_sort_key)


def postprocess_wo_changelog(file_path):
    """Expands pipe-separated or numbered change lists inside a git-cliff generated
    WO CHANGELOG.md so every change appears as its own bullet point while preserving Commit ID links."""
    if not os.path.exists(file_path):
        return
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    out = []
    pipe_split = re.compile(r"(?<!\\)\|")
    commit_count = 0
    for line in lines:
        s = line.strip()
        if s.startswith("|") and not is_md_table_separator(s) and not s.startswith("| Date"):
            cells = pipe_split.split(s)[1:-1]
            if len(cells) >= 4:
                commit_count += 1
                desc_cell = cells[2].strip().replace("\\|", "|")
                raw_parts = [p.strip() for p in desc_cell.split("<br>") if p.strip()]
                first_part = raw_parts[0].replace("**", "").strip() if raw_parts else ""
                extra_parts = [p.lstrip("•").strip() for p in raw_parts[1:] if p.strip()]
                items = extract_change_items(first_part, extra_parts)
                cells[2] = f" {format_items_for_md(items)} "
                line = "|" + "|".join(cells) + "|"
        out.append(line)

    text_out = "\n".join(out)
    commit_badge = f"[![Commits](https://img.shields.io/badge/Commits-{commit_count}-0EA5E9?style=flat-square)](#)"
    text_out = text_out.replace("<!-- COMMIT-COUNT-BADGE -->", commit_badge)
    if commit_count == 0 and "*No commits recorded" not in text_out:
        text_out = text_out.rstrip() + "\n\n> ℹ️ *No commits recorded for this Work Order folder yet.*\n\n---\n"

    footer = (
        "\n<div align=\"center\">\n"
        "<sub><a href=\"../CHANGELOG.md\">📋 Master Changelog</a> · "
        "<a href=\"../README.md\">📖 Product README</a> · "
        "<a href=\"https://paltro-sd01.github.io\">🖥️ Live Command Center</a></sub>\n"
        "</div>\n"
    )
    if "Live Command Center</a>" not in text_out:
        text_out = text_out.rstrip() + "\n" + footer

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text_out)


def parse_commit_line(line):
    """Parses formatted git log line into a commit dictionary."""
    if not line or not line.strip():
        return None
    parts = line.strip().split("|")
    if len(parts) >= 5:
        return {
            "hash": parts[0],
            "author": parts[1],
            "date": parts[2],
            "timestamp": int(parts[3]) if parts[3].isdigit() else 0,
            "message": "|".join(parts[4:])
        }
    return None

def get_folder_version(repo_path, folder_name):
    """
    Determines accurate LabVIEW version from version folders (e.g. v01, v02, v07) inside the WO folder.
    Whatever the latest one is, that version is returned.
    """
    folder_path = os.path.join(repo_path, folder_name)
    if not os.path.exists(folder_path):
        return "v01"

    # Priority 1: Direct subdirectories of WO folder (e.g., 'v01', 'v02', ..., 'v07' or 'BOCLE - v05', 'BOCLE - v10- 64 BIT')
    direct_versions = []
    try:
        for d in os.listdir(folder_path):
            dp = os.path.join(folder_path, d)
            if not os.path.isdir(dp):
                continue
            m1 = re.match(r"^v(\d+)", d, re.IGNORECASE)
            if m1:
                direct_versions.append(int(m1.group(1)))
                continue
            m2 = re.search(r"[-_\s]v(\d+)", d, re.IGNORECASE)
            if m2:
                direct_versions.append(int(m2.group(1)))
                continue
    except Exception:
        pass

    if direct_versions:
        return f"v{max(direct_versions):02d}"

    # Priority 2: Builds / exe / nested subdirectories inside the folder (avoiding foreign WO copies)
    nested_versions = []
    for root, dirs, files in os.walk(folder_path):
        if ".git" in root or "node_modules" in root:
            continue
        rel = os.path.relpath(root, folder_path)
        parts = rel.split(os.sep)
        if any(p.startswith("WO ") and p != folder_name for p in parts):
            continue
        for d in dirs:
            m = re.match(r"^v(\d+)", d, re.IGNORECASE)
            if m:
                nested_versions.append(int(m.group(1)))
            else:
                m2 = re.search(r"[-_\s]v(\d+)", d, re.IGNORECASE)
                if m2:
                    nested_versions.append(int(m2.group(1)))

    if nested_versions:
        return f"v{max(nested_versions):02d}"

    # Priority 3: VI or EXE files inside the folder
    file_versions = []
    for root, dirs, files in os.walk(folder_path):
        if ".git" in root or "node_modules" in root:
            continue
        rel = os.path.relpath(root, folder_path)
        parts = rel.split(os.sep)
        if any(p.startswith("WO ") and p != folder_name for p in parts):
            continue
        for f in files:
            if f.endswith(".vi") or f.endswith(".exe"):
                m = re.search(r"[-_\s]v0?(\d+)", f, re.IGNORECASE)
                if m:
                    file_versions.append(int(m.group(1)))

    if file_versions:
        return f"v{max(file_versions):02d}"

    return "v01"

def get_latest_commit_for_folder(repo_path, folder_name):
    """
    Finds the latest real engineering commit for a workorder (filtering out noise/[skip ci] commits):
    Method 1: File changes within folder (excluding changelogs & repo infrastructure)
    Method 2: Commit message mentioning scope (e.g., WO 2485 or WO2485)
    Returns whichever commit is newer.
    """
    candidates = []

    # Method 1: File changes inside the folder
    cmd1 = [
        GIT_BIN, "log", "-n", "15",
        "--format=%h|%an|%ad|%at|%s",
        "--date=format:%Y-%m-%d %H:%M:%S",
        "--", folder_name,
        ":(exclude)*/CHANGELOG.md", ":(exclude)CHANGELOG.md", ":(exclude)README.md",
        ":(exclude).github/**", ":(exclude).githooks/**",
        ":(exclude).gitignore", ":(exclude).gitattributes",
    ]
    res1 = subprocess.run(cmd1, cwd=repo_path, capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=NO_WINDOW)
    if res1.returncode == 0 and res1.stdout.strip():
        for raw_line in res1.stdout.strip().splitlines():
            c1 = parse_commit_line(raw_line)
            if c1 and not is_noise_commit(c1["message"]):
                candidates.append(c1)
                break

    # Method 2: Scope search in commit messages
    wo_clean = folder_name.replace(" ", "").upper()
    cmd2 = [
        GIT_BIN, "log", "-n", "15",
        "-i",
        f"--grep={folder_name}", f"--grep={wo_clean}",
        "--format=%h|%an|%ad|%at|%s",
        "--date=format:%Y-%m-%d %H:%M:%S"
    ]
    res2 = subprocess.run(cmd2, cwd=repo_path, capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=NO_WINDOW)
    if res2.returncode == 0 and res2.stdout.strip():
        for raw_line in res2.stdout.strip().splitlines():
            c2 = parse_commit_line(raw_line)
            if c2 and not is_noise_commit(c2["message"]):
                candidates.append(c2)
                break

    if not candidates:
        return None

    candidates.sort(key=lambda x: x["timestamp"], reverse=True)
    return candidates[0]

def detect_status(commit_msg):
    """Extracts status tag from commit message."""
    if not commit_msg:
        return ""
    
    msg_upper = commit_msg.upper()
    if "[CLOSED]" in msg_upper:
        return "🔒 CLOSED"
    elif "[REOPENED]" in msg_upper:
        return "🔄 REOPENED"
    elif "[TESTING]" in msg_upper:
        return "🧪 TESTING"
    elif "[INTEGRATION]" in msg_upper:
        return "⚡ INTEGRATION"
    elif "[IN-DEV]" in msg_upper or "[DEV]" in msg_upper:
        return "🛠️ IN-DEV"
    
    return ""

def compute_wo_counts(rows):
    total_wo = len(rows)
    closed_wo = sum(1 for r in rows if "CLOSED" in str(r.get("status", "")).upper())
    testing_wo = sum(
        1 for r in rows
        if "TESTING" in str(r.get("status", "")).upper() or "INTEGRATION" in str(r.get("status", "")).upper()
    )
    active_wo = total_wo - closed_wo - testing_wo
    return total_wo, closed_wo, testing_wo, active_wo


def build_status_summary_line(rows, latest_tag="", repo_url=""):
    total_wo, closed_wo, testing_wo, active_wo = compute_wo_counts(rows)
    reopened_now = sum(1 for r in rows if r.get("currently_reopened"))
    reopened_hist = sum(1 for r in rows if r.get("was_reopened") and not r.get("currently_reopened"))
    reopen_parts = []
    if reopened_now:
        reopen_parts.append(f"🔄 **{reopened_now}** Reopened")
    if reopened_hist:
        reopen_parts.append(f"🔁 **{reopened_hist}** Re-Closed")
    reopen_str = (" · " + " · ".join(reopen_parts)) if reopen_parts else ""
    if latest_tag:
        tag_md = f"[`{latest_tag}`]({repo_url}/releases/tag/{latest_tag})" if repo_url else f"`{latest_tag}`"
        tag_part = f" · 🏷️ **Latest Tag:** {tag_md}"
    else:
        tag_part = ""
    return (
        f"> [!NOTE]\n"
        f"> **Portfolio Snapshot:** **{total_wo}** Work Orders · "
        f"🔒 **{closed_wo}** Closed · 🧪 **{testing_wo}** Testing / Integration · 🛠️ **{active_wo}** Active"
        f"{reopen_str}{tag_part}"
    )


def format_commit_link(commit_hash, repo_url=""):
    if not commit_hash or commit_hash == "-":
        return "-"
    if repo_url:
        return f"[`{commit_hash}`]({repo_url}/commit/{commit_hash})"
    return f"`{commit_hash}`"


_LC_NOISE_RE = re.compile(
    r"^(?:chore.*(?:rebuild|update changelog|upgrade repo|ci\):|hooks[,)]|auto-sync)|docs:\s*(?:update CHANGELOG|add comprehensive product README|update work order versions|upgrade README)|style:\s*upgrade LabVIEW changelog)",
    re.I,
)
_LC_STAGE_STRIP_RE = re.compile(r"^\[(?:CLOSED|TESTING|INTEGRATION|REOPENED|ACTIVE)\]\s*", re.I)
_LC_FW_STRIP_RE = re.compile(r"^\[FW:[^\]]+\]\s*", re.I)


def _norm_wo_token_lc(s):
    return re.sub(r"[^A-Za-z0-9]", "", str(s or "")).upper()


def _is_noise_commit_lc(subj):
    s = (subj or "").strip()
    if not s or "[skip ci]" in s.lower() or is_noise_commit(s):
        return True
    return bool(_LC_NOISE_RE.match(s))


def _belongs_to_wo_lifecycle(subj, target_wo):
    """Exact match to wo_lifecycle._belongs_to_wo: filters commits scoped to a different WO unless general [CLOSED]."""
    m = re.match(r"^[A-Za-z]+\(([^)]+)\)", subj or "")
    if not m:
        return True
    scope = m.group(1).strip()
    up_scope = scope.upper()
    if "WO" not in up_scope and "EROSION" not in up_scope and "WORKORDER" not in up_scope:
        return True
    if _norm_wo_token_lc(scope) == _norm_wo_token_lc(target_wo):
        return True
    if "[CLOSED]" in (subj or "").upper() and "GENERAL" in (subj or "").upper():
        return True
    return False


def _clean_subject_lc(subj):
    s = re.sub(r"^[A-Za-z]+(\([^)]*\))?!?:\s*", "", str(subj or "")).strip()
    for _ in range(3):
        s = _LC_STAGE_STRIP_RE.sub("", s).strip()
        s = _LC_FW_STRIP_RE.sub("", s).strip()
    return s or str(subj or "").strip()


def _extract_reopen_reason_inline(subject, body_lines):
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
    clean_subj = _clean_subject_lc(subject)
    if explicit:
        base = "; ".join(explicit)
        if clean_subj and clean_subj.lower() not in base.lower():
            return f"{base} — {clean_subj}"
        return base
    if extra:
        return f"{clean_subj} ({'; '.join(extra[:2])})"
    return clean_subj


def _is_closed_commit_lc(subject):
    up = (subject or "").upper()
    return "[CLOSED]" in up or bool(re.search(r"\bWORK\s*ORDER\s+CLOSED\b|\bWORKORDER\s+CLOSED\b", up))


def _is_reopen_tagged_lc(subject):
    return "[REOPENED]" in (subject or "").upper()


def analyze_wo_lifecycle_inline(repo_path, wo_folder):
    """Tracks CLOSED -> REOPENED -> RE-CLOSED cycles (identical rules to wo_lifecycle.py)."""
    empty = {
        "wo": wo_folder,
        "state": "ACTIVE",
        "closure_count": 0,
        "reopen_count": 0,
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

    wo_compact = _norm_wo_token_lc(wo_folder)
    queries = [
        [GIT_BIN, "-C", repo_path, "log", "--reverse", "--format=@@@%H|%h|%an|%ai|%s%x1e%b%x1e", "--", wo_rel, f"{wo_rel}/CHANGELOG.md"],
        [GIT_BIN, "-C", repo_path, "log", "--reverse", "-i", f"--grep=({wo_folder})", f"--grep=({wo_compact})", "--format=@@@%H|%h|%an|%ai|%s%x1e%b%x1e"],
    ]
    raw_by_hash = {}
    for cmd in queries:
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
            if res.returncode != 0 or not res.stdout:
                continue
            for chunk in res.stdout.split("@@@")[1:]:
                segs = chunk.split("\x1e")
                hdr = segs[0].strip().splitlines()[0] if segs[0].strip() else ""
                parts = hdr.split("|", 4)
                if len(parts) < 5:
                    continue
                full_h, short_h, author, dt_str, subj = [x.strip() for x in parts]
                if _is_noise_commit_lc(subj) or not _belongs_to_wo_lifecycle(subj, wo_folder):
                    continue
                body_lines = [l.strip() for l in (segs[1] if len(segs) > 1 else "").splitlines() if l.strip()]
                raw_by_hash[full_h] = {
                    "full_hash": full_h,
                    "hash": short_h,
                    "author": author,
                    "date": dt_str[:19],
                    "subject": subj,
                    "body": body_lines,
                }
        except Exception:
            continue

    if not raw_by_hash:
        return empty
    commits = sorted(raw_by_hash.values(), key=lambda x: x["date"])
    if not commits:
        return empty

    state = "OPEN"
    closure_count = 0
    reopen_count = 0
    first_closed_at = ""
    last_closed_at = ""
    last_reopen_at = ""
    last_reopen_reason = ""
    events = []

    for c in commits:
        subj = c["subject"]
        is_closed = _is_closed_commit_lc(subj)
        is_reopen_tag = _is_reopen_tagged_lc(subj)
        reason_txt = _extract_reopen_reason_inline(subj, c["body"])
        clean_sum = _clean_subject_lc(subj)

        if is_closed and not is_reopen_tag:
            if state == "OPEN":
                state = "CLOSED"
                closure_count += 1
                first_closed_at = c["date"]
                last_closed_at = c["date"]
                events.append({
                    "cycle": f"v{closure_count}", "kind": "CLOSED", "badge": "🔒 CLOSED",
                    "date": c["date"], "hash": c["hash"], "commit_hash": c["hash"], "full_hash": c["full_hash"],
                    "author": c["author"], "summary": clean_sum, "reason": reason_txt,
                })
            elif state == "REOPENED":
                state = "CLOSED"
                closure_count += 1
                last_closed_at = c["date"]
                events.append({
                    "cycle": f"C{closure_count}", "kind": "RE_CLOSED", "badge": "🔁 RE-CLOSED",
                    "date": c["date"], "hash": c["hash"], "commit_hash": c["hash"], "full_hash": c["full_hash"],
                    "author": c["author"], "summary": clean_sum, "reason": reason_txt,
                })
            else:
                last_closed_at = c["date"]
        else:
            if state == "CLOSED":
                state = "REOPENED"
                reopen_count += 1
                last_reopen_at = c["date"]
                last_reopen_reason = reason_txt
                events.append({
                    "cycle": f"R{reopen_count}", "kind": "REOPENED", "badge": "🔄 REOPENED",
                    "date": c["date"], "hash": c["hash"], "commit_hash": c["hash"], "full_hash": c["full_hash"],
                    "author": c["author"], "summary": clean_sum, "reason": reason_txt,
                })
            elif state == "REOPENED":
                events.append({
                    "cycle": f"R{reopen_count}", "kind": "REOPEN_PUSH", "badge": "🔧 POST-REOPEN PUSH",
                    "date": c["date"], "hash": c["hash"], "commit_hash": c["hash"], "full_hash": c["full_hash"],
                    "author": c["author"], "summary": clean_sum, "reason": reason_txt,
                })

    if reopen_count == 0 and closure_count == 0:
        return empty

    return {
        "wo": wo_folder,
        "state": state,
        "closure_count": closure_count,
        "reopen_count": reopen_count,
        "was_reopened": reopen_count > 0,
        "currently_reopened": state == "REOPENED",
        "first_closed_at": first_closed_at,
        "last_closed_at": last_closed_at,
        "last_reopen_at": last_reopen_at,
        "last_reopen_reason": last_reopen_reason,
        "events": events,
    }


def _format_lifecycle_table_cells(r):
    """Returns (status_cell, extra_summary_html) incorporating lifecycle badges."""
    raw_status = r.get("status") if r.get("raw_status") else "🛠️ ACTIVE"
    if r.get("currently_reopened"):
        status_cell = "`🔄 REOPENED`"
        reason = md_cell(r.get("last_reopen_reason") or "Post-closure code pushed")
        extra = f"<br>⚠️ **Reopened ({r.get('reopen_count', 1)}×) — Pending Re-Closure:** {reason}"
        return status_cell, extra
    if r.get("was_reopened"):
        n = r.get("reopen_count", 1)
        base_status = raw_status.replace("CLOSED", "RE-CLOSED") if "CLOSED" in raw_status else raw_status
        status_cell = f"`{base_status}`<br>`🔄 Reopened {n}×`"
        reason = md_cell(r.get("last_reopen_reason") or "Reopened after prior closure")
        extra = f"<br>🔄 **Reopen History ({n}×):** {reason}"
        return status_cell, extra
    return f"`{raw_status}`", ""


def render_wo_lifecycle_section_inline(lc, repo_url=""):
    """Renders the per-WO Closure & Reopen Lifecycle Audit Trail section."""
    if not lc or (lc.get("closure_count", 0) == 0 and lc.get("reopen_count", 0) == 0):
        return ""
    lines = ["## 🔄 Closure & Reopen Lifecycle Audit Trail", ""]
    if lc.get("currently_reopened"):
        alert = "IMPORTANT"
        headline = f"**WORK ORDER REOPENED ({lc['reopen_count']}×) — PENDING RE-CLOSURE**"
    elif lc.get("was_reopened"):
        alert = "NOTE"
        headline = f"**Re-Closed after {lc['reopen_count']} Reopen Cycle(s)** ({lc['closure_count']} total closures)"
    else:
        alert = "TIP"
        headline = f"**Closed Cleanly** on `{lc.get('first_closed_at', '-')}` (0 post-closure reopens)"
    lines.append(f"> [!{alert}]")
    lines.append(f"> {headline}")
    if lc.get("first_closed_at"):
        lines.append(f"> **First Closed:** `{lc['first_closed_at']}` · **Latest Closed:** `{lc.get('last_closed_at') or '-'}`")
    if lc.get("was_reopened"):
        lines.append(f"> **Last Reopened:** `{lc.get('last_reopen_at') or '-'}` · **Root Cause / Reason:** {md_cell(lc.get('last_reopen_reason') or '-')}")
    lines.extend([
        "",
        "| Cycle | Event | Timestamp (IST) | Commit | Author | Engineering Summary / Reopen Reason |",
        "| :---: | :--- | :---: | :---: | :--- | :--- |",
    ])
    for ev in lc.get("events", []):
        commit_cell = format_commit_link(ev.get("hash", "-"), repo_url)
        summary_cell = md_cell(ev.get("summary") or "-")
        if ev.get("kind") == "REOPENED" and ev.get("reason") and ev["reason"] != ev.get("summary"):
            summary_cell += f"<br>💡 *Reason:* {md_cell(ev['reason'])}"
        lines.append(
            f"| `{ev['cycle']}` | `{ev['badge']}` | `{ev['date']}` | {commit_cell} | {md_cell(ev['author'])} | {summary_cell} |"
        )
    return "\n".join(lines)


def append_wo_lifecycle_section(changelog_path, repo_path, wo_folder, repo_url=""):
    """Injects or refreshes the idempotent lifecycle audit trail in `<WO>/CHANGELOG.md`."""
    if not os.path.isfile(changelog_path):
        return
    try:
        lc = analyze_wo_lifecycle_inline(repo_path, wo_folder)
        section = render_wo_lifecycle_section_inline(lc, repo_url=repo_url or get_github_repo_url(repo_path))
        with open(changelog_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        content = re.sub(r"\n?<!-- LIFECYCLE-AUDIT:START -->[\s\S]*?<!-- LIFECYCLE-AUDIT:END -->\n?", "\n", content)
        content = re.sub(r"\n?## 🔄 Closure & Reopen Lifecycle Audit Trail[\s\S]*?(?=\n## |\n---|\Z)", "\n", content)
        if not section:
            with open(changelog_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(content.rstrip() + "\n")
            return
        block = f"<!-- LIFECYCLE-AUDIT:START -->\n{section}\n<!-- LIFECYCLE-AUDIT:END -->"
        m_sep = re.search(r"(\n---\n|\n## \[)", content)
        if m_sep:
            idx = m_sep.start()
            new_content = content[:idx].rstrip() + "\n\n" + block + "\n" + content[idx:].lstrip("\n")
        else:
            new_content = content.rstrip() + "\n\n" + block + "\n"
        with open(changelog_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_content)
    except Exception as exc:
        print(f"  [Warn] Lifecycle audit append skipped for {wo_folder}: {exc}")


def build_master_changelog(repo_path, repo_url="", latest_tag=""):
    """Scans all WO folders, gathers latest commits & versions, writes root CHANGELOG.md.
    Returns the collected rows so the README status table can reuse them."""
    if not repo_url:
        repo_url = get_github_repo_url(repo_path)
    if not latest_tag:
        latest_tag = get_latest_tag(repo_path)

    repo_name = get_repo_display_name(repo_path, repo_url)
    wo_folders = list_wo_folders(repo_path)
    rows = []

    for folder in wo_folders:
        commit_info = get_latest_commit_for_folder(repo_path, folder)
        version_str = get_folder_version(repo_path, folder)
        lc = analyze_wo_lifecycle_inline(repo_path, folder)
        if commit_info:
            status = detect_status(commit_info["message"])
            if lc.get("currently_reopened"):
                status = "🔄 REOPENED"
            body_lines = get_commit_body(repo_path, commit_info["hash"])
            items = extract_change_items(commit_info["message"], body_lines)
            clean_items = list(items)
            if clean_items:
                clean_items[0] = strip_leading_stage_tag(clean_items[0])
            rows.append({
                "folder": folder,
                "version": version_str,
                "status": status or "🛠️ ACTIVE",
                "raw_status": status,
                "hash": commit_info["hash"],
                "date": commit_info["date"],
                "author": commit_info["author"],
                "subject": clean_items[0],
                "items": clean_items,
                "was_reopened": lc.get("was_reopened", False),
                "currently_reopened": lc.get("currently_reopened", False),
                "reopen_count": lc.get("reopen_count", 0),
                "closure_count": lc.get("closure_count", 0),
                "last_reopen_reason": lc.get("last_reopen_reason", ""),
                "lifecycle": lc,
            })
        else:
            rows.append({
                "folder": folder,
                "version": version_str,
                "status": "🛠️ ACTIVE",
                "raw_status": "",
                "hash": "-",
                "date": "-",
                "author": "-",
                "subject": "No commit history recorded",
                "items": ["No commit history recorded"],
            })

    sorted_rows = sort_wo_rows(rows)
    total_wo, closed_wo, testing_wo, active_wo = compute_wo_counts(sorted_rows)
    dated = [r["date"] for r in sorted_rows if r.get("date") and r["date"] != "-"]
    latest_activity_ist = max(dated) if dated else "No recorded activity"

    table_lines = []
    for r in sorted_rows:
        wo_link = f"[**{r['folder']}**]({quote(r['folder'])}/CHANGELOG.md)"
        commit_cell = format_commit_link(r["hash"], repo_url)
        summary = format_items_for_md(r["items"]) if r["hash"] != "-" else "*No commit history recorded*"
        author_cell = f"`@{r['author']}`" if r["author"] != "-" else "-"
        status_cell, summary_extra = _format_lifecycle_table_cells(r)
        summary_full = f"{summary}{summary_extra}"
        table_lines.append(
            f"| {wo_link} | `{r['version']}` | {status_cell} | {commit_cell} | {r['date']} | {summary_full} | {author_cell} |"
        )

    badges = [
        f"[![Work Orders](https://img.shields.io/badge/Work%20Orders-{total_wo}-0A84FF?style=flat-square)](#)",
        f"[![Closed](https://img.shields.io/badge/Closed-{closed_wo}-2EA043?style=flat-square)](#)",
        f"[![Testing](https://img.shields.io/badge/Testing%20%2F%20Int-{testing_wo}-F59E0B?style=flat-square)](#)",
        f"[![Active](https://img.shields.io/badge/Active-{active_wo}-8B5CF6?style=flat-square)](#)",
    ]
    if latest_tag:
        t_enc = shield_encode(latest_tag)
        t_href = f"{repo_url}/releases/tag/{latest_tag}" if repo_url else "#"
        badges.append(f"[![Latest Release](https://img.shields.io/badge/Release-{t_enc}-success?style=flat-square)]({t_href})")
    badges.append("[![Command Center](https://img.shields.io/badge/Dashboard-paltro--sd01.github.io-0EA5E9?style=flat-square)](https://paltro-sd01.github.io)")

    releases_link = f"{repo_url}/releases" if repo_url else "#"
    tag_cell = f"[`{latest_tag}`]({repo_url}/releases/tag/{latest_tag})" if (latest_tag and repo_url) else (f"`{latest_tag}`" if latest_tag else "`Unpublished`")

    markdown_content = (
        f"<div align=\"center\">\n\n"
        f"# ⚙️ {repo_name} — Master Engineering Changelog\n\n"
        + " ".join(badges) + "\n\n"
        f"**Consolidated Work Order release ledger, LabVIEW version inventory, and engineering commit history.**\n\n"
        f"[📖 Product README](README.md) · [🏷️ GitHub Releases]({releases_link}) · [🖥️ Live Web Dashboard](https://paltro-sd01.github.io) · [📱 Android App](https://paltro-sd01.github.io/app.html)\n\n"
        f"</div>\n\n"
        f"---\n\n"
        f"{build_status_summary_line(sorted_rows, latest_tag, repo_url=repo_url)}  \n"
        f"> *(Active / Testing Work Orders are prioritized at the top, sorted newest-first · Latest Activity: `{latest_activity_ist}`)*\n\n"
        f"| Total Work Orders | 🔒 Closed | 🧪 Testing / Integration | 🛠️ Active | 🏷️ Latest Release |\n"
        f"| :---: | :---: | :---: | :---: | :---: |\n"
        f"| **{total_wo}** | **{closed_wo}** | **{testing_wo}** | **{active_wo}** | {tag_cell} |\n\n"
        f"## 📋 Work Order Index\n\n"
        f"| Work Order / Folder | LabVIEW Version | Status | Last Commit | Last Updated (IST) | Latest Engineering Summary | Author |\n"
        f"| :--- | :---: | :---: | :---: | :---: | :--- | :---: |\n"
        + "\n".join(table_lines)
        + "\n\n"
        "<details>\n"
        "<summary>🧭 Status Legend &amp; Commit Categorization Guide</summary>\n\n"
        "- `🔒 CLOSED` — Validated on hardware & signed off for production delivery\n"
        "- `🧪 TESTING` — Feature complete, currently undergoing rig QA verification\n"
        "- `⚡ INTEGRATION` — Active cross-department integration with Firmware / DAQ\n"
        "- `🔄 REOPENED` — Post-release issue or field revision under active fix\n"
        "- `🛠️ ACTIVE / IN-DEV` — Active LabVIEW / Python development in progress\n"
        "- **Categorization Prefixes:** `feat`, `fix`, `ui`, `logic`, `hw`, `calib`, `report`, `config`, `perf`, `refactor`, `safety`, `test`, `build`, `docs`, `revert`\n\n"
        "</details>\n\n"
        "---\n"
        "<div align=\"center\">\n"
        "<sub>Automatically maintained by <code>update_all_configs.py</code> &amp; GitHub Actions CI · <a href=\"https://paltro-sd01.github.io\">Paltro-SD01 Command Center</a></sub>\n"
        "</div>\n"
    )

    root_changelog_path = os.path.join(repo_path, "CHANGELOG.md")
    with open(root_changelog_path, "w", encoding="utf-8") as f:
        f.write(markdown_content)

    print(f"  [Success] Built Master Root CHANGELOG.md with Version column for {len(wo_folders)} Work Orders.")
    return sorted_rows


def _format_readme_row(r, repo_url=""):
    wo_link = f"[**{r['folder']}**]({quote(r['folder'])}/CHANGELOG.md)"
    commit = format_commit_link(r["hash"], repo_url)
    items = r.get("items") or [r["subject"]]
    summary = format_items_for_md(items) if r["hash"] != "-" else "*No commit history recorded*"
    status_cell, summary_extra = _format_lifecycle_table_cells(r)
    return f"| {wo_link} | `{r['version']}` | {status_cell} | {commit} | {r['date']} | {summary}{summary_extra} |"


def build_readme_table(rows, repo_url="", latest_tag=""):
    sorted_rows = sort_wo_rows(rows)
    summary_line = build_status_summary_line(sorted_rows, latest_tag, repo_url=repo_url)
    lines = [
        summary_line,
        "",
        "| Work Order | Version | Status | Latest Commit | Last Updated (IST) | Latest Summary |",
        "| :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    if len(sorted_rows) > 8:
        active_or_recent = [r for r in sorted_rows if "CLOSED" not in str(r.get("status", "")).upper()]
        closed_rows = [r for r in sorted_rows if "CLOSED" in str(r.get("status", "")).upper()]
        keep_closed = max(2, 8 - len(active_or_recent))
        primary_rows = active_or_recent + closed_rows[:keep_closed]
        archived_rows = closed_rows[keep_closed:]
    else:
        primary_rows = sorted_rows
        archived_rows = []

    for r in primary_rows:
        lines.append(_format_readme_row(r, repo_url=repo_url))

    if archived_rows:
        lines.extend([
            "",
            f"<details>",
            f"<summary>📦 View {len(archived_rows)} Archived Closed Work Orders (Click to expand)</summary>",
            "",
            "| Work Order | Version | Status | Latest Commit | Last Updated (IST) | Latest Summary |",
            "| :--- | :---: | :---: | :---: | :---: | :--- |",
        ])
        for r in archived_rows:
            lines.append(_format_readme_row(r, repo_url=repo_url))
        lines.extend(["", "</details>"])

    lines.append("")
    lines.append(f"> 📜 *[Open Full Master Changelog →](CHANGELOG.md)*")
    return "\n".join(lines)


def update_readme_status(repo_path, rows, repo_url="", latest_tag=""):
    """Keeps the 'Tracked Work Orders & Status' table in README.md in sync with the repo."""
    readme_path = os.path.join(repo_path, "README.md")
    if not os.path.exists(readme_path):
        print("  [Skipped] No README.md found for status table.")
        return

    with open(readme_path, "r", encoding="utf-8", newline="") as f:
        original = f.read()
    text = original.replace("\r\n", "\n")

    badge_style = "?style=flat-square" if "style=flat-square" in text else ".svg"
    # Auto-sync top shields.io badges (Latest Tag & Work Orders)
    if latest_tag:
        tag_shield = shield_encode(latest_tag)
        tag_href = f"{repo_url}/releases/tag/{latest_tag}" if repo_url else "#"
        text = re.sub(
            r"\[!\[Latest Tag\]\(https://img\.shields\.io/badge/Release-[^)]+\)\]\([^)]+\)",
            f"[![Latest Tag](https://img.shields.io/badge/Release-{tag_shield}-success{badge_style})]({tag_href})",
            text,
            count=1,
        )
    if rows:
        recent_wos = [r["folder"] for r in rows[:5]]
        wo_parts = []
        for idx, wf in enumerate(recent_wos):
            if idx == 0:
                wo_parts.append(wf)
            else:
                wo_parts.append(re.sub(r"^WO\s+", "", wf, flags=re.I))
        wo_badge_raw = " | ".join(wo_parts)
        wo_shield = shield_encode(wo_badge_raw)
        text = re.sub(
            r"\[!\[Work Orders\]\(https://img\.shields\.io/badge/Work%20Orders-[^)]+\)\]\([^)]+\)",
            f"[![Work Orders](https://img.shields.io/badge/Work%20Orders-{wo_shield}-purple{badge_style})](#)",
            text,
            count=1,
        )

    block = f"{README_START}\n{build_readme_table(rows, repo_url=repo_url, latest_tag=latest_tag)}\n{README_END}"

    # Normalize heading title so all READMEs explicitly show 'Tracked Work Orders & Status'
    text = re.sub(
        r"^##\s+.*(Tracked Work Orders|Work Order Status|Tracked Software Status).*$",
        "## 📋 Tracked Work Orders & Status",
        text,
        count=1,
        flags=re.M,
    )

    if README_START in text and README_END in text:
        pre, rest = text.split(README_START, 1)
        _, post = rest.split(README_END, 1)
        new_text = pre + block + post
    else:
        m = re.search(r"^##\s+.*Tracked Work Orders & Status.*$", text, re.M)
        if not m:
            print("  [Warning] README.md has no 'Tracked Work Orders' section - status table not updated.")
            return
        start = m.end()
        nxt = re.search(r"^## ", text[start:], re.M)
        end = start + nxt.start() if nxt else len(text)
        section = text[start:end]
        tbl = re.search(r"(?:^\|.*\n?)+", section, re.M)
        if tbl:
            new_section = section[:tbl.start()] + block + "\n" + section[tbl.end():]
        else:
            new_section = "\n\n" + block + "\n" + section
        new_text = text[:start] + new_section + text[end:]

    if "\r\n" in original:
        new_text = new_text.replace("\n", "\r\n")
    if new_text != original:
        with open(readme_path, "w", encoding="utf-8", newline="") as f:
            f.write(new_text)
        print(f"  [Success] README.md 'Tracked Work Orders & Status' updated ({len(rows)} work orders).")
    else:
        print("  [OK] README.md status table already up to date.")


def generate_folder_cliff_config(wo_name, version_tag, repo_url="", status="", latest_wo_tag=""):
    """
    Generates git-cliff configuration for an individual Work Order folder.
    The FULL commit message (subject + every extra line the engineer typed) is listed,
    with IST timezone, noise filtering, and clickable commit links.
    """
    parsers = [
        r"""{ message = '(?i)\[skip ci\]', skip = true }""",
        r"""{ message = '(?i)^chore.*(rebuild|update changelog|upgrade repo)', skip = true }""",
        r"""{ message = '(?i)^docs:\s*(update CHANGELOG|add comprehensive product README|update work order versions)', skip = true }""",
        r"""{ message = '(?i)^style:\s*upgrade LabVIEW changelog', skip = true }""",
        r"""{ message = '(?i)\[CLOSED\]', group = "🔒 Releases & Closed Milestones" }""",
        r"""{ message = '(?i)\[REOPENED\]', group = "🔄 Reopened Issues & Hotfixes" }""",
    ]
    # New-style categories win over the [TESTING]/[INTEGRATION] stage tags so a
    # "Hardware + Testing" commit is filed under Hardware (the tag stays visible in the text).
    legacy = ("fix", "ui", "logic", "feat")
    for prefix, title in CATEGORY_GROUPS:
        if prefix not in legacy:
            parsers.append("{ message = '(?i)^" + prefix + r"\b', group = " + '"' + title + '" }')
    parsers.append(r"""{ message = '(?i)\[TESTING\]', group = "🧪 Testing & QA Logs" }""")
    parsers.append(r"""{ message = '(?i)\[INTEGRATION\]', group = "⚡ Module Integration & System Tests" }""")
    for prefix, title in CATEGORY_GROUPS:
        if prefix in legacy:
            parsers.append("{ message = '(?i)^" + prefix + r"\b', group = " + '"' + title + '" }')
    parsers.append('{ message = \'.*\', group = "' + MISC_GROUP + '" }')
    parsers_toml = ",\n    ".join(parsers)

    ver_enc = shield_encode(version_tag or "v01")
    clean_status = status or "🛠️ ACTIVE"
    st_color = "2EA043" if "CLOSED" in clean_status else ("F59E0B" if ("TESTING" in clean_status or "INTEGRATION" in clean_status) else "0A84FF")
    st_text = re.sub(r"^[^\w]+", "", clean_status).strip() or "ACTIVE"
    st_enc = shield_encode(st_text)

    badges = [
        f"[![Version](https://img.shields.io/badge/LabVIEW-{ver_enc}-8B5CF6?style=flat-square)](#)",
        f"[![Status](https://img.shields.io/badge/Status-{st_enc}-{st_color}?style=flat-square)](#)",
        "<!-- COMMIT-COUNT-BADGE -->",
        "[![Timezone](https://img.shields.io/badge/Timezone-IST%20UTC%2B5%3A30-64748B?style=flat-square)](#)",
    ]
    if latest_wo_tag:
        t_enc = shield_encode(latest_wo_tag)
        t_href = f"{repo_url}/releases/tag/{latest_wo_tag}" if repo_url else "#"
        badges.append(f"[![Release Tag](https://img.shields.io/badge/Tag-{t_enc}-success?style=flat-square)]({t_href})")
    badges_str = " ".join(badges)

    if repo_url:
        commit_cell_tpl = f"[`{{{{ commit.id | truncate(length=7, end=\"\") }}}}`]({repo_url}/commit/{{{{ commit.id }}}})"
    else:
        commit_cell_tpl = "`{{ commit.id | truncate(length=7, end=\"\") }}`"

    template = r"""[changelog]
header = '''<div align="center">

[⬅️ Product README](../README.md) · [📋 Master Changelog](../CHANGELOG.md) · [🖥️ Live Dashboard](https://paltro-sd01.github.io) · [📱 Android App](https://paltro-sd01.github.io/app.html)

# 📋 Work Order Detailed History: __WO__

__BADGES__

**Complete chronological engineering log of LabVIEW updates, DAQ changes, UI revisions, bug fixes, and QA verification.**

</div>

---

> [!TIP]
> Each commit hash links directly to the exact file diff on GitHub. View consolidated cross-rig telemetry on the [Paltro-SD01 Command Center](https://paltro-sd01.github.io).

'''
body = '''
{% for group, commits in commits | group_by(attribute="group") %}
### {{ group }}

| Date & Time (IST) | Commit ID | Description | Author |
| :---: | :---: | :--- | :---: |
{% for commit in commits %}{% set lines = commit.message | split(pat="\n") %}{% set subj = lines | first | trim %}{% if subj is matching("^[A-Za-z]+(\([^)]*\))?!?: ") %}{% set parts = subj | split(pat=": ") %}{% set subj = parts | slice(start=1) | join(sep=": ") %}{% endif %}| {{ commit.author.timestamp | date(format="%Y-%m-%d %H:%M:%S", timezone="Asia/Kolkata") }} | __COMMIT_CELL__ | **{{ subj | upper_first | replace(from="|", to="\|") }}**{% for l in lines | slice(start=1) %}{% if l | trim | length > 0 %}<br>• {{ l | trim | replace(from="|", to="\|") }}{% endif %}{% endfor %} | `@{{ commit.author.name }}` |
{% endfor %}
{% endfor %}
---
'''
trim = true

[git]
conventional_commits = false
filter_unconventional = false
ignore_tags = ".*"
include_paths = ["__WO__/**", "__WO__/*"]
exclude_paths = ["**/CHANGELOG.md", "CHANGELOG.md", "README.md", ".github/**", ".githooks/**", ".gitignore", ".gitattributes", "cliff.toml", "**/.cliff.toml"]

commit_parsers = [
    __PARSERS__
]
"""
    return (template.replace("__WO__", wo_name)
                    .replace("__BADGES__", badges_str)
                    .replace("__COMMIT_CELL__", commit_cell_tpl)
                    .replace("__PARSERS__", parsers_toml))


def process_repository(repo_path, target_wo=None):
    print(f"\n=========================================")
    print(f" Processing Repository: {repo_path}")
    if target_wo:
        print(f" Scoped Work Order    : {target_wo} (ONLY this Work Order folder will be updated)")
    print(f"=========================================")

    if not os.path.exists(repo_path):
        print("--> [SKIPPED] Directory does not exist.")
        return

    repo_url = get_github_repo_url(repo_path)
    latest_tag = get_latest_tag(repo_path)

    # STEP 1: Build Master Root CHANGELOG.md (includes Version column & clickable links)
    rows = build_master_changelog(repo_path, repo_url=repo_url, latest_tag=latest_tag)
    row_map = {r["folder"]: r for r in rows}

    # STEP 1b: Keep README 'Tracked Work Orders & Status' table in sync
    update_readme_status(repo_path, rows, repo_url=repo_url, latest_tag=latest_tag)

    # STEP 2: Build Detailed CHANGELOG.md for Work Order Subfolder(s)
    wo_folders = list_wo_folders(repo_path)
    if target_wo:
        t_clean = target_wo.strip().lower()
        matched = [w for w in wo_folders if w.lower() == t_clean]
        if not matched and os.path.isdir(os.path.join(repo_path, target_wo.strip())):
            matched = [target_wo.strip()]
        wo_folders = matched

    # Store temporary git-cliff config in OS temp directory so zero files are created/deleted inside any repo
    temp_cliff_path = os.path.join(tempfile.gettempdir(), f"paltro_cliff_{os.getpid()}.toml")

    for entry in wo_folders:
        full_path = os.path.join(repo_path, entry)
        folder_changelog_path = os.path.join(full_path, "CHANGELOG.md")
        version_str = get_folder_version(repo_path, entry)
        wo_status = row_map.get(entry, {}).get("status", "")
        wo_tag = get_latest_wo_tag(repo_path, entry)

        with open(temp_cliff_path, "w", encoding="utf-8") as f:
            f.write(generate_folder_cliff_config(entry, version_str, repo_url=repo_url, status=wo_status, latest_wo_tag=wo_tag))

        cmd_folder = [
            GIT_CLIFF_BIN,
            "-c", temp_cliff_path,
            "-o", folder_changelog_path
        ]
        res_folder = subprocess.run(
            cmd_folder,
            cwd=repo_path,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            creationflags=NO_WINDOW,
        )

        if res_folder.returncode == 0:
            postprocess_wo_changelog(folder_changelog_path)
            _wo_dir = os.path.dirname(folder_changelog_path)
            append_wo_lifecycle_section(folder_changelog_path, os.path.dirname(_wo_dir), os.path.basename(_wo_dir))
            print(f"  [Success] Individual Log generated: {entry}/CHANGELOG.md (Version: {version_str})")
        else:
            print(f"  [Error] Failed generating {entry}/CHANGELOG.md: {res_folder.stderr.strip()}")


if __name__ == "__main__":
    for repo in REPOSITORIES:
        process_repository(repo, target_wo=CLI_ARGS.wo)
    print("\nMaster Summary Table, README status tables & Folder Changelogs with Versions Generated Successfully!")
