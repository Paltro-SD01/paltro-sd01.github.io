#!/usr/bin/env python3
"""
Paltro-SD01 | Offline Disaster-Recovery `git bundle` Snapshot Utility

100% READ-ONLY against all 7 source Git repositories (6 LabVIEW repos + Command Center).
Creates verifiable single-file `.bundle` backups containing full Git history,
branches, and release tags, plus BACKUP_MANIFEST.json and RESTORE_INSTRUCTIONS.md.
Never modifies or deletes any repository file or prior backup snapshot.
"""
import os
import sys
import json
import hashlib
import shutil
import argparse
import subprocess
from datetime import datetime, timezone, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
IST_TZ = timezone(timedelta(hours=5, minutes=30))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if sys.platform == "win32" else 0


def collect_all_repos():
    if DASHBOARD_DIR not in sys.path:
        sys.path.insert(0, DASHBOARD_DIR)
    try:
        import refresh_data
        items = [{"id": c["id"], "local_path": c["local_path"]} for c in refresh_data.REPOS_CONFIG]
    except Exception:
        items = [
            {"id": "LAB-IQ-150", "local_path": r"D:\Projects\Software Repo\LAB-IQ 150"},
            {"id": "BOCLE", "local_path": r"D:\Projects\Software Repo\BOCLE"},
            {"id": "HFRR-ADV", "local_path": r"D:\Projects\Software Repo\LAB-IQ\HFRR Adv"},
            {"id": "LAB-IQ-350", "local_path": r"D:\Projects\Software Repo\LAB-IQ 350"},
            {"id": "B2V2", "local_path": r"D:\Projects\Software Repo\LAB-IQ\B2V2"},
            {"id": "AIRJET", "local_path": r"D:\Projects\Software Repo\LAB-IQ\Airjet"},
        ]
    items.append({"id": "paltro-sd01.github.io", "local_path": DASHBOARD_DIR})
    return items


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def run_backup(dest_dir=None, only_id=None, dry_run=False):
    git_bin = shutil.which("git") or shutil.which("git.exe") or "git"
    now_dt = datetime.now(IST_TZ)
    stamp = now_dt.strftime("%Y-%m-%d_%H%M%S")
    if not dest_dir:
        base_parent = os.path.dirname(DASHBOARD_DIR)
        dest_dir = os.path.join(base_parent, "Paltro-Git-Backups", stamp)

    repos = collect_all_repos()
    if only_id:
        key = only_id.strip().lower()
        repos = [r for r in repos if r["id"].lower() == key]
        if not repos:
            raise SystemExit(f"Repository ID '{only_id}' not found.")

    if dry_run:
        print(f"[DRY RUN] Snapshot folder: {dest_dir}")
        for r in repos:
            exists = os.path.isdir(os.path.join(r["local_path"], ".git"))
            print(f"  - {r['id']}: {r['local_path']} (git_exists={exists}) -> {r['id']}_{stamp}.bundle")
        return {"dest_dir": dest_dir, "bundles": []}

    os.makedirs(dest_dir, exist_ok=True)
    results = []
    for r in repos:
        rid = r["id"]
        rp = r["local_path"]
        if not os.path.isdir(os.path.join(rp, ".git")):
            print(f"[SKIP] {rid}: .git not found at {rp}")
            continue
        bundle_name = f"{rid}_{stamp}.bundle"
        bundle_path = os.path.join(dest_dir, bundle_name)
        print(f"[Bundling] {rid} -> {bundle_name} ...", flush=True)

        cr = subprocess.run(
            [git_bin, "-C", rp, "bundle", "create", bundle_path, "--all"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW,
        )
        if cr.returncode != 0:
            print(f"  [ERROR] bundle create failed for {rid}: {cr.stderr.strip()}")
            continue

        vr = subprocess.run(
            [git_bin, "-C", rp, "bundle", "verify", bundle_path],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW,
        )
        verified = (vr.returncode == 0)
        head_sha = subprocess.check_output(
            [git_bin, "-C", rp, "rev-parse", "HEAD"], text=True, errors="replace",
            creationflags=NO_WINDOW,
        ).strip()
        commit_cnt = int(subprocess.check_output(
            [git_bin, "-C", rp, "rev-list", "--count", "--all"], text=True, errors="replace",
            creationflags=NO_WINDOW,
        ).strip())
        sz_bytes = os.path.getsize(bundle_path)
        digest = sha256_file(bundle_path)

        results.append({
            "id": rid,
            "source_path": rp,
            "bundle_file": bundle_name,
            "size_mb": round(sz_bytes / 1048576.0, 2),
            "sha256": digest,
            "head": head_sha,
            "commits_all": commit_cnt,
            "verified": verified,
        })
        print(f"  [OK] {bundle_name}: {results[-1]['size_mb']} MB | verified={verified} | sha256={digest[:12]}")

    manifest = {
        "created_at": now_dt.strftime("%Y-%m-%d %H:%M:%S IST"),
        "snapshot_dir": dest_dir,
        "total_bundles": len(results),
        "total_size_mb": round(sum(x["size_mb"] for x in results), 2),
        "bundles": results,
    }
    with open(os.path.join(dest_dir, "BACKUP_MANIFEST.json"), "w", encoding="utf-8", newline="\n") as jf:
        json.dump(manifest, jf, indent=2)

    restore_lines = [
        "# Paltro-SD01 Offline Git Bundle Recovery Guide",
        "",
        f"- **Snapshot Created:** `{manifest['created_at']}`",
        f"- **Total Bundles:** `{manifest['total_bundles']}` ({manifest['total_size_mb']} MB)",
        "",
        "## How to Restore Any Repository Offline",
        "Each `.bundle` file is a complete standalone Git archive (all commits, branches, and tags):",
        "",
        "| Repository | Bundle File | Size (MB) | Verified | Restore Command |",
        "| :--- | :--- | :---: | :---: | :--- |",
    ]
    for b in results:
        restore_lines.append(
            f"| **{b['id']}** | `{b['bundle_file']}` | `{b['size_mb']}` | `{'✅' if b['verified'] else '❌'}` | "
            f"`git clone \"{b['bundle_file']}\" \"{b['id']}\"` |"
        )
    with open(os.path.join(dest_dir, "RESTORE_INSTRUCTIONS.md"), "w", encoding="utf-8", newline="\n") as mf:
        mf.write("\n".join(restore_lines) + "\n")

    print(f"\n[Backup Complete] {manifest['total_bundles']} bundle(s) ({manifest['total_size_mb']} MB) saved to {dest_dir}")
    return manifest


def main():
    parser = argparse.ArgumentParser(description="Create verified offline git bundle backups")
    parser.add_argument("--dest", default=None, help="Target snapshot folder path")
    parser.add_argument("--only", default=None, help="Backup only one repo ID (e.g. paltro-sd01.github.io)")
    parser.add_argument("--dry-run", action="store_true", help="List repos and planned bundle filenames without writing")
    args = parser.parse_args()
    run_backup(dest_dir=args.dest, only_id=args.only, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
