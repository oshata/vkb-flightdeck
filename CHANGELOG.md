# Changelog

All notable changes to **VKB FlightDeck** are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and Semantic Versioning.

## [0.3.23] - 2026-12-30

### Changed & Polished
- **Zero Emoji Across the Entire UI** (`ui/configurator.html`, `ui/js/01-catalog.js`, `ui/js/02-state-diagrams.js`, `ui/js/03-tuning-views.js`, `ui/js/05-tools-modals.js`): removed all emoji and decorative Unicode glyphs from buttons, tabs, menus, dropdowns, pills, checklist chips, and dialogs.
- **Redesigned Compact 4-Tab "Controller LEDs" Dialog** (`ui/configurator.html`, `ui/configurator.css`, `ui/js/05-tools-modals.js`, `docs/screenshots/led-palette.png`): replaced the tall scrolling palette with a clean 3-way master mode selector (**Hardware Default** / **Custom / Reactive** / **All Off (Stealth)**) and 4 focused tabs (**Core States**, **Mode Dial (1–5)**, **Sim Alerts**, **Hardware & IDs**). Each tab fits 5 clean single-line rows with zero rainbow preset dots, zero scrolling, and **Reset Defaults / Cancel / Apply** always visible.
- **Decluttered Single-Row Workspace Bar & Calm STECS Gauge** (`ui/configurator.html`, `ui/configurator.css`, `ui/js/03-tuning-views.js`, `docs/screenshots/side-by-side.png`): consolidated the main workspace bar onto one crisp single-line row (`Normal`, profile pill, `Undo`/`Redo`, `Find`, `Swap L/R`, `Audit`, `LEDs`, `Detents`, `Mode Dial`, `Tuning`, `Axes`, `Tester`), moved `Virtual Out:` readout into Axis Monitor, calmed `.pill.active` and the slim STECS throttle bar (solid accent fill, amber on active detent), and hid `Quick Setup` automatically once bindings exist.

## [0.3.22] - 2026-12-30

### Changed & Polished
- **Single-Row Top Bar Polish (`1280–1440px`)** (`ui/configurator.css`, `ui/configurator.html`, `ui/js/03-tuning-views.js`): tightened header spacing, shortened `Bridge:` pill text (full detail in tooltip), and shortened the `Hardware Bench` tab label (`[Experimental]` retained in tooltip) so brand, tabs, `File ▾ / Controls ▾ / Help ▾`, and `Save & Apply` sit cleanly on **one single row**.
- **Major Reactive LED Palette & Stealth UX Overhaul** (`ui/configurator.html`, `ui/configurator.css`, `ui/js/05-tools-modals.js`, `docs/screenshots/led-palette.png`): replaced raw `0–7` number boxes and truncated mode labels with visual color pickers (`<input type="color">`), 8 clickable quick-color preset dots, human-friendly blink labels (`Off`, `Solid`, `Slow Blink`, `Fast Blink`, `Rapid Pulse`), grouped sections (`Flight & Layer States`, `STECS 5-Pos Mode Dial`, `Sim Telemetry Alerts`), an inline `Enable Reactive LEDs` toggle, clean human-readable `Test` feedback, and a collapsible `Advanced LED IDs, Mode Dial Sync & Hardware Scanner (0–31)` drawer.

### Added
- **1-Click Toolbar Stealth LED Toggle (`🌙 LEDs`) & Active Profile Pill** (`ui/configurator.html`, `ui/configurator.css`, `ui/js/03-tuning-views.js`): mute/unmute all controller LEDs in one click from the main toolbar (RAM-only, restoring factory NVRAM LEDs when unmuted), alongside a live badge displaying the loaded profile or active game preset.
- **Live STECS Mini Throttle & Detent Gauge** (`ui/configurator.html`, `ui/configurator.css`, `ui/js/03-tuning-views.js`, `ui/js/06-telemetry-init.js`): compact real-time throttle bar with detent tick markers, `%`, active detent badge, and quick `Detents…` trigger right above the STECS diagram (in both `STECS Mini` and `Side-by-Side` views).
- **Timestamped Read-Only NVRAM Snapshot History in Hardware Bench** (`port/web.py`, `port/web_ui.html`): added `POST /api/hw/njoy32/save-snapshot` and a **Save Timestamped Snapshot (Safe)** button in Tab 2 that archives dated `4096 B` decrypted NVRAM snapshots + `.bin.json` manifests (zero flash writes) directly into `Saved Backups` and pre-selects them for instant live diffing (also fixed `axis_num` display in live axis diff lines).
- **Refreshed GitHub Pages & Screenshots** (`docs/index.html`, `docs/screenshots/side-by-side.png`, `docs/screenshots/led-palette.png`, `docs/screenshots/about-dialog.png`): updated showcase screenshots and added the **About VKB FlightDeck** dialog card.

## [0.3.21] - 2026-12-30

### Added
- **Split Top-Bar Menus (`File ▾`, `Controls ▾`, `Help ▾`)** (`ui/configurator.html`, `ui/configurator.css`, `ui/js/03-tuning-views.js`): replaced the long single `Tools ▾` dropdown with three concise, categorized native popover menus — **File ▾** (Profiles, Import/Export, Print/PDF, Quit), **Controls ▾** (Hardware & Curves, Bridge/LEDs/HUD, Inspect & Reset), and **Help ▾** (Quick Setup Wizard, Setup & Updates, Steam Launch Option, Keyboard Shortcuts, About) — with anchor positioning, fallback placement, and full keyboard arrow/Home/End/Tab navigation on all three.
- **About VKB FlightDeck Dialog** (`#about-dialog`, `/?modal=about`, `ui/configurator.html`, `ui/js/05-tools-modals.js`, `vkb-ac8-configurator.py`): displays app version & build ID, AppImage vs. Source runtime, Python/OS version, MIT license & GitHub links, a live read-only **Connected VKB Hardware & Firmware** scan (`POST /api/hw/njoy32/health-check`), **Check for Updates…**, and 1-click **Copy System Info**. Enriched `GET /api/meta` with `python_version`, `platform`, `license`, and `repo_url`.

