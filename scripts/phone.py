#!/usr/bin/env python3
"""
Android / Realme Headless Control & Recovery Suite
Cross-platform (Windows, macOS, Linux) TUI + CLI for booting, mirroring,
and recovering an Android device without working physical buttons or screen.
"""

import argparse
import os
import subprocess
import sys
import tempfile
import time

from _adb_utils import (
    C_BLUE,
    C_BOLD,
    C_CYAN,
    C_DIM,
    C_GREEN,
    C_MAGENTA,
    C_RED,
    C_RESET,
    C_YELLOW,
    clear_screen,
    find_binary,
    get_scrcpy_path,
    get_target_device,
    init_console,
    run_adb as _run_adb,
)

init_console()
ADB = find_binary("adb")


def run_adb(cmd, capture=True, timeout=10):
    return _run_adb(ADB, cmd, capture=capture, timeout=timeout)


def fetch_status():
    """Query battery, Wi-Fi IP, screen state, heads-up state, and CPU governor."""
    target = get_target_device(ADB)
    if not target:
        return {
            "connected": False,
            "target": None,
            "battery_level": "N/A",
            "voltage": "N/A",
            "temp": "N/A",
            "charging": "Disconnected",
            "wifi_ip": "N/A",
            "screen": "Unknown",
            "governor": "Unknown",
            "heads_up": "Unknown",
        }

    batt_raw = run_adb(["shell", "dumpsys", "battery"]).stdout
    batt_level = "Unknown"
    voltage = "Unknown"
    temp = "Unknown"
    batt_status = "Discharging"

    for line in batt_raw.splitlines():
        line = line.strip()
        if line.startswith("level:"):
            batt_level = line.split(":", 1)[1].strip() + "%"
        elif line.startswith("voltage:"):
            v_val = line.split(":", 1)[1].strip()
            try:
                voltage = f"{float(v_val) / 1000:.2f}V"
            except ValueError:
                voltage = f"{v_val}mV"
        elif line.startswith("temperature:"):
            t_val = line.split(":", 1)[1].strip()
            try:
                temp = f"{float(t_val) / 10:.1f}°C"
            except ValueError:
                temp = t_val
        elif line.startswith("status:"):
            s_val = line.split(":", 1)[1].strip()
            if s_val == "2":
                batt_status = "Charging"
            elif s_val == "5":
                batt_status = "Full"

    ip_raw = run_adb(["shell", "ip", "-f", "inet", "addr", "show", "wlan0"]).stdout
    wifi_ip = "Offline"
    for line in ip_raw.splitlines():
        if "inet " in line:
            wifi_ip = line.strip().split()[1].split("/")[0]
            break

    disp_raw = run_adb(["shell", "dumpsys", "display"]).stdout
    if "mScreenState=ON" in disp_raw:
        screen_state = "ON"
    elif "mScreenOffBecauseOfProximity=true" in disp_raw:
        screen_state = "OFF (Proximity Blocked)"
    else:
        screen_state = "OFF"

    gov_raw = run_adb(["shell", "cat", "/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"]).stdout.strip()
    governor = gov_raw or "Unknown"

    heads_up_raw = run_adb(["shell", "settings", "get", "global", "heads_up_notifications_enabled"]).stdout.strip()
    heads_up = "ON" if heads_up_raw == "1" else ("OFF" if heads_up_raw == "0" else "Default")

    return {
        "connected": True,
        "target": target,
        "battery_level": batt_level,
        "voltage": voltage,
        "temp": temp,
        "charging": batt_status,
        "wifi_ip": wifi_ip,
        "screen": screen_state,
        "governor": governor,
        "heads_up": heads_up,
    }


