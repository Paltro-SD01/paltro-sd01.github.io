#!/usr/bin/env python3
"""
PALTRO-SD01 | PRODUCTION LABVIEW .EXE OTA RELEASE & version.json PUBLISHER

Validates compiled LabVIEW executables, checks Firmware Registry alignment against
team_ecosystem.json, uploads .exe + .sha256 assets to GitHub Releases, updates
releases/<RIG>.json + releases/version.json, regenerates data.js, and safely pushes
to main + gh-pages without ever deleting files or force-pushing main.

Example usage:
  python publish_labview_release.py --rig HFRR-ADV --wo "WO 2472" --version "44.0.0" --tag "v44" --fw "FW-v3.2.0" --exe "D:\\Paltro\\HFRR-ADV.exe" --notes "Fixed DAQ timeout and calibrated ROI"
"""
import os
import sys
import json
import hashlib
import tempfile
import argparse
import subprocess
import urllib.request
from datetime import datetime, timezone, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RELEASES_DIR = os.path.join(SCRIPT_DIR, "releases")
OTA_SYNC_URL = "https://ntfy.sh/paltro_sd01_ota_sync_84f29a1c"
REPO_SLUG = "Paltro-SD01/paltro-sd01.github.io"
IST_TZ = timezone(timedelta(hours=5, minutes=30))


def compute_sha256(file_path):
    if not file_path or not os.path.isfile(file_path):
        return "SHA256-PENDING-UPLOAD"
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def check_firmware_alignment(rig, fw_arg):
    """Returns (is_aligned, expected_fw) against team_ecosystem.json firmware_releases."""
    eco_path = os.path.join(SCRIPT_DIR, "team_ecosystem.json")
    if not os.path.isfile(eco_path):
        return True, ""
    try:
        with open(eco_path, "r", encoding="utf-8") as f:
            eco = json.load(f)
        for fw in eco.get("firmware_releases", []):
            if str(fw.get("rig", "")).strip().upper() == rig:
                expected = str(fw.get("version", "")).strip()
                if expected and fw_arg.strip() != expected:
                    return False, expected
                return True, expected
    except Exception:
        pass
    return True, ""


def upload_release_assets(rig, wo, v_tag, gh_release_tag, exe_path, exe_name, sha256_hex, notes):
    with tempfile.TemporaryDirectory() as tmpdir:
        sha_path = os.path.join(tmpdir, f"{exe_name}.sha256")
        with open(sha_path, "w", encoding="utf-8", newline="\n") as sf:
            sf.write(f"{sha256_hex.lower()}  {exe_name}\n")

        view_res = subprocess.run(
            ["gh", "release", "view", gh_release_tag, "--repo", REPO_SLUG],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        )
        if view_res.returncode == 0:
            subprocess.run(
                ["gh", "release", "upload", gh_release_tag, exe_path, sha_path,
                 "--repo", REPO_SLUG, "--clobber"],
                check=True,
            )
            subprocess.run(
                ["gh", "release", "edit", gh_release_tag,
                 "--repo", REPO_SLUG, "--notes", f"{notes}\n\nSHA-256 ({exe_name}): `{sha256_hex}`"],
                check=False,
            )
        else:
            subprocess.run(
                ["gh", "release", "create", gh_release_tag, exe_path, sha_path,
                 "--repo", REPO_SLUG,
                 "--title", f"{rig} {v_tag} ({wo})",
                 "--notes", f"{notes}\n\nSHA-256 ({exe_name}): `{sha256_hex}`"],
                check=True,
            )