## [0.3.20] - 2026-12-30

### Added
- **All-Axes `Auto-Tune All Axes (2s)` + Live Deadzone & Center Overlay in Axis Monitor** (`ui/configurator.html`, `ui/configurator.css`, `ui/js/06-telemetry-init.js`): upgraded Axis Monitor bars with translucent green deadzone-band overlays (`.axis-meter-dz`), amber calibrated center ticks (`.axis-meter-cal-center`), role + active DZ labels, and a 1-click **Auto-Tune All Axes (2s)** button.
- **Hardware Bench: Compare Live Controller vs. Saved `.zip`/`.bin` Backup (Read-Only)** (`port/nvram.py`, `port/web.py`, `port/web_ui.html`): enriched `diff_nvram()` with hardware-verified `0xFFFF` table diffs (`+0x040` HW axes, `+0x0C0` curves, `+0x140` HW button matrix, `+0x3B8` LED rules, and firmware version tags), added `POST /api/hw/njoy32/diff-live` supporting both `.bin` and multi-controller `.zip` backups, and added a 1-click **Diff Live Controller vs. Backup (Safe)** card in Hardware Bench Tab 2 (zero writes).
- **Per-Game Watcher Actions (Auto-Apply Detent Preset & LED Mode on Launch)** (`vkb-ac8-hotas.py`, `ui/configurator.html`, `ui/js/04-stecs-gladiator.js`): extended Game Watchers with backwards-compatible per-game `detent_preset` and `led_mode` (`Reactive`, `Stealth Off`, `Factory`) actions so launching a watched sim can automatically apply your profile, STECS detent preset, and RAM LED mode together.
- **1-Click Printable Single-Page Landscape Kneeboard (`Print / Save PDF`)** (`ui/configurator.html`, `ui/configurator.css`, `ui/js/05-tools-modals.js`): added `@page { size: landscape; }` dense 3-column print layout, STECS 5-Position Mode Dial & Throttle Detent summary cards in `buildKneeboardDOM()`, and **Print / Save PDF** in the Kneeboard dialog.

## [0.3.19] - 2026-12-30

### Added
- **Decluttered Collapsible Tuning Panel** (`ui/configurator.html`, `ui/configurator.css`): grouped advanced Tuning controls into clean collapsible `<details class="tuning-sub">` sections (`STECS Split Levers`, `Reactive LEDs, Stealth & OpenTrack / Trim`, and `Sim Telemetry Sync`) while keeping core Game/Mode, hardware selectors, and Response Curve / Deadzone / `Auto-Tune DZ (2s)` controls front and center.
- **Headless CLI Read-Only NVRAM Backup (`--backup-nvram-zip`)** (`vkb-ac8-configurator.py`, `ui/configurator.html`): run `--backup-nvram-zip <out.zip>` (with optional `--dry-run` / `--json`) from the AppImage or source to archive raw + decrypted `4096 B` (`0x1000`) NVRAM snapshots, decoded tables, and SHA-256 manifests for all connected VKB controllers in one command — verified live on Gladiator EVO R (`v2.20.C`) and STECS Mini (`v2.19.9`).
- **Controller Firmware & NVRAM Health in Bug-Report ZIP** (`port/diagnostics_bundle.py`, `vkb-ac8-configurator.py`): `/api/diagnostics/bundle` now includes a redacted `hardware_health.json` snapshot and a `Controller Firmware & NVRAM Health (Read-Only)` summary inside `issue_template.md` for faster hardware troubleshooting.

## [0.3.18] - 2026-12-30

### Added
- **Hardware-Verified `0xFFFF` NVRAM Decoders (`+0x040` Axes, `+0x0C0` Curves, `+0x140` Button Matrix)** (`port/nvram.py`, `port/web.py`, `port/web_ui.html`, `docs/profile_layout.md`): decodes the 8 × 8 B hardware axis config (`+0x040`) + calibration (`+0x080`) records, 128 B response curve table (`+0x0C0`), and 2-byte physical-to-logical button matrix (`+0x140..+0x27F`) from live `0xFFFF`-headed NVRAM dumps — verified live on **Gladiator EVO R** (`8` HW axes, `34` HW button slots, `5` LED rules) and **STECS Mini** (`8` HW axes, `32` HW button slots, `6` LED rules).
- **1-Click "Backup All Controllers (`.zip`, Safe)" (Read-Only)** (`GET /api/hw/njoy32/backup-all.zip`, `port/web.py`, `port/web_ui.html`): captures raw + decrypted `4096 B` (`0x1000`) NVRAM snapshots, full inspection JSONs, and SHA-256 manifests for every connected VKB controller in one downloadable `.zip` (never writing CPUID or RC4 keys to disk) — verified live (`14.5 KiB` archive with both Gladiator EVO R & STECS Mini, `CRC-16 ok=True`).
- **Dark-Mode Hardware Bench Embed Polish** (`port/web_ui.html`): defaults embedded/standalone Hardware Bench to FlightDeck's dark cockpit palette (`html[data-theme="dark"]`, `?theme=light` still supported) and fixes the `.vkb` file-picker label wrapping in Tab 1.
- **Hands-Off 2-Second Noise & Center Auto-Calibrator** (`vkb-ac8-hotas.py` `compute_hands_off_deadzone()`, `ui/configurator.html`, `ui/js/03-tuning-views.js`): added **Auto-Tune DZ (2s)** buttons in Tuning and Axis Monitor that sample live rest jitter & center offset for 2 seconds and automatically apply clean per-axis deadzones and centered calibration offsets.

