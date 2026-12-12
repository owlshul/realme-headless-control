# Android / Realme Headless Control & Boot Suite

Cross-platform (**Windows, macOS, Linux**) terminal tools for booting, mirroring, and recovering an Android phone (such as a Realme 2 Pro / RMX1801) when physical buttons or the proximity/display state prevent normal use.

## Features

- **Interactive TUI & CLI (`scripts/phone.py`)**
  - Live status header (USB/Wi-Fi ADB connection, battery %, voltage, temp, screen state, CPU governor, heads-up popups)
  - Screen mirroring via `scrcpy` (with physical screen ON or `--off` power-saving mode)
  - Virtual Power, Wake/Unlock, Volume Up/Down/Mute, and Screenshot capture
  - **Display & Popup Recovery (`recover`)**: clears stuck proximity sleep (`KEYCODE_SLEEP` → `KEYCODE_WAKEUP`) and re-enables `heads_up_notifications_enabled`
  - Reboot menu (Normal, Recovery, Fastboot, Power Off) & Wireless ADB (`tcpip 5555`)
- **Automated Boot Watcher (`scripts/boot_phone.py`)**
  - Polls for Fastboot or ADB/Recovery connections and immediately runs `fastboot reboot` / `adb reboot` so you can boot a phone with a broken power button using `Volume Down + USB`.
- **Optional Rooted On-Device Magisk Scripts (`scripts/headless_tweaks.sh`, `scripts/super_power_saver.sh`)**
  - `headless_tweaks.sh`: keeps ADB authorization active, enables ADB over Wi-Fi (`5555`) at boot.
  - `super_power_saver.sh`: battery-threshold (`<= 20%`) background-restriction daemon with automatic restoration on charging/`>= 25%` or after reboot.

## Requirements

- **Python 3.8+**
- **Android Platform Tools** (`adb`, `fastboot`) on `PATH` (or in standard SDK locations like `%LOCALAPPDATA%\Android\Sdk\platform-tools` on Windows or `~/Library/Android/sdk/platform-tools` on macOS)
- **scrcpy** on `PATH` (or placed in `bin/scrcpy/`) for screen mirroring

## Quick Start

### Windows
Double-click or run from Command Prompt / PowerShell:
```bat
scripts\phone.bat
scripts\boot_phone.bat
```
Or call CLI commands directly:
```bat
python scripts\phone.py status
python scripts\phone.py mirror
python scripts\phone.py wake
python scripts\phone.py recover
python scripts\phone.py bootwatcher
```

### macOS / Linux
```bash
chmod +x scripts/*.sh scripts/*.py
./scripts/phone.sh
./scripts/boot_phone.sh
```
Or run CLI subcommands:
```bash
python3 scripts/phone.py status
python3 scripts/phone.py mirror --off
python3 scripts/phone.py reboot recovery
```

## Optional Rooted Device Setup (`/data/adb/service.d/`)

To install the on-device boot scripts on a Magisk-rooted phone:
```bash
adb push scripts/headless_tweaks.sh /data/local/tmp/
adb push scripts/super_power_saver.sh /data/local/tmp/
adb shell "su -c 'mv /data/local/tmp/headless_tweaks.sh /data/local/tmp/super_power_saver.sh /data/adb/service.d/ && chmod 755 /data/adb/service.d/*.sh'"
```
