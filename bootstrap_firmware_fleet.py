#!/usr/bin/env python3
"""
Paltro-SD01 | Firmware Department Fleet Provisioner

Reads `firmware_releases` from `team_ecosystem.json` and provisions all 6 Firmware
repositories (`FW-HFRR-ADV`, `FW-BOCLE`, `FW-LAB-IQ-150`, `FW-LAB-IQ-350`, `FW-B2V2`,
`FW-AIRJET`) using `init_firmware_repo.py`:
  - `--dry-run`       Preview planned local scaffolds and private GitHub repos (safe default check)
  - `--local-only`    Create local folders under D:\\Projects\\Firmware Repo\\FW-*
  - `--create-github` Also create private GitHub repos under Paltro-SD01 and push initial commit + tag

Never deletes existing local folders, remotes, or repository files.
"""
import os
import sys
import json
import argparse
import subprocess
from datetime import datetime, timezone, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
IST_TZ = timezone(timedelta(hours=5, minutes=30))


def load_firmware_targets():
    eco_path = os.path.join(DASHBOARD_DIR, "team_ecosystem.json")
    with open(eco_path, "r", encoding="utf-8") as f:
        eco = json.load(f)
    return eco.get("firmware_releases", [])


def github_repo_exists(slug):
    res = subprocess.run(
        ["gh", "repo", "view", slug],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    )
    return res.returncode == 0


def provision_fleet(dest_root, create_github=False, local_only=False, dry_run=False, only_rig=""):
    if DASHBOARD_DIR not in sys.path:
        sys.path.insert(0, DASHBOARD_DIR)
    import init_firmware_repo

    targets = load_firmware_targets()
    if only_rig:
        key = only_rig.strip().upper()
        targets = [t for t in targets if str(t.get("rig", "")).upper() == key]
        if not targets:
            raise SystemExit(f"Rig '{only_rig}' not found in team_ecosystem.json firmware_releases.")

    if not dry_run and not create_github and not local_only:
        dry_run = True
        print("[Notice] Neither --local-only nor --create-github passed — running in --dry-run preview mode.")

    print(f"[Firmware Fleet] Processing {len(targets)} Firmware Department target(s) -> {dest_root}")
    summary = []
    for fw in targets:
        rig = str(fw.get("rig", "")).strip()
        slug = str(fw.get("fw_repo") or f"Paltro-SD01/FW-{rig}").strip()
        org, repo_name = slug.split("/", 1) if "/" in slug else ("Paltro-SD01", slug)
        mcu = str(fw.get("mcu_target") or "STM32F4 / Industrial Controller")
        proto = str(fw.get("protocol") or "Modbus RTU / Serial 115200")
        ver = str(fw.get("version") or "FW-v1.0.0")
        dest_dir = os.path.join(dest_root, repo_name)

        if dry_run:
            exists_local = os.path.isdir(dest_dir)
            print(f"\n-> {slug} ({rig}) | MCU={mcu} | Tag={ver} | LocalExists={exists_local}")
            init_firmware_repo.scaffold_firmware_repo(
                rig=rig,
                repo_name=repo_name,
                mcu=mcu,
                protocol=proto,
                dest_dir=dest_dir,
                org=org,
                dry_run=True,
                init_git=True,
            )
            summary.append((slug, "DRY_RUN"))
            continue

        _, created = init_firmware_repo.scaffold_firmware_repo(
            rig=rig,
            repo_name=repo_name,
            mcu=mcu,
            protocol=proto,
            dest_dir=dest_dir,
            org=org,
            dry_run=False,
            init_git=True,
        )

        # Commit initial scaffold if repo has no commits yet
        has_head = subprocess.run(
            ["git", "-C", dest_dir, "rev-parse", "--verify", "HEAD"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        ).returncode == 0
        if not has_head and created:
            subprocess.run(["git", "-C", dest_dir, "add", "--", ".gitignore", ".githooks", ".github", "README.md", "CHANGELOG.md", "releases"], check=False)
            subprocess.run(["git", "-C", dest_dir, "commit", "-m", f"chore(init): initialize {repo_name} firmware repository ({ver})"], check=False)
            subprocess.run(["git", "-C", dest_dir, "tag", "-f", ver], check=False)

        if create_github:
            if not github_repo_exists(slug):
                subprocess.run(
                    ["gh", "repo", "create", slug, "--private",
                     "--description", f"Paltro {rig} Embedded Firmware ({mcu})",
                     "--source", dest_dir, "--remote", "origin", "--push"],
                    check=True,
                )
                subprocess.run(["git", "-C", dest_dir, "push", "origin", "--tags"], check=False)
                summary.append((slug, "CREATED_PRIVATE_AND_PUSHED"))
            else:
                has_remote = subprocess.run(
                    ["git", "-C", dest_dir, "remote", "get-url", "origin"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
                ).returncode == 0
                if not has_remote:
                    subprocess.run(["git", "-C", dest_dir, "remote", "add", "origin", f"https://github.com/{slug}.git"], check=False)
                summary.append((slug, "GITHUB_EXISTS_PRESERVED"))
        else:
            summary.append((slug, "LOCAL_SCAFFOLDED"))

    print("\n[Firmware Fleet Summary]")
    for slug, st in summary:
        print(f"  - {slug}: {st}")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Provision all 6 Firmware Department repositories")
    parser.add_argument("--dest-root", default=r"D:\Projects\Firmware Repo", help="Parent directory for FW-* repos")
    parser.add_argument("--rig", default="", help="Optional single rig ID filter")
    parser.add_argument("--local-only", action="store_true", help="Create local Git repositories only")
    parser.add_argument("--create-github", action="store_true", help="Create PRIVATE GitHub repos under Paltro-SD01 and push initial tag")
    parser.add_argument("--dry-run", action="store_true", help="Preview plan without writing files or creating GitHub repos")
    args = parser.parse_args()

    provision_fleet(
        dest_root=args.dest_root,
        create_github=args.create_github,
        local_only=args.local_only,
        dry_run=args.dry_run,
        only_rig=args.rig,
    )


if __name__ == "__main__":
    main()
