<div align="center">
  <img src="assets/vkb-flightdeck.png" width="72" height="72" alt="VKB FlightDeck icon" />
  <h1>VKB FlightDeck</h1>
  <p>A visual HOTAS configurator and Linux/Proton controller bridge for <strong>VKB-Sim</strong> sticks, throttles, and pedals.</p>
  <p>
    <a href="https://github.com/oshata/vkb-flightdeck/releases/latest"><img src="https://img.shields.io/github/v/release/oshata/vkb-flightdeck?style=flat-square&color=4d9de0" alt="Latest Release" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3fb97a?style=flat-square" alt="MIT License" /></a>
    <img src="https://img.shields.io/badge/platform-Linux%20%7C%20SteamOS%20%7C%20Proton-232833?style=flat-square" alt="Linux / SteamOS / Proton" />
    <img src="https://img.shields.io/badge/tests-181%20passing-3fb97a?style=flat-square" alt="181 offline tests passing" />
  </p>
  <p>
    <a href="#quick-start">Quick Start</a> &bull;
    <a href="#what-it-does">Features</a> &bull;
    <a href="#screenshots">Screenshots</a> &bull;
    <a href="#supported-hardware--games">Hardware</a> &bull;
    <a href="#hardware-bench-experimental">Hardware Bench</a>
  </p>
</div>

![VKB FlightDeck Side-by-Side HOTAS Configurator](docs/screenshots/side-by-side.png)

## Quick Start

