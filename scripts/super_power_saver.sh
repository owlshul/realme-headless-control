#!/system/bin/sh
# Boot-safe Super Power Saver Daemon (<= 20% battery)
# Place in /data/adb/service.d/ (root required). Only acts after sys.boot_completed=1.
# Kill-switch: touch /data/adb/disable_super_power_saver

KILL_SWITCH="/data/adb/disable_super_power_saver"
LOG_FILE="/data/adb/super_power_saver.log"
STATE_FILE="/data/adb/.super_power_state"
RESTRICTED_LIST="/data/adb/.super_power_restricted_pkgs"

LOW_THRESH=20
HIGH_THRESH=25

# Packages kept active even during <= 20% Super Power Saver (add your own package IDs)
ALLOWLIST="
com.whatsapp
"

# Packages kept background-restricted even after exiting Super Power Saver (optional)
PERM_RESTRICTED="
"

is_in_list() {
    _pkg="$1"
    _list="$2"
    for _item in $_list; do
        [ "$_item" = "$_pkg" ] && return 0
    done
    return 1
}

log_msg() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $1" >> "$LOG_FILE" 2>/dev/null || true
}

enter_super_power() {
    log_msg "ENTERING Super Power Saver (cap=$1%)"
    cmd power set-mode 1 >/dev/null 2>&1 || settings put global low_power 1 2>/dev/null || true
    cmd content set-master-sync-automatically false >/dev/null 2>&1 || true

    echo "conservative" > /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null || true
    echo "conservative" > /sys/devices/system/cpu/cpu4/cpufreq/scaling_governor 2>/dev/null || true

    settings put system screen_off_timeout 15000 2>/dev/null || true
    settings put global window_animation_scale 0 2>/dev/null || true
    settings put global transition_animation_scale 0 2>/dev/null || true
    settings put global animator_duration_scale 0 2>/dev/null || true

    fg_info=$(dumpsys activity activities 2>/dev/null | grep -m1 "mResumedActivity" || true)
    : > "$RESTRICTED_LIST"

    for line in $(pm list packages -3 2>/dev/null); do
        pkg=${line#package:}
        [ -z "$pkg" ] && continue
        is_in_list "$pkg" "$ALLOWLIST" && continue

        cmd appops set "$pkg" RUN_ANY_IN_BACKGROUND ignore >/dev/null 2>&1 || true
        if ! is_in_list "$pkg" "$PERM_RESTRICTED"; then
            echo "$pkg" >> "$RESTRICTED_LIST"
        fi

        case "$fg_info" in
            *"$pkg/"*) ;;
            *) am force-stop "$pkg" >/dev/null 2>&1 || true ;;
        esac
    done

    echo "1" > "$STATE_FILE" 2>/dev/null || true
}

exit_super_power() {
    log_msg "EXITING Super Power Saver (cap=$1%, status=$2)"
    cmd power set-mode 0 >/dev/null 2>&1 || settings put global low_power 0 2>/dev/null || true
    cmd content set-master-sync-automatically true >/dev/null 2>&1 || true

    echo "interactive" > /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null || true
    echo "interactive" > /sys/devices/system/cpu/cpu4/cpufreq/scaling_governor 2>/dev/null || true

    settings put system screen_off_timeout 60000 2>/dev/null || true
    settings put global window_animation_scale 1 2>/dev/null || true
    settings put global transition_animation_scale 1 2>/dev/null || true
    settings put global animator_duration_scale 1 2>/dev/null || true

    if [ -f "$RESTRICTED_LIST" ]; then
        while IFS= read -r pkg; do
            [ -z "$pkg" ] && continue
            cmd appops set "$pkg" RUN_ANY_IN_BACKGROUND allow >/dev/null 2>&1 || true
        done < "$RESTRICTED_LIST"
        rm -f "$RESTRICTED_LIST" 2>/dev/null || true
    fi

    echo "0" > "$STATE_FILE" 2>/dev/null || true
}

{
    while [ "$(getprop sys.boot_completed 2>/dev/null)" != "1" ]; do
        sleep 5
    done
    sleep 25

    [ -f "$KILL_SWITCH" ] && exit 0
    if [ -f "$RESTRICTED_LIST" ]; then
        echo "1" > "$STATE_FILE" 2>/dev/null || true
        log_msg "Daemon started after boot with pending restricted list; preserving state=1."
    else
        echo "0" > "$STATE_FILE" 2>/dev/null || true
        log_msg "Daemon started cleanly after boot."
    fi

    while true; do
        [ -f "$KILL_SWITCH" ] && {
            [ "$(cat "$STATE_FILE" 2>/dev/null)" = "1" ] && exit_super_power "killswitch" "manual"
            exit 0
        }

        cap=$(cat /sys/class/power_supply/battery/capacity 2>/dev/null)
        stat=$(cat /sys/class/power_supply/battery/status 2>/dev/null)
        cur=$(cat "$STATE_FILE" 2>/dev/null)

        if [ -n "$cap" ] && [ "$cap" -le "$LOW_THRESH" ] 2>/dev/null; then
            if [ "$stat" != "Charging" ] && [ "$stat" != "Full" ]; then
                [ "$cur" != "1" ] && enter_super_power "$cap"
            else
                [ "$cur" = "1" ] && exit_super_power "$cap" "$stat"
            fi
        elif [ -n "$cap" ] && [ "$cap" -ge "$HIGH_THRESH" ] 2>/dev/null; then
            [ "$cur" = "1" ] && exit_super_power "$cap" "$stat"
        elif [ "$stat" = "Charging" ] || [ "$stat" = "Full" ]; then
            [ "$cur" = "1" ] && exit_super_power "$cap" "$stat"
        fi

        sleep 60
    done
} &
