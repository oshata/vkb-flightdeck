#!/usr/bin/env bash
set -euo pipefail

RULE_FILE="/etc/udev/rules.d/70-vkb-flightdeck.rules"
LEGACY_RULE_FILE="/etc/udev/rules.d/99-vkb-flightdeck.rules"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RULES_CONTENT="$(PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}" python3 -c 'from port.zconfig import udev_rules_text; print(udev_rules_text(), end="")')"

echo "Installing VKB hidraw udev rules to $RULE_FILE (requires sudo)..."
if [[ -e "$LEGACY_RULE_FILE" ]]; then
    sudo rm -f "$LEGACY_RULE_FILE"
fi
printf '%s\n' "$RULES_CONTENT" | sudo tee "$RULE_FILE" >/dev/null
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=hidraw --action=change || true
echo "Installed $RULE_FILE. Replug your VKB stick/throttle if it was already connected."
