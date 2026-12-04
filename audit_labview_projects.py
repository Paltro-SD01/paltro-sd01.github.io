#!/usr/bin/env python3
"""
Paltro-SD01 | LabVIEW Project (.lvproj) Source-Only Compliance Auditor
Scans all .lvproj files across the 6 rig repositories and verifies that
NI.LV.All.SourceOnly is set to 'true' (Separate Compiled Code from Source File).
"""
import os
import re
import sys
import glob

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))


def resolve_root():
    try:
        if DASHBOARD_DIR not in sys.path:
            sys.path.insert(0, DASHBOARD_DIR)
        import refresh_data
        return refresh_data.REPO_ROOT
    except Exception:
        return r"D:\Projects\Software Repo"


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else resolve_root()
    projs = sorted(glob.glob(os.path.join(root, "**", "*.lvproj"), recursive=True))
    print(f"=== LabVIEW SourceOnly Audit ({root}) ===")
    if not projs:
        print("No .lvproj files found.")
        return 0

    compliant = 0
    non_compliant = []
    for p in projs:
        txt = open(p, "r", encoding="utf-8", errors="ignore").read()
        m = re.search(r'NI\.LV\.All\.SourceOnly[^>]*>([^<]+)<', txt)
        val = m.group(1).strip().lower() if m else "missing"
        rel = os.path.relpath(p, root)
        if val == "true":
            compliant += 1
        else:
            non_compliant.append((rel, val))

    print(f"Total .lvproj scanned : {len(projs)}")
    print(f"SourceOnly=true (OK)  : {compliant}/{len(projs)}")
    if non_compliant:
        print(f"Non-compliant         : {len(non_compliant)}")
        for rel, val in non_compliant:
            print(f"  [FIX NEEDED: {val}] {rel}")
        return 1

    print("PASS: All LabVIEW projects use Separate Compiled Code (NI.LV.All.SourceOnly = true).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
