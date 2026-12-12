#!/usr/bin/env python3
"""Wait up to 30 seconds for an authorized ADB connection, then reboot."""

import argparse
import subprocess
import sys
import time

from _adb_utils import find_binary, get_adb_devices, init_console

init_console()
ADB = find_binary("adb", fallback_to_name=False)


def main():
    parser = argparse.ArgumentParser(description="Wait for authorized ADB connection and reboot")
    parser.add_argument("--serial", default=None, help="Optional target device serial")
    parser.add_argument("--timeout", type=int, default=30, help="Seconds to wait before timing out")
    args = parser.parse_args()

    if not ADB:
        print("[!] adb not found on PATH.", flush=True)
        return 1

    print("[*] Listener started. Unlock / authorize ADB on the device...", flush=True)
    start = time.time()
    while time.time() - start < args.timeout:
        for serial, state in get_adb_devices(ADB):
            if args.serial and serial != args.serial:
                continue
            if state == "device":
                print(f"\n[✓] Device authorized ({serial}). Rebooting...", flush=True)
                subprocess.run([ADB, "-s", serial, "reboot"], capture_output=True, text=True)
                print("[✓] Reboot command executed.", flush=True)
                return 0
        time.sleep(0.3)

    print("\n[-] Timeout: device still unauthorized or disconnected.", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
