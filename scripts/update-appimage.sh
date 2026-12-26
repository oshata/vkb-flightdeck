#!/usr/bin/env bash
# Download, SHA-256 verify, and atomically update VKB-FlightDeck-x86_64.AppImage
set -euo pipefail

REPO="oshata/vkb-flightdeck"
ASSET="VKB-FlightDeck-x86_64.AppImage"
SHA_ASSET="${ASSET}.sha256"
DEST="${HOME}/.local/bin/${ASSET}"
TAG="latest"
DRY_RUN=0

usage() {
    cat <<EOF
Usage: $(basename "$0") [--dest PATH] [--tag TAG|latest] [--dry-run]

Downloads and verifies ${ASSET} from GitHub Releases (${REPO})
and atomically replaces the target file after checking its SHA-256 digest.
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dest)
            DEST="${2:-}"
            shift 2
            ;;
        --tag)
            TAG="${2:-}"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            usage >&2
            exit 1
            ;;
    esac
done

if [[ "$TAG" == "latest" ]]; then
    BASE_URL="https://github.com/${REPO}/releases/latest/download"
else
    BASE_URL="https://github.com/${REPO}/releases/download/${TAG}"
fi

APP_URL="${BASE_URL}/${ASSET}"
SHA_URL="${BASE_URL}/${SHA_ASSET}"

if [[ $DRY_RUN -eq 1 ]]; then
    echo "[dry-run] Would download: ${APP_URL}"
    echo "[dry-run] Would verify  : ${SHA_URL}"
    echo "[dry-run] Destination   : ${DEST}"
    exit 0
fi

TMP_DIR="$(mktemp -d /tmp/vkb-flightdeck-upd.XXXXXX)"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

echo "Downloading ${APP_URL} ..."
curl -fsSL "$APP_URL" -o "${TMP_DIR}/${ASSET}"
echo "Downloading ${SHA_URL} ..."
curl -fsSL "$SHA_URL" -o "${TMP_DIR}/${SHA_ASSET}"

echo "Verifying SHA-256 checksum ..."
(cd "$TMP_DIR" && sha256sum -c "${SHA_ASSET}")

chmod +x "${TMP_DIR}/${ASSET}"
mkdir -p "$(dirname "$DEST")"
mv -f "${TMP_DIR}/${ASSET}" "${DEST}"
echo "Updated ${DEST} successfully."
