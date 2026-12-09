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
import http.server
import json
import mimetypes
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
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
            st_check = _run_subprocess([GIT_BIN, "-C", repo_path, "--no-optional-locks", "status", "--porcelain", "--", wo])
            if not st_check.stdout.strip():
                marker_path = os.path.join(wo_abs, ".wo_status")
                with open(marker_path, "w", encoding="utf-8", newline="\n") as mf:
                    mf.write(f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {subject}\n")
                _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "add", "--", f"{wo}/.wo_status"], check=True)
        else:
            _exec_logged(job_id, [GIT_BIN, "-C", repo_path, "add", "."], check=True)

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
                    gh_res = _exec_logged(
                        job_id,
                        [gh_bin, "release", "create", release_tag, "--title", rel_title, "--notes", rel_notes],
                        cwd=repo_path,
                        check=False,
                    )
                    if gh_res.returncode == 0 and gh_res.stdout.strip().startswith("http"):
                        release_url = gh_res.stdout.strip().splitlines()[-1].strip()
                        _update_job(job_id, release_url=release_url)
                    elif gh_res.returncode != 0:
                        _append_log(job_id, "[Warn] Milestone tag pushed cleanly, but 'gh release create' skipped/warned.")
                else:
                    _append_log(job_id, "[Info] GitHub CLI ('gh') not found on PATH; tag pushed without GitHub Release API call.")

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
            "version": "1.0.0",
            "pc_name": socket.gethostname(),
            "user": os.environ.get("USERNAME") or os.environ.get("USER") or "engineer",
            "busy": is_busy(),
            "gh_available": bool(shutil.which("gh") or shutil.which("gh.exe")),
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
    return srv, t


if __name__ == "__main__":
    srv = create_bridge_server(host="127.0.0.1", port=DEFAULT_PORT)
    print(f"Paltro-SD01 Local Git Bridge listening on http://127.0.0.1:{DEFAULT_PORT}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()
        srv.server_close()