def draw_header(st):
    """Render status banner for connected or offline device."""
    clear_screen()
    print(f"{C_BOLD}{C_CYAN}╔═══════════════════════════════════════════════════════════════════════════╗{C_RESET}")
    print(f"{C_BOLD}{C_CYAN}║                  Android / Realme Headless Control Suite                  ║{C_RESET}")
    print(f"{C_BOLD}{C_CYAN}╚═══════════════════════════════════════════════════════════════════════════╝{C_RESET}")

    if not st["connected"]:
        print(f"  {C_RED}{C_BOLD}● Device Offline:{C_RESET} No ADB device detected via USB or Wi-Fi.")
        print(f"  {C_DIM}Connect phone via USB or use Boot Watcher to power on.{C_RESET}\n")
        return

    try:
        lvl_num = int(st["battery_level"].replace("%", ""))
        filled = int(lvl_num / 10)
        bar_color = C_GREEN if lvl_num >= 20 else (C_YELLOW if lvl_num >= 10 else C_RED)
        bar = f"{bar_color}[{'█' * filled}{'░' * (10 - filled)}]{C_RESET}"
    except ValueError:
        bar = "[???]"

    conn_type = f"{C_GREEN}Wi-Fi{C_RESET} ({st['target']})" if ":" in str(st["target"]) else f"{C_GREEN}USB{C_RESET} ({st['target']})"
    screen_color = C_GREEN if st["screen"] == "ON" else (C_RED if "Proximity" in st["screen"] else C_YELLOW)

    print(f"  {C_BOLD}Status:{C_RESET} {conn_type}   {C_BOLD}Screen:{C_RESET} {screen_color}{st['screen']}{C_RESET}")
    print(f"  {C_BOLD}Battery:{C_RESET} {bar} {C_BOLD}{st['battery_level']}{C_RESET} ({st['charging']}, {st['voltage']}, {st['temp']})")
    print(f"  {C_BOLD}Wi-Fi IP:{C_RESET} {C_CYAN}{st['wifi_ip']}{C_RESET} (Port 5555)   {C_BOLD}Governor:{C_RESET} {C_GREEN}{st['governor']}{C_RESET}   {C_BOLD}Popups:{C_RESET} {st['heads_up']}")
    print(f"{C_DIM}{'─' * 75}{C_RESET}")


def cmd_mirror(turn_off_screen=False):
    """Launch scrcpy screen mirror."""
    target = get_target_device(ADB)
    target_args = ["-s", target] if target else []
    scrcpy_bin = get_scrcpy_path()

    cmd = [scrcpy_bin] + target_args + ["--stay-awake", "--window-title=Android Control"]
    if turn_off_screen:
        cmd.append("--turn-screen-off")

    mod_key = "Cmd" if sys.platform == "darwin" else "Alt"
    mode_label = "Power-Saving (Physical Screen OFF)" if turn_off_screen else "Standard (Physical Screen ON)"
    print(f"\n{C_BOLD}{C_CYAN}=== Launching Scrcpy Screen Mirror [{mode_label}] ==={C_RESET}")
    print(f"[*] Target device: {C_GREEN}{target or 'Default'}{C_RESET}")
    print(f"[*] Shortcuts: {C_BOLD}{mod_key}+H{C_RESET}=Home, {C_BOLD}{mod_key}+B{C_RESET}=Back, {C_BOLD}{mod_key}+S{C_RESET}=Recents, {C_BOLD}{mod_key}+P{C_RESET}=Power.")
    print("[*] Close the scrcpy window to return to this menu.\n")

    try:
        subprocess.run(cmd)
    except FileNotFoundError:
        print(f"{C_RED}[!] scrcpy not found ({scrcpy_bin}). Install scrcpy and add it to PATH.{C_RESET}")
        time.sleep(2)
    except KeyboardInterrupt:
        pass
    print("\n[*] Mirroring session ended.")
    time.sleep(1)


def cmd_power():
    print("[*] Pressing virtual Power Button (KEYCODE_POWER 26)...")
    run_adb(["shell", "input", "keyevent", "26"])
    print(f"{C_GREEN}[✓] Power signal delivered.{C_RESET}")
    time.sleep(1)


def cmd_wake():
    print("[*] Waking display and dismissing lockscreen...")
    run_adb(["shell", "input", "keyevent", "224"])
    run_adb(["shell", "input", "keyevent", "82"])
    print(f"{C_GREEN}[✓] Wake & Unlock event sent.{C_RESET}")
    time.sleep(1)


def cmd_recover_display():
    """Clear stuck proximity sleep (SLEEP -> WAKEUP) and enable heads-up popups."""
    print("[*] Cycling sleep/wake to clear stuck proximity display lock...")
    run_adb(["shell", "input", "keyevent", "223"])
    time.sleep(1)
    run_adb(["shell", "input", "keyevent", "224"])
    run_adb(["shell", "settings", "put", "global", "heads_up_notifications_enabled", "1"])
    print(f"{C_GREEN}[✓] Display woken and heads-up notification popups enabled.{C_RESET}")
    time.sleep(1.5)


def cmd_volume(direction):
    codes = {"up": ("24", "Volume Up", C_GREEN), "down": ("25", "Volume Down", C_GREEN), "mute": ("164", "Volume Mute Toggle", C_YELLOW)}
    code, label, color = codes[direction]
    run_adb(["shell", "input", "keyevent", code])
    print(f"{color}[✓] {label}{C_RESET}")
    time.sleep(0.5)