1. **Download & run:** Grab `VKB-FlightDeck-x86_64.AppImage` from [**GitHub Releases**](https://github.com/oshata/vkb-flightdeck/releases/latest), make it executable, and double-click it.
2. **Map & play:** Pick a game preset, tweak your buttons visually, and click **Start Bridge** (then **Save & Apply**).
3. **Optional — Steam auto-launch:** Open **Help ▾ → Copy Steam Launch Option** and paste it into your game's Steam Launch Options:
   ```bash
   "/path/to/VKB-FlightDeck-x86_64.AppImage" --steam-launch %command%
   ```

> **Note:** Works across Linux distros (Fedora, Arch, Ubuntu/Debian, SteamOS, Bazzite, etc.). Requires `python3-evdev` (install via your distro package manager — e.g. `dnf`/`apt`/`pacman` — or `pip`).

<details>
<summary><strong>More setup options (run from source, build AppImage, tray icon, udev rules)</strong></summary>

```bash
# Universal zero-sudo Linux AppImage installer (downloads, verifies SHA-256, installs launcher + tray)
bash scripts/install-linux.sh --dry-run
bash scripts/install-linux.sh

# Check Linux desktop/Wayland tray & notification backends
python3 vkb-tray.py --check-env

# Distro packaging reference recipes (Arch PKGBUILD, Fedora .spec, Debian control, Flatpak YAML)
ls packaging/

# Run directly from source
python3 vkb-ac8-configurator.py

# Build the AppImage locally (outputs dist/VKB-FlightDeck-x86_64.AppImage)
bash scripts/build-appimage.sh

# Install desktop launcher + KDE Plasma / AppIndicator tray autostart
bash scripts/install-desktop.sh --tray-autostart

# Optional: download & SHA-256 verify the latest release AppImage
bash scripts/update-appimage.sh --dry-run

# Optional: grant non-root hidraw access for safe read-only Hardware Bench checks
sudo bash scripts/install-udev-rules.sh

# Standalone offline protocol bench / CLI
python3 -m port --mock ui

# Headless CLI status, profile switching, LEDs & read-only NVRAM backup (works via AppImage too)
python3 vkb-ac8-configurator.py --status --json
python3 vkb-ac8-configurator.py --list-profiles
python3 vkb-ac8-configurator.py --switch-profile my-dcs-profile
python3 vkb-ac8-configurator.py --backup-nvram-zip ~/vkb-nvram-backup.zip --json
```

</details>

## What It Does

### Visual Configurator & Bridge
- **Interactive VKB diagrams** with live button, hat, and axis highlights plus **Side-by-Side** Left/Right swap.
- **Three output modes:** Xbox 360 + Keyboard + Mouse Wheel (`uinput`), Thrustmaster T.Flight Hotas 4 (`/dev/uhid`), or **Combined Virtual HOTAS** (1 unified 32-button, 8-axis joystick).
- **12 built-in game presets** including Ace Combat, DCS, MSFS, Star Citizen, and Elite Dangerous (6DoF HOSAS).
- **Deep tuning:** Shift layer, short/long-press **Tempo**, multi-key macros, per-axis curves, custom curve editor, and **Gladiator EVO Base & A1 Ministick** 3-way toggle (Analog ↔ POV Hat ↔ Cockpit Mouse Cursor `REL_X`/`REL_Y` + clicks).
- **Offline Input Simulator & Live Virtual Tester:** Drag virtual Stick/Twist/Aux/Throttle sliders, click an 8-way POV pad, step button ramps (`+150ms`), toggle synthetic `/hud` cockpit annunciators (`GEAR`/`FLAPS`/`HPTS`/`FA-OFF`/`AB`/`BRK`/`WARN` + aircraft name), and load curated presets right inside **Tester** to live-drive curves, detents, bands, Shift, Reactive LEDs, and `/hud` while unplugged — plus a hands-free **Live Physical Controls Shakeout** checklist (`Stick X/Y`, `Throttle`, `Mode Dial`, `Detent`, `A1 Toggle`) with confirmation chimes & green completion flash, system/Steam Input diagnostics, and a 1-click redacted **Bug-Report ZIP** (`/api/diagnostics/bundle`, including read-only controller firmware & NVRAM health).
- **Binding Search & Complete Matrix (`Ctrl+K`) + `SHIFT_TOGGLE`:** Filter every binding across Stick, Throttle, Aux, Normal/Shift layers, Tempo, Detents, and Macros with **Game Labels / Raw Codes** toggle and click-to-jump diagram highlighting, plus sticky toggle Shift layer support.
- **Axis EMA Smoothing, Live Deadzone Overlays & 2-Second All-Axes Auto-Calibrator:** Optional low-pass smoothing slider (`0–85%`, global or per-axis) for noisy sensors, **Apply Suggested DZ**, live deadzone-band & calibrated-center overlays on every Axis Monitor bar, and a 1-click **Auto-Tune All Axes (2s)** hands-off rest-noise & center-drift calibrator.
- **Joystick Gremlin / Elite / DCS Profile Importer:** Migrate existing Windows `.xml`, `.binds`, or `.diff.lua` profiles directly into FlightDeck without overwriting your personal slot mappings or calibration.
- **Automatic Config Snapshot History ("Time Machine") & Diff Previews:** Auto-keeps up to 30 timestamped snapshots before every save, import, library load, or reset, with field-level diff previews before applying snapshots, library profiles, or external imports.
- **Interactive Kneeboard Diagram Overlay:** Toggle between table view and standalone base64-embedded VKB diagrams with **Dark (Screen) / Light (Print Ink-Saver)** theme, **Side-by-Side / Stick Only / Throttle Only**, **Normal / Shift / Both Layers**, **Game Labels / Raw Codes**, **Swap L/R**, and **+ Aux** panel switchers (SVG & 2× PNG export).
- **Custom Game Labels, Markdown/Reddit Export & `?` Cheatsheet:** Override action names for any custom sim (`Custom Labels…`), copy formatted Reddit/Discord Markdown tables alongside `VKB1:…` share codes, press `?` for a quick shortcuts reference, and watch a live input dot inside the Multi-Point Custom Curve Editor.
- **Cross-Desktop Linux Tray & Packaging Recipes:** `vkb-tray.py` auto-selects `AyatanaAppIndicator3`, `AppIndicator3`, or `Gtk.StatusIcon` (with `--check-env`), OSD notifications fall back to `gdbus` when `notify-send` is missing, plus `scripts/install-linux.sh` and reference recipes in [`packaging/`](packaging/README.md).
- **Clean `File ▾` / `Controls ▾` / `Help ▾` Menus & About Dialog:** Replaced the single long `Tools ▾` dropdown with three categorized menus, plus **Help ▾ → About VKB FlightDeck…** showing version, runtime, OS/Python info, license/links, live read-only connected VKB hardware & firmware, and 1-click **Copy System Info**.
- **Binding Coverage & Dead-Button Auditor:** Live toolbar health pill, Stick/Throttle button & axis coverage bars, missing essential sim actions with 1-click **Auto-Assign** onto free controls, clickable unbound physical control chips, and 1-click **Keep B# · Clear Dupes** overlap cleanup.
- **Headless CLI Status, Profile, LED & Read-Only NVRAM Backup Control:** Run `--status`, `--list-profiles`, `--switch-profile <name>`, `--leds off | factory | idle | "<ids>:<r>,<g>,<b>[:<mode>]"`, and `--backup-nvram-zip <out.zip>` (with optional `--dry-run` / `--json`) from the AppImage or source — with copy-ready Stream Deck / desktop hotkey snippets inside **Linux Desktop Setup & Updates**.
- **Software Trim, Live Curve Dot & OpenTrack UDP:** Bindable `TRIM_PITCH/ROLL/YAW/RESET` actions, a live moving dot on the Tuning curve graph, and an optional OpenTrack 6DoF UDP head-tracking bridge (`<6d`).
- **Reactive Cockpit LEDs, Visual Palette, Stealth Toggle & Factory Import:** Hardware-verified RAM-only LED driver (`0xA5 0x0A`, zero flash writes) with a redesigned **Reactive LED Palette & Stealth** editor (visual color pickers, 8 quick-color dots, friendly blink labels, grouped states, and collapsible Advanced LED IDs/Scanner drawer), 1-click toolbar **🌙 LEDs / Stealth** mute toggle, **Per-Device Stick vs. Throttle** targeting, **Independent STECS Mode Dial LED (`LED 2`) Sync**, **Two-Color Alternating (`1 ↔ 2` / `1 + 2`)** rules, live hardware **Test** previews, and 1-click read-only NVRAM (`+0x3B8`) **Import Factory Colors** & **Restore Factory**.
- **Second-Monitor / OBS Telemetry HUD (`/hud`) & URL Builder:** Standalone overlay (`?transparent=1`, `?compact=1`, `?hide_top=1`, `?hide_trim=1`, `?hide_ann=1`, `?scale=`) plus an interactive **OBS / HUD Overlay Builder** modal with live preview showing stick crosshair, throttle needle, detents, RGB-synced Mode Dial badge, Trim, active buttons, and **Cockpit Annunciators** (incl. `BRK` and aircraft name).
- **True Sim Telemetry Sync (Elite + Star Citizen + DCS + X-Plane + MSFS):** Reads Elite Dangerous `Status.json`, Star Citizen `Game.log`, X-Plane binary `DATA` UDP, DCS World `Export.lua` UDP, and an optional MSFS SimConnect UDP bridge script (`/api/sim-telemetry/msfs-bridge`) to drive `/hud` annunciators and sim-synced Reactive Cockpit LEDs.
- **Community Profile Library & In-App Browser:** Searchable browser with 8 curated starter profiles across Arcade, Combat Sim, Space Sim, and Civilian setups — preserves your personal `pdf_slots`, calibration, watchers, and Mode Dial mappings.
- **Axis Jitter & Polling-Rate (Hz) Profiler:** Real-time polling rate, peak jitter %, suggested deadzone, and live sparkline inside Axis Monitor & Tester.
- **First-Launch Quick Setup Wizard:** Guided 3-step onboarding (*Hardware → Game & Mode → Steam/Linux Readiness*).
- **Interactive Macro Editor & Live Recorder:** Step-by-step `tap` / `press` / `release` / `wait` sequence builder with **Record Live** input capture.
- **Steam / Proton Auto-Discovery & Direct Sim Export:** Scans Steam libraries (`libraryfolders.vdf` / `compatdata`) to suggest Game Watchers and save Elite/Star Citizen/DCS bindings directly with automatic `.bak` backups.
- **Undo/Redo, Profile Diff, Axis Bands & Button Ramps:** `Ctrl+Z` / `Ctrl+Y` history, side-by-side profile diff viewer, custom axis-to-button bands, smooth button-held virtual axis ramps, flight curve presets, and asymmetric pitch curves.
- **Cockpit Audio Themes & Upgraded System Tray:** Choose *Fighter Cockpit*, *Subtle Clicks*, or *Sci-Fi Bridge* (plus custom `.wav` callouts), and switch Output Mode, Grab, Reactive LEDs, Profiles, or open `/hud` directly from the KDE tray.
- **Sim Binding Exporters, Share Codes & Kneeboard Exports:** Starter exports for **Elite Dangerous** (`.binds`), **Star Citizen** (`.xml`), and **DCS World** (`.diff.lua`), compact `VKB1:…` share codes, and vector **SVG / 2× PNG** kneeboard downloads.
- **1-Click Linux Desktop Setup, Headless `systemd --user` Bridge Service, Full Machine Backup (`.zip`) & In-App Self-Updater:** In-app GitHub Release checker, dry-run preview & SHA-256 verified atomic AppImage self-updater, 1-click full-machine migration backup/restore (`.zip` containing active config, custom labels, profiles, and snapshots), zero-`sudo` `.desktop` launcher + XDG tray autostart + optional headless `vkb-flightdeck-bridge.service` (`systemd --user`), headless CLI shortcut generator, and copyable `udev` command.

### Built for STECS Mini
- **Software Throttle Detents & Live STECS Gauge:** Compact real-time throttle bar with detent tick markers right above the STECS diagram, plus capture of physical bumps with a live needle gauge, snap zones, and hold/pulse triggers — no flashing.
- **Split Dual-Throttle:** Coupled average, independent L/R axes, differential thrust yaw assist, or right lever as a secondary axis.
- **5-Position Mode Dial:** Turn `B3`–`B7` to switch **Saved Profiles** or **Detent Presets** on the fly.
- **Thumb Roller & Encoders:** Turn `ABS_Z` into mouse wheel, zoom, radar, or trim ticks, with 1-click sim presets.

### Quality of Life
- **In-game OSD alerts & optional audio cues:** Desktop notifications and subtle PipeWire chimes for Mode Dial, Detents, Shift, A1 Mode, and Pause.
- **Auto profile, detent & LED switching** when a configured game launches (Game Watchers support per-game Profile + STECS Detent Preset + Reactive/Stealth/Factory LED Mode), plus **Bundle Pack** export/import for sharing setups.
- **Live conflict detector**, per-axis **Calibration Wizard**, and 1-click **Print / Save PDF** single-page landscape **Kneeboard Cheat Sheet** (including Stick, Throttle, Mode Dial, Detents, and Macros).
- **Grab mode & pause combo:** Hide raw VKB devices from Proton, and hold `SYS + START` (`B1 + B2`) 1s in-game to pause.

## Screenshots

| Flight Tuning & Custom Curves | Software Throttle Detents |
| :---: | :---: |
| ![Flight Tuning Panel](docs/screenshots/tuning-panel.png) | ![Throttle Detents Dialog](docs/screenshots/throttle-detents.png) |
| **STECS 5-Position Mode Dial** | **STECS Thumb Roller & Encoders** |
| ![STECS Mode Dial Switcher](docs/screenshots/mode-dial.png) | ![STECS Roller and Encoders](docs/screenshots/roller-encoders.png) |
| **Virtual Tester & Diagnostics** | **Sim Binding File Exporter** |
| ![Live Virtual Controller Tester](docs/screenshots/virtual-tester.png) | ![Sim Binding Exporter](docs/screenshots/sim-export.png) |
| **Linux Desktop Setup & Updates** | **Community Profile Share Code** |
| ![Setup and Updates](docs/screenshots/setup-updates.png) | ![Profile Share Code](docs/screenshots/share-code.png) |
| **Telemetry HUD (`/hud`)** | **Reactive LED Palette `[Experimental]`** |
| ![OBS Telemetry HUD](docs/screenshots/telemetry-hud.png) | ![Reactive LED Palette Editor](docs/screenshots/led-palette.png) |
| **Profile Diff Viewer** | **Axis Bands & Button Ramps** |
| ![Compare and Diff Profiles](docs/screenshots/profile-diff.png) | ![Axis Bands and Button Ramps](docs/screenshots/axis-bands.png) |
| **Quick Setup Wizard** | **Community Profile Library** |
| ![First-Launch Setup Wizard](docs/screenshots/setup-wizard.png) | ![Community Profile Library Browser](docs/screenshots/profile-library.png) |
| **Binding Search & Matrix (`Ctrl+K`)** | **Config History (Time Machine)** |
| ![Global Binding Matrix](docs/screenshots/binding-matrix.png) | ![Automatic Config Snapshots](docs/screenshots/snapshots-history.png) |
| **Kneeboard Diagram Overlay** | **Binding Coverage Auditor** |
| ![Kneeboard Diagram Overlay](docs/screenshots/kneeboard-diagram.png) | ![Binding Coverage and Dead-Button Auditor](docs/screenshots/binding-auditor.png) |
| **Custom Game Action Labels** | **Keyboard Shortcuts Cheatsheet (`?`)** |
| ![Custom Game Action Labels](docs/screenshots/custom-labels.png) | ![Keyboard Shortcuts Cheatsheet](docs/screenshots/shortcuts-cheatsheet.png) |
| **OBS / Stream HUD Overlay Builder** | |
| ![OBS Telemetry HUD Builder](docs/screenshots/obs-hud-builder.png) | |

<p align="center">
  <img src="docs/screenshots/hardware-bench.png" width="90%" alt="Hardware Bench [Experimental]" /><br />
  <sub><em>Hardware Bench <code>[Experimental]</code> — Safe read-only USB checks, live profile reads, and offline mock tools.</em></sub>
</p>

## Supported Hardware & Games

| Status | Controllers |
| --- | --- |
| **Confirmed** *(tested on real hardware)* | Gladiator EVO (SCG Right), STECS Mini / Mini Plus |
| **`[Unconfirmed]`** *(templates ready, untested)* | Gladiator EVO SCG Left / Omni Throttle / F-14 / WWII KG12 · Gunfighter Mk.III/IV MCG / F-14 / KG12 · STECS Standard / Max / Space Throttle STG (+ STEM & ATEM) · GNX THQ / THQ WWII / SEM / FSM-GA · VKB T-Rudder Pedals Mk.IV/V |

**Built-in game presets:** Ace Combat 7 / 8 · Ace Combat Zero (Steam) · Project Wingman · Star Wars: Squadrons · DCS World · Elite Dangerous (HOTAS & 6DoF HOSAS) · Star Citizen (6DoF HOSAS) · MSFS 2024 · War Thunder · IL-2 Great Battles · Generic Flight Sim.

## Hardware Bench `[Experimental]`

Built into the **Hardware Bench `[Experimental]`** tab is an open-source, Linux-native port of VKBDevCfg's USB HID protocol.

- **Safe & verified read-only:** Scans connected VKB devices, checks HID access, reads live NJoy32 profiles and CPUIDs, and decrypts `SYS_Encode` profiles automatically.
- **Strictly guarded writes:** Every mutating or flashing action (`write`, `restore`, `partial`, `short`, Hardware mode writes, and the RAM-only **RGB LED Lab** `0xA5 0x0A`) is labeled **`[Experimental]`** and requires explicit confirmation (`--yes` on CLI or a warning dialog in the UI). Tab 4 also accepts direct **USBPcap / usbmon `.pcap` / `.pcapng`** imports to extract HID Feature frames and check Phase 2 write readiness.

<details>
<summary><strong>Technical details (NJoy32 protocol, tests &amp; project layout)</strong></summary>

#### Verified Read-Only Hardware Findings
- Linux `hidraw` Feature report geometry auto-detection (`RID=0x59 / 129 B`).
- `NJoy32 Type=6` commands verified read-only: `0x02` (Read Profile `3072 B`, `CRC-16/MODBUS ok=True`) and `0x0B` (Read CPUID `120 B`).
- Automatic `SYS_Encode` RC4 decryption, firmware version decoding, 1-click **Backup All Controllers (`.zip`, Safe)** (`4096 B` raw + decrypted), and read-only sub-table inspection (`+0x040/+0x080` HW Axes & Cal, `+0x0C0` Curves, `+0x140` HW Button Matrix, `+0x3B0/+0x3B8` LED Brightness & 32 × 6 B LED Event Table) verified on **STECS Mini (`v2.19.9`)** and **Gladiator EVO R (`v2.20.C`)**.
- udev rule `70-vkb-flightdeck.rules` ordered before systemd's `73-seat-late.rules` so `uaccess` applies cleanly to both stick and throttle.

#### Offline Tests

```bash
python3 -m unittest discover -s tests -q   # 177 tests passing
```

#### Project Layout

| Path | Purpose |
| --- | --- |
| `vkb-ac8-configurator.py` | Local web server & API backend (~1.6k lines, loads modular `ui/` assets) |
| `ui/` | Split frontend assets (`configurator.html`, `configurator.css`, `ui/js/01-*.js`..`06-*.js`) |
| `vkb-ac8-hotas.py` | `evdev` → `uinput` (Xbox + Keyboard + Mouse) / `uhid` (T.Flight Hotas 4) daemon |
| `vkb-tray.py` | KDE Plasma / AppIndicator3 system tray applet |
| `port/` | Stdlib-only protocol & sim helpers (`hid_link`, `block_io`, `short_cmd`, `capture`, `replay`, `mock`, `cli`, `web`, `zconfig`, `nvram`, `firmware_vkb`, `led`, `sim_export`, `sim_import`, `sim_telemetry`, `simulator`, `snapshots`, `diagnostics_bundle`, `profile_library`, `share`, `steam_discovery`, `hud.html`) |
| `docs/` | `protocol_spec.md`, `profile_layout.md`, `capture_checklist.md`, `hardware_shakeout.md`, `index.html`, `screenshots/` |
| `scripts/` | `build-appimage.sh`, `update-appimage.sh`, `install-linux.sh`, `install-desktop.sh`, `install-udev-rules.sh`, `led-watch-test.py`, `scan-windows-vkb.py`, `vkb-capture-helper.sh` |
| `tests/` | 177 offline unit & integration tests |

See [CHANGELOG.md](CHANGELOG.md) for release history and [CONTRIBUTING.md](CONTRIBUTING.md) for development & safety guidelines.

Proprietary Windows binaries (`VKBDevCfg-C.exe`) and large disassembly dumps (`disasm/text.asm`) are excluded via `.gitignore`.

</details>
