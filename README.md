<div align="center">
  <img src="assets/vkb-flightdeck.png" width="72" height="72" alt="VKB FlightDeck icon" />
  <h1>VKB FlightDeck</h1>
  <p><strong>Unified Linux/Proton VKB-Sim HOTAS &amp; HOSAS bridge, visual configurator, STECS detents &amp; mode dial switcher, and reverse-engineered NJoy32 USB HID bench.</strong></p>
  <p>
    <a href="https://github.com/oshata/vkb-flightdeck/releases/latest"><img src="https://img.shields.io/github/v/release/oshata/vkb-flightdeck?style=flat-square&color=4d9de0" alt="Latest Release" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3fb97a?style=flat-square" alt="MIT License" /></a>
    <img src="https://img.shields.io/badge/platform-Linux%20%7C%20Bazzite%20%7C%20SteamOS-232833?style=flat-square" alt="Linux / Bazzite / SteamOS" />
    <img src="https://img.shields.io/badge/tests-132%20passing-3fb97a?style=flat-square" alt="132 offline tests passing" />
  </p>
</div>

![VKB FlightDeck Side-by-Side HOTAS Configurator](docs/screenshots/side-by-side.png)

## Screenshots

| Flight Tuning & Custom Response Curves | Software Throttle Detents (Live Gauge) |
| :---: | :---: |
| ![Flight Tuning Panel](docs/screenshots/tuning-panel.png) | ![Throttle Detents Dialog](docs/screenshots/throttle-detents.png) |
| **STECS 5-Position Mode Dial Switcher** | **STECS Thumb Roller & Encoders** |
| ![STECS Mode Dial Switcher](docs/screenshots/mode-dial.png) | ![STECS Roller and Encoders](docs/screenshots/roller-encoders.png) |

<p align="center">
  <img src="docs/screenshots/hardware-bench.png" width="90%" alt="Hardware Bench [Experimental]" /><br />
  <sub><em>Hardware Bench <code>[Experimental]</code> — Safe read-only USB checks, live NJoy32 profile read, and offline MockLink backup/diff tools.</em></sub>
</p>

## Highlights & Features

### 1. Visual HOTAS / HOSAS Configurator & Bridge (`vkb-ac8-configurator.py` + `vkb-ac8-hotas.py`)
- **Confirmed on Physical Hardware:** Interactive dark-mode diagrams (with print-friendly light print sheet) for **Gladiator EVO (SCG Right)** and **STECS Mini / Mini Plus**, **Side-by-Side** view with **Throttle Left / Stick Right** swap, live button/hat/axis highlighting, and click-to-arm `B#` re-linking.
- **Unconfirmed Hardware Catalog `[Unconfirmed]`:** Diagrams and starter templates for `Gladiator EVO SCG Left / Omni Throttle / F-14 / WWII KG12`, `Gunfighter Mk.III/IV MCG Pro/Ultimate / F-14 / WWII KG12`, `STECS Standard / Max & Space Throttle Grip (STG Left) (+ STEM & ATEM)`, `GNX THQ / THQ WWII / SEM / FSM-GA`, and **VKB T-Rudder Pedals Mk.IV/V** (clearly marked `[Unconfirmed]` until verified on real units).
- **Output Modes & 12 Game Presets:** Outputs **Xbox 360 + Virtual Keyboard + Virtual Mouse Wheel** (`uinput`) or **Thrustmaster T.Flight Hotas 4** (`/dev/uhid`) plus 6DoF Strafe axes (`STRAFE_X/Y/Z`). Presets for *Ace Combat 7/8*, *Ace Combat Zero (Steam)*, *Project Wingman*, *Star Wars: Squadrons*, *DCS World*, *Elite Dangerous* (HOTAS & 6DoF HOSAS), *Star Citizen (6DoF HOSAS)*, *MSFS 2024*, *War Thunder*, *IL-2 Great Battles*, and *Generic Flight Sim*.

### 2. STECS Mini Power Features
- **Software Throttle Detents** (**Detents** button / **Tools ▾ → Throttle Detents…**): Zero-flash software detents with a live needle gauge, **Cap** physical position capture, flat lip/snap shaping, built-in & custom presets (*Idle Cutoff + Afterburner*, *Afterburner Only*, *Center Reverse / Space*, *Ace Combat Idle + Cruise + AB*), and **Hold / Pulse Enter / Pulse Exit** actions (buttons, `LT`/`RT`/`HIGH_G`, keys, or macros) in both Xbox and Thrustmaster modes.
- **5-Position Mode Dial Switcher** (**Mode Dial** button / **Tools ▾ → STECS Mode Dial (5-Pos)…**): Maps STECS base switches `B3`–`B7` (`Pos 1`–`Pos 5`) to switch between **Saved Profiles** or **Throttle Detent Presets** on the fly, preserves dial mappings across profile switches, and consumes latched switch states cleanly.
- **Thumb Roller & Encoders** (**Tools ▾ → STECS Roller & Encoders…** or **Tuning → Roller & Encoders…**): Quantizes the STECS Thumb Roller (`ABS_Z`) into discrete ticks (`STEP_WHEEL` via a dedicated virtual mouse wheel, `STEP_ZOOM` Numpad `+/-`, `STEP_RADAR` `[`/`]`, `STEP_TRIM` `PgUp`/`PgDn`, or `STEP_CUSTOM`), with 1-click **Fighter Sim**, **Space Sim**, and **Arcade Combat** presets covering `ABS_Z`, Side Encoder (`B15`/`B14`), and Ring Finger Encoder (`B12`/`B13`).

