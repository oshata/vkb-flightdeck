# VKB FlightDeck

Unified Linux/Proton **VKB-Sim** HOTAS bridge, visual configurator, and reverse-engineered **VKBDevCfg USB HID protocol port** (`Gladiator EVO SCG / F-14 / WWII KG12 & Omni Throttle`, `Gunfighter Mk.III/IV MCG / F-14 / KG12`, `STECS Mini / Standard / Max & Space Throttle STG (+ STEM & ATEM)`, `GNX THQ / THQ WWII / SEM / FSM-GA`, and `VKB T-Rudder Pedals Mk.IV/V`).

## Two Layers in One App

1. **HOTAS Bridge & Visual Configurator (`vkb-ac8-configurator.py` + `vkb-ac8-hotas.py`):**
   - **Confirmed on Physical Hardware:** `Gladiator EVO (SCG Right)` + `STECS Mini / Mini Plus` interactive dark diagrams (with print-friendly light mode), dynamic axis scaling, live button/hat/axis highlighting, and click-to-arm `B#` button re-linking.
   - **Unconfirmed / Best-Effort Hardware Support `[Unconfirmed]`:** Diagrams and starter button/axis templates for `Gladiator EVO SCG Left / Omni Throttle / F-14 / WWII KG12`, `Gunfighter Mk.III/IV MCG Pro/Ultimate / F-14 / WWII KG12`, `STECS Standard / Max & STECS Space Throttle Grip (STG Left) (+ STEM & ATEM)`, `GNX THQ / THQ WWII / SEM / FSM-GA`, and the **Pedals / Aux** Control Deck for `VKB T-Rudder Pedals Mk.IV/V`. Because these have not been tested against physical devices yet, they are marked **`[Unconfirmed]`** in the UI until verified.
   - **Game Profiles & Output Modes:** Built-in game presets & labels (`Ace Combat 7/8`, `Ace Combat Zero (Steam)`, `Project Wingman`, `Star Wars: Squadrons`, `DCS World`, `Elite Dangerous` + **6DoF HOSAS**, `Star Citizen (6DoF HOSAS)`, `Microsoft Flight Simulator 2024`, `War Thunder`, `IL-2 Sturmovik: Great Battles`, and `Generic Flight Sim`), outputting Xbox 360 + Keyboard (`uinput`) or Thrustmaster T.Flight Hotas 4 (`/dev/uhid`) plus 6DoF Strafe axes (`STRAFE_X`, `STRAFE_Y`, `STRAFE_Z`).
   - **Shift Layer, Tempo, Macros & Per-Axis Curves:** Shift modifier layer, **Software Tempo** (short tap vs. hold actions via **Tools → Tempo & Macros…**), sequential **Multi-Key Macros**, Global & **Per-Axis Deadzone / Expo / Saturation Curves** plus an interactive **Multi-Point Custom Curve Editor** (**Custom Points…** with draggable SVG nodes & presets), Twist Yaw threshold, Throttle Center % & Deadband, Menu-Safe 0% cutoff, Smart High-G Turn, axis inversions, and **interactive Axis Calibration Wizard** (per-axis min/center/max).
   - **QoL, Kneeboard, Bundles & Desktop Integration:** USB hardware auto-detection banner (one-click Stick/Throttle/Aux model selection), live **Binding Conflict / Overlap Detector**, **Per-Game Auto-Profile Switcher** (**Tools → Game Watchers…** + **Auto Profile Switch**), **Profile Bundle Pack Export/Import** (**Tools → Export/Import Bundle Pack…** for sharing configs + all saved profiles), printable/downloadable **Kneeboard Cheat Sheet** (**Tools → Kneeboard Cheat Sheet…**), **KDE Plasma / AppIndicator tray** (`vkb-tray.py` / `--tray`), and one-command XDG launcher/autostart installer (`scripts/install-desktop.sh`).
   - **Grab Mode, Pause Combo & Profiles:** Exclusively grab raw VKB devices from Steam/Proton, hold STECS `SYS + START` (`B1 + B2`) 1s in-game to pause/resume, and manage per-game profiles (`~/.config/vkb-ac8-hotas/profiles/`).
