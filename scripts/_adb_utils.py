#!/usr/bin/env python3
"""Shared cross-platform ADB, Fastboot, and scrcpy helpers."""

import os
import shutil
import subprocess
import sys

C_RESET = "\033[0m"
C_BOLD = "\033[1m"
C_DIM = "\033[2m"
C_GREEN = "\033[32m"
C_YELLOW = "\033[33m"
C_CYAN = "\033[36m"
C_RED = "\033[31m"
C_BLUE = "\033[34m"
C_MAGENTA = "\033[35m"


def init_console():
    """Enable ANSI colors on Windows and UTF-8 stdout where supported."""
    if os.name == "nt":
        os.system("")
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def clear_screen():
    """Clear the terminal screen on Windows or Unix."""
    os.system("cls" if os.name == "nt" else "clear")


def find_binary(name, fallback_to_name=True):
    """Locate adb, fastboot, or scrcpy on PATH or standard SDK install paths."""
    exe_name = f"{name}.exe" if os.name == "nt" and not name.endswith(".exe") else name
    path = shutil.which(exe_name) or shutil.which(name)
    if path and os.path.isfile(path):
        return path

    home = os.path.expanduser("~")
    candidates = []
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates.extend([
            os.path.join(local_app, "Android", "Sdk", "platform-tools", exe_name),
            os.path.join(home, "AppData", "Local", "Android", "Sdk", "platform-tools", exe_name),
            os.path.join("C:\\", "platform-tools", exe_name),
            os.path.join("C:\\", "scrcpy", exe_name),
        ])
    else:
        candidates.extend([
            os.path.join(home, "Library", "Android", "sdk", "platform-tools", name),
            os.path.join(home, "Android", "Sdk", "platform-tools", name),
            f"/opt/homebrew/bin/{name}",
            f"/usr/local/bin/{name}",
            f"/usr/bin/{name}",
        ])

    for candidate in candidates:
        if os.path.isfile(candidate) and (os.name == "nt" or os.access(candidate, os.X_OK)):
            return candidate
    return exe_name if fallback_to_name else None


def get_scrcpy_path():
    """Locate bundled scrcpy binary under bin/scrcpy or on PATH."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    exe_name = "scrcpy.exe" if os.name == "nt" else "scrcpy"
    bundled = os.path.join(base_dir, "bin", "scrcpy", exe_name)
    if os.path.isfile(bundled) and (os.name == "nt" or os.access(bundled, os.X_OK)):
        return bundled
    return find_binary("scrcpy")


def get_adb_devices(adb_bin):
    """Return list of (serial, state) tuples from `adb devices`."""
    if not adb_bin:
        return []
    try:
        res = subprocess.run([adb_bin, "devices"], capture_output=True, text=True, timeout=3)
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        devices = []
        for line in lines[1:]:
            parts = line.split()
            if len(parts) >= 2:
                devices.append((parts[0], parts[1]))
        return devices
    except Exception:
        return []


def get_fastboot_devices(fastboot_bin):
    """Return list of serials from `fastboot devices`."""
    if not fastboot_bin:
        return []
    try:
        res = subprocess.run([fastboot_bin, "devices"], capture_output=True, text=True, timeout=3)
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        devices = []
        for line in lines:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "fastboot":
                devices.append(parts[0])
            elif len(parts) == 1:
                devices.append(parts[0])
        return devices
    except Exception:
        return []


def get_target_device(adb_bin):
    """Return preferred online ADB serial (USB over TCP/IP when both exist)."""
    online = [serial for serial, state in get_adb_devices(adb_bin) if state == "device"]
    for serial in online:
        if ":" not in serial:
            return serial
    return online[0] if online else None


def run_adb(adb_bin, cmd, capture=True, timeout=10):
    """Run an ADB command targeting the active device."""
    target = get_target_device(adb_bin)
    target_args = ["-s", target] if target else []
    full_cmd = [adb_bin] + target_args + cmd
    try:
        return subprocess.run(full_cmd, capture_output=capture, text=True, timeout=timeout)
    except Exception as exc:
        return subprocess.CompletedProcess(args=full_cmd, returncode=1, stdout="", stderr=str(exc))