### 3. Flight Tuning, Automation & Desktop QoL
- **Shift Layer, Tempo & Macros:** Second binding layer, software short/long press **Tempo** triggers, sequential **Multi-Key Macros**, global & **per-axis Deadzone / Expo / Saturation**, and an interactive **Multi-Point Custom Curve Editor** (`Custom Points…`).
- **Calibration & Profiles:** Interactive per-axis min/center/max **Calibration Wizard**, live **Binding Conflict / Overlap Detector**, **Per-Game Auto-Profile Switchers** (**Game Watchers…**), **Bundle Pack Export/Import**, printable/downloadable **Kneeboard Cheat Sheet**, **Grab Raw VKB** mode, and in-game pause/resume (`SYS + START` / `B1 + B2` held 1s).
- **Desktop Integration:** Custom app icon, single-instance launcher (`127.0.0.1:47892`) with automatic stale-server replacement on upgrade, KDE Plasma / AppIndicator tray (`vkb-tray.py` / `--tray`), and Steam launch wrapper (`--steam-launch`).

### 4. Hardware Bench `[Experimental]` & NJoy32 Protocol Port (`port/`)
- **Verified Read-Only on Real VKB Hardware:**
  - Auto-detects Linux `hidraw` Feature report geometry (`RID=0x59 / 129 B`).
  - `NJoy32 Type=6` read-only commands: `0x02` (**Read Profile 3072 B**, `CRC-16/MODBUS ok=True`) and `0x0B` (**Read CPUID 120 B**).
  - Automatic **`SYS_Encode` RC4 decryption** and firmware version decoding verified on **STECS Mini (`v2.19.9`)** and **Gladiator EVO R (`v2.20.C`)**.
  - Linux `udev` rule generator (`70-vkb-flightdeck.rules`, ordered before systemd `73-seat-late.rules` so `uaccess` applies cleanly to both stick and throttle).
- **`[Experimental]` Flashing Safety:** All mutating operations (`write`, `restore`, `partial`, `short`, and Hardware `hidapi` mode writes) are explicitly marked **`[Experimental]`** and gated behind `--yes` (CLI) or an explicit confirmation `<dialog>` (HTTP `409` in the UI).

## Quick Start

### Option A: AppImage (Recommended — Bazzite / KDE / SteamOS)
1. Download the latest `VKB-FlightDeck-x86_64.AppImage` from [**GitHub Releases**](https://github.com/oshata/vkb-flightdeck/releases/latest) *(or build locally with `bash scripts/build-appimage.sh`)*.
2. Make it executable and double-click (or integrate via **Gear Lever** / `bash scripts/install-desktop.sh --tray-autostart`).
3. Optional — grant user-space `hidraw` access for read-only Hardware Bench checks:
   ```bash
   sudo bash scripts/install-udev-rules.sh
   ```
4. Steam Launch Options (**Tools ▾ → Copy Steam Launch Option**):
   ```bash
   "/path/to/VKB-FlightDeck-x86_64.AppImage" --steam-launch %command%
   ```

*(Requires `python3-evdev` on the host — pre-installed on Bazzite.)*

### Option B: Run From Source
```bash
# Unified configurator + Hardware Bench tab
python3 vkb-ac8-configurator.py

# Standalone protocol bench / CLI offline with MockLink
python3 -m port --mock ui
python3 -m port --help
```

## Offline Tests & Project Layout

```bash
python3 -m unittest discover -s tests -q   # 132 tests passing
```

| Path | Description |
| --- | --- |
| `vkb-ac8-configurator.py` | Unified web UI (HOTAS/HOSAS visual configurator, Detents, Mode Dial, Roller & Encoders, mounted Hardware Bench) |
| `vkb-ac8-hotas.py` | `evdev` → `uinput` (Xbox + Keyboard + Virtual Wheel) / `uhid` (T.Flight Hotas 4) daemon |
| `vkb-tray.py` | KDE Plasma / AppIndicator3 system tray launcher & quick-control menu |
| `port/` | Stdlib-only VKBDevCfg HID protocol port (`hid_link`, `block_io`, `short_cmd`, `capture`, `replay`, `mock`, `cli`, `web`, `zconfig`, `nvram`) |
| `docs/` | `protocol_spec.md`, `profile_layout.md`, `capture_checklist.md`, `index.html`, and `screenshots/` |
| `scripts/` | `build-appimage.sh`, `install-desktop.sh`, `install-udev-rules.sh`, `vkb-capture-helper.sh` |
| `tests/` | 132 offline unit & integration tests (protocol, CLI, capture, web UI, NVRAM, detents, mode dial, roller/wheel, bundles) |

Proprietary Windows binaries (`VKBDevCfg-C.exe`) and large disassembly dumps (`disasm/text.asm`) are excluded via `.gitignore`.
