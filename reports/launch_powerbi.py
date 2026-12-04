"""
launch_powerbi.py
=================
Automated launcher and verifier for the Phase 7 Power BI Dashboard.
Locates PBIDesktop (including Microsoft Store app or Program Files)
and launches the project.
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PBIP_FILE = PROJECT_ROOT / "reports" / "phase7_data_quality_sales_dashboard.pbip"

# Known installation candidates
CANDIDATES = [
    # Microsoft Store App location (verified on this system)
    Path(r"C:\Program Files\WindowsApps\Microsoft.MicrosoftPowerBIDesktop_2.160.1151.0_x64__8wekyb3d8bbwe\bin\PBIDesktop.exe"),
    # Standard 64-bit installer
    Path(r"C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe"),
    # Standard 32-bit installer
    Path(r"C:\Program Files (x86)\Microsoft Power BI Desktop\bin\PBIDesktop.exe"),
]


def find_pbi_desktop() -> Path | None:
    """Find installed PBIDesktop.exe."""
    for cand in CANDIDATES:
        if cand.exists():
            return cand

    # Check via Windows Apps directory search
    apps_dir = Path(r"C:\Program Files\WindowsApps")
    if apps_dir.exists():
        try:
            for match in apps_dir.glob("Microsoft.MicrosoftPowerBIDesktop_*"):
                exe = match / "bin" / "PBIDesktop.exe"
                if exe.exists():
                    return exe
        except Exception:
            pass

    return None


def main():
    print("=" * 70)
    print("Power BI Dashboard Launcher — Phase 7 Deliverable")
    print("=" * 70)

    if not PBIP_FILE.exists():
        print(f"[ERROR] PBIP file not found at: {PBIP_FILE}")
        sys.exit(1)

    print(f"[OK] Target Power BI Project: {PBIP_FILE.name}")
    print(f"     Path: {PBIP_FILE}")

    pbi_exe = find_pbi_desktop()
    if pbi_exe:
        print(f"[OK] Found Power BI Desktop at:")
        print(f"     {pbi_exe}")
        print("\nLaunching Power BI Desktop with dashboard project...")
        try:
            # Use Windows Shell start or subprocess
            cmd = ['powershell', '-NoProfile', '-Command', f'Start-Process -FilePath "{pbi_exe}" -ArgumentList '"{PBIP_FILE}"'']
            subprocess.run(cmd, check=True)
            print("[SUCCESS] Power BI Desktop launched successfully!")
        except Exception as e:
            print(f"[WARNING] Direct process start returned: {e}")
            print("Attempting Windows default shell launch...")
            try:
                subprocess.run(['powershell', '-NoProfile', '-Command', f'Start-Process "{PBIP_FILE}"'], check=True)
                print("[SUCCESS] Project opened via file association!")
            except Exception as e2:
                print(f"[ERROR] Failed to launch: {e2}")
    else:
        print("[NOTICE] PBIDesktop.exe not found at standard paths.")
        print(f"You can double-click: {PBIP_FILE}")


if __name__ == "__main__":
    main()
