#!/usr/bin/env python3
"""Continuous watcher that reboots the device as soon as ADB or Fastboot appears."""

import subprocess
import sys
import time

from _adb_utils import find_binary, get_adb_devices, get_fastboot_devices, init_console

init_console()
ADB = find_binary("adb", fallback_to_name=False)
FASTBOOT = find_binary("fastboot", fallback_to_name=False)


def main():
    print("[*] Continuous Reboot Watcher active...", flush=True)
    while True:
        try:
            for serial, state in get_adb_devices(ADB):
                if state == "device":
                    print(f"\n[✓] ADB authorized ({serial}). Rebooting...", flush=True)
                    subprocess.run([ADB, "-s", serial, "reboot"], capture_output=True)
                    print("[✓] Reboot command sent via ADB!")
                    return 0

            for serial in get_fastboot_devices(FASTBOOT):
                print(f"\n[✓] Fastboot detected ({serial}). Rebooting...", flush=True)
                subprocess.run([FASTBOOT, "-s", serial, "reboot"], capture_output=True)
                print("[✓] Reboot command sent via Fastboot!")
                return 0

            time.sleep(0.5)
        except KeyboardInterrupt:
            return 0
        except Exception:
            time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
