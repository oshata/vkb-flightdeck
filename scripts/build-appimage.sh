#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST_DIR="$ROOT/dist"
OUT_APPIMAGE="$DIST_DIR/VKB-FlightDeck-x86_64.AppImage"
TOOL="/tmp/appimagetool-x86_64.AppImage"
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
RUNTIME="/tmp/appimage-runtime-x86_64"
RUNTIME_URL="https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64"

if [[ ! -f "$ROOT/assets/vkb-flightdeck.png" ]]; then
    python3 "$ROOT/scripts/make_icon.py"
fi

STAGE="$(mktemp -d /tmp/vkb-flightdeck-appdir.XXXXXX)"
cleanup() { rm -rf "$STAGE"; }
trap cleanup EXIT

APPDIR="$STAGE/VKB-FlightDeck.AppDir"
SHARE="$APPDIR/usr/share/vkb-flightdeck"
ICON_DIR="$APPDIR/usr/share/icons/hicolor/256x256/apps"
mkdir -p "$SHARE" "$ICON_DIR"

cp "$ROOT/vkb-ac8-configurator.py" "$SHARE/"
cp "$ROOT/vkb-ac8-hotas.py" "$SHARE/"
cp "$ROOT/vkb-tray.py" "$SHARE/"
cp "$ROOT/vkb-ac8-launch.sh" "$SHARE/"
cp "$ROOT/vkb-diagram-boxes.json" "$SHARE/"
cp "$ROOT"/vkb-*.png "$SHARE/"
if [[ -f "$ROOT/assets/vkb-flightdeck.png" ]]; then
    cp "$ROOT/assets/vkb-flightdeck.png" "$SHARE/"
fi
if [[ -f "$ROOT/assets/vkb-flightdeck.svg" ]]; then
    cp "$ROOT/assets/vkb-flightdeck.svg" "$SHARE/"
fi
chmod +x "$SHARE/vkb-ac8-configurator.py" "$SHARE/vkb-ac8-hotas.py" "$SHARE/vkb-tray.py" "$SHARE/vkb-ac8-launch.sh"

mkdir -p "$SHARE/port" "$SHARE/tools" "$SHARE/ui/js"
cp "$ROOT/port/"*.py "$SHARE/port/"
cp "$ROOT/port/web_ui.html" "$SHARE/port/"
cp "$ROOT/port/hud.html" "$SHARE/port/"
cp "$ROOT/ui/"*.html "$ROOT/ui/"*.css "$SHARE/ui/"
cp "$ROOT/ui/js/"*.js "$SHARE/ui/js/"
cp "$ROOT/tools/crc16.py" "$SHARE/tools/"

cp "$ROOT/assets/vkb-flightdeck.png" "$APPDIR/vkb-flightdeck.png"
cp "$ROOT/assets/vkb-flightdeck.png" "$APPDIR/.DirIcon"
cp "$ROOT/assets/vkb-flightdeck.png" "$ICON_DIR/vkb-flightdeck.png"
if [[ -f "$ROOT/assets/vkb-flightdeck.svg" ]]; then
    mkdir -p "$APPDIR/usr/share/icons/hicolor/scalable/apps"
    cp "$ROOT/assets/vkb-flightdeck.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/vkb-flightdeck.svg"
fi

cat > "$APPDIR/vkb-flightdeck.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=VKB FlightDeck
Comment=VKB-Sim HOTAS configurator, virtual controller bridge, and USB HID hardware bench
Exec=AppRun
Icon=vkb-flightdeck
StartupWMClass=vkb-flightdeck
Terminal=false
Categories=Game;
StartupNotify=true
EOF

cat > "$APPDIR/AppRun" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

APPDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FD_HOME="$APPDIR/usr/share/vkb-flightdeck"

if [[ "${1:-}" == "--steam-launch" ]]; then
    shift
    exec bash "$FD_HOME/vkb-ac8-launch.sh" "$@"
elif [[ "${1:-}" == "--bridge" ]]; then
    shift
    exec python3 "$FD_HOME/vkb-ac8-hotas.py" "$@"
elif [[ "${1:-}" == "--tray" ]]; then
    shift
    exec python3 "$FD_HOME/vkb-tray.py" "$@"
elif [[ "${1:-}" == "--cli" ]]; then
    shift
    export PYTHONPATH="$FD_HOME${PYTHONPATH:+:$PYTHONPATH}"
    exec python3 -m port "$@"
fi

if ! python3 -c "import evdev" >/dev/null 2>&1; then
    MSG="VKB FlightDeck requires python3-evdev (install via your distro package manager — e.g. dnf/apt/pacman — or pip)."
    if command -v kdialog >/dev/null 2>&1; then
        kdialog --error "$MSG" --title "VKB FlightDeck"
    elif command -v zenity >/dev/null 2>&1; then
        zenity --error --text="$MSG" --title="VKB FlightDeck"
    else
        echo "ERROR: $MSG" >&2
    fi
    exit 1
fi

exec python3 "$FD_HOME/vkb-ac8-configurator.py" "$@"
EOF
chmod +x "$APPDIR/AppRun"

if [[ ! -x "$TOOL" ]]; then
    echo "Downloading appimagetool..."
    curl -sSL "$TOOL_URL" -o "$TOOL"
    chmod +x "$TOOL"
fi

if [[ ! -f "$RUNTIME" ]]; then
    echo "Downloading AppImage type2 runtime..."
    curl -sSL "$RUNTIME_URL" -o "$RUNTIME"
fi

mkdir -p "$DIST_DIR"
export ARCH=x86_64
if ! "$TOOL" --no-appstream --runtime-file "$RUNTIME" "$APPDIR" "$OUT_APPIMAGE" 2>/tmp/appimagetool.log; then
    "$TOOL" --appimage-extract-and-run --no-appstream --runtime-file "$RUNTIME" "$APPDIR" "$OUT_APPIMAGE"
fi
chmod +x "$OUT_APPIMAGE"
ls -lh "$OUT_APPIMAGE"
