#!/usr/bin/env bash
# Steam launch wrapper for Ace Combat 8 (or any flight game) with VKB HOTAS bridge.
# Examples:
#   "/home/lrose/Dev/VKB FlightDeck/vkb-ac8-launch.sh" %command%
#   "/home/lrose/Dev/VKB FlightDeck/vkb-ac8-launch.sh" --profile ac8 %command%

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BRIDGE="$SCRIPT_DIR/vkb-ac8-hotas.py"
CFG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/vkb-ac8-hotas"
BRIDGE_PID=""

if [[ "$1" == "--profile" && -n "$2" ]]; then
    PROFILE_FILE="$CFG_DIR/profiles/$2.json"
    if [[ -f "$PROFILE_FILE" ]]; then
        mkdir -p "$CFG_DIR"
        cp "$PROFILE_FILE" "$CFG_DIR/bindings.json"
    fi
    shift 2
fi

cleanup() {
    if [[ -n "$BRIDGE_PID" ]] && kill -0 "$BRIDGE_PID" 2>/dev/null; then
        kill "$BRIDGE_PID" 2>/dev/null
        wait "$BRIDGE_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT INT TERM

if ! pgrep -f "vkb-ac8-hotas.py" >/dev/null 2>&1; then
    python3 "$BRIDGE" >/tmp/vkb-ac8-hotas.log 2>&1 &
    BRIDGE_PID=$!
    sleep 0.5
fi

"$@"
