#!/usr/bin/env python3
"""
Paltro-SD01 | Loopback-Only Local Git Push Bridge (127.0.0.1:8765)

Enables 1-click direct git add / commit / changelog rebuild / tag / push from the
web dashboard HTML UI (local HTTP or https://paltro-sd01.github.io) to GitHub
without copying PowerShell commands.

Security guarantees:
- Binds strictly to 127.0.0.1 (never 0.0.0.0).
- Enforces Origin allowlist + Chrome/Edge Private Network Access (PNA) headers.
- Validates repo strictly against refresh_data.REPOS_CONFIG (or explicit test registry).
- Validates WO folder names (blocks path traversal / control chars) and allowlists stage/type.
- Uses shell=False and creationflags=NO_WINDOW on every subprocess call.
"""
import glob
import hashlib
import http.server
import json
import mimetypes
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
if DASHBOARD_DIR not in sys.path:
    sys.path.insert(0, DASHBOARD_DIR)

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if sys.platform == "win32" else 0
GIT_BIN = shutil.which("git") or shutil.which("git.exe") or "git"

DEFAULT_PORT = 8765
MAX_BODY_BYTES = 1024 * 1024  # 1 MB

ALLOWED_CHANGE_TYPES = {
    "fix", "ui", "logic", "feat", "hw", "calib", "safety", "config",
    "report", "test", "perf", "refactor", "build", "docs", "revert", "chore",
}
ALLOWED_STAGES = {"closed", "dev", "testing", "integration", "reopen"}
STAGE_TAG_MAP = {
    "closed": "[CLOSED]",
    "reopen": "[REOPENED]",
    "testing": "[TESTING]",
    "integration": "[INTEGRATION]",
    "dev": "",
}
_LOCAL_ORIGIN_RE = re.compile(r"^http://(?:127\.0\.0\.1|localhost)(?::\d+)?$", re.IGNORECASE)
_FW_TAG_RE = re.compile(r"^[A-Za-z0-9._\- /]{0,40}$")
_DATA_BLOAT_RE = re.compile(r"(?:^|/)[Dd]ata/|.*\.bst$", re.IGNORECASE)
ALLOWED_STATIC_EXTS = {
    ".html", ".htm", ".js", ".css", ".json", ".md",
    ".png", ".jpg", ".jpeg", ".svg", ".ico", ".webp",
    ".txt", ".webmanifest", ".xml", ".pdf",
}
FORBIDDEN_STATIC_EXTS = {
    ".py", ".ps1", ".vbs", ".bat", ".sh", ".log", ".bak", ".pid", ".pyc",
}
LVCOMPARE_EXTS = {".vi", ".ctl", ".vit", ".ctt"}
_HEX_HASH_RE = re.compile(r"^[0-9a-fA-F]{6,40}$")
ALLOWED_UTILITY_ACTIONS = {"pull-all", "backup-all", "sync-dashboard"}
ALLOWED_LVCLI_OPS = {"mass-compile", "execute-build-spec"}
DELIVERIES_DIR = os.path.join(os.path.dirname(DASHBOARD_DIR), "Paltro-Deliveries")

_HEALTH_CACHE = {"ts": 0.0, "slow": None, "refreshing": False}
_HEALTH_LOCK = threading.Lock()
_DATA_FILE_LOCK = threading.Lock()

_PUSH_LOCK = threading.Lock()
_JOBS_LOCK = threading.Lock()
_JOBS = {}
_ACTIVE_JOB_ID = None
_REPOS_OVERRIDE = None


def set_repos_override(repos_list):
    """Allows isolated unit tests to bind an in-memory temporary repo registry."""
    global _REPOS_OVERRIDE
    _REPOS_OVERRIDE = repos_list


def _get_repos_registry():
    if _REPOS_OVERRIDE is not None:
        return list(_REPOS_OVERRIDE)
    import refresh_data
    return list(refresh_data.REPOS_CONFIG)


def is_busy():
    """Returns True while a direct push job holds _PUSH_LOCK."""
    if _PUSH_LOCK.locked():
        return True
    with _JOBS_LOCK:
        if _ACTIVE_JOB_ID and _JOBS.get(_ACTIVE_JOB_ID, {}).get("status") == "running":
            return True
    return False


def _is_allowed_origin(origin):
    if origin is None or origin == "":
        return True
    if origin in ("null", "https://paltro-sd01.github.io"):
        return True
    return bool(_LOCAL_ORIGIN_RE.match(origin))


def _validate_wo_name(wo, required=False):
    val = (wo or "").strip()
    if not val:
        if required:
            raise ValueError("Work Order folder name is required when isolated mode is enabled.")
        return ""
    if len(val) > 80:
        raise ValueError("Work Order folder name exceeds 80 characters.")
    if val.startswith(".") or ".." in val:
        raise ValueError("Invalid Work Order folder name ('..' or leading '.' not allowed).")
    if any(ch in val for ch in ("/", "\\", ":", "<", ">", '"', "|", "?", "*", "\x00")):
        raise ValueError("Work Order folder name contains forbidden path characters.")
    if any(ord(ch) < 32 for ch in val):
        raise ValueError("Work Order folder name contains control characters.")
    return val


def _resolve_repo(payload, registry=None):
    repos = registry if registry is not None else _get_repos_registry()
    req_id = (payload.get("repo_id") or payload.get("repo") or "").strip().lower()
    req_path = os.path.normcase(os.path.abspath(payload.get("local_path"))) if payload.get("local_path") else ""

    matched = None
    for cfg in repos:
        cfg_id = (cfg.get("id") or "").strip().lower()
        cfg_name = (cfg.get("name") or "").strip().lower()
        cfg_path = os.path.normcase(os.path.abspath(cfg.get("local_path") or "")) if cfg.get("local_path") else ""
        if req_id and req_id in (cfg_id, cfg_name):
            matched = cfg
            break
        if req_path and cfg_path and req_path == cfg_path:
            matched = cfg
            break

    if not matched:
        raise ValueError("Unknown repository. Target repository is not registered in REPOS_CONFIG.")
    repo_path = matched.get("local_path") or ""
    if not os.path.isdir(repo_path) or not os.path.isdir(os.path.join(repo_path, ".git")):
        raise ValueError(f"Repository path missing or not a Git repo on this PC: {repo_path}")
    return matched


def _sanitize_push_payload(payload, registry=None):
    if not isinstance(payload, dict):
        raise ValueError("Request JSON must be an object.")
    repo_cfg = _resolve_repo(payload, registry=registry)
    only_selected_wo = bool(payload.get("only_selected_wo", True))
    wo = _validate_wo_name(payload.get("wo"), required=only_selected_wo)

    change_type = (payload.get("change_type") or "chore").strip().lower()
    if change_type not in ALLOWED_CHANGE_TYPES:
        raise ValueError(f"Unsupported change_type '{change_type}'.")

    stage = (payload.get("stage") or "dev").strip().lower()
    if stage not in ALLOWED_STAGES:
        raise ValueError(f"Unsupported stage '{stage}'.")

    fw_tag = (payload.get("fw_tag") or "").strip()
    if fw_tag and not _FW_TAG_RE.match(fw_tag):
        raise ValueError("Invalid firmware tag characters.")

    raw_items = payload.get("items")
    if isinstance(raw_items, str):
        raw_items = [ln.strip() for ln in raw_items.replace("\r", "").splitlines() if ln.strip()]
    if not isinstance(raw_items, list):
        raw_items = []
    items = []
    for x in raw_items[:50]:
        s = re.sub(r"[\r\n\x00]+", " ", str(x)).strip()
        if s:
            items.append(s)
    if not items:
        items = ["Updated work order files"]

    reopen_reason = re.sub(r"[\r\n\x00]+", " ", str(payload.get("reopen_reason") or "")).strip()[:300]
    create_gh_release = bool(payload.get("create_gh_release", False))
    sync_dashboard = bool(payload.get("sync_dashboard", True))
    exclude_data_bloat = bool(payload.get("exclude_data_bloat", False))
    attach_release_zip = bool(payload.get("attach_release_zip", False))
    auto_release_lock = bool(payload.get("auto_release_lock", False))

    return {
        "repo_cfg": repo_cfg,
        "wo": wo,
        "only_selected_wo": only_selected_wo,
        "change_type": change_type,
        "stage": stage,
        "fw_tag": fw_tag,
        "items": items,
        "reopen_reason": reopen_reason,
        "create_gh_release": create_gh_release,
        "sync_dashboard": sync_dashboard,
        "exclude_data_bloat": exclude_data_bloat,
        "attach_release_zip": attach_release_zip,
        "auto_release_lock": auto_release_lock,
    }


def _run_subprocess(cmd, cwd=None):
    return subprocess.run(
        cmd,
        cwd=cwd,
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=NO_WINDOW,
    )


def _preview_repo_status(repo_cfg, wo="", only_selected_wo=True):
    repo_path = repo_cfg["local_path"]
    br_res = _run_subprocess([GIT_BIN, "-C", repo_path, "rev-parse", "--abbrev-ref", "HEAD"])
    branch = br_res.stdout.strip() if br_res.returncode == 0 and br_res.stdout.strip() else "main"

    cmd = [GIT_BIN, "-C", repo_path, "--no-optional-locks", "-c", "core.quotePath=false", "status", "--porcelain", "-uall"]
    if only_selected_wo and wo:
        wo_abs = os.path.join(repo_path, wo)
        if not os.path.isdir(wo_abs):
            return {
                "ok": True,
                "repo_id": repo_cfg["id"],
                "repo_name": repo_cfg["name"],
                "wo": wo,
                "branch": branch,
                "only_selected_wo": only_selected_wo,
                "changed_count": 0,
                "added": 0,
                "modified": 0,
                "deleted": 0,
                "data_bloat_count": 0,
                "sample_files": [],
                "will_create_status_marker": True,
            }
        cmd.extend(["--", wo])

    st_res = _run_subprocess(cmd)
    if st_res.returncode != 0:
        raise RuntimeError(f"git status failed: {st_res.stderr.strip()}")

    added = 0
    modified = 0
    deleted = 0
    data_bloat_count = 0
    sample_files = []

    for line in (st_res.stdout or "").splitlines():
        if len(line) < 4:
            continue
        code = line[:2]
        raw_path = line[3:].strip()
        if " -> " in raw_path:
            raw_path = raw_path.split(" -> ", 1)[1].strip()
        if raw_path.startswith('"') and raw_path.endswith('"') and len(raw_path) >= 2:
            raw_path = raw_path[1:-1]
        norm_p = raw_path.replace("\\", "/")

        if "?" in code or "A" in code:
            added += 1
        elif "D" in code:
            deleted += 1
        else:
            modified += 1

        if _DATA_BLOAT_RE.search(norm_p):
            data_bloat_count += 1

        if len(sample_files) < 15:
            sample_files.append({"code": code.strip() or "M", "path": norm_p})

    changed_count = added + modified + deleted
    return {
        "ok": True,
        "repo_id": repo_cfg["id"],
        "repo_name": repo_cfg["name"],
        "wo": wo,
        "branch": branch,
        "only_selected_wo": only_selected_wo,
        "changed_count": changed_count,
        "added": added,
        "modified": modified,
        "deleted": deleted,
        "data_bloat_count": data_bloat_count,
        "sample_files": sample_files,
        "will_create_status_marker": bool(changed_count == 0 and wo),
    }


