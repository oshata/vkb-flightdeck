# Linux Packaging & Distro Recipes

VKB FlightDeck ships a portable x86_64 **AppImage** on [GitHub Releases](https://github.com/oshata/vkb-flightdeck/releases/latest) that works across Linux distributions without `sudo`. This directory also provides reference recipes for native distro packaging and desktop integration.

## Universal One-Step Linux AppImage Installer (Zero `sudo`)

```bash
# Preview what will be downloaded & installed
bash scripts/install-linux.sh --dry-run

# Download, SHA-256 verify, and install AppImage + desktop launcher + XDG tray autostart
bash scripts/install-linux.sh
```

## Distro Dependencies (`python3-evdev` + optional tray/OSD)

| Distro | Required (`evdev`) | Optional Tray & OSD (`vkb-tray.py` / `notify-send`) |
| --- | --- | --- |
| **Fedora / Silverblue / Bazzite** | `sudo dnf install python3-evdev` | `sudo dnf install python3-gobject libayatana-appindicator-gtk3 libnotify` |
| **Ubuntu / Debian / Pop!_OS / Mint** | `sudo apt install python3-evdev` | `sudo apt install python3-gi gir1.2-ayatanaappindicator3-0.1 libnotify-bin` |
| **Arch / EndeavourOS / CachyOS / SteamOS** | `sudo pacman -S python-evdev` | `sudo pacman -S python-gobject libayatana-appindicator libnotify` |
| **openSUSE Tumbleweed** | `sudo zypper install python3-evdev` | `sudo zypper install python3-gobject typelib-1_0-AyatanaAppIndicator3-0_1 libnotify-tools` |

Check your active desktop session, tray backend (`AyatanaAppIndicator3`, `AppIndicator3`, or `GtkStatusIcon`), and notification backend at any time:

```bash
python3 vkb-tray.py --check-env
```

## Included Reference Recipes

- **Arch Linux / AUR:** [`arch/PKGBUILD`](arch/PKGBUILD) (`vkb-flightdeck-bin`)
- **Fedora / RPM:** [`fedora/vkb-flightdeck.spec`](fedora/vkb-flightdeck.spec)
- **Debian / Ubuntu:** [`debian/control`](debian/control)
- **Flatpak Manifest:** [`flatpak/io.github.oshata.VKBFlightDeck.yml`](flatpak/io.github.oshata.VKBFlightDeck.yml) (note: `/dev/uinput` and `/dev/uhid` still require host udev permissions)