## [0.3.17] - 2026-12-30

### Added
- **Read-Only `.vkb` Firmware Bundle Inspector & Live Controller Version Comparison** (`port/firmware_vkb.py`, `scripts/scan-windows-vkb.py`, `port/web.py`, `port/web_ui.html`): pure-stdlib read-only parser for official VKB `.vkb` firmware headers (`0x00..0x4F`: device/MCU family tag, `0xA9` marker, BCD firmware version matching NVRAM `+0x008`, build date/time, payload size, SHA-256/CRC-32) — verified across all 54 official `.vkb` files on your mounted Windows drive, with a **Read-Only `.vkb` Firmware Bundle Inspector** card in Hardware Bench Tab 1 comparing live controller firmware against bundles on disk (zero bootloader/flashing).
- **Richer 1-Click "Check My VKB Hardware (Safe)" NVRAM & Firmware Report** (`POST /api/hw/njoy32/health-check`, `port/web.py`, `port/web_ui.html`): one read-only click now reports each plugged-in VKB controller's exact firmware version (`v2.20.C` / `v2.19.9`), `CRC-16/MODBUS` status, decoded `+0x800` physical buttons, `+0x470` booleans, `+0x3B8` hardware LED rules, and `.vkb` firmware comparison (`UP TO DATE` on Gladiator EVO R vs. `NEWER ON DISK` on STECS Mini).
- **Headless CLI LED Control (`--leds`) & Setup Shortcuts** (`vkb-ac8-configurator.py`, `ui/configurator.html`, `ui/js/05-tools-modals.js`): added `--leds off | factory | idle | "<ids>:<r>,<g>,<b>[:<mode>]"` (plus `--leds-dry-run` and `--json`, and fixed `sys.exit(main())` exit code propagation) with copy-ready Stream Deck / desktop hotkey snippets inside **Linux Desktop Setup & Updates** and `?` Shortcuts.
- **Synced `/hud` Mode Dial Pill Color with STECS Mode Dial LED Palette** (`port/led.py`, `vkb-ac8-hotas.py`, `vkb-ac8-configurator.py`, `port/hud.html`): detects the active Mode Dial position from `active_mode_dial` or latched physical STECS buttons `B3`–`B7`, exposing `mode_dial_slot` + `mode_dial_rgb` in `/api/last-input` so the `/hud` **DIAL** badge glows in the exact color of your physical STECS Mode Dial LED.
- **Updated Reverse-Engineering Spec Documentation** ([docs/profile_layout.md](docs/profile_layout.md), [docs/protocol_spec.md](docs/protocol_spec.md), [docs/hardware_shakeout.md](docs/hardware_shakeout.md)): documented hardware-verified `SYS_Encode` RC4 decryption on `RID=0x59`, `+0x330` axes, `+0x3B0/+0x3B8` LED tables, Gladiator/STECS LED ID maps, Windows `zconfig.ini` `Type=6` findings, and the `.vkb` firmware container header format.

## [0.3.16] - 2026-12-30

### Added
- **Independent STECS Mode Dial LED (`LED 2`) Sync** (`port/led.py`, `vkb-ac8-hotas.py`, `vkb-ac8-configurator.py`, `ui/configurator.html`, `ui/js/05-tools-modals.js`): keeps the physical STECS Mode Dial RGB LED (`stecs_dial_led_id`, default `2`) locked to your active Mode Dial 1–5 color while Stick (`LED 10`) and Base (`LED 0`) display reactive Shift, Afterburner, A1 Mouse, and Sim Telemetry alerts (still blinking on Pause and blacking out in Stealth mode).
- **1-Click "Import Factory Palette" + Tray & Tuning "Restore Factory LEDs"** (`port/led.py`, `vkb-ac8-configurator.py`, `vkb-tray.py`, `ui/configurator.html`, `ui/js/03-tuning-views.js`, `ui/js/05-tools-modals.js`): read-only NVRAM (`+0x3B8`) import pulls your controllers' saved Idle, Shift, A1, and Mode Dial 1–5 colors straight into your FlightDeck profile palette (verified live on Gladiator EVO R + STECS Mini, importing 6 factory states including two-color Shift), plus 1-click **Factory LEDs** in Tuning and **Restore Factory LEDs** in the system tray.
- **Visual NVRAM LED Table (`+0x3B8`) & Axis Table (`+0x330`) in Hardware Bench** (`port/nvram.py`, `port/web_ui.html`): renders live RGB color swatches (including `Color 1 ↔ Color 2` pairs), event labels, and `+0x330` axis descriptors directly in the **Hardware Bench → Phase 2 NVRAM Inspector**.
- **Zero-`sudo` Headless `systemd --user` Bridge Service (`vkb-flightdeck-bridge.service`)** (`vkb-ac8-configurator.py`, `ui/configurator.html`, `ui/js/05-tools-modals.js`): 1-click **Enable / Disable Headless Bridge Service** toggle inside **Linux Desktop Setup & Updates** (`POST /api/setup/bridge-service`) so your virtual HOTAS bridge starts automatically at login without keeping the UI open.
- **Hands-Free Shakeout Chimes & Completion Flash** (`ui/configurator.html`, `ui/js/05-tools-modals.js`): plays ascending Web Audio confirmation chimes as each control checks off in **Live Physical Controls Shakeout** (`Stick X/Y`, `Throttle`, `Mode Dial`, `Detent`, `A1 Toggle`) and briefly pulses green on `5/5` completion.
- **1-Click Mounted Windows Drive Scanner in Hardware Bench** (`scripts/scan-windows-vkb.py`, `port/web.py`, `port/web_ui.html`): added **Scan Windows Drive (Read-Only)** (`POST /api/hw/zconfig/scan-windows`) in Tab 4 to auto-discover and parse `zconfig*.ini` plus inventory `.vkb` firmware bundles, `VKBDevCfg*.exe`, `.cfg`, and `.pcapng` files (verified read-only against mounted `/dev/sda3`: `1 zconfig.ini`, `54 .vkb` firmware files, `1 VKBDevCfg-C.exe`).

