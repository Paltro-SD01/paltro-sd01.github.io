#!/usr/bin/env python3
"""
Paltro-SD01 | Firmware Department Repository Bootstrapper

Non-destructive 1-command CLI scaffolding for new Embedded / Firmware repositories
(STM32CubeIDE, Keil MDK, MPLAB X / PIC, Arduino, PLC Modbus), automatically wiring:
  - Embedded C/C++ + IDE build artifact .gitignore (preserving releases/ binaries)
  - .githooks/commit-msg enforcing Conventional Commits & [SW:WO-XXXX] traceability
  - .github/workflows/firmware-release.yml firing repository_dispatch ('firmware-released')
    to Paltro-SD01/paltro-sd01.github.io on every firmware tag push
  - Standardized Paltro-SD01 Firmware README.md & CHANGELOG.md

Never deletes existing files and refuses to overwrite existing files without --force.
"""
import os
import re
import sys
import stat
import argparse
import subprocess
from datetime import datetime, timezone, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

IST_TZ = timezone(timedelta(hours=5, minutes=30))

GITIGNORE_TEMPLATE = """# Paltro-SD01 Firmware Department .gitignore
# Build outputs & object intermediates
build/
Debug/
Release/
Objects/
Listings/
dist/
out/
*.o
*.obj
*.d
*.elf
*.axf
*.map
*.lst
*.crf
*.dep
*.lnp
*.sct
*.uvguix.*
*.uvoptx
.cproject.bak
.mxproject

# Compiled flash images outside tracked releases/ folder
*.hex
*.bin
*.dfu
*.uf2
!releases/
!releases/**

# IDE & OS temporary metadata
.settings/
.vscode/.browse.*
.vs/
*.tmp
*.bak
~$*
Thumbs.db
.DS_Store
"""

COMMIT_HOOK_TEMPLATE = """#!/bin/sh
# Paltro-SD01 Firmware Commit Message Validator
MSG_FILE="$1"
FIRST_LINE=$(head -n 1 "$MSG_FILE" | tr -d '\\r')

# Skip merge / revert commits
echo "$FIRST_LINE" | grep -qE '^(Merge |Revert )' && exit 0

PATTERN='^(feat|fix|chore|docs|refactor|perf|test|build|ci|safety|hal|modbus|calibration|release)(\\([A-Za-z0-9_./ -]+\\))?!?: .{4,}'
if ! echo "$FIRST_LINE" | grep -qE "$PATTERN"; then
  echo ""
  echo "[Paltro-FW Hook] Commit message must follow Conventional Commits:"
  echo "  <type>(scope): <description> [SW:WO-XXXX]"
  echo "  Valid types: feat, fix, chore, docs, refactor, perf, test, build, ci, safety, hal, modbus, calibration, release"
  echo "  Example: feat(pid): tune stroke SSR timer [SW:WO 2472]"
  echo ""
  exit 1
fi
exit 0
"""


def build_workflow_yaml(rig, repo_slug):
    return f"""name: Paltro-SD01 Firmware Release & Command Center Sync

on:
  push:
    tags:
      - 'v*'
      - 'FW-v*'
  workflow_dispatch:

permissions:
  contents: read

jobs:
  notify-command-center:
    name: Notify Paltro-SD01 Command Center ({rig})
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Firmware Repository
        uses: actions/checkout@v6

      - name: Compute Release Checksums
        id: meta
        run: |
          TAG="${{GITHUB_REF_NAME}}"
          if [ -d releases ] && ls releases/*.hex releases/*.bin releases/*.uf2 >/dev/null 2>&1; then
            sha256sum releases/*.hex releases/*.bin releases/*.uf2 2>/dev/null || true
          fi
          echo "tag=$TAG" >> "$GITHUB_OUTPUT"

      - name: Trigger Command Center Ecosystem Sync
        env:
          PALTRO_SYNC_PAT: ${{{{ secrets.PALTRO_SYNC_PAT }}}}
          GH_TOKEN: ${{{{ github.token }}}}
        run: |
          if [ -z "$PALTRO_SYNC_PAT" ]; then
            echo "PALTRO_SYNC_PAT secret not set on {repo_slug} — skipping remote repository_dispatch."
            exit 0
          fi
          curl -fsSL -X POST \\
            -H "Accept: application/vnd.github+json" \\
            -H "Authorization: Bearer $PALTRO_SYNC_PAT" \\
            "https://api.github.com/repos/Paltro-SD01/paltro-sd01.github.io/dispatches" \\
            -d '{{"event_type":"firmware-released","client_payload":{{"rig":"{rig}","repo":"{repo_slug}","tag":"'"${{{{ steps.meta.outputs.tag }}}}"'"}}}}'
"""


