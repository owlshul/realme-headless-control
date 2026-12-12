#!/system/bin/sh
# Headless & Recovery Tweaks for Rooted Android (place in /data/adb/service.d/)
sleep 10

# 1. Never expire or revoke ADB authorizations
settings put global adb_allowed_connection_time 0

# 2. Optional: keep screen awake while plugged in (0 = disabled, 7 = AC+USB+Wireless)
settings put global stay_on_while_plugged_in 0

# 3. Enable persistent ADB over Wi-Fi (port 5555)
setprop service.adb.tcp.port 5555
stop adbd
start adbd

# 4. Ensure secure permissions on adb_keys
chmod 640 /data/misc/adb/adb_keys 2>/dev/null
chown system:shell /data/misc/adb/adb_keys 2>/dev/null

# 5. Disable background Wi-Fi/BLE scanning when radios are off
settings put global wifi_scan_always_enabled 0
settings put global ble_scan_always_enabled 0