## [0.3.15] - 2026-12-30

### Added
- **Per-Device Stick vs. Throttle LED Routing & Interactive `0–31` LED Scanner** (`port/led.py`, `vkb-ac8-hotas.py`, `vkb-ac8-configurator.py`, `ui/configurator.html`, `ui/js/05-tools-modals.js`): enable **Per-Device Routing** to target separate LED IDs on your stick (`stick_led_ids`, default `10`) vs. throttle (`throttle_led_ids`, default `0, 2`), and step through LED IDs `0–31` with **Identify My LEDs (`0–31`)** (`All Devices / Stick Only / Throttle Only`, `◀ / ▶ / Blink LED`) to discover physical LED indices live in RAM.
- **Hardware-Verified NJoy32 NVRAM LED Event Table Decoder (`+0x3B8`) & Read-Only "Restore Factory Hardware LEDs"** (`port/nvram.py`, `port/led.py`, `vkb-ac8-configurator.py`, `scripts/led-watch-test.py`): decodes the 8-byte LED brightness header (`+0x3B0`) and 32 × 6-byte LED event records (`+0x3B8..+0x477`) from decrypted `0xFFFF`-headed NJoy32 `3072 B` dumps, and adds 1-click **Restore Factory LEDs** (`POST /api/leds/live {"action": "factory_restore"}` and `scripts/led-watch-test.py --factory-restore`) that reads each controller's NVRAM read-only and restores its exact factory LED colors in RAM (zero flash writes) — verified live on Gladiator EVO R (`LED 0` blue + `LED 10` sky-blue) and STECS Mini (`LED 0` blue + `LED 2` green Mode Dial + `LED 12` sky-blue).
- **Two-Color Alternating LEDs (`Color 1 ↔ Color 2` & `Color 1 + 2`)** (`port/led.py`, `vkb-ac8-configurator.py`, `ui/js/05-tools-modals.js`): every row in the Reactive LED Palette now supports `Single Color`, `Color 1 ↔ 2` (`color1_alt_2`), and `Color 1 + 2` (`color1_plus_2`) with a second RGB (`0–7`) swatch and live hardware `Test` preview.
- **Live Physical Controls Shakeout Card in Virtual Tester** (`ui/configurator.html`, `ui/js/05-tools-modals.js`): auto-verifies **Stick X/Y**, **Throttle**, **Mode Dial**, **Detent**, and **A1 Toggle** (`0/5` → `5/5`) inside `#tester-dialog` with a 1-click **Reset Check** button.
- **Read-Only Windows Drive Phase 2 Artifact Scanner** (`scripts/scan-windows-vkb.py`, `.github/workflows/ci-release.yml`): scans a mounted Windows NTFS drive for `zconfig*.ini`, VKB `.cfg`, and USBPcap `.pcap`/`.pcapng` captures (read-only, `--dry-run --json` verified in CI).

## [0.3.14] - 2026-12-30

### Fixed
- **Exact 24-Bit VKB RAM-Only LED Bit Packing** (`port/led.py`, `scripts/led-watch-test.py`): fixed `pack_led_entry()` to match VKBDevCfg-C's exact 24-bit contiguous little-endian wire layout disassembled from `0x436881..0x43694a` (`u24 = r1 | g1<<3 | b1<<6 | r2<<9 | g2<<12 | b2<<15 | led_mode<<18 | color_mode<<21`). Previously `b1`'s MSB spilled into `entry[3]` bit 0 and `led_mode` was shifted `<< 4` instead of `<< 2`, causing `constant` (`led_mode=1`) to land as `ultra_fast` blinking (`4`) and turning `rgb=(0, 1, 4)` flashing green on real Gladiator EVO R + STECS Mini hardware.
- **Reactive LED Auto-Restore on Disable** (`port/led.py`, `vkb-ac8-hotas.py`): disabling Reactive Cockpit LEDs now automatically sends a steady `constant` idle packet across all configured LED IDs so controllers are never left mid-blink.

