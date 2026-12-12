#!/usr/bin/env python3
"""
Cross-platform Automated Boot Watcher
Detects when an Android phone connects in Fastboot or Recovery/ADB mode
and reboots it into Android OS without needing a physical power button.
"""

import sys
import time

from _adb_utils import (
    C_BOLD,
    C_CYAN,
    C_GREEN,
    C_RED,
    C_RESET,
    C_YELLOW,
    find_binary,
    get_adb_devices,
    get_fastboot_devices,
    init_console,
)
import subprocess

init_console()


def main():
    print(f"{C_BOLD}{C_CYAN}=================================================={C_RESET}")
    print(f"{C_BOLD}{C_CYAN}     Android Automated Power-On / Boot Watcher    {C_RESET}")
    print(f"{C_BOLD}{C_CYAN}=================================================={C_RESET}\n")

    fastboot_bin = find_binary("fastboot", fallback_to_name=False)
    adb_bin = find_binary("adb", fallback_to_name=False)

    if not fastboot_bin and not adb_bin:
        print(f"{C_RED}[!] Error: Neither fastboot nor adb could be located.{C_RESET}")
        print("Ensure Android platform-tools is installed and on your PATH.")
        return 1

    print(f"[*] Fastboot tool: {C_GREEN}{fastboot_bin or 'Not found'}{C_RESET}")
    print(f"[*] ADB tool:      {C_GREEN}{adb_bin or 'Not found'}{C_RESET}\n")

    print(f"{C_BOLD}Instructions:{C_RESET}")
    print(" 1. Disconnect the USB cable from the phone.")
    print(" 2. Wait until the phone is completely powered off.")
    print(f" 3. Press and {C_BOLD}HOLD VOLUME DOWN{C_RESET} (or Volume Up if Vol Down fails).")
    print(" 4. While holding the button, plug the USB cable into your PC.")
    print(" 5. Keep holding until the phone enters Fastboot or Recovery.\n")
    print(f"{C_YELLOW}[*] Waiting for device connection... (Press Ctrl+C to stop){C_RESET}")

    spinner = ["|", "/", "-", "\\"]
    idx = 0

    try:
        while True:
            for serial in get_fastboot_devices(fastboot_bin):
                print(f"\n\n{C_GREEN}{C_BOLD}[✓] FASTBOOT DEVICE DETECTED: {serial}{C_RESET}")
                print(f"[*] Sending '{C_CYAN}fastboot reboot{C_RESET}'...")
                res = subprocess.run([fastboot_bin, "-s", serial, "reboot"], capture_output=True, text=True)
                if res.returncode == 0:
                    print(f"{C_GREEN}{C_BOLD}[SUCCESS] Device is rebooting into Android OS!{C_RESET}\n")
                    return 0
                print(f"{C_RED}[!] fastboot reboot error: {res.stderr.strip()}{C_RESET}")

            for serial, state in get_adb_devices(adb_bin):
                if state in ("device", "recovery", "sideload"):
                    print(f"\n\n{C_GREEN}{C_BOLD}[✓] ADB DEVICE DETECTED ({state}): {serial}{C_RESET}")
                    print(f"[*] Sending '{C_CYAN}adb reboot{C_RESET}'...")
                    res = subprocess.run([adb_bin, "-s", serial, "reboot"], capture_output=True, text=True)
                    if res.returncode == 0:
                        print(f"{C_GREEN}{C_BOLD}[SUCCESS] Device is rebooting into Android OS!{C_RESET}\n")
                        return 0
                    print(f"{C_RED}[!] adb reboot error: {res.stderr.strip()}{C_RESET}")

            sys.stdout.write(f"\r  {C_CYAN}{spinner[idx % len(spinner)]}{C_RESET} Listening for Fastboot / ADB connection... ")
            sys.stdout.flush()
            idx += 1
            time.sleep(0.5)
    except KeyboardInterrupt:
        print(f"\n{C_YELLOW}[*] Watcher stopped by user.{C_RESET}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