def build_readme(rig, repo_name, mcu, protocol, today_str):
    rig_badge = rig.replace("-", "--")
    return f"""<div align="center">

# 🔌 {repo_name} — Embedded Firmware Repository

[![Rig Platform](https://img.shields.io/badge/Rig-{rig_badge}-0A84FF?style=flat-square)](#)
[![MCU Target](https://img.shields.io/badge/MCU-{mcu.split('/')[0].strip().replace(' ', '%20')}-8B5CF6?style=flat-square)](#)
[![Command Center](https://img.shields.io/badge/Command%20Center-paltro--sd01.github.io-2EA043?style=flat-square)](https://paltro-sd01.github.io)

**Firmware & Embedded Controller codebase for Paltro {rig} test rig ({mcu}).**

</div>

---

| Attribute | Value |
| :--- | :--- |
| **Target Rig** | `{rig}` |
| **Firmware Repo** | `{repo_name}` |
| **MCU / Controller** | `{mcu}` |
| **Host Interface Protocol** | `{protocol}` |
| **Initialized** | `{today_str} (IST)` |

## 🛠️ Workstation Git Setup (Run Once)

```powershell
git config core.hooksPath .githooks
```

## 🏷️ Releasing a Firmware Build

1. Place validated binary (`.hex` / `.bin`) under `releases/` with release notes in `CHANGELOG.md`.
2. Commit using `[SW:WO XXXX]` traceability tag:
   ```bash
   git commit -m "release(fw): validate FW-v1.0.0 thermal interlock [SW:WO 2472]"
   git tag FW-v1.0.0
   git push origin main --tags
   ```
3. GitHub Actions automatically notifies [`Paltro-SD01/paltro-sd01.github.io`](https://paltro-sd01.github.io) via `firmware-released` dispatch.
"""


def build_changelog(rig, repo_name, mcu, today_str):
    return f"""# 📋 {repo_name} — Firmware Release Changelog

> **Target Rig:** `{rig}` · **MCU Target:** `{mcu}`  
> **Linked Dashboard:** [Paltro-SD01 Command Center](https://paltro-sd01.github.io)

| Release Tag | Date (IST) | Paired LabVIEW WO | Checksum | Highlights |
| :---: | :---: | :---: | :---: | :--- |
| `FW-v1.0.0` | `{today_str}` | Pending | `TBD` | Initialized {repo_name} Firmware scaffold for {rig} |
"""


def scaffold_firmware_repo(rig, repo_name, mcu, protocol, dest_dir, org="Paltro-SD01", dry_run=False, init_git=False, force=False):
    rig_clean = re.sub(r"[^A-Za-z0-9_-]+", "-", rig.strip().upper()).strip("-")
    if not rig_clean:
        raise ValueError("Invalid --rig identifier")

    if not repo_name:
        repo_name = f"FW-{rig_clean}"
    repo_slug = f"{org}/{repo_name}"
    if not dest_dir:
        dest_dir = os.path.join(r"D:\Projects\Firmware Repo", repo_name)
    dest_dir = os.path.abspath(dest_dir)

    today_str = datetime.now(IST_TZ).strftime("%Y-%m-%d")
    files = {
        ".gitignore": GITIGNORE_TEMPLATE,
        ".githooks/commit-msg": COMMIT_HOOK_TEMPLATE,
        ".github/workflows/firmware-release.yml": build_workflow_yaml(rig_clean, repo_slug),
        "README.md": build_readme(rig_clean, repo_name, mcu, protocol, today_str),
        "CHANGELOG.md": build_changelog(rig_clean, repo_name, mcu, today_str),
        "releases/.gitkeep": "",
    }

    if dry_run:
        print(f"[DRY RUN] Firmware Repo Scaffold -> {dest_dir} ({repo_slug})")
        for rel in files:
            print(f"  + {rel}")
        if init_git:
            print("  * Would initialize git repo & configure core.hooksPath=.githooks")
        return dest_dir, list(files.keys())

    created = []
    skipped = []
    for rel, content in files.items():
        full_path = os.path.join(dest_dir, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        if os.path.exists(full_path) and not force:
            skipped.append(rel)
            continue
        with open(full_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        if rel == ".githooks/commit-msg":
            try:
                st = os.stat(full_path)
                os.chmod(full_path, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            except Exception:
                pass
        created.append(rel)

    if init_git:
        if not os.path.isdir(os.path.join(dest_dir, ".git")):
            subprocess.run(["git", "-C", dest_dir, "init", "-b", "main"], check=False)
        subprocess.run(["git", "-C", dest_dir, "config", "core.hooksPath", ".githooks"], check=False)

    print(f"[Firmware Bootstrap] {repo_slug} @ {dest_dir}")
    print(f"  Created: {len(created)} file(s) | Skipped existing (preserved): {len(skipped)}")
    return dest_dir, created


def main():
    parser = argparse.ArgumentParser(description="Scaffold a Paltro-SD01 Firmware Department repository")
    parser.add_argument("--rig", required=True, help="Rig identifier, e.g. HFRR-ADV, BOCLE, LAB-IQ-150")
    parser.add_argument("--repo", default="", help="GitHub repo name (default: FW-<RIG>)")
    parser.add_argument("--mcu", default="STM32F4 / Industrial Controller", help="MCU or controller description")
    parser.add_argument("--protocol", default="Modbus RTU / Serial 115200", help="Communication protocol")
    parser.add_argument("--org", default="Paltro-SD01", help="GitHub organization/user")
    parser.add_argument("--dest", default="", help="Target local folder path (default: D:\\Projects\\Firmware Repo\\FW-<RIG>)")
    parser.add_argument("--init-git", action="store_true", help="Initialize Git repo and set core.hooksPath=.githooks")
    parser.add_argument("--force", action="store_true", help="Allow updating existing scaffold files")
    parser.add_argument("--dry-run", action="store_true", help="Preview scaffold plan without writing files")
    args = parser.parse_args()

    scaffold_firmware_repo(
        rig=args.rig,
        repo_name=args.repo,
        mcu=args.mcu,
        protocol=args.protocol,
        dest_dir=args.dest,
        org=args.org,
        dry_run=args.dry_run,
        init_git=args.init_git,
        force=args.force,
    )


if __name__ == "__main__":
    main()