### Added
- **Multi-LED Stick & Throttle IDs (`reactive_led_ids`)** (`port/led.py`, `vkb-ac8-configurator.py`, `vkb-ac8-hotas.py`, `ui/configurator.html`): target multiple LED IDs at once (default `0, 10` for STECS/Gladiator base + Gladiator grip top LED, with quick presets `Both (0, 10)`, `All (0,1,10,11)`, `Grip (10)`, `Base (0)`).
- **Stealth / Dark Cockpit Mode (All LEDs Off)** (`led_stealth_off`, `POST /api/leds/live`, `vkb-tray.py`): 1-click **All Off** / **Stealth (LEDs Off)** toggle in Tuning, the **Reactive LED Palette & Stealth Control** dialog, and the cross-desktop Linux system tray to black out LEDs across all connected VKB controllers without flashing.
- **Live Hardware `Test` Preview in Reactive LED Palette** (`POST /api/leds/live`, `ui/js/05-tools-modals.js`): clicking **Test** on any row now lights up connected VKB sticks live on your desk (RAM-only, zero flash writes), alongside **All LEDs Off** and **Restore Idle** buttons.
- **`unpack_led_entry()` & `--restore` / `--off` CLI Flags** (`port/led.py`, `scripts/led-watch-test.py`, `port/web.py`): added inverse 4-byte LED entry decoder, immediate `--restore` (steady dim blue) and `--off` flags to `scripts/led-watch-test.py`, and allowed `0..12` entries in `port/web.py`.

## [0.3.13] - 2026-12-30

### Added
- **Ink-Saver (Light / Print) Kneeboard Diagram Theme** (`port/share.py`, `GET /api/kneeboard-diagram.svg?theme=dark|light`, `#kb-diag-theme`): switch Diagram Overlay previews and SVG/PNG exports between **Dark (Screen)** and **Light (Print Ink-Saver)** using light VKB diagrams and a printer-friendly white/slate palette.
- **OBS / Stream Telemetry HUD URL Builder** (`port/hud.html`, `#obs-hud-dialog`, `/?modal=obs-hud`): added `?hide_top=1`, `?hide_trim=1`, `?hide_ann=1`, and `?scale=` query options to `/hud`, plus an interactive **OBS / HUD Overlay Builder…** dialog with checkboxes, scale selector, 1-click Copy URL, and live preview `<iframe>`.
- **Interactive RAM-Only Visual RGB LED Sweep Script** (`scripts/led-watch-test.py`): safe, zero-flash-write `0xA5 0x0A` sweep (`RED → GREEN → BLUE → AMBER BLINK → IDLE DIM BLUE`) across all connected VKB controllers (`--dry-run` verified in CI).
- **CI Dry-Run Guardrails** (`.github/workflows/ci-release.yml`): added automated dry-run verification of `install-linux.sh --dry-run`, `update-appimage.sh --dry-run`, `vkb-tray.py --check-env`, and `scripts/led-watch-test.py --dry-run`.

### Fixed
- **Motion-Aware Hall-Sensor Jitter Profiler** (`vkb-ac8-hotas.py` `compute_axis_profiler_stats`): detrends intentional smooth lever movement via OLS linear regression + 2nd-difference high-pass RMS so moving the STECS throttle smoothly no longer falsely triggers high jitter % or inflated deadzone suggestions, while still catching stationary sensor noise.
- **Top-Bar `#bridge-pill` Mode Label in `hotas` Mode** (`ui/js/03-tuning-views.js`): displays `Bridge: Virtual HOTAS (Grabbed)` instead of `Bridge: Xbox+KB (Grabbed)` when running Combined Virtual HOTAS mode.

### Changed
- Rolls up all `0.3.12` real-hardware shakeout fixes and `0.3.13` additions since `v0.3.11` into the published `v0.3.13` GitHub Release.

## [0.3.12] - 2026-12-30 (`main`)

### Fixed
- **Combined Virtual HOTAS Self-Capture (`0x231D:0xF001`)** (`vkb-ac8-configurator.py`, `vkb-ac8-hotas.py`): excluded FlightDeck's own `VKB FlightDeck Combined HOTAS` virtual `uinput` device (`PID 0xF001`) from `classify_vkb_device()`, `detect_vkb_model()`, `find_vkb_devices()`, `input_listener()`, `_list_vkb_sysfs_events()`, and `/api/diagnostics` so the bridge never opens or `EVIOCGRAB`s its own virtual output device into the `aux` slot. Also tightened Omni Throttle (`ota`) model matching so the substring `"ota"` inside `"hotas"` no longer mis-detects as `ota_left`.
- **Staggered USB Hotplug Detection** (`vkb-ac8-configurator.py`, `vkb-ac8-hotas.py`): added zero-fd sysfs polling (`_list_vkb_sysfs_events()` every 1.5 s) so plugging in a second or third VKB controller after the first is picked up automatically without unplugging the first controller or disturbing `EVIOCGRAB`.
- **Multi-Controller Reactive Cockpit LED Fan-Out** (`port/led.py`): `ReactiveLedController` now sends RAM-only `0xA5 0x0A` state updates to all connected `0x231D` VKB controllers (both Gladiator EVO R and STECS Mini) instead of only the first enumerated HID interface.

### Added
- **URL `?view=` Deep-Link Parameter** (`ui/js/03-tuning-views.js`): supports `?view=stick|throttle|aux|both|hw` on load.
- **Live Hardware Shakeout Verified (`2026-12-30`):** verified dual-controller detection, `6/6 PASS` diagnostics, read-only NJoy32 `Type=6` `CPUID` (`120 B`) + `3072 B` `CRC-16/MODBUS ok=True` + `SYS_Encode` RC4 decryption on both STECS Mini (`FW v2.19.9`) and Gladiator EVO R (`FW v2.20.C`), all 3 virtual output modes (`Xbox 360`, `T.Flight Hotas 4 /dev/uhid`, `Combined Virtual HOTAS`) with `EVIOCGRAB`, and dual-device RAM-only `0xA5 0x0A` LED fan-out.

