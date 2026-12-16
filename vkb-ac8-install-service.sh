#!/usr/bin/env bash
# Optional: install & enable a systemd --user service for the VKB AC8 HOTAS bridge.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
mkdir -p "$UNIT_DIR"

cat > "$UNIT_DIR/vkb-ac8-hotas.service" << EOF
[Unit]
Description=VKB HOTAS Bridge for Ace Combat 8
After=graphical-session.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 "$SCRIPT_DIR/vkb-ac8-hotas.py"
Restart=on-failure
RestartSec=2

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now vkb-ac8-hotas.service
echo "vkb-ac8-hotas.service installed and started."