2. **VKBDevCfg USB HID Protocol Port & Hardware Bench (`port/` + embedded **Hardware Bench `[Experimental]`** tab):**
   - **Mounted directly inside FlightDeck** under the **Hardware Bench `[Experimental]`** tab (and available standalone via `python3 -m port --mock ui` or the 15-verb CLI `python3 -m port`).
   - **What it covers today:** HID device scan (`hidapi`), Engine A `read` / `backup` (with SHA-256 / CRC-32 manifests), byte-by-byte `diff`, `[Experimental]` Engine B `write` / `restore`, §10.2 / §10.3 section-list mask builder & dry-run inspector, live feature-report `monitor` + `--tap` recording, §E hex-frame import, §6 `analyse`, **`zconfig*.ini` §6 importer**, Linux `udev` rules generator (`70-vkb-flightdeck.rules`), visual read-only Phase 2 **NVRAM / `.cfg` Inspector & Side-by-Side Diff Viewer** (`port/nvram.py`, `inspect-nvram`, `diff-nvram`), and `--from-capture` replay.
   - **Safety gate & `[Experimental]` labeling:** Every hardware flashing/mutating action (`write`, `restore`, `partial`, `short`, `monitor --cmd`, and Hardware `hidapi` mode) is explicitly marked **`[Experimental]`** in the UI and refuses without `--yes` (CLI) or an explicit `<dialog>` confirmation (HTTP `409` in the UI).
   - **Honest status (§6 & Phase 2):** Static RE findings for on-device NVRAM (`docs/profile_layout.md`, including Classic RC4 `SYS_Encode` + `0x400`/`0x330` axis records and Next-Gen `0xC00` `+0x2b9` shift header, `+0x470` boolean/axis2btn entries, and `+0x800` `128 × 3`-byte physical button table + `+0x6c0`/`+0x9e0` sub-tables) are ready for validation alongside the **`zconfig*.ini` importer** and Linux capture helpers (`scripts/install-udev-rules.sh`, `scripts/vkb-capture-helper.sh`) until captured against a live Windows `VKBDevCfg` + device session ([`docs/capture_checklist.md`](docs/capture_checklist.md)).

## Quick Start

### Option A: Double-Click AppImage (Bazzite / KDE / Gear Lever)

Build the portable single-file AppImage (requires `python3-evdev` on the host, pre-installed on Bazzite):

```bash
bash scripts/build-appimage.sh
# Outputs: dist/VKB-FlightDeck-x86_64.AppImage
```

- Double-click `dist/VKB-FlightDeck-x86_64.AppImage` (or run `--tray` for the KDE Plasma tray applet) or add it to **Gear Lever** for menu integration & icon. Automated CI & tagged GitHub Releases (`v*`) are configured in [`.github/workflows/ci-release.yml`](.github/workflows/ci-release.yml).
- Re-clicking opens/reuses the single running instance (`127.0.0.1:47892`); use **Tools → Quit FlightDeck** to stop it cleanly.
- Steam Launch Options inside the AppImage work via `--steam-launch` (click **Tools → Copy Steam Launch Option** in FlightDeck):
  ```bash
  "/path/to/VKB-FlightDeck-x86_64.AppImage" --steam-launch %command%
  ```

### Option B: Run Directly From Source

```bash
# 1. Launch the unified VKB FlightDeck app (HOTAS Configurator + Hardware Bench tab)
python3 vkb-ac8-configurator.py

# 2. Or run the standalone protocol bench / CLI offline with MockLink
python3 -m port --mock ui
python3 -m port --help
python3 -m port --mock --ng --force-keys mask --on Curves --on Buttons
```

For Steam auto-launch from source, set your game's **Launch Options** to:
```bash
"/home/lrose/Dev/VKB FlightDeck/vkb-ac8-launch.sh" %command%
```
*(Or load a specific profile automatically with `--profile <name>` before `%command%`.)*

Optional systemd `--user` auto-start for the HOTAS bridge:
```bash
bash "/home/lrose/Dev/VKB FlightDeck/vkb-ac8-install-service.sh"
```

## Offline Tests & Layout

```bash
python3 -m unittest discover -s tests -q   # 123 cases (protocol, CLI, capture, web UI, NVRAM, HOSAS, curves, bundles)
```

| Path | What it is |
| --- | --- |
| `vkb-ac8-configurator.py` | Unified local web app (HOTAS/HOSAS visual configurator + mounted Hardware Bench `[Experimental]` tab) |
| `vkb-ac8-hotas.py` | `evdev` → `uinput` / `uhid` HOTAS/HOSAS daemon (per-axis curves, calibration, Tempo/macros, auto-switch) |
| `vkb-tray.py` | KDE Plasma / AppIndicator3 system tray launcher & quick-control menu |
| `vkb-ac8-launch.sh`, `vkb-ac8-install-service.sh` | Steam launch wrapper and systemd user service installer |
| `port/` | Stdlib-only VKBDevCfg HID transport (`block_io`, `short_cmd`, `capture`, `replay`, `mock`, `cli`, `web`, `zconfig`, `nvram`) |
| `docs/protocol_spec.md`, `docs/profile_layout.md`, `docs/capture_checklist.md` | Reverse-engineered VKBDevCfg protocol spec, Phase 2 NVRAM layout notes, and hardware capture guide |
| `decompiled/`, `dfm_text/`, `resources/`, `rtti/`, `tools/`, `scripts/` | Static RE artifacts, desktop/udev/capture helpers (`install-desktop.sh`, `install-udev-rules.sh`, `vkb-capture-helper.sh`) & tooling |
| `scripts/build-appimage.sh`, `assets/`, `.github/workflows/ci-release.yml` | AppImage packager, icons & GitHub Actions CI/Release workflow |
| `tests/` | 44 protocol + 30 CLI + 16 capture + 9 standalone web + 24 FlightDeck, NVRAM, HOSAS, curve/bundle & bridge tests |

Both `VKBDevCfg-C_v0.93.89/VKBDevCfg-C.exe` (proprietary Windows binary) and `disasm/text.asm` (166 MB `objdump`) are intentionally excluded via `.gitignore`.