## [0.3.11] - 2026-12-26

### Added
- **Sim Telemetry Annunciator Simulator for `/hud` & OBS** (`port/simulator.py`, `POST /api/sim-input`, `#tester-dialog`): toggle synthetic `GEAR`, `FLAPS`, `HPTS`, `FA-OFF`, `AB`, `BRK`, `WARN`, and custom aircraft names right inside the Offline Input Simulator to live-preview OBS `/hud` overlays and sim-synced Reactive Cockpit LEDs without launching DCS, Elite, or MSFS.
- **Full Machine Backup & Migration Archive (`.zip`)** (`port/migration.py`, `GET /api/migration/export`, `POST /api/migration/import`): export and restore your entire FlightDeck configuration (`bindings.json`, custom labels, all saved profiles, and Time Machine snapshots) in one path-traversal-safe ZIP archive with automatic pre-restore snapshotting.
- **Automated Headless Browser Console & DOM Smoke Check** (`scripts/smoke-browser.py`, `#fd-js-errors`): verifies live DOM hydration and zero uncaught JavaScript errors across `/`, `/?modal=audit`, `/?modal=kneeboard-diagram`, `/?modal=setup`, `/?modal=shortcuts`, and `/hud` in CI.

### Changed
- Rolls up all `0.3.10` and `0.3.11` additions since `v0.3.9` into the published `v0.3.11` GitHub Release.
- CI now compile-checks `port/migration.py` and `scripts/smoke-browser.py` and executes the headless browser smoke check on every push.

## [0.3.10] - 2026-12-26 (`main`)

### Added
- **Cross-Desktop Linux Tray & Wayland/OSD Hardening** (`vkb-tray.py`, `vkb-ac8-hotas.py`): multi-backend tray detection (`AyatanaAppIndicator3` → `AppIndicator3` → `Gtk.StatusIcon`), `vkb-tray.py --check-env [--json]` environment probe with Fedora/Ubuntu/Arch install hints, and `gdbus` (`org.freedesktop.Notifications`) OSD fallback when `notify-send` is unavailable.
- **Universal Linux Installer & Distro Packaging Recipes** (`scripts/install-linux.sh`, `packaging/`): zero-`sudo` AppImage + XDG desktop/tray installer with `--dry-run` & SHA-256 verification, plus reference recipes for Arch (`PKGBUILD`), Fedora (`vkb-flightdeck.spec`), Debian/Ubuntu (`control`), and Flatpak (`io.github.oshata.VKBFlightDeck.yml`).
- **Custom Game Action Labels & Markdown/Reddit Profile Summary** (`port/share.py`, `POST /api/share/markdown`, `#custom-labels-dialog`, `#share-code-dialog`): rename any core action (`A`, `B`, `HIGH_G`, etc.) for any custom sim across dropdowns, Matrix, Auditor, Kneeboard SVG, and copy-ready Reddit/Discord Markdown tables with embedded `VKB1:…` share code.
- **Keyboard Shortcuts Cheatsheet (`?`)** (`#shortcuts-dialog`): press `?` anywhere outside text inputs for a compact reference of UI shortcuts, in-game combos, and headless CLI commands.
- **Live Input Dot Inside Multi-Point Custom Curve Editor** (`#curve-editor-live-dot`): live virtual output tracking right inside the drag-handle curve editor (works with both physical sticks and the Offline Input Simulator).
- **Kneeboard Diagram Swap L/R & Aux/Pedals Panel** (`GET /api/kneeboard-diagram.svg?swap=1&aux=1`, `#kb-diag-swap`, `#kb-diag-aux`): honor Side-by-Side Left/Right swap (Stick Left · Throttle Right) and optionally include configured Aux/Pedals panels in SVG/PNG kneeboards.

## [0.3.9] - 2026-12-26

### Added
- **Game-Friendly Labels on Kneeboard Diagram & `Ctrl+K` Matrix** (`port/share.py`, `GET /api/kneeboard-diagram.svg?labels=friendly|raw`, `#kb-diag-labels`, `#matrix-friendly-labels`): display human-readable sim action names (`Machine Gun`, `FA-Off`, `Decoupled`, `Roll (X)`, `Throttle`) on dark VKB diagram kneeboards and inside the `Ctrl+K` Binding Matrix, with a 1-click toggle back to raw codes.
- **Toolbar Health Pill & 1-Click Overlap Cleanup** (`#btn-audit-pill`, `#audit-dialog`): live toolbar badge (`✓ 69% · 8/8` or `⚠ N missing`) that opens the Binding Coverage Auditor in one click, plus 1-click **Keep B# · Clear Dupes** buttons for same-controller duplicate bindings.
- **Headless CLI / Stream Deck & Desktop Shortcut Generator** (`#setup-dialog`): copy-ready `--switch-profile "<name>"` and `--status --json` commands pre-filled with your active AppImage or script path.
- **In-App AppImage Self-Updater (`POST /api/update-apply`)**: preview (`dry_run`) or download, SHA-256 verify, and atomically update `VKB-FlightDeck-x86_64.AppImage` right inside **Setup & Updates**.

