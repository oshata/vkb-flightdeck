#!/usr/bin/env bash
# Universal Linux installer for VKB FlightDeck (AppImage + XDG desktop launcher + optional tray autostart)
# Zero sudo required; works across Fedora, Ubuntu/Debian, Arch, openSUSE, SteamOS, and immutable distros.
set -euo pipefail

REPO="oshata/vkb-flightdeck"
ASSET="VKB-FlightDeck-x86_64.AppImage"
SHA_ASSET="${ASSET}.sha256"
DEST="${HOME}/.local/bin/${ASSET}"
TAG="latest"
DRY_RUN=0
WITH_TRAY=1

usage() {
    cat <<EOF
Usage: $(basename "$0") [--dest PATH] [--tag TAG|latest] [--no-tray] [--dry-run]

Installs VKB FlightDeck on any x86_64 Linux desktop without sudo:
  1. Downloads ${ASSET} + ${SHA_ASSET} from GitHub Releases (${REPO})
  2. Verifies SHA-256 integrity
  3. Installs an XDG desktop entry (~/.local/share/applications/vkb-flightdeck.desktop)
  4. Optionally installs XDG system tray autostart (~/.config/autostart/vkb-flightdeck-tray.desktop)
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dest) DEST="${2:-}"; shift 2 ;;
        --tag) TAG="${2:-}"; shift 2 ;;
        --no-tray) WITH_TRAY=0; shift ;;
        --dry-run) DRY_RUN=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
    esac
done

if [[ "$TAG" == "latest" ]]; then
    BASE_URL="https://github.com/${REPO}/releases/latest/download"
else
    BASE_URL="https://github.com/${REPO}/releases/download/${TAG}"
fi
APP_URL="${BASE_URL}/${ASSET}"
SHA_URL="${BASE_URL}/${SHA_ASSET}"

XDG_DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DESKTOP_FILE="${XDG_DATA_HOME}/applications/vkb-flightdeck.desktop"
AUTOSTART_FILE="${XDG_CONFIG_HOME}/autostart/vkb-flightdeck-tray.desktop"

if ! python3 -c "import evdev" >/dev/null 2>&1; then
    echo "Warning: python3-evdev was not detected in system python3." >&2
    echo "  Fedora/RHEL:   sudo dnf install python3-evdev" >&2
    echo "  Ubuntu/Debian: sudo apt install python3-evdev" >&2
    echo "  Arch Linux:    sudo pacman -S python-evdev" >&2
    echo "  Pip fallback:  python3 -m pip install --user evdev" >&2
fi

if [[ $DRY_RUN -eq 1 ]]; then
    echo "[dry-run] Download AppImage : ${APP_URL}"
    echo "[dry-run] Verify SHA-256    : ${SHA_URL}"
    echo "[dry-run] Install binary    : ${DEST}"
    echo "[dry-run] Desktop launcher  : ${DESKTOP_FILE}"
    if [[ $WITH_TRAY -eq 1 ]]; then
        echo "[dry-run] Tray autostart    : ${AUTOSTART_FILE}"
    fi
    exit 0
fi

TMP_DIR="$(mktemp -d /tmp/vkb-flightdeck-install.XXXXXX)"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

echo "Downloading ${APP_URL} ..."
curl -fsSL "$APP_URL" -o "${TMP_DIR}/${ASSET}"
echo "Downloading ${SHA_URL} ..."
curl -fsSL "$SHA_URL" -o "${TMP_DIR}/${SHA_ASSET}"

echo "Verifying SHA-256 checksum ..."
(cd "$TMP_DIR" && sha256sum -c "${SHA_ASSET}")

chmod +x "${TMP_DIR}/${ASSET}"
mkdir -p "$(dirname "$DEST")" "${XDG_DATA_HOME}/applications"
mv -f "${TMP_DIR}/${ASSET}" "${DEST}"

cat > "${DESKTOP_FILE}" <<EOF
[Desktop Entry]
Type=Application
Name=VKB FlightDeck
Comment=VKB-Sim HOTAS Bridge, Visual Configurator & Hardware Bench
Exec="${DEST}"
Icon=vkb-flightdeck
StartupWMClass=vkb-flightdeck
Terminal=false
Categories=Game;Utility;
Keywords=VKB;HOTAS;Joystick;Throttle;Flight;
EOF

if [[ $WITH_TRAY -eq 1 ]]; then
    mkdir -p "${XDG_CONFIG_HOME}/autostart"
    cat > "${AUTOSTART_FILE}" <<EOF
[Desktop Entry]
Type=Application
Name=VKB FlightDeck Tray
Comment=Cross-Desktop Linux System Tray for VKB FlightDeck
Exec="${DEST}" --tray
Icon=vkb-flightdeck
Terminal=false
EOF
fi

echo "Installed VKB FlightDeck to ${DEST}"
echo "Launcher: ${DESKTOP_FILE}"
if [[ $WITH_TRAY -eq 1 ]]; then
    echo "Tray autostart: ${AUTOSTART_FILE}"
fi
echo "Tip: Run '${DEST} --status' to verify installation."
