#!/usr/bin/env bash
# Install (or remove) KDE Plasma / XDG desktop launcher, icon, and optional tray autostart
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APPIMAGE=""
TRAY_AUTOSTART=0
UNINSTALL=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --appimage)
            APPIMAGE="${2:-}"
            shift 2
            ;;
        --tray-autostart)
            TRAY_AUTOSTART=1
            shift
            ;;
        --uninstall)
            UNINSTALL=1
            shift
            ;;
        --dry-run)
            DRY_RUN=1
            shift
            ;;
        -h|--help)
            echo "Usage: $(basename "$0") [--appimage PATH] [--tray-autostart] [--uninstall] [--dry-run]"
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"
SVG_ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
AUTO_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"

DESKTOP_FILE="$APP_DIR/vkb-flightdeck.desktop"
LEGACY_DESKTOP_FILE="$APP_DIR/vkb-ac8-configurator.desktop"
AUTOSTART_FILE="$AUTO_DIR/vkb-flightdeck-tray.desktop"
ICON_DST="$ICON_DIR/vkb-flightdeck.png"
ICON_SRC="$ROOT/assets/vkb-flightdeck.png"
SVG_ICON_DST="$SVG_ICON_DIR/vkb-flightdeck.svg"
SVG_ICON_SRC="$ROOT/assets/vkb-flightdeck.svg"

if [[ $UNINSTALL -eq 1 ]]; then
    if [[ $DRY_RUN -eq 1 ]]; then
        echo "[dry-run] Would remove: $DESKTOP_FILE $AUTOSTART_FILE $ICON_DST $SVG_ICON_DST"
    else
        rm -f "$DESKTOP_FILE" "$AUTOSTART_FILE" "$ICON_DST" "$SVG_ICON_DST"
        echo "Removed VKB FlightDeck desktop entries and icon."
    fi
    exit 0
fi

if [[ -z "$APPIMAGE" && -x "$ROOT/dist/VKB-FlightDeck-x86_64.AppImage" ]]; then
    APPIMAGE="$ROOT/dist/VKB-FlightDeck-x86_64.AppImage"
fi

if [[ -n "$APPIMAGE" ]]; then
    EXEC_UI="\"$APPIMAGE\""
    EXEC_TRAY="\"$APPIMAGE\" --tray"
else
    EXEC_UI="python3 \"$ROOT/vkb-ac8-configurator.py\""
    EXEC_TRAY="python3 \"$ROOT/vkb-tray.py\""
fi

DESKTOP_CONTENT="[Desktop Entry]
Type=Application
Name=VKB FlightDeck
Comment=VKB-Sim HOTAS Bridge, Configurator & Hardware Bench
Exec=$EXEC_UI
Icon=vkb-flightdeck
StartupWMClass=vkb-flightdeck
Terminal=false
Categories=Game;Utility;
Keywords=VKB;HOTAS;Joystick;Throttle;Flight;
"

AUTOSTART_CONTENT="[Desktop Entry]
Type=Application
Name=VKB FlightDeck Tray
Comment=KDE Plasma / AppIndicator Tray for VKB FlightDeck
Exec=$EXEC_TRAY
Icon=vkb-flightdeck
Terminal=false
X-GNOME-Autostart-enabled=true
"

if [[ $DRY_RUN -eq 1 ]]; then
    echo "=== $DESKTOP_FILE ==="
    printf "%s" "$DESKTOP_CONTENT"
    echo "=== Icon ==="
    echo "$ICON_SRC -> $ICON_DST"
    if [[ $TRAY_AUTOSTART -eq 1 ]]; then
        echo "=== $AUTOSTART_FILE ==="
        printf "%s" "$AUTOSTART_CONTENT"
    fi
    exit 0
fi

mkdir -p "$APP_DIR" "$ICON_DIR" "$SVG_ICON_DIR"
if [[ -f "$ICON_SRC" ]]; then
    cp "$ICON_SRC" "$ICON_DST"
fi
if [[ -f "$SVG_ICON_SRC" ]]; then
    cp "$SVG_ICON_SRC" "$SVG_ICON_DST"
fi
if [[ -f "$LEGACY_DESKTOP_FILE" ]]; then
    rm -f "$LEGACY_DESKTOP_FILE"
    echo "Removed stale legacy launcher: $LEGACY_DESKTOP_FILE"
fi
printf "%s" "$DESKTOP_CONTENT" > "$DESKTOP_FILE"
chmod +x "$DESKTOP_FILE"
echo "Installed launcher: $DESKTOP_FILE"

if [[ $TRAY_AUTOSTART -eq 1 ]]; then
    mkdir -p "$AUTO_DIR"
    printf "%s" "$AUTOSTART_CONTENT" > "$AUTOSTART_FILE"
    chmod +x "$AUTOSTART_FILE"
    echo "Installed tray autostart: $AUTOSTART_FILE"
fi

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor" >/dev/null 2>&1 || true
fi
if command -v kbuildsycoca6 >/dev/null 2>&1; then
    kbuildsycoca6 >/dev/null 2>&1 || true
fi
