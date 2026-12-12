#!/usr/bin/env bash
# Auto Boot Watcher Launcher (macOS / Linux)
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="$HOME/Library/Android/sdk/platform-tools:$HOME/Android/Sdk/platform-tools:$PATH"
python3 "$DIR/boot_phone.py" "$@"