def main():
    parser = argparse.ArgumentParser(description="Publish a LabVIEW EXE Release & update version.json")
    parser.add_argument("--rig", required=True, help="Rig ID: HFRR-ADV, BOCLE, LAB-IQ-150, LAB-IQ-350, B2V2, AIRJET")
    parser.add_argument("--wo", required=True, help="Work Order name, e.g. 'WO 2472'")
    parser.add_argument("--version", required=True, help="Numeric semantic version for LabVIEW comparison, e.g. '44.0.0'")
    parser.add_argument("--tag", default="", help="Short version tag, e.g. 'v44'")
    parser.add_argument("--fw", default="FW-v1.0.0", help="Required Firmware release, e.g. 'FW-v3.2.0'")
    parser.add_argument("--exe", default="", help="Path to local compiled LabVIEW .exe binary to upload to GitHub Releases")
    parser.add_argument("--download-url", default="", help="Custom direct download URL (auto-generated if omitted)")
    parser.add_argument("--notes", default="Validated production release", help="Release notes shown in LabVIEW popup")
    parser.add_argument("--allow-drift", action="store_true", help="Proceed even if --fw differs from Firmware Registry")
    parser.add_argument("--require-exe", action="store_true", help="Fail if --exe file does not exist or is empty")
    parser.add_argument("--no-push", action="store_true", help="Update manifests locally without committing or pushing")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs & print planned actions without modifying anything")
    args = parser.parse_args()

    rig = args.rig.strip().upper()
    v_tag = args.tag.strip() or f"v{args.version.split('.')[0]}"
    exe_name = os.path.basename(args.exe) if args.exe else f"{rig}.exe"
    gh_release_tag = f"{rig}-{v_tag}"
    dl_url = args.download_url.strip() or f"https://github.com/{REPO_SLUG}/releases/download/{gh_release_tag}/{exe_name}"
    now_str = datetime.now(IST_TZ).strftime("%Y-%m-%d %H:%M:%S")

    has_exe = bool(args.exe and os.path.isfile(args.exe))
    if args.require_exe and (not has_exe or os.path.getsize(args.exe) <= 0):
        raise SystemExit(f"[ERROR] --require-exe set but binary missing or empty: {args.exe!r}")
    if has_exe and os.path.getsize(args.exe) <= 0:
        raise SystemExit(f"[ERROR] Executable is 0 bytes: {args.exe}")

    fw_ok, expected_fw = check_firmware_alignment(rig, args.fw)
    if not fw_ok:
        msg = f"[FW Alignment Warning] {rig} specified --fw '{args.fw}' but Firmware Registry expects '{expected_fw}'."
        if not args.allow_drift:
            raise SystemExit(msg + " Pass --allow-drift to override.")
        print(msg + " Proceeding due to --allow-drift.")

    sha256 = compute_sha256(args.exe)
    rig_manifest = {
        "rig": rig,
        "work_order": args.wo,
        "latest_version": args.version,
        "version_tag": v_tag,
        "required_firmware": args.fw,
        "exe_name": exe_name,
        "download_url": dl_url,
        "sha256": sha256,
        "published_at": now_str,
        "release_notes": args.notes,
    }

    if args.dry_run:
        print(f"[DRY RUN] Would publish {rig} {v_tag} ({args.version}) | FW={args.fw} (aligned={fw_ok})")
        print(f"  EXE        : {args.exe or '(none)'} | exists={has_exe} | sha256={sha256}")
        print(f"  GH Release : {gh_release_tag} -> {dl_url}")
        print(f"  Push Git   : {not args.no_push} (safe main fast-forward + gh-pages)")
        return

    # 1. Upload compiled .exe + .sha256 sidecar to GitHub Releases if available
    if has_exe:
        print(f"[1/4] Uploading {args.exe} + .sha256 to GitHub Release {gh_release_tag}...")
        try:
            upload_release_assets(rig, args.wo, v_tag, gh_release_tag, args.exe, exe_name, sha256, args.notes)
        except Exception as exc:
            print(f"  [Warning] gh release upload skipped ({exc}). Manifest URL set to: {dl_url}")
    else:
        print(f"[1/4] No local .exe supplied at {args.exe!r} — updating manifest metadata only.")

    # 2. Write flat JSON manifest for LabVIEW Unflatten From JSON
    os.makedirs(RELEASES_DIR, exist_ok=True)
    rig_json_path = os.path.join(RELEASES_DIR, f"{rig}.json")
    with open(rig_json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rig_manifest, f, indent=2, ensure_ascii=False)
    print(f"[2/4] Updated {rig_json_path}")

    # 3. Update master releases/version.json + broadcast to ntfy cloud relay
    master_path = os.path.join(RELEASES_DIR, "version.json")
    master = {
        "schema": "Paltro-SD01-LabVIEW-OTA-v1",
        "updated_at": now_str,
        "base_url": "https://paltro-sd01.github.io/releases",
        "rigs": {},
    }
    if os.path.exists(master_path):
        try:
            with open(master_path, "r", encoding="utf-8") as f:
                master = json.load(f)
        except Exception:
            pass
    master["updated_at"] = now_str
    master.setdefault("rigs", {})[rig] = rig_manifest
    with open(master_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(master, f, indent=2, ensure_ascii=False)

    try:
        req = urllib.request.Request(OTA_SYNC_URL, data=json.dumps(master).encode("utf-8"), method="POST")
        urllib.request.urlopen(req, timeout=5)
    except Exception:
        pass

    # 4. Run Firmware Bridge + Refresh Telemetry
    print("[3/4] Syncing Firmware Bridge & refreshing dashboard telemetry...")
    subprocess.run([sys.executable, os.path.join(SCRIPT_DIR, "sync_firmware_bridge.py"), "--no-github"], check=False)
    subprocess.run([sys.executable, os.path.join(SCRIPT_DIR, "refresh_data.py")], check=False)

    if args.no_push:
        print("[4/4] Skipped Git commit/push (--no-push).")
        return

    print("[4/4] Staging & pushing release manifests safely (main fast-forward + gh-pages)...")
    stage_files = [
        f"releases/{rig}.json",
        "releases/version.json",
        "team_ecosystem.json",
        "TEAM_ECOSYSTEM_AND_RELEASES.md",
        "data.js",
    ]
    subprocess.run(["git", "-C", SCRIPT_DIR, "add", "--"] + stage_files, check=True)
    diff_chk = subprocess.run(["git", "-C", SCRIPT_DIR, "diff", "--cached", "--quiet"], check=False)
    if diff_chk.returncode != 0:
        subprocess.run(
            ["git", "-C", SCRIPT_DIR, "commit", "--only"] + stage_files +
            ["-m", f"release({rig}): publish LabVIEW OTA {v_tag} ({args.version}) for {args.wo}"],
            check=True,
        )
        subprocess.run(["git", "-C", SCRIPT_DIR, "pull", "origin", "main", "--rebase", "--autostash", "-X", "theirs"], check=True)
        subprocess.run(["git", "-C", SCRIPT_DIR, "push", "origin", "main"], check=True)
        subprocess.run(["git", "-C", SCRIPT_DIR, "push", "origin", "main:gh-pages", "--force"], check=True)

    print(f"\n[SUCCESS] {rig} {v_tag} ({args.version}) is now LIVE at:")
    print(f"  -> https://paltro-sd01.github.io/releases/{rig}.json")


if __name__ == "__main__":
    main()