### Changed
- Generalized UI headings, AppImage runtime prompts, README, and GitHub Pages copy from Bazzite-specific phrasing to general Linux desktop & SteamOS/Proton support (Fedora, Ubuntu, Arch, SteamOS, Bazzite, etc.).
- Rolls up all `0.3.7`, `0.3.8`, and `0.3.9` additions since `v0.3.6` into the published `v0.3.9` GitHub Release.

## [0.3.8] - 2026-12-26 (`main`)

### Added
- **Kneeboard Diagram Mode Switcher** (`port/share.py`, `GET /api/kneeboard-diagram.svg?side=...&layer=...`): switch Diagram Overlay previews and SVG/PNG exports between **Side-by-Side**, **Stick Only**, and **Throttle Only** plus **Normal + Shift**, **Normal Layer Only**, and **Shift Layer Only** (amber-highlighted shift labels).
- **Binding Coverage & Dead-Button Auditor** (`port/auditor.py`, `GET/POST /api/audit`, `#audit-dialog`): shows Stick/Throttle button & axis coverage bars, missing essential sim actions with 1-click **Auto-Assign** and **Auto-Assign All** suggestions onto free physical buttons, clickable unbound control chips (jump straight to diagram slot), and housekeeping warnings (unused macros, empty detent sets, same-controller duplicate bindings).
- **Standalone Headless CLI Status & Profile Switcher** (`--status`, `--list-profiles`, `--switch-profile NAME`, `--json` on `vkb-ac8-configurator.py` and the AppImage): script-friendly Stream Deck / KDE shortcut / Steam launch integration without opening a browser or HTTP server.

## [0.3.7] - Unreleased (`main`)

### Added
- **Interactive Kneeboard Diagram Overlay** (`GET /api/kneeboard-diagram.svg`): renders bound labels (plus Shift badges) directly over the base64-embedded dark VKB stick/throttle diagrams inside a toggleable **Table View / Diagram Overlay** Kneeboard dialog, with standalone SVG & 2× PNG export.
- **Offline Input Simulator Polish** (`port/simulator.py`): adds **Aux/Rudder** slider, 8-way **POV/HAT** pad, live **Button-Ramp** stepping (`Step Ramp +150ms`), and 1-click **Load Preset & Sim** (simulates curated Community Library profiles without touching your saved config).
- **Field-Level Diff Previews**: inline color-coded diffs before applying changes across the **Community Profile Library**, **External Importer** (Gremlin/Elite/DCS), and **Config History (Time Machine)** via `GET /api/snapshots/preview`.

### Fixed
- Isolated `UnifiedFlightDeckTests` (`CONFIG_DIR`, `CONFIG_PATH`, `PROFILES_DIR`, `PAUSE_PATH`) into a temporary directory so running the unit test suite never writes to `~/.config/vkb-ac8-hotas/`.
- Fixed untouched button-ramp defaults in `simulate_inputs()` overwriting another active ramp targeting the same virtual axis.

## [0.3.6] - 2026-12-26

### Added
- **Interactive Offline Input Simulator** (`port/simulator.py`, `/api/sim-input`, `/api/sim-input/reset`): drag synthetic Stick X/Y, Twist, Throttle sliders and toggle buttons inside **Tester** to live-test curves, detents, axis bands, Shift layers, Reactive LED state, and `/hud` while unplugged.
- **Global Binding Search & Complete Matrix View (`Ctrl+K`)**: instant filterable table across Stick, Throttle, Aux, Normal/Shift layers, Tempo, Detents, and Macros with click-to-jump diagram highlighting.
- **Sticky Shift Layer (`SHIFT_TOGGLE`)**: toggle Shift layer on/off with one press (in addition to hold-to-shift `SHIFT`).
- **Axis EMA Smoothing Filter & 1-Click Suggested Deadzone**: configurable low-pass EMA smoothing (`0–85%`, global or per-axis) for noisy sensors, plus **Apply Suggested DZ** buttons in Axis Monitor and Tester.
- **External Profile Importer** (`port/sim_import.py`, `POST /api/import/external`): import Windows **Joystick Gremlin (`.xml`)**, **Elite Dangerous (`.binds`)**, and **DCS World (`.diff.lua`)** profiles while preserving `pdf_slots`, calibration, watchers, and Mode Dial mappings.
- **Automatic Config Snapshot History ("Time Machine")** (`port/snapshots.py`, `/api/snapshots`, `/api/snapshots/restore`, `/api/snapshots/delete`): auto-saves timestamped snapshots (up to 30) before every config change with 1-click preview & rollback.

### Changed
- Rolls up all `0.3.4`, `0.3.5`, and `0.3.6` additions since `v0.3.3` into the published `v0.3.6` release (staying on `0.3.x`).
- CI now compile-checks `port/simulator.py`, `port/sim_import.py`, and `port/snapshots.py`.

## [0.3.5] - 2026-12-26 (`main`)

### Added
- **One-click Diagnostic / Bug-Report ZIP Bundle** (`port/diagnostics_bundle.py`, `GET /api/diagnostics/bundle`): packages redacted logs, `/api/diagnostics`, setup status, active config, hardware state, and a ready-to-paste `issue_template.md` into a downloadable ZIP from both **Tester** and **Setup & Updates**.
- **Expanded Sim Telemetry Adapters** (`port/sim_telemetry.py`): adds incremental **Star Citizen `Game.log`** event parsing, **X-Plane binary `DATA` UDP** decoding, a downloadable **MSFS SimConnect UDP bridge** (`/api/sim-telemetry/msfs-bridge`), and a `BRK` annunciator + aircraft readout on `/hud`.
- **Curated Community Profile Library** (`port/profile_library.py`, `/api/library`, `/api/library/item`, `/api/library/install`): in-app searchable browser with 8 starter profiles across Arcade, Combat Sim, Space Sim, and Civilian categories that preserve personal `pdf_slots`, calibration, watchers, and Mode Dial mappings.