def cmd_screenshot():
    print("[*] Capturing screenshot from device...")
    tmp_dev = "/sdcard/_screencap_tmp.png"
    tmp_local = os.path.join(tempfile.gettempdir(), f"android_screen_{int(time.time())}.png")

    res_cap = run_adb(["shell", "screencap", "-p", tmp_dev])
    if res_cap.returncode != 0:
        run_adb(["shell", "su", "-c", f"screencap -p {tmp_dev} && chmod 666 {tmp_dev}"])
    res = run_adb(["pull", tmp_dev, tmp_local])
    run_adb(["shell", "rm", "-f", tmp_dev])

    if os.path.isfile(tmp_local) and os.path.getsize(tmp_local) > 0:
        print(f"{C_GREEN}[✓] Screenshot captured:{C_RESET} {tmp_local}")
        if os.name == "nt":
            os.startfile(tmp_local)
        elif sys.platform == "darwin":
            subprocess.run(["open", tmp_local])
        else:
            subprocess.run(["xdg-open", tmp_local])
    else:
        print(f"{C_RED}[!] Failed to capture screenshot: {res.stderr.strip()}{C_RESET}")
    time.sleep(1.5)


def cmd_reboot_interactive():
    print(f"\n{C_BOLD}{C_YELLOW}=== Reboot Options ==={C_RESET}")
    print(f"  {C_BOLD}[1]{C_RESET} Reboot into Android OS (Normal)")
    print(f"  {C_BOLD}[2]{C_RESET} Reboot into Recovery Mode")
    print(f"  {C_BOLD}[3]{C_RESET} Reboot into Fastboot / Bootloader")
    print(f"  {C_BOLD}[4]{C_RESET} Power Off (Shutdown - requires USB+Vol to boot if buttons are broken!)")
    print(f"  {C_BOLD}[0]{C_RESET} Cancel")

    choice = input(f"\n{C_BOLD}Select reboot target [0-4]: {C_RESET}").strip()
    if choice == "1":
        print("[*] Rebooting into Android OS...")
        run_adb(["reboot"])
    elif choice == "2":
        print("[*] Rebooting into Recovery...")
        run_adb(["reboot", "recovery"])
    elif choice == "3":
        print("[*] Rebooting into Fastboot...")
        run_adb(["reboot", "bootloader"])
    elif choice == "4":
        confirm = input(f"{C_RED}Confirm SHUT DOWN? (y/N): {C_RESET}").strip().lower()
        if confirm == "y":
            print("[*] Powering off phone...")
            run_adb(["shell", "reboot", "-p"])
    else:
        print("[*] Reboot cancelled.")
    time.sleep(1.5)


def cmd_boot_watcher():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    boot_script = os.path.join(script_dir, "boot_phone.py")
    if os.path.isfile(boot_script):
        clear_screen()
        subprocess.run([sys.executable, boot_script])
    else:
        print(f"{C_RED}[!] Could not locate boot_phone.py{C_RESET}")
        time.sleep(2)


def cmd_wifi_connect():
    st = fetch_status()
    ip = st.get("wifi_ip")
    if not ip or ip in ("Offline", "N/A"):
        ip = input(f"{C_BOLD}Enter Phone Wi-Fi IP address: {C_RESET}").strip()
    if not ip:
        print(f"{C_RED}[!] Invalid IP.{C_RESET}")
        time.sleep(1)
        return

    run_adb(["tcpip", "5555"])
    print(f"[*] Connecting to {ip}:5555 wirelessly...")
    res = subprocess.run([ADB, "connect", f"{ip}:5555"], capture_output=True, text=True)
    print(f"{C_GREEN}{res.stdout.strip() or res.stderr.strip()}{C_RESET}")
    time.sleep(1.5)


def cmd_shell():
    target = get_target_device(ADB)
    target_args = ["-s", target] if target else []
    print(f"\n{C_CYAN}[*] Opening interactive ADB Shell. Type 'exit' to return to menu.{C_RESET}\n")
    try:
        subprocess.run([ADB] + target_args + ["shell"])
    except KeyboardInterrupt:
        pass