def _append_log(job_id, text):
    if not text:
        return
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return
        for ln in str(text).splitlines():
            job["logs"].append(ln.rstrip())
        if len(job["logs"]) > 250:
            job["logs"] = job["logs"][-250:]


def _update_job(job_id, **kwargs):
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if job:
            job.update(kwargs)


def _detect_wo_is_currently_closed(repo_path, wo):
    if not wo or not os.path.isdir(os.path.join(repo_path, wo)):
        return False
    try:
        import wo_lifecycle
        lc = wo_lifecycle.analyze_wo_lifecycle(repo_path, wo)
        return lc.get("state") == "CLOSED"
    except Exception:
        return False


def _exec_logged(job_id, cmd, cwd=None, check=True, display_prefix="$"):
    printable = " ".join(cmd)
    _append_log(job_id, f"{display_prefix} {printable}")
    res = _run_subprocess(cmd, cwd=cwd)
    if res.stdout:
        _append_log(job_id, res.stdout.strip())
    if res.stderr:
        _append_log(job_id, res.stderr.strip())
    if check and res.returncode != 0:
        err_tail = (res.stderr or res.stdout or f"Exit code {res.returncode}").strip()
        raise RuntimeError(f"Command failed ({res.returncode}): {err_tail}")
    return res


def _has_active_git_process():
    if sys.platform != "win32":
        return False
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq git.exe", "/FO", "CSV", "/NH"],
            stderr=subprocess.DEVNULL, text=True, errors="replace",
            creationflags=NO_WINDOW,
        )
        return '"git.exe"' in out.lower()
    except Exception:
        return False


def _heal_stale_index_lock(repo_path, job_id=None):
    """Archives orphaned .git/index.lock (>60s old with no git.exe running); waits briefly if active."""
    lock_path = os.path.join(repo_path, ".git", "index.lock")
    if not os.path.exists(lock_path):
        return
    for _ in range(5):
        if not os.path.exists(lock_path):
            return
        try:
            age = max(0.0, time.time() - os.path.getmtime(lock_path))
        except OSError:
            return
        if not _has_active_git_process() and age >= 60.0:
            bak_name = f"stale_index_lock_{datetime.now().strftime('%Y%m%d_%H%M%S')}.bak"
            bak_path = os.path.join(repo_path, ".git", bak_name)
            shutil.move(lock_path, bak_path)
            if job_id:
                _append_log(job_id, f"[Self-Heal] Archived orphaned .git/index.lock ({int(age)}s old, no active git.exe) -> .git/{bak_name}")
            return
        time.sleep(1.0)
    if os.path.exists(lock_path):
        try:
            age = max(0.0, time.time() - os.path.getmtime(lock_path))
        except OSError:
            age = 0.0
        raise RuntimeError(f"Repository has an active .git/index.lock ({int(age)}s old). Wait for the active git process to finish.")