### Changed
- Version bumped to `0.3.5` (staying on `0.3.x` as requested; no release tag cut yet).
- CI now compile-checks `port/diagnostics_bundle.py` and `port/profile_library.py`.

## [0.3.4] - 2026-12-26 (`main`)

### Added
- Modular frontend split under `ui/js/` (`01-catalog.js` through `06-telemetry-init.js`), keeping `vkb-ac8-configurator.py` focused on the backend server (~1.6k lines).
- True sim telemetry sync (`port/sim_telemetry.py`): reads Elite Dangerous `Status.json` and optional DCS World `Export.lua` UDP to drive `/hud` **Cockpit Annunciators** and sim-synced Reactive Cockpit LEDs.
- Real-time axis jitter and polling-rate (Hz) sparkline profiler in Axis Monitor and Live Virtual Controller Tester.
- First-launch 3-step **Quick Setup Wizard** (*Hardware → Game & Output Mode → Linux & Steam Readiness*).
- `scripts/update-appimage.sh` (with `--dry-run` and SHA-256 verification), `CONTRIBUTING.md`, and `docs/hardware_shakeout.md`.

### Changed
- Version stays on `0.3.x` (`0.3.4`) until a `0.4.0` milestone is explicitly cut.
- AppImage build script and CI now validate and bundle `ui/js/*.js` individually.

## [0.3.3] - 2026-12-25

### Added
- Visual per-profile **Reactive LED Palette Editor** (`#led-palette-dialog`) for RAM-only `0xA5 0x0A` state colors and blink modes `[Experimental]`.
- Second-monitor / OBS-ready **Telemetry HUD** (`/hud`, `?transparent=1`, `?compact=1`).
- Interactive step-by-step **Macro Sequence Editor** (`tap`/`press`/`release`/`wait`) with **● Record Live** input capture.
- **Steam / Proton Auto-Discovery** (`port/steam_discovery.py`) and direct game-folder sim binding export with automatic `.bak` backups.
- Undo / Redo (`Ctrl+Z` / `Ctrl+Y`), **Profile Diff Viewer** (`port/share.py`), **Axis-to-Button Bands**, **Button-to-Axis Ramps** (`RAMP_1_*`/`RAMP_2_*`), **Flight Curve Presets**, and **Asymmetric Pitch Curves**.
- Upgraded KDE Plasma / AppIndicator system tray (`vkb-tray.py`) with Output Mode submenu, Grab/Reactive LED toggles, and `/hud` shortcut.
- Cockpit audio themes (*Subtle Clicks*, *Fighter Cockpit*, *Sci-Fi Bridge*) and custom `.wav` callout overrides.
- Modernized GitHub Actions workflow (`v7`/`v3` actions, Node 24) with automated `--smoke-ui` AppImage testing.

## [0.3.2] - 2026-12-25

### Added
- **Cockpit Mouse-Look** (`MOUSE_X` / `MOUSE_Y`, `MOUSE_LEFT` / `RIGHT` / `MIDDLE`, 3-way A1 ministick toggle `analog → hat → mouse`).
- **Live Virtual Controller Tester & System Diagnostics** (`#tester-dialog`, `GET /api/diagnostics`).
- **RAM-Only RGB LED Lab `[Experimental]`** (`port/led.py`, exact `ProfileIDChange` `0xA5 0x0A` wire format).
- **Sim Binding File Exporter** (`port/sim_export.py`) for Elite Dangerous (`.binds`), Star Citizen (`.xml`), and DCS World (`.diff.lua`).
- **Reactive Cockpit LEDs**, **Software Trim**, **Live Curve Dot**, **OpenTrack 6DoF UDP**, **1-Click Setup & Self-Updater**, **Profile Share Codes** (`VKB1:`), **SVG/PNG Kneeboard**, and direct **USBPcap `.pcap`/`.pcapng` Importer**.
- Enabled GitHub Pages at `https://oshata.github.io/vkb-flightdeck/`.

## [0.3.1] - 2026-12-24

### Added
- Desktop OSD alerts (`notify-send`) and synthesized PipeWire audio cues.
- **Combined Virtual HOTAS** mode (32 buttons, 8 axes).
- **STECS Split Dual-Throttle** modes (`combined`, `independent`, `diff_yaw`, `right_aux`).
- **Gladiator EVO Base & A1 Ministick** dual-mode toggle (`TOGGLE_A1_MODE`).
- Deeper read-only NJoy32 Next-Gen NVRAM table decoder (`+0x270` encoders/POV, `+0x470` booleans/axis2btn, `+0x800` physical buttons, `+0x9E0` logical slots).

## [0.3.0] - 2026-12-23

### Added
- Initial unified **VKB FlightDeck** release combining the visual configurator, `evdev` → `uinput`/`uhid` bridge, KDE tray applet, and embedded Hardware Bench (`[Experimental]`).
- Software Throttle Detents with live gauge and physical `Cap` capture.
- STECS 5-Position Mode Dial switcher (`B3`–`B7`).
- Dedicated virtual mouse wheel `UInput` and STECS Thumb Roller / Encoder presets.
- Official dark-mode VKB diagrams and verified read-only NJoy32 `Type=6` profile/CPUID reads with automatic `SYS_Encode` RC4 decryption.