def tui_loop():
    while True:
        st = fetch_status()
        draw_header(st)

        print(f"  {C_BOLD}{C_GREEN}[1]{C_RESET} Screen Mirror (Display ON)")
        print(f"  {C_BOLD}{C_GREEN}[2]{C_RESET} Screen Mirror (Power-Saving / Display OFF)")
        print(f"  {C_BOLD}{C_CYAN}[3]{C_RESET} Virtual Power Button (Toggle Screen)")
        print(f"  {C_BOLD}{C_CYAN}[4]{C_RESET} Wake & Unlock Screen")
        print(f"  {C_BOLD}{C_CYAN}[5]{C_RESET} Volume Up    {C_BOLD}{C_CYAN}[6]{C_RESET} Volume Down    {C_BOLD}{C_CYAN}[7]{C_RESET} Mute")
        print(f"  {C_BOLD}{C_BLUE}[8]{C_RESET} Take Screenshot")
        print(f"  {C_BOLD}{C_YELLOW}[9]{C_RESET} Reboot Menu (OS / Recovery / Fastboot / Power Off)")
        print(f"  {C_BOLD}{C_YELLOW}[0]{C_RESET} Boot Watcher (Auto Power-On from Fastboot/Recovery)")
        print(f"  {C_BOLD}{C_GREEN}[d]{C_RESET} Display & Popup Recovery (Clear Proximity Lock + Enable Popups)")
        print(f"  {C_BOLD}{C_MAGENTA}[w]{C_RESET} Connect Wireless ADB (Wi-Fi 5555)")
        print(f"  {C_BOLD}{C_MAGENTA}[s]{C_RESET} Open ADB Terminal Shell")
        print(f"  {C_BOLD}{C_DIM}[r]{C_RESET} Refresh Status")
        print(f"  {C_BOLD}{C_RED}[q]{C_RESET} Exit")
        print(f"{C_DIM}{'─' * 75}{C_RESET}")

        try:
            choice = input(f"{C_BOLD}Select an option [1-9, 0, d, w, s, r, q]: {C_RESET}").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        actions = {
            "1": lambda: cmd_mirror(turn_off_screen=False),
            "2": lambda: cmd_mirror(turn_off_screen=True),
            "3": cmd_power,
            "4": cmd_wake,
            "5": lambda: cmd_volume("up"),
            "6": lambda: cmd_volume("down"),
            "7": lambda: cmd_volume("mute"),
            "8": cmd_screenshot,
            "9": cmd_reboot_interactive,
            "0": cmd_boot_watcher,
            "d": cmd_recover_display,
            "w": cmd_wifi_connect,
            "s": cmd_shell,
        }

        if choice == "r":
            continue
        if choice == "q":
            print(f"\n{C_CYAN}Goodbye!{C_RESET}")
            break
        action = actions.get(choice)
        if action:
            action()
        else:
            print(f"{C_RED}[!] Invalid selection.{C_RESET}")
            time.sleep(0.5)


def main():
    parser = argparse.ArgumentParser(description="Android / Realme Headless Control & Boot Suite")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("tui", help="Launch interactive Terminal UI (Default)")
    subparsers.add_parser("status", help="Show battery, screen, Wi-Fi & ADB status")
    subparsers.add_parser("screenshot", help="Take screenshot and open in default viewer")
    mirror_p = subparsers.add_parser("mirror", help="Launch scrcpy screen mirror & input controls")
    mirror_p.add_argument("--off", action="store_true", help="Turn off physical screen while mirroring")
    subparsers.add_parser("power", help="Press virtual Power Button")
    subparsers.add_parser("wake", help="Wake screen and dismiss lockscreen")
    subparsers.add_parser("recover", help="Clear stuck proximity sleep and enable heads-up popups")
    subparsers.add_parser("wifi", help="Enable tcpip 5555 and connect via Wireless ADB")
    subparsers.add_parser("bootwatcher", help="Run automated Fastboot/ADB Boot Watcher")

    reboot_p = subparsers.add_parser("reboot", help="Reboot phone")
    reboot_p.add_argument("target", nargs="?", default="", choices=["", "recovery", "bootloader", "fastboot"])

    args = parser.parse_args()

    if not args.command or args.command == "tui":
        tui_loop()
        return 0

    if args.command == "status":
        draw_header(fetch_status())
    elif args.command == "screenshot":
        cmd_screenshot()
    elif args.command == "mirror":
        cmd_mirror(args.off)
    elif args.command == "power":
        cmd_power()
    elif args.command == "wake":
        cmd_wake()
    elif args.command == "recover":
        cmd_recover_display()
    elif args.command == "reboot":
        run_adb(["reboot", args.target] if args.target else ["reboot"])
    elif args.command == "wifi":
        cmd_wifi_connect()
    elif args.command == "bootwatcher":
        cmd_boot_watcher()
    return 0


if __name__ == "__main__":
    sys.exit(main())