def _run_push_job(job_id, params):
    global _ACTIVE_JOB_ID
    repo_cfg = params["repo_cfg"]
    repo_path = repo_cfg["local_path"]
    repo_id = repo_cfg["id"]
    github_url = (repo_cfg.get("github_url") or "").rstrip("/")
    wo = params["wo"]
    only_selected_wo = params["only_selected_wo"]
    change_type = params["change_type"]
    stage = params["stage"]
    fw_tag = params["fw_tag"]
    items = params["items"]
    reopen_reason = params["reopen_reason"]
    create_gh_release = params["create_gh_release"]
    sync_dashboard = params["sync_dashboard"]
    exclude_data_bloat = bool(params.get("exclude_data_bloat", False))
    attach_release_zip = bool(params.get("attach_release_zip", False))
    auto_release_lock = bool(params.get("auto_release_lock", False))

    try:
        _heal_stale_index_lock(repo_path, job_id=job_id)

        stage_tag = STAGE_TAG_MAP.get(stage, "")
        if not stage_tag and stage != "closed" and wo and _detect_wo_is_currently_closed(repo_path, wo):
            stage_tag = "[REOPENED]"
            _append_log(job_id, f"[Lifecycle] '{wo}' was previously CLOSED — auto-tagging commit as [REOPENED].")

        first = items[0]
        body_lines = list(items[1:])
        if reopen_reason:
            body_lines.append(f"Reopen Reason: {reopen_reason}")
        body_text = "\n".join(body_lines).strip()

        wo_part = f"({wo})" if wo else ""
        stage_part = f" {stage_tag}" if stage_tag else ""
        fw_part = f" [FW:{fw_tag}]" if fw_tag else ""
        subject = f"{change_type}{wo_part}:{stage_part}{fw_part} {first}"

        # Step 1: Checkout main & sync only if remote has newer commits
        _update_job(job_id, progress=15, step="Step 1/7: Checking branch & remote sync...")
        br_res = _run_subprocess([GIT_BIN, "-C", repo_path, "rev-parse", "--abbrev-ref", "HEAD"])
        cur_br = br_res.stdout.strip() if br_res.returncode == 0 else "main"
        if cur_br != "main":
            _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "checkout", "main"], check=True)

        has_origin = _run_subprocess([GIT_BIN, "-C", repo_path, "remote", "get-url", "origin"]).returncode == 0
        if has_origin:
            f_res = _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "fetch", "origin"], check=False)
            if f_res.returncode == 0:
                beh_res = _run_subprocess([GIT_BIN, "-C", repo_path, "rev-list", "--count", "HEAD..origin/main"])
                behind = int(beh_res.stdout.strip() or "0") if beh_res.returncode == 0 else 0
                if behind > 0:
                    _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "pull", "origin", "main", "--rebase", "--autostash"], check=True)
                else:
                    _append_log(job_id, "[Sync] Local main is up-to-date with origin/main (skipped pull to preserve WIP).")

        # Step 2: Stage target files
        _update_job(job_id, progress=30, step="Step 2/7: Staging changes...")
        if only_selected_wo and wo:
            _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "reset", "-q"], check=False)
            wo_abs = os.path.join(repo_path, wo)
            os.makedirs(wo_abs, exist_ok=True)
            _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "add", "--", wo], check=True)
        else:
            _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "add", "."], check=True)

        if exclude_data_bloat:
            diff_res = _run_subprocess([GIT_BIN, "-C", repo_path, "-c", "core.quotePath=false", "diff", "--cached", "--name-only"])
            bloat_paths = [
                ln.strip().replace("\\", "/")
                for ln in (diff_res.stdout or "").splitlines()
                if ln.strip() and _DATA_BLOAT_RE.search(ln.strip().replace("\\", "/"))
            ]
            if bloat_paths:
                for idx in range(0, len(bloat_paths), 50):
                    chunk = bloat_paths[idx:idx + 50]
                    _run_subprocess([GIT_BIN, "-C", repo_path, "reset", "-q", "HEAD", "--"] + chunk)
                _append_log(job_id, f"[Bloat Guard] Excluded {len(bloat_paths)} Data/* / *.bst file(s) from commit (preserved on disk).")

        if only_selected_wo and wo:
            st_check = _run_subprocess([GIT_BIN, "-C", repo_path, "--no-optional-locks", "diff", "--cached", "--name-only", "--", wo])
            if not st_check.stdout.strip():
                wo_abs = os.path.join(repo_path, wo)
                marker_path = os.path.join(wo_abs, ".wo_status")
                with open(marker_path, "w", encoding="utf-8", newline="\n") as mf:
                    mf.write(f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {subject}\n")
                _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "add", "--", f"{wo}/.wo_status"], check=True)

        # Step 3: Commit
        _update_job(job_id, progress=45, step="Step 3/7: Committing Work Order changes...")
        if only_selected_wo and wo:
            cmd_commit = [GIT_BIN, "-C", repo_path, "commit", "--only", wo, "-m", subject]
            if body_text:
                cmd_commit.extend(["-m", body_text])
            _exec_logged(job_id, cmd_commit, check=True)
        else:
            st_all = _run_subprocess([GIT_BIN, "-C", repo_path, "--no-optional-locks", "status", "--porcelain"])
            if st_all.stdout.strip():
                cmd_commit = [GIT_BIN, "-C", repo_path, "commit", "-m", subject]
                if body_text:
                    cmd_commit.extend(["-m", body_text])
                _exec_logged(job_id, cmd_commit, check=True)
            else:
                _append_log(job_id, "[Commit] No modifications staged in full repo.")

        hash_res = _run_subprocess([GIT_BIN, "-C", repo_path, "rev-parse", "--short", "HEAD"])
        commit_hash = hash_res.stdout.strip() if hash_res.returncode == 0 else ""
        commit_url = f"{github_url}/commit/{commit_hash}" if (github_url and commit_hash) else ""
        _update_job(job_id, commit_hash=commit_hash, commit_url=commit_url)

        # Step 4: Rebuild CHANGELOG.md & README.md
        _update_job(job_id, progress=60, step="Step 4/7: Rebuilding CHANGELOG.md & README status...")
        updater_py = os.path.join(DASHBOARD_DIR, "update_all_configs.py")
        if not os.path.isfile(updater_py):
            updater_py = os.path.join(repo_path, ".github", "scripts", "update_repo_changelogs.py")
        if os.path.isfile(updater_py):
            upd_cmd = [sys.executable, updater_py, "--repo", repo_path]
            if only_selected_wo and wo:
                upd_cmd.extend(["--wo", wo])
            _exec_logged(job_id, upd_cmd, cwd=DASHBOARD_DIR, check=True)
        else:
            _append_log(job_id, "[Warn] update_all_configs.py not found; skipped changelog rebuild.")

        if only_selected_wo and wo:
            cl_targets = [p for p in (f"{wo}/CHANGELOG.md", "CHANGELOG.md", "README.md") if os.path.exists(os.path.join(repo_path, p))]
            if cl_targets:
                _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "add", "--"] + cl_targets, check=True)
                st_cl = _run_subprocess([GIT_BIN, "-C", repo_path, "--no-optional-locks", "status", "--porcelain", "--"] + cl_targets)
                if st_cl.stdout.strip():
                    _exec_logged(
                        job_id,
                        [GIT_BIN, "-C", repo_path, "commit", "--only"] + cl_targets + [
                            "-m", f"chore({wo}): rebuild WO CHANGELOG.md and README work-order status [skip ci]"
                        ],
                        check=True,
                    )
        else:
            _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "add", "."], check=True)
            st_cl = _run_subprocess([GIT_BIN, "-C", repo_path, "--no-optional-locks", "status", "--porcelain"])
            if st_cl.stdout.strip():
                _exec_logged(
                    job_id,
                    [GIT_BIN, "-C", repo_path, "commit", "-m", "chore: rebuild CHANGELOG.md and README work-order status [skip ci]"],
                    check=True,
                )

        # Step 5: Push commits to origin main
        _update_job(job_id, progress=75, step="Step 5/7: Pushing to GitHub (origin/main)...")
        _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "push", "origin", "main"], check=True)

        # Step 6: Tag [CLOSED] milestone & optional GitHub Release
        release_tag = ""
        release_url = ""
        if stage == "closed" and wo:
            _update_job(job_id, progress=85, step="Step 6/7: Pushing [CLOSED] milestone tag...")
            tag_clean = re.sub(r"\s+", "", wo)
            release_tag = f"{tag_clean}-CLOSED-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            _exec_logged(
                job_id,
                [GIT_BIN, "-C", repo_path, "tag", "-a", release_tag, "-m", f"Release closed milestone for {wo}"],
                check=True,
            )
            _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "push", "origin", release_tag], check=True)
            if github_url:
                release_url = f"{github_url}/releases/tag/{release_tag}"
            _update_job(job_id, release_tag=release_tag, release_url=release_url)

            if create_gh_release:
                gh_bin = shutil.which("gh") or shutil.which("gh.exe")
                if gh_bin:
                    rel_title = f"{wo} [CLOSED] - {first}"
                    rel_notes = subject + (f"\n\n{body_text}" if body_text else "")
                    asset_tmp_dir = None
                    release_assets = []
                    try:
                        if attach_release_zip and os.path.isdir(os.path.join(repo_path, wo)):
                            asset_tmp_dir = tempfile.mkdtemp(prefix="paltro_relzip_")
                            wo_abs = os.path.join(repo_path, wo)
                            safe_repo = re.sub(r"[^A-Za-z0-9_-]+", "_", repo_id)
                            zip_name = f"{safe_repo}_{tag_clean}_{release_tag}.zip"
                            zip_path = os.path.join(asset_tmp_dir, zip_name)
                            sum_path = os.path.join(asset_tmp_dir, "SHA256SUMS.txt")
                            sum_lines = []
                            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                                for root_d, dir_names, file_names in os.walk(wo_abs):
                                    dir_names[:] = [d for d in dir_names if d not in (".git", "__pycache__")]
                                    for fn in file_names:
                                        full_f = os.path.join(root_d, fn)
                                        rel_f = os.path.relpath(full_f, repo_path).replace("\\", "/")
                                        if _DATA_BLOAT_RE.search(rel_f):
                                            continue
                                        zf.write(full_f, arcname=rel_f)
                                        if fn.lower().endswith(".exe"):
                                            exe_sha = _sha256_file(full_f)
                                            sum_lines.append(f"{exe_sha}  {rel_f}")
                            zip_sha = _sha256_file(zip_path)
                            sum_lines.insert(0, f"{zip_sha}  {zip_name}")
                            with open(sum_path, "w", encoding="utf-8", newline="\n") as sf:
                                sf.write("\n".join(sum_lines) + "\n")
                            release_assets = [zip_path, sum_path]
                            _update_job(job_id, release_sha256=zip_sha)
                            _append_log(job_id, f"[Release Pack] Built {zip_name} (SHA-256: {zip_sha[:16]}...) + SHA256SUMS.txt")

                        gh_cmd = [gh_bin, "release", "create", release_tag] + release_assets + ["--title", rel_title, "--notes", rel_notes]
                        gh_res = _exec_logged(job_id, gh_cmd, cwd=repo_path, check=False)
                        if gh_res.returncode == 0 and gh_res.stdout.strip().startswith("http"):
                            release_url = gh_res.stdout.strip().splitlines()[-1].strip()
                            _update_job(job_id, release_url=release_url)
                        elif gh_res.returncode != 0:
                            _append_log(job_id, "[Warn] Milestone tag pushed cleanly, but 'gh release create' skipped/warned.")
                    finally:
                        if asset_tmp_dir:
                            shutil.rmtree(asset_tmp_dir, ignore_errors=True)
                else:
                    _append_log(job_id, "[Info] GitHub CLI ('gh') not found on PATH; tag pushed without GitHub Release API call.")

            if auto_release_lock:
                _release_team_wo_lock(repo_id, wo, job_id=job_id)

        # Step 7: Refresh dashboard & push Pages
        if sync_dashboard:
            _update_job(job_id, progress=93, step="Step 7/7: Syncing dashboard telemetry & GitHub Pages...")
            import refresh_data
            import auto_sync_daemon
            refresh_data.refresh_data()
            pushed_dash = auto_sync_daemon.push_dashboard_changes(f"direct-push {repo_id} {wo or 'repo'}")
            _append_log(job_id, f"[Dashboard Sync] Telemetry refreshed (pushed_to_pages={pushed_dash}).")
        else:
            _append_log(job_id, "[Dashboard Sync] Skipped per request flag.")

        _update_job(job_id, status="success", progress=100, step="Completed! Pushed cleanly to GitHub.")
    except Exception as exc:
        _append_log(job_id, f"[ERROR] {exc}")
        _update_job(job_id, status="error", step="Push failed", error=str(exc))
    finally:
        with _JOBS_LOCK:
            _ACTIVE_JOB_ID = None
        if _PUSH_LOCK.locked():
            _PUSH_LOCK.release()


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _find_lvcompare_exe():
    candidates = [
        r"C:\Program Files\National Instruments\Shared\LabVIEW Compare\LVCompare.exe",
        r"C:\Program Files (x86)\National Instruments\Shared\LabVIEW Compare\LVCompare.exe",
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return shutil.which("LVCompare.exe")


def _release_team_wo_lock(repo_id, wo, job_id=None):
    eco_path = os.path.join(DASHBOARD_DIR, "team_ecosystem.json")
    if not os.path.isfile(eco_path):
        return False
    try:
        eco = json.load(open(eco_path, "r", encoding="utf-8"))
        changed = False
        for m in eco.get("team_roster", []):
            if str(m.get("active_repo") or "").strip().lower() == str(repo_id or "").strip().lower():
                if not wo or str(m.get("active_wo") or "").strip() == str(wo).strip():
                    if m.get("active_wo"):
                        m["active_wo"] = ""
                        changed = True
                        if job_id:
                            _append_log(job_id, f"[Team Lock] Auto-released WO lock '{wo}' held by {m.get('name', 'engineer')} ({m.get('pc_name', '')}).")
        if changed:
            eco["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(eco_path, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(eco, fh, indent=2)
        return changed
    except Exception as exc:
        if job_id:
            _append_log(job_id, f"[Warn] Could not auto-release team lock: {exc}")
        return False


def _get_backup_status():
    backup_root = os.path.join(os.path.dirname(DASHBOARD_DIR), "Paltro-Git-Backups")
    if not os.path.isdir(backup_root):
        return {
            "ok": True, "has_backup": False, "created_at": "",
            "total_bundles": 0, "total_size_mb": 0, "snapshot_dir": backup_root,
        }
    manifests = []
    try:
        for d in sorted(os.listdir(backup_root), reverse=True):
            mf = os.path.join(backup_root, d, "BACKUP_MANIFEST.json")
            if os.path.isfile(mf):
                manifests.append(mf)
                break
    except Exception:
        pass
    if not manifests:
        return {
            "ok": True, "has_backup": False, "created_at": "",
            "total_bundles": 0, "total_size_mb": 0, "snapshot_dir": backup_root,
        }
    try:
        data = json.load(open(manifests[0], "r", encoding="utf-8"))
        return {
            "ok": True,
            "has_backup": True,
            "created_at": data.get("created_at", ""),
            "total_bundles": data.get("total_bundles", 0),
            "total_size_mb": data.get("total_size_mb", 0),
            "snapshot_dir": data.get("snapshot_dir", os.path.dirname(manifests[0])),
        }
    except Exception as exc:
        return {
            "ok": True, "has_backup": False, "created_at": "",
            "total_bundles": 0, "total_size_mb": 0, "snapshot_dir": backup_root, "warn": str(exc),
        }


def _inspect_wip_repos(repo_id=None, registry=None):
    repos = registry if registry is not None else _get_repos_registry()
    if repo_id:
        repos = [_resolve_repo({"repo_id": repo_id}, registry=repos)]

    out_repos = []
    total_dirty = 0
    for cfg in repos:
        rp = cfg.get("local_path") or ""
        if not os.path.isdir(os.path.join(rp, ".git")):
            out_repos.append({
                "id": cfg.get("id"), "name": cfg.get("name"), "local_path": rp,
                "exists": False, "dirty_count": 0, "ahead_count": 0, "truncated": 0, "groups": [],
            })
            continue
        br_res = _run_subprocess([GIT_BIN, "-C", rp, "rev-parse", "--abbrev-ref", "HEAD"])
        branch = br_res.stdout.strip() if br_res.returncode == 0 and br_res.stdout.strip() else "main"
        ah_res = _run_subprocess([GIT_BIN, "-C", rp, "--no-optional-locks", "rev-list", "--count", "origin/main..HEAD"])
        ahead_count = int(ah_res.stdout.strip() or "0") if ah_res.returncode == 0 and ah_res.stdout.strip().isdigit() else 0

        st_res = _run_subprocess([GIT_BIN, "-C", rp, "--no-optional-locks", "-c", "core.quotePath=false", "status", "--porcelain", "-uall"])
        raw_lines = [ln for ln in (st_res.stdout or "").splitlines() if len(ln) >= 4] if st_res.returncode == 0 else []
        capped_lines = raw_lines[:300]
        truncated = max(0, len(raw_lines) - len(capped_lines))

        grouped = {}
        for line in capped_lines:
            code = line[:2].strip() or "M"
            raw_path = line[3:].strip()
            if " -> " in raw_path:
                raw_path = raw_path.split(" -> ", 1)[1].strip()
            if raw_path.startswith('"') and raw_path.endswith('"') and len(raw_path) >= 2:
                raw_path = raw_path[1:-1]
            norm_p = raw_path.replace("\\", "/")
            top = norm_p.split("/", 1)[0]
            group_key = top if re.match(r"^(?:WO|wo)[ _\-]?\d+", top) else "(Root / Other)"
            grouped.setdefault(group_key, []).append({
                "code": code,
                "path": norm_p,
                "is_data_bloat": bool(_DATA_BLOAT_RE.search(norm_p)),
            })

        groups_list = [
            {
                "wo": k,
                "count": len(v),
                "bloat_count": sum(1 for item in v if item["is_data_bloat"]),
                "files": v,
            }
            for k, v in sorted(grouped.items(), key=lambda kv: (kv[0] == "(Root / Other)", kv[0]))
        ]
        dirty_cnt = len(raw_lines)
        total_dirty += dirty_cnt
        out_repos.append({
            "id": cfg.get("id"),
            "name": cfg.get("name"),
            "local_path": rp,
            "github_url": cfg.get("github_url"),
            "exists": True,
            "branch": branch,
            "dirty_count": dirty_cnt,
            "ahead_count": ahead_count,
            "truncated": truncated,
            "groups": groups_list,
        })

    return {"ok": True, "total_dirty": total_dirty, "repos": out_repos}


def _run_qa_check(repo_cfg, wo="", stage="dev"):
    repo_id = repo_cfg.get("id")
    repo_path = repo_cfg.get("local_path") or ""
    checks = []

    # 1. LabVIEW .lvproj Integrity check
    lv_status = "pass"
    lv_detail = "100% Source-Only (0 missing/hardcoded refs)"
    lv_path = os.path.join(DASHBOARD_DIR, "lvproj_integrity_report.json")
    if os.path.isfile(lv_path):
        try:
            lv_data = json.load(open(lv_path, "r", encoding="utf-8"))
            repo_lv = next((r for r in lv_data.get("repos", []) if str(r.get("id") or "").lower() == str(repo_id or "").lower()), None)
            if repo_lv:
                findings = [fd for fd in repo_lv.get("findings", []) if (not wo or str(fd.get("wo") or "").lower() == wo.lower())]
                if findings:
                    src_ok = sum(1 for fd in findings if fd.get("source_only"))
                    miss = sum(fd.get("missing_count", 0) for fd in findings)
                    habs = sum(fd.get("hardcoded_abs_count", 0) for fd in findings)
                    if src_ok < len(findings) or miss > 0 or habs > 0:
                        lv_status = "warn"
                        lv_detail = f"{src_ok}/{len(findings)} Source-Only · {miss} missing · {habs} hardcoded abs"
                    else:
                        lv_detail = f"{src_ok}/{len(findings)} Source-Only · 0 missing · 0 hardcoded"
                else:
                    act = repo_lv.get("active") or repo_lv
                    miss = act.get("missing_refs_count", 0)
                    habs = act.get("hardcoded_abs_count", 0)
                    if miss > 0 or habs > 0:
                        lv_status = "warn"
                        lv_detail = f"Active projects: {miss} missing · {habs} hardcoded abs"
                    else:
                        lv_detail = f"Active projects: {act.get('source_only_ok', 0)}/{act.get('lvproj_count', 0)} Source-Only · 0 missing"
        except Exception:
            pass
    checks.append({"id": "lvproj", "label": "LabVIEW .lvproj Integrity", "status": lv_status, "detail": lv_detail})

    # 2. Data bloat check (Data/* or *.bst)
    bloat_cnt = 0
    changed_cnt = 0
    try:
        prev = _preview_repo_status(repo_cfg, wo=wo, only_selected_wo=bool(wo))
        bloat_cnt = prev.get("data_bloat_count", 0)
        changed_cnt = prev.get("changed_count", 0)
    except Exception:
        pass
    checks.append({
        "id": "data_bloat",
        "label": "Test-Data Bloat Guard",
        "status": "warn" if bloat_cnt > 0 else "pass",
        "detail": f"{bloat_cnt} Data/* or *.bst file(s) staged/modified ({changed_cnt} total)" if bloat_cnt > 0 else f"Clean ({changed_cnt} pending change(s), 0 bloat)",
    })

    # 3. Team Lock check
    lock_status = "pass"
    lock_detail = "No conflicting lock on another PC"
    eco_path = os.path.join(DASHBOARD_DIR, "team_ecosystem.json")
    this_pc = socket.gethostname().strip().lower()
    if os.path.isfile(eco_path):
        try:
            eco = json.load(open(eco_path, "r", encoding="utf-8"))
            conflicts = []
            local_locks = []
            for m in eco.get("team_roster", []):
                if str(m.get("active_repo") or "").strip().lower() == str(repo_id or "").strip().lower():
                    m_wo = str(m.get("active_wo") or "").strip()
                    if not wo or not m_wo or m_wo.lower() == wo.lower():
                        m_pc = str(m.get("pc_name") or "").strip()
                        if m_pc and m_pc.lower() != this_pc and "lead" not in str(m.get("name") or "").lower():
                            conflicts.append(f"{m.get('name')} ({m_pc})")
                        elif m_wo:
                            local_locks.append(f"{m.get('name')} on {m_wo}")
            if conflicts:
                lock_status = "warn"
                lock_detail = f"Locked on another PC: {', '.join(conflicts)}"
            elif local_locks:
                lock_detail = f"Checked out to {', '.join(local_locks)} (auto-releasable)"
        except Exception:
            pass
    checks.append({"id": "team_lock", "label": "Team Lock Status", "status": lock_status, "detail": lock_detail})

    # 4. Docs / CHANGELOG check
    docs_status = "pass"
    docs_detail = "Work Order Docs & CHANGELOG present"
    if wo:
        wo_abs = os.path.join(repo_path, wo)
        has_cl = os.path.isfile(os.path.join(wo_abs, "CHANGELOG.md"))
        has_docs_dir = False
        if os.path.isdir(wo_abs):
            for root_d, dir_names, _ in os.walk(wo_abs):
                if any("doc" in d.lower() for d in dir_names):
                    has_docs_dir = True
                    break
        if not has_docs_dir and stage == "closed":
            docs_status = "warn"
            docs_detail = f"{'CHANGELOG.md OK, ' if has_cl else ''}no documentation/ subfolder found in {wo}"
        elif not has_docs_dir:
            docs_detail = f"{'CHANGELOG.md ready' if has_cl else 'CHANGELOG.md auto-generated on push'} · no docs folder yet"
        else:
            docs_detail = f"Documentation folder verified · {'CHANGELOG.md exists' if has_cl else 'CHANGELOG auto-rebuilt'}"
    checks.append({"id": "docs_changelog", "label": "Docs & Changelog", "status": docs_status, "detail": docs_detail})

    # 5. FAT Sign-off check
    fat_store = _load_fat_store()
    tpl = fat_store.get("template") or []
    fat_key = f"{repo_id}::{wo}" if wo else ""
    fat_entry = (fat_store.get("checklists") or {}).get(fat_key, {}) if fat_key else {}
    fat_done = sum(1 for item in tpl if (fat_entry.get("checks") or {}).get(item.get("id")))
    fat_total = len(tpl) or 7
    if not wo:
        fat_status = "info"
        fat_detail = "Select a specific Work Order to verify FAT sign-off"
    elif fat_done >= fat_total:
        fat_status = "pass"
        fat_detail = f"{fat_done}/{fat_total} FAT checks signed off" + (f" by {fat_entry.get('engineer')}" if fat_entry.get("engineer") else "")
    elif stage == "closed":
        fat_status = "warn"
        fat_detail = f"{fat_done}/{fat_total} FAT checks completed — sign off before customer handover"
    else:
        fat_status = "info"
        fat_detail = f"{fat_done}/{fat_total} FAT checks completed so far"
    checks.append({"id": "fat_checklist", "label": "FAT Checklist", "status": fat_status, "detail": fat_detail})

    overall = "warn" if any(c["status"] == "warn" for c in checks) else "pass"
    return {"ok": True, "repo_id": repo_id, "wo": wo, "stage": stage, "overall": overall, "checks": checks}


def _find_labview_cli_exe():
    candidates = [
        r"C:\Program Files (x86)\National Instruments\Shared\LabVIEW CLI\LabVIEWCLI.exe",
        r"C:\Program Files\National Instruments\Shared\LabVIEW CLI\LabVIEWCLI.exe",
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return shutil.which("LabVIEWCLI") or shutil.which("LabVIEWCLI.exe") or ""


def _find_labview_exes():
    out = []
    seen = set()
    roots = [
        (r"C:\Program Files\National Instruments", "64-bit"),
        (r"C:\Program Files (x86)\National Instruments", "32-bit"),
    ]
    for base, arch in roots:
        if not os.path.isdir(base):
            continue
        for p in sorted(glob.glob(os.path.join(base, "LabVIEW *", "LabVIEW.exe")), reverse=True):
            norm = os.path.normcase(os.path.abspath(p))
            if norm in seen:
                continue
            seen.add(norm)
            folder = os.path.basename(os.path.dirname(p))
            out.append({"label": f"{folder} ({arch})", "path": p})
    return out


def _scan_lvproj_build_specs(repo_cfg, wo=""):
    repo_path = repo_cfg.get("local_path") or ""
    scan_root = os.path.join(repo_path, wo) if wo else repo_path
    if not os.path.isdir(scan_root):
        return {"ok": True, "repo_id": repo_cfg.get("id"), "wo": wo, "projects": []}

    projects = []
    for root_d, dir_names, file_names in os.walk(scan_root):
        dir_names[:] = [d for d in dir_names if d not in (".git", "__pycache__", "builds", "Data", "data")]
        for fn in sorted(file_names):
            if not fn.lower().endswith(".lvproj"):
                continue
            full_p = os.path.join(root_d, fn)
            rel_p = os.path.relpath(full_p, repo_path).replace("\\", "/")
            specs = []
            target_name = "My Computer"
            try:
                tree_root = ET.parse(full_p).getroot()
                for target_el in tree_root.iter("Item"):
                    if target_el.attrib.get("Type") != "Target":
                        continue
                    t_name = target_el.attrib.get("Name") or "My Computer"
                    for child in target_el:
                        if child.tag == "Item" and child.attrib.get("Name") == "Build Specifications":
                            for spec_el in child:
                                if spec_el.tag == "Item" and spec_el.attrib.get("Name"):
                                    target_name = t_name
                                    specs.append({
                                        "name": spec_el.attrib.get("Name"),
                                        "type": spec_el.attrib.get("Type") or "EXE",
                                    })
                    if specs:
                        break
            except Exception as exc:
                specs = [{"name": f"Parse error: {exc}", "type": "WARN"}]
            projects.append({
                "lvproj_rel": rel_p,
                "lvproj_name": fn,
                "target_name": target_name,
                "specs": specs,
            })
            if len(projects) >= 25:
                break
        if len(projects) >= 25:
            break
    return {"ok": True, "repo_id": repo_cfg.get("id"), "wo": wo, "projects": projects}


def _scan_or_heal_index_locks(heal=False, min_age_seconds=60.0, registry=None):
    repos = registry if registry is not None else _get_repos_registry()
    targets = [("DASHBOARD", DASHBOARD_DIR)] + [
        (cfg.get("id") or os.path.basename(cfg.get("local_path") or ""), cfg.get("local_path") or "")
        for cfg in repos
    ]
    git_active = _has_active_git_process()
    found = []
    healed = []
    now = time.time()
    for rid, rp in targets:
        if not rp or not os.path.isdir(os.path.join(rp, ".git")):
            continue
        lock_p = os.path.join(rp, ".git", "index.lock")
        if os.path.exists(lock_p):
            try:
                age = max(0.0, now - os.path.getmtime(lock_p))
            except OSError:
                age = 0.0
            is_stale = (not git_active) and (age >= float(min_age_seconds))
            entry = {"repo_id": rid, "lock_path": lock_p, "age_sec": int(age), "stale": is_stale}
            if heal and is_stale:
                bak_name = f"stale_index_lock_{datetime.now().strftime('%Y%m%d_%H%M%S')}.bak"
                bak_path = os.path.join(rp, ".git", bak_name)
                shutil.move(lock_p, bak_path)
                entry["archived_to"] = bak_path
                healed.append(entry)
            else:
                found.append(entry)
    return {
        "ok": True,
        "git_active": git_active,
        "stale_locks": found,
        "healed": healed,
        "healed_count": len(healed),
    }


def _refresh_slow_health_cache():
    tray_running = False
    weekly_task_ok = False
    try:
        if sys.platform == "win32":
            try:
                ps_res = subprocess.run(
                    ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command",
                     "@(Get-CimInstance Win32_Process -Filter \"Name='powershell.exe'\" | Where-Object { $_.CommandLine -like '*paltro_tray_monitor.ps1*' }).Count"],
                    shell=False, capture_output=True, text=True, timeout=8, creationflags=NO_WINDOW,
                )
                tray_running = (ps_res.stdout.strip().isdigit() and int(ps_res.stdout.strip()) > 0)
            except Exception:
                pass
            try:
                sch = _run_subprocess(["schtasks", "/Query", "/TN", "Paltro-SD01-Weekly-Git-Backup"])
                weekly_task_ok = (sch.returncode == 0)
            except Exception:
                pass
        with _HEALTH_LOCK:
            _HEALTH_CACHE["slow"] = {
                "tray_monitor_running": tray_running,
                "weekly_backup_task_ok": weekly_task_ok,
            }
            _HEALTH_CACHE["ts"] = time.time()
    finally:
        with _HEALTH_LOCK:
            _HEALTH_CACHE["refreshing"] = False


def _get_workstation_health(force=False):
    now = time.time()
    need_refresh = False
    with _HEALTH_LOCK:
        if force or _HEALTH_CACHE["slow"] is None or (now - _HEALTH_CACHE["ts"]) > 120.0:
            if not _HEALTH_CACHE["refreshing"]:
                _HEALTH_CACHE["refreshing"] = True
                need_refresh = True
        slow = dict(_HEALTH_CACHE["slow"]) if _HEALTH_CACHE["slow"] is not None else None

    if need_refresh:
        if slow is None:
            # First ever cold call (e.g. unit tests): populate synchronously once
            _refresh_slow_health_cache()
            with _HEALTH_LOCK:
                slow = dict(_HEALTH_CACHE["slow"] or {})
        else:
            # Refresh stale cache in background so HTTP response never stalls
            threading.Thread(target=_refresh_slow_health_cache, daemon=True).start()

    appdata = os.environ.get("APPDATA") or ""
    startup_lnk = os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup", "Paltro-SD01-Monitor.lnk")
    lock_info = _scan_or_heal_index_locks(heal=False, min_age_seconds=60.0)
    slow = slow or {}
    return {
        "ok": True,
        "pc_name": socket.gethostname(),
        "daemon_ok": True,
        "tray_monitor_running": bool(slow.get("tray_monitor_running")),
        "startup_shortcut_ok": bool(appdata and os.path.isfile(startup_lnk)),
        "weekly_backup_task_ok": bool(slow.get("weekly_backup_task_ok")),
        "pre_push_hook_ok": os.path.isfile(os.path.join(DASHBOARD_DIR, ".githooks", "pre-push")),
        "pre_commit_hook_ok": os.path.isfile(os.path.join(DASHBOARD_DIR, ".githooks", "pre-commit")),
        "lvcompare_ok": bool(_find_lvcompare_exe()),
        "labview_cli_ok": bool(_find_labview_cli_exe()),
        "stale_locks": lock_info.get("stale_locks", []),
        "backup": _get_backup_status(),
    }


def _fat_file_path():
    return os.path.join(DASHBOARD_DIR, "fat_checklists.json")


def _load_fat_store():
    fp = _fat_file_path()
    default_tpl = [
        {"id": "safety_trips", "label": "Safety Trips & Interlocks Validated", "description": ""},
        {"id": "sensor_comms", "label": "Sensor & Actuator Comms Verified", "description": ""},
        {"id": "calibration", "label": "Calibration & Zero/Tare Offsets Locked", "description": ""},
        {"id": "pdf_tamper", "label": "PDF Report & Tamper-Proof Check Passed", "description": ""},
        {"id": "lvproj_clean", "label": "LabVIEW .lvproj Source-Only & 0 Missing VIs", "description": ""},
        {"id": "fw_hw_aligned", "label": "Firmware & PCB Hardware Revision Aligned", "description": ""},
        {"id": "docs_readme", "label": "CHANGELOG, README & Customer Docs Complete", "description": ""},
    ]
    if not os.path.isfile(fp):
        return {"schema": "Paltro-SD01-FAT-Checklists-v1", "updated_at": "", "template": default_tpl, "checklists": {}}
    try:
        with _DATA_FILE_LOCK:
            data = json.load(open(fp, "r", encoding="utf-8"))
        if not isinstance(data.get("template"), list):
            data["template"] = default_tpl
        if not isinstance(data.get("checklists"), dict):
            data["checklists"] = {}
        return data
    except Exception:
        return {"schema": "Paltro-SD01-FAT-Checklists-v1", "updated_at": "", "template": default_tpl, "checklists": {}}


def _save_fat_entry(repo_id, wo, checks, engineer="", notes=""):
    key = f"{repo_id}::{wo}"
    fp = _fat_file_path()
    with _DATA_FILE_LOCK:
        if os.path.isfile(fp):
            data = json.load(open(fp, "r", encoding="utf-8"))
        else:
            data = {"schema": "Paltro-SD01-FAT-Checklists-v1", "template": [], "checklists": {}}
        tpl_ids = [t.get("id") for t in (data.get("template") or []) if t.get("id")]
        clean_checks = {cid: bool((checks or {}).get(cid)) for cid in (tpl_ids or (checks or {}).keys())}
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        data["updated_at"] = now_str
        data.setdefault("checklists", {})[key] = {
            "checks": clean_checks,
            "engineer": re.sub(r"[\r\n\x00]+", " ", str(engineer or "")).strip()[:80],
            "notes": re.sub(r"[\r\n\x00]+", " ", str(notes or "")).strip()[:500],
            "updated_at": now_str,
        }
        with open(fp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=2)
        return data


def _build_delivery_kit(repo_cfg, wo, include_exe=True):
    repo_id = repo_cfg.get("id") or "RIG"
    repo_path = repo_cfg.get("local_path") or ""
    wo_abs = os.path.join(repo_path, wo)
    if not os.path.isdir(wo_abs):
        raise ValueError(f"Work Order folder '{wo}' does not exist in {repo_id}.")

    os.makedirs(DELIVERIES_DIR, exist_ok=True)
    safe_repo = re.sub(r"[^A-Za-z0-9_-]+", "_", repo_id)
    safe_wo = re.sub(r"[^A-Za-z0-9_-]+", "_", wo)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    zip_name = f"{safe_repo}_{safe_wo}_Customer_Delivery_{stamp}.zip"
    zip_path = os.path.join(DELIVERIES_DIR, zip_name)

    log_res = _run_subprocess([GIT_BIN, "-C", repo_path, "log", "-n", "30", "--format=%h|%ad|%s", "--date=short", "--", wo])
    rel_lines = [
        f"# Customer Release Notes — {repo_id} / {wo}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Validated Updates & Fixes",
    ]
    kept = 0
    for ln in (log_res.stdout or "").splitlines():
        parts = ln.split("|", 2)
        if len(parts) != 3:
            continue
        h_val, dt_val, subj = parts
        low_s = subj.lower()
        if "[skip ci]" in low_s or low_s.startswith("chore(") or low_s.startswith("chore:"):
            continue
        rel_lines.append(f"- `{dt_val}` ({h_val}) {subj}")
        kept += 1
    if kept == 0:
        rel_lines.append("- Initial validated delivery build.")

    fat_store = _load_fat_store()
    tpl = fat_store.get("template") or []
    entry = (fat_store.get("checklists") or {}).get(f"{repo_id}::{wo}", {})
    checks_map = entry.get("checks") or {}
    fat_lines = [
        f"# Factory Acceptance Test (FAT) Checklist — {repo_id} / {wo}",
        f"- **Engineer:** {entry.get('engineer') or 'Not specified'}",
        f"- **Signed Off At:** {entry.get('updated_at') or 'Pending'}",
        f"- **Notes:** {entry.get('notes') or 'None'}",
        "",
        "| Status | Check | Detail |",
        "| :---: | :--- | :--- |",
    ]
    for item in tpl:
        mark = "PASS" if checks_map.get(item.get("id")) else "PENDING"
        fat_lines.append(f"| {mark} | {item.get('label')} | {item.get('description')} |")

    sum_lines = []
    file_count = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        rn_bytes = ("\n".join(rel_lines) + "\n").encode("utf-8")
        zf.writestr("RELEASE_NOTES.md", rn_bytes)
        sum_lines.append(f"{hashlib.sha256(rn_bytes).hexdigest()}  RELEASE_NOTES.md")
        file_count += 1

        fat_bytes = ("\n".join(fat_lines) + "\n").encode("utf-8")
        zf.writestr("FAT_CHECKLIST_REPORT.md", fat_bytes)
        sum_lines.append(f"{hashlib.sha256(fat_bytes).hexdigest()}  FAT_CHECKLIST_REPORT.md")
        file_count += 1

        for root_d, dir_names, file_names in os.walk(wo_abs):
            dir_names[:] = [d for d in dir_names if d not in (".git", "__pycache__", "Data", "data")]
            for fn in sorted(file_names):
                full_f = os.path.join(root_d, fn)
                rel_f = os.path.relpath(full_f, repo_path).replace("\\", "/")
                low_rel = rel_f.lower()
                if _DATA_BLOAT_RE.search(rel_f):
                    continue
                is_exe = low_rel.endswith(".exe")
                is_doc = ("/doc" in low_rel or fn.lower() in ("changelog.md", "settings.xml") or low_rel.endswith((".pdf", ".html", ".ini")))
                if is_exe and not include_exe:
                    continue
                if not (is_exe or is_doc):
                    continue
                zf.write(full_f, arcname=rel_f)
                sum_lines.append(f"{_sha256_file(full_f)}  {rel_f}")
                file_count += 1

        zf.writestr("SHA256SUMS.txt", ("\n".join(sum_lines) + "\n").encode("utf-8"))

    zip_sha = _sha256_file(zip_path)
    size_mb = round(os.path.getsize(zip_path) / (1024 * 1024), 2)
    return {
        "ok": True,
        "repo_id": repo_id,
        "wo": wo,
        "zip_path": zip_path,
        "zip_name": zip_name,
        "deliveries_dir": DELIVERIES_DIR,
        "size_mb": size_mb,
        "sha256": zip_sha,
        "file_count": file_count,
    }


def _fleet_file_path():
    return os.path.join(DASHBOARD_DIR, "fleet_registry.json")


def _load_fleet_store():
    fp = _fleet_file_path()
    if not os.path.isfile(fp):
        return {"schema": "Paltro-SD01-Field-Fleet-v1", "updated_at": "", "machines": []}
    try:
        with _DATA_FILE_LOCK:
            data = json.load(open(fp, "r", encoding="utf-8"))
        if not isinstance(data.get("machines"), list):
            data["machines"] = []
        return data
    except Exception:
        return {"schema": "Paltro-SD01-Field-Fleet-v1", "updated_at": "", "machines": []}


def _upsert_fleet_machine(entry):
    if not isinstance(entry, dict):
        raise ValueError("Machine record must be an object.")
    customer = re.sub(r"[\r\n\x00]+", " ", str(entry.get("customer") or "")).strip()
    serial_no = re.sub(r"[\r\n\x00]+", " ", str(entry.get("serial_no") or "")).strip()
    rig = re.sub(r"[\r\n\x00]+", " ", str(entry.get("rig") or "")).strip().upper()
    if not customer or not serial_no or not rig:
        raise ValueError("Customer, Rig, and Serial # are required.")

    fp = _fleet_file_path()
    with _DATA_FILE_LOCK:
        if os.path.isfile(fp):
            data = json.load(open(fp, "r", encoding="utf-8"))
        else:
            data = {"schema": "Paltro-SD01-Field-Fleet-v1", "machines": []}
        machines = list(data.get("machines") or [])
        mid = str(entry.get("id") or "").strip()
        if not mid:
            nums = []
            for m in machines:
                mt = re.search(r"(\d+)$", str(m.get("id") or ""))
                if mt:
                    nums.append(int(mt.group(1)))
            mid = f"FLT-{(max(nums) + 1 if nums else len(machines) + 1):03d}"

        clean = {
            "id": mid,
            "customer": customer[:100],
            "location": re.sub(r"[\r\n\x00]+", " ", str(entry.get("location") or "")).strip()[:80],
            "rig": rig[:30],
            "serial_no": serial_no[:60],
            "work_order": _validate_wo_name(entry.get("work_order") or "", required=False),
            "installed_version": re.sub(r"[\r\n\x00]+", " ", str(entry.get("installed_version") or "v01")).strip()[:30],
            "installed_fw": re.sub(r"[\r\n\x00]+", " ", str(entry.get("installed_fw") or "")).strip()[:40],
            "hw_revision": re.sub(r"[\r\n\x00]+", " ", str(entry.get("hw_revision") or "")).strip()[:40],
            "ship_date": re.sub(r"[^0-9\-]", "", str(entry.get("ship_date") or ""))[:16],
            "status": re.sub(r"[\r\n\x00]+", " ", str(entry.get("status") or "Deployed")).strip()[:30],
            "notes": re.sub(r"[\r\n\x00]+", " ", str(entry.get("notes") or "")).strip()[:300],
        }
        replaced = False
        for i, m in enumerate(machines):
            if str(m.get("id") or "") == mid:
                machines[i] = clean
                replaced = True
                break
        if not replaced:
            machines.append(clean)
        data["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        data["machines"] = machines
        with open(fp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=2)
        return data, clean


def _run_lvcli_job(job_id, params):
    global _ACTIVE_JOB_ID
    op = params["operation"]
    try:
        cli_exe = _find_labview_cli_exe()
        if not cli_exe:
            raise RuntimeError("NI LabVIEWCLI.exe is not installed on this workstation.")
        repo_cfg = params["repo_cfg"]
        repo_path = repo_cfg["local_path"]
        repo_id = repo_cfg["id"]
        wo = params["wo"]
        lv_exe = params["labview_path"]

        if op == "mass-compile":
            target_dir = os.path.realpath(os.path.join(repo_path, wo)) if wo else os.path.realpath(repo_path)
            if os.path.commonpath([os.path.realpath(repo_path), target_dir]) != os.path.realpath(repo_path) or not os.path.isdir(target_dir):
                raise ValueError("Target directory for MassCompile does not exist inside repository.")
            log_file = os.path.join(tempfile.gettempdir(), f"lvcli_mass_{job_id}.log")
            _update_job(job_id, progress=20, step=f"Running LabVIEWCLI MassCompile on {wo or repo_id}...")
            cmd = [
                cli_exe, "-OperationName", "MassCompile",
                "-LabVIEWPath", lv_exe,
                "-DirectoryToCompile", target_dir,
                "-LogFilePath", log_file,
                "-Headless",
            ]
            _exec_logged(job_id, cmd, cwd=repo_path, check=True)
            _update_job(job_id, status="success", progress=100, step=f"MassCompile passed for {wo or repo_id}!")
        elif op == "execute-build-spec":
            lvproj_rel = params["lvproj_rel"]
            proj_abs = os.path.realpath(os.path.join(repo_path, lvproj_rel.replace("/", os.sep)))
            if os.path.commonpath([os.path.realpath(repo_path), proj_abs]) != os.path.realpath(repo_path) or not os.path.isfile(proj_abs):
                raise ValueError("Selected .lvproj file does not exist inside repository.")
            target_name = params["target_name"] or "My Computer"
            spec_name = params["build_spec_name"]
            log_file = os.path.join(tempfile.gettempdir(), f"lvcli_build_{job_id}.log")
            _update_job(job_id, progress=25, step=f"Building '{spec_name}' via LabVIEWCLI...")
            cmd = [
                cli_exe, "-OperationName", "ExecuteBuildSpec",
                "-LabVIEWPath", lv_exe,
                "-ProjectPath", proj_abs,
                "-TargetName", target_name,
                "-BuildSpecName", spec_name,
                "-LogFilePath", log_file,
                "-Headless",
            ]
            _exec_logged(job_id, cmd, cwd=repo_path, check=True)

            search_base = os.path.join(repo_path, wo) if wo else os.path.dirname(os.path.dirname(proj_abs))
            exes = []
            for rd, _, fns in os.walk(search_base):
                for fn in fns:
                    if fn.lower().endswith(".exe"):
                        fp = os.path.join(rd, fn)
                        try:
                            exes.append((os.path.getmtime(fp), fp))
                        except OSError:
                            pass
            newest_exe = max(exes, key=lambda t: t[0])[1] if exes else ""
            if newest_exe:
                exe_sha = _sha256_file(newest_exe)
                _update_job(job_id, release_sha256=exe_sha)
                _append_log(job_id, f"[Build Output] {newest_exe} (SHA-256: {exe_sha[:16]}...)")
            if params.get("publish_ota") and newest_exe:
                _update_job(job_id, progress=80, step="Publishing built EXE manifest to OTA version.json...")
                ota_ver = params.get("ota_version") or "1.0.0"
                ota_tag = params.get("ota_tag") or f"v{ota_ver.split('.')[0]}"
                pub_script = os.path.join(DASHBOARD_DIR, "publish_labview_release.py")
                pub_cmd = [
                    sys.executable, pub_script,
                    "--rig", repo_id, "--wo", wo or "Main",
                    "--version", ota_ver, "--tag", ota_tag,
                    "--exe", newest_exe, "--notes", f"Headless LabVIEWCLI build ({spec_name})",
                ]
                _exec_logged(job_id, pub_cmd, cwd=DASHBOARD_DIR, check=False)
            _update_job(job_id, status="success", progress=100, step=f"Build Spec '{spec_name}' completed!")
    except Exception as exc:
        _append_log(job_id, f"[ERROR] {exc}")
        _update_job(job_id, status="error", step=f"LabVIEWCLI '{op}' failed", error=str(exc))
    finally:
        with _JOBS_LOCK:
            _ACTIVE_JOB_ID = None
        if _PUSH_LOCK.locked():
            _PUSH_LOCK.release()


def _run_utility_job(job_id, action):
    global _ACTIVE_JOB_ID
    try:
        if action == "pull-all":
            _update_job(job_id, progress=10, step="Pulling clean repositories (origin/main)...")
            repos = _get_repos_registry()
            total = max(1, len(repos))
            for idx, cfg in enumerate(repos):
                rp = cfg.get("local_path") or ""
                rid = cfg.get("id") or os.path.basename(rp)
                pct = 10 + int(((idx + 1) / total) * 75)
                _update_job(job_id, progress=pct, step=f"Checking & pulling {rid} ({idx + 1}/{total})...")
                if not os.path.isdir(os.path.join(rp, ".git")):
                    _append_log(job_id, f"[Skip] {rid}: repository path missing.")
                    continue
                st_res = _run_subprocess([GIT_BIN, "-C", rp, "--no-optional-locks", "status", "--porcelain"])
                if st_res.stdout.strip():
                    _append_log(job_id, f"[Skip WIP] {rid} has uncommitted local WIP — skipped pull to protect your work.")
                    continue
                p_res = _exec_logged(job_id, [GIT_BIN, "-C", rp, "pull", "origin", "main", "--rebase", "--autostash"], check=False)
                if p_res.returncode != 0:
                    _append_log(job_id, f"[Warn] {rid} pull returned exit {p_res.returncode}.")
            _update_job(job_id, progress=92, step="Refreshing dashboard telemetry...")
            import refresh_data
            refresh_data.refresh_data()
            _update_job(job_id, status="success", progress=100, step="Pull All completed cleanly (WIP repos preserved)!")
        elif action == "backup-all":
            _update_job(job_id, progress=20, step="Creating offline Git bundle backups (all 7 repos)...")
            import backup_all_repos
            manifest = backup_all_repos.run_backup()
            _append_log(job_id, f"[Backup Complete] {manifest.get('total_bundles', 0)} verified bundles ({manifest.get('total_size_mb', 0)} MB) -> {manifest.get('snapshot_dir', '')}")
            _update_job(job_id, status="success", progress=100, step=f"Backup complete: {manifest.get('total_bundles', 0)} bundles ({manifest.get('total_size_mb', 0)} MB)!")
        elif action == "sync-dashboard":
            _update_job(job_id, progress=35, step="Refreshing data.js & engineering audit reports...")
            import refresh_data
            import auto_sync_daemon
            refresh_data.refresh_data()
            _update_job(job_id, progress=75, step="Pushing refreshed telemetry to GitHub & Pages...")
            pushed = auto_sync_daemon.push_dashboard_changes("manual dashboard sync via UI")
            _append_log(job_id, f"[Sync Complete] Dashboard refreshed (pushed_to_pages={pushed}).")
            _update_job(job_id, status="success", progress=100, step="Dashboard telemetry synced & published!")
    except Exception as exc:
        _append_log(job_id, f"[ERROR] {exc}")
        _update_job(job_id, status="error", step=f"Utility job '{action}' failed", error=str(exc))
    finally:
        with _JOBS_LOCK:
            _ACTIVE_JOB_ID = None
        if _PUSH_LOCK.locked():
            _PUSH_LOCK.release()


class _BridgeHandler(http.server.BaseHTTPRequestHandler):
    server_version = "PaltroLocalGitBridge/1.0"

    def log_message(self, format, *args):
        # Suppress noisy stdout access logging when running inside pythonw daemon
        pass

    def _get_origin(self):
        return self.headers.get("Origin", "")

    def _send_cors_headers(self, origin):
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Cache-Control", "no-store")

    def _send_json(self, code, obj):
        origin = self._get_origin()
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._send_cors_headers(origin)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _check_origin_or_403(self):
        origin = self._get_origin()
        if not _is_allowed_origin(origin):
            self._send_json(403, {"ok": False, "error": f"Origin '{origin}' is not permitted on local Git bridge."})
            return False
        return True

    def _read_json_body(self):
        raw_len = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_len)
        except ValueError:
            raise ValueError("Invalid Content-Length header.")
        if length < 0 or length > MAX_BODY_BYTES:
            raise OverflowError("Request payload too large.")
        if length == 0:
            return {}
        data = self.rfile.read(length)
        try:
            return json.loads(data.decode("utf-8"))
        except Exception:
            raise ValueError("Malformed JSON request body.")

    def do_OPTIONS(self):
        origin = self._get_origin()
        if not _is_allowed_origin(origin):
            self.send_response(403)
            self.end_headers()
            return
        self.send_response(204)
        self._send_cors_headers(origin)
        self.end_headers()

    def _handle_health(self):
        repos_out = []
        for cfg in _get_repos_registry():
            lp = cfg.get("local_path") or ""
            repos_out.append({
                "id": cfg.get("id"),
                "name": cfg.get("name"),
                "local_path": lp,
                "github_url": cfg.get("github_url"),
                "exists": os.path.isdir(os.path.join(lp, ".git")),
            })
        self._send_json(200, {
            "ok": True,
            "service": "paltro-local-git-bridge",
            "version": "1.2.0",
            "pc_name": socket.gethostname(),
            "user": os.environ.get("USERNAME") or os.environ.get("USER") or "engineer",
            "busy": is_busy(),
            "gh_available": bool(shutil.which("gh") or shutil.which("gh.exe")),
            "lvcompare_available": bool(_find_lvcompare_exe()),
            "labview_cli_available": bool(_find_labview_cli_exe()),
            "labview_cli_path": _find_labview_cli_exe(),
            "labview_versions": _find_labview_exes(),
            "repos": repos_out,
        })

    def _handle_job_status(self, job_id):
        with _JOBS_LOCK:
            job = _JOBS.get(job_id)
            snap = dict(job, logs=list(job["logs"])) if job else None
        if not snap:
            self._send_json(404, {"ok": False, "error": f"Unknown job id '{job_id}'."})
            return
        snap["ok"] = True
        self._send_json(200, snap)

    def _serve_static_dashboard(self, url_path):
        unquoted = urllib.parse.unquote(url_path or "/")
        if unquoted in ("", "/"):
            rel = "index.html"
        else:
            rel = unquoted.lstrip("/")
            if rel.endswith("/"):
                rel = rel + "index.html"
        parts = [p for p in rel.replace("\\", "/").split("/") if p != ""]
        if not parts or any(p.startswith(".") or p == ".." for p in parts):
            self._send_json(403, {"ok": False, "error": "Forbidden path segment."})
            return
        safe_rel = os.path.join(*parts)
        ext = os.path.splitext(safe_rel)[1].lower()
        if ext in FORBIDDEN_STATIC_EXTS or ext not in ALLOWED_STATIC_EXTS:
            self._send_json(403, {"ok": False, "error": f"File type '{ext or 'none'}' is not served by Local Git Bridge."})
            return
        real_root = os.path.realpath(DASHBOARD_DIR)
        real_target = os.path.realpath(os.path.join(real_root, safe_rel))
        try:
            common = os.path.commonpath([real_root, real_target])
        except ValueError:
            self._send_json(403, {"ok": False, "error": "Invalid path."})
            return
        if common != real_root:
            self._send_json(403, {"ok": False, "error": "Path traversal denied."})
            return
        if not os.path.isfile(real_target):
            self._send_json(404, {"ok": False, "error": "Static asset not found."})
            return
        ctype, _ = mimetypes.guess_type(real_target)
        if ext == ".md":
            ctype = "text/markdown"
        elif ext == ".webmanifest":
            ctype = "application/manifest+json"
        elif ext == ".js":
            ctype = "application/javascript"
        elif not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ext in (".js", ".json", ".svg", ".md", ".xml", ".webmanifest"):
            ctype = f"{ctype}; charset=utf-8"
        with open(real_target, "rb") as fh:
            data = fh.read()
        origin = self._get_origin()
        self.send_response(200)
        self._send_cors_headers(origin)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._check_origin_or_403():
            return
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._handle_health()
            return

        if path == "/api/backup-status":
            self._send_json(200, _get_backup_status())
            return

        if path == "/api/workstation-health":
            self._send_json(200, _get_workstation_health(force=False))
            return

        if path == "/api/fat-checklist":
            self._send_json(200, dict(_load_fat_store(), ok=True))
            return

        if path == "/api/fleet":
            self._send_json(200, dict(_load_fleet_store(), ok=True))
            return

        if path.startswith("/api/job/"):
            job_id = path[len("/api/job/"):].strip("/")
            self._handle_job_status(job_id)
            return

        if path.startswith("/api/"):
            self._send_json(404, {"ok": False, "error": "Unknown endpoint."})
            return

        self._serve_static_dashboard(path)

    def do_POST(self):
        global _ACTIVE_JOB_ID
        if not self._check_origin_or_403():
            return
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._handle_health()
            return

        if path == "/api/backup-status":
            self._send_json(200, _get_backup_status())
            return

        if path == "/api/workstation-health":
            try:
                body = self._read_json_body()
            except Exception:
                body = {}
            self._send_json(200, _get_workstation_health(force=bool((body or {}).get("force"))))
            return

        if path == "/api/fat-checklist":
            self._send_json(200, dict(_load_fat_store(), ok=True))
            return

        if path == "/api/fleet":
            self._send_json(200, dict(_load_fleet_store(), ok=True))
            return

        if path.startswith("/api/job/"):
            job_id = path[len("/api/job/"):].strip("/")
            self._handle_job_status(job_id)
            return

        try:
            payload = self._read_json_body()
        except OverflowError as exc:
            self._send_json(413, {"ok": False, "error": str(exc)})
            return
        except ValueError as exc:
            self._send_json(400, {"ok": False, "error": str(exc)})
            return

        if path == "/api/preview":
            try:
                repo_cfg = _resolve_repo(payload)
                only_sel = bool(payload.get("only_selected_wo", True))
                wo = _validate_wo_name(payload.get("wo"), required=only_sel)
                preview = _preview_repo_status(repo_cfg, wo=wo, only_selected_wo=only_sel)
                self._send_json(200, preview)
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/wip-inspect":
            try:
                repo_id = (payload.get("repo_id") or payload.get("repo") or "").strip() or None
                self._send_json(200, _inspect_wip_repos(repo_id=repo_id))
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/qa-check":
            try:
                repo_cfg = _resolve_repo(payload)
                wo = _validate_wo_name(payload.get("wo"), required=False)
                stage = (payload.get("stage") or "dev").strip().lower()
                if stage not in ALLOWED_STAGES:
                    stage = "dev"
                self._send_json(200, _run_qa_check(repo_cfg, wo=wo, stage=stage))
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/open-folder":
            try:
                if payload.get("open_deliveries"):
                    os.makedirs(DELIVERIES_DIR, exist_ok=True)
                    subprocess.Popen(["explorer.exe", DELIVERIES_DIR], shell=False, creationflags=NO_WINDOW)
                    self._send_json(200, {"ok": True, "opened": DELIVERIES_DIR})
                    return
                repo_cfg = _resolve_repo(payload)
                wo = _validate_wo_name(payload.get("wo"), required=False)
                root_real = os.path.realpath(repo_cfg["local_path"])
                target = os.path.realpath(os.path.join(root_real, wo)) if wo else root_real
                if os.path.commonpath([root_real, target]) != root_real or not os.path.isdir(target):
                    raise ValueError("Target folder does not exist inside repository.")
                subprocess.Popen(["explorer.exe", target], shell=False, creationflags=NO_WINDOW)
                self._send_json(200, {"ok": True, "opened": target})
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/heal-locks":
            try:
                min_age = float(payload.get("min_age_seconds", 60.0))
                res = _scan_or_heal_index_locks(heal=True, min_age_seconds=max(0.0, min_age))
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/fat-checklist/save":
            try:
                repo_cfg = _resolve_repo(payload)
                wo = _validate_wo_name(payload.get("wo"), required=True)
                checks = payload.get("checks") or {}
                if not isinstance(checks, dict):
                    raise ValueError("checks must be an object.")
                saved = _save_fat_entry(repo_cfg["id"], wo, checks, payload.get("engineer", ""), payload.get("notes", ""))
                self._send_json(200, {"ok": True, "updated_at": saved.get("updated_at"), "entry": (saved.get("checklists") or {}).get(f"{repo_cfg['id']}::{wo}")})
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/delivery-kit":
            try:
                repo_cfg = _resolve_repo(payload)
                wo = _validate_wo_name(payload.get("wo"), required=True)
                include_exe = bool(payload.get("include_exe", True))
                self._send_json(200, _build_delivery_kit(repo_cfg, wo, include_exe=include_exe))
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/fleet/save":
            try:
                data, saved_rec = _upsert_fleet_machine(payload)
                self._send_json(200, {"ok": True, "machine": saved_rec, "total": len(data.get("machines") or [])})
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/lvcli-specs":
            try:
                repo_cfg = _resolve_repo(payload)
                wo = _validate_wo_name(payload.get("wo"), required=False)
                self._send_json(200, _scan_lvproj_build_specs(repo_cfg, wo=wo))
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/lvcli-job":
            try:
                op = (payload.get("operation") or "").strip().lower()
                if op not in ALLOWED_LVCLI_OPS:
                    raise ValueError(f"Unsupported LabVIEWCLI operation '{op}'.")
                repo_cfg = _resolve_repo(payload)
                wo = _validate_wo_name(payload.get("wo"), required=False)
                exes = _find_labview_exes()
                req_lv = (payload.get("labview_path") or "").strip()
                valid_paths = {os.path.normcase(os.path.abspath(x["path"])): x["path"] for x in exes}
                if req_lv:
                    norm_lv = os.path.normcase(os.path.abspath(req_lv))
                    if norm_lv not in valid_paths:
                        raise ValueError("Requested LabVIEW.exe path is not an allowlisted NI installation.")
                    lv_path = valid_paths[norm_lv]
                elif exes:
                    lv_path = exes[0]["path"]
                else:
                    raise ValueError("No LabVIEW.exe installation found on this workstation.")

                lvproj_rel = (payload.get("lvproj_rel") or "").strip().replace("\\", "/")
                if lvproj_rel and (lvproj_rel.startswith("/") or ".." in lvproj_rel.split("/")):
                    raise ValueError("Invalid .lvproj relative path.")
                if op == "execute-build-spec" and (not lvproj_rel or not (payload.get("build_spec_name") or "").strip()):
                    raise ValueError("lvproj_rel and build_spec_name are required for ExecuteBuildSpec.")

                lv_params = {
                    "operation": op,
                    "repo_cfg": repo_cfg,
                    "wo": wo,
                    "labview_path": lv_path,
                    "lvproj_rel": lvproj_rel,
                    "target_name": re.sub(r"[\r\n\x00]+", "", str(payload.get("target_name") or "My Computer")).strip()[:80],
                    "build_spec_name": re.sub(r"[\r\n\x00]+", "", str(payload.get("build_spec_name") or "")).strip()[:100],
                    "publish_ota": bool(payload.get("publish_ota", False)),
                    "ota_version": re.sub(r"[^0-9.]", "", str(payload.get("ota_version") or "1.0.0"))[:20],
                    "ota_tag": re.sub(r"[^A-Za-z0-9._\-]", "", str(payload.get("ota_tag") or ""))[:20],
                }
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
                return

            if not _PUSH_LOCK.acquire(blocking=False):
                self._send_json(409, {"ok": False, "error": "Another bridge operation is already running."})
                return
            job_id = uuid.uuid4().hex[:12]
            with _JOBS_LOCK:
                _ACTIVE_JOB_ID = job_id
                _JOBS[job_id] = {
                    "job_id": job_id,
                    "status": "running",
                    "step": f"Starting LabVIEWCLI {op}...",
                    "progress": 5,
                    "logs": [f"[Bridge] Triggered LabVIEWCLI '{op}' for {repo_cfg['id']} / {wo or 'repo'}"],
                    "commit_hash": "",
                    "commit_url": "",
                    "release_tag": "",
                    "release_url": "",
                    "release_sha256": "",
                    "error": "",
                }
            try:
                t = threading.Thread(target=_run_lvcli_job, args=(job_id, lv_params), daemon=True)
                t.start()
            except Exception as exc:
                with _JOBS_LOCK:
                    _ACTIVE_JOB_ID = None
                    _JOBS[job_id]["status"] = "error"
                    _JOBS[job_id]["error"] = str(exc)
                if _PUSH_LOCK.locked():
                    _PUSH_LOCK.release()
                self._send_json(500, {"ok": False, "error": str(exc)})
                return
            self._send_json(202, {"ok": True, "job_id": job_id})
            return

        if path == "/api/lvcompare":
            try:
                lv_exe = _find_lvcompare_exe()
                if not lv_exe:
                    self._send_json(503, {"ok": False, "error": "NI LVCompare.exe is not installed on this PC."})
                    return
                repo_cfg = _resolve_repo(payload)
                repo_path = repo_cfg["local_path"]
                rel_raw = (payload.get("rel_path") or "").strip().replace("\\", "/")
                if not rel_raw or rel_raw.startswith("/") or ".." in rel_raw.split("/"):
                    raise ValueError("Invalid relative file path.")
                ext = os.path.splitext(rel_raw)[1].lower()
                if ext not in LVCOMPARE_EXTS:
                    raise ValueError(f"Unsupported LVCompare file extension '{ext}'.")
                root_real = os.path.realpath(repo_path)
                disk_target = os.path.realpath(os.path.join(root_real, rel_raw.replace("/", os.sep)))
                if os.path.commonpath([root_real, disk_target]) != root_real:
                    raise ValueError("Path escapes repository directory.")

                commit_hash = (payload.get("commit_hash") or "").strip()
                if commit_hash and not _HEX_HASH_RE.match(commit_hash):
                    raise ValueError("Invalid commit hash.")

                cmp_dir = os.path.join(tempfile.gettempdir(), "paltro_lvcompare", uuid.uuid4().hex[:8])
                os.makedirs(cmp_dir, exist_ok=True)
                base_name = os.path.basename(rel_raw)

                if commit_hash:
                    left_ref = f"{commit_hash}^:{rel_raw}"
                    right_ref = f"{commit_hash}:{rel_raw}"
                    r_left = subprocess.run(
                        [GIT_BIN, "-C", repo_path, "show", left_ref],
                        shell=False, capture_output=True, text=False, creationflags=NO_WINDOW,
                    )
                    if r_left.returncode != 0:
                        raise ValueError("No parent revision found for this file (newly added in this commit).")
                    r_right = subprocess.run(
                        [GIT_BIN, "-C", repo_path, "show", right_ref],
                        shell=False, capture_output=True, text=False, creationflags=NO_WINDOW,
                    )
                    if r_right.returncode != 0:
                        raise ValueError("Selected commit revision could not be extracted.")
                    left_path = os.path.join(cmp_dir, f"prev_{base_name}")
                    right_path = os.path.join(cmp_dir, f"{commit_hash[:7]}_{base_name}")
                    with open(left_path, "wb") as lf:
                        lf.write(r_left.stdout)
                    with open(right_path, "wb") as rf:
                        rf.write(r_right.stdout)
                else:
                    if not os.path.isfile(disk_target):
                        raise ValueError("Target working-tree VI file not found on disk.")
                    r_head = subprocess.run(
                        [GIT_BIN, "-C", repo_path, "show", f"HEAD:{rel_raw}"],
                        shell=False, capture_output=True, text=False, creationflags=NO_WINDOW,
                    )
                    if r_head.returncode != 0:
                        raise ValueError("No HEAD baseline exists for untracked VI file.")
                    left_path = os.path.join(cmp_dir, f"HEAD_{base_name}")
                    with open(left_path, "wb") as lf:
                        lf.write(r_head.stdout)
                    right_path = disk_target

                subprocess.Popen([lv_exe, left_path, right_path], shell=False, creationflags=NO_WINDOW)
                self._send_json(200, {"ok": True, "launched": True, "left": left_path, "right": right_path})
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if path == "/api/utility-job":
            action = (payload.get("action") or "").strip().lower()
            if action not in ALLOWED_UTILITY_ACTIONS:
                self._send_json(400, {"ok": False, "error": f"Unsupported utility action '{action}'."})
                return
            if not _PUSH_LOCK.acquire(blocking=False):
                self._send_json(409, {"ok": False, "error": "Another bridge operation is already running."})
                return
            job_id = uuid.uuid4().hex[:12]
            with _JOBS_LOCK:
                _ACTIVE_JOB_ID = job_id
                _JOBS[job_id] = {
                    "job_id": job_id,
                    "status": "running",
                    "step": f"Starting utility job ({action})...",
                    "progress": 5,
                    "logs": [f"[Bridge] Triggered utility job '{action}'"],
                    "commit_hash": "",
                    "commit_url": "",
                    "release_tag": "",
                    "release_url": "",
                    "release_sha256": "",
                    "error": "",
                }
            try:
                t = threading.Thread(target=_run_utility_job, args=(job_id, action), daemon=True)
                t.start()
            except Exception as exc:
                with _JOBS_LOCK:
                    _ACTIVE_JOB_ID = None
                    _JOBS[job_id]["status"] = "error"
                    _JOBS[job_id]["error"] = str(exc)
                if _PUSH_LOCK.locked():
                    _PUSH_LOCK.release()
                self._send_json(500, {"ok": False, "error": str(exc)})
                return
            self._send_json(202, {"ok": True, "job_id": job_id})
            return

        if path == "/api/push":
            try:
                clean_params = _sanitize_push_payload(payload)
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
                return

            if not _PUSH_LOCK.acquire(blocking=False):
                self._send_json(409, {"ok": False, "error": "A direct push job is already running. Please wait for it to finish."})
                return

            job_id = uuid.uuid4().hex[:12]
            with _JOBS_LOCK:
                _ACTIVE_JOB_ID = job_id
                _JOBS[job_id] = {
                    "job_id": job_id,
                    "status": "running",
                    "step": "Queued push pipeline...",
                    "progress": 5,
                    "logs": [f"[Bridge] Started direct push for {clean_params['repo_cfg']['id']} / {clean_params['wo'] or 'Full Repo'}"],
                    "commit_hash": "",
                    "commit_url": "",
                    "release_tag": "",
                    "release_url": "",
                    "release_sha256": "",
                    "error": "",
                }

            try:
                t = threading.Thread(target=_run_push_job, args=(job_id, clean_params), daemon=True)
                t.start()
            except Exception as exc:
                with _JOBS_LOCK:
                    _ACTIVE_JOB_ID = None
                    _JOBS[job_id]["status"] = "error"
                    _JOBS[job_id]["error"] = str(exc)
                if _PUSH_LOCK.locked():
                    _PUSH_LOCK.release()
                self._send_json(500, {"ok": False, "error": str(exc)})
                return

            self._send_json(202, {"ok": True, "job_id": job_id})
            return

        self._send_json(404, {"ok": False, "error": "Unknown endpoint."})


class _BridgeHTTPServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def create_bridge_server(host="127.0.0.1", port=DEFAULT_PORT):
    """Creates and returns a configured loopback-only _BridgeHTTPServer instance."""
    return _BridgeHTTPServer((host, port), _BridgeHandler)


def start_bridge_thread(host="127.0.0.1", port=DEFAULT_PORT):
    """Starts the loopback HTTP bridge in a daemon thread and returns (server, thread)."""
    srv = create_bridge_server(host=host, port=port)
    t = threading.Thread(target=srv.serve_forever, name="PaltroLocalGitBridge", daemon=True)
    t.start()
    if _REPOS_OVERRIDE is None:
        threading.Thread(target=_get_workstation_health, kwargs={"force": True}, daemon=True).start()
    return srv, t


if __name__ == "__main__":
    srv = create_bridge_server(host="127.0.0.1", port=DEFAULT_PORT)
    threading.Thread(target=_get_workstation_health, kwargs={"force": True}, daemon=True).start()
    print(f"Paltro-SD01 Local Git Bridge listening on http://127.0.0.1:{DEFAULT_PORT}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()
        srv.server_close()
