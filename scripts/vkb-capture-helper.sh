#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

OUT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/vkb-flightdeck/captures"
mkdir -p "$OUT_DIR"
TS="$(date +%Y%m%d_%H%M%S)"
TAP_FILE="$OUT_DIR/vkb_idle_${TS}.jsonl"

echo "1) Scanning USB HID devices for VKB-Sim hardware (VID 0x231d / 0x007e)..."
SCAN_OUT="$(python3 -m port scan || true)"
printf '%s\n' "$SCAN_OUT"

VKB_LINE="$(printf '%s\n' "$SCAN_OUT" | grep -iE '^(00231d|231d|00007e|007e)\b' | head -n 1 || true)"
if [[ -z "$VKB_LINE" ]]; then
    echo
    echo "No VKB-Sim HID device detected right now."
    echo "Plug in your Gladiator EVO or STECS Mini (and run scripts/install-udev-rules.sh if needed), then re-run this script."
    exit 0
fi

VID="0x$(printf '%s\n' "$VKB_LINE" | awk '{print $1}' | sed 's/^00//')"
PID="0x$(printf '%s\n' "$VKB_LINE" | awk '{print $2}' | sed 's/^00//')"
echo
echo "2) Recording read-only idle monitor session ($VID:$PID) -> $TAP_FILE"
python3 -m port --vid "$VID" --pid "$PID" --tap "$TAP_FILE" monitor --polls 20

echo
echo "3) Running spec §6 capture analysis..."
python3 -m port analyse "$TAP_FILE"
echo
echo "Done! Saved capture: $TAP_FILE"
