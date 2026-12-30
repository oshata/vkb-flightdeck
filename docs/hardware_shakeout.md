# Live Hardware Shakeout & Phase 2 Checklist

Use this quick 5-minute guide once your **Gladiator EVO** and **STECS Mini** are plugged in (and optionally after capturing a short Windows USBPcap write trace).

## 1. Safe Read-Only Check & Plugged-In Screenshot
- [x] Open **Hardware Bench `[Experimental]` → Check My VKB Hardware (Safe)** and confirm both controllers report `PASS` on `/dev/hidraw*` — verified `2026-12-30` on **STECS Mini** (`/dev/hidraw20`, `0x231d:0x012b`, `RID 0x59 · 129 B`) and **Gladiator EVO R** (`/dev/hidraw21`, `0x231d:0x0200`, `RID 0x59 · 129 B`), `6/6 PASS` in `/api/diagnostics`.
- [x] Confirm **Read Live Profile (Safe)** still reads `3072 B` with `CRC-16/MODBUS ok=True` on both devices — verified `2026-12-30` with `SYS_Encode` RC4 decryption:
  - **STECS Mini (`/dev/hidraw20`):** `CPUID=120 B crc=True`, `Profile=3072 B crc=True`, `FW=v2.19.9 (0x2199)`, `layout=nextgen_profile_3072` (`ng_table_6c0`, `ng_table_800`, `ng_table_9e0`).
  - **Gladiator EVO R (`/dev/hidraw21`):** `CPUID=120 B crc=True`, `Profile=3072 B crc=True`, `FW=v2.20.C (0x220c)`, `layout=nextgen_profile_3072` (`ng_table_6c0`, `ng_table_800`, `ng_table_9e0`).
- [x] Capture a fresh plugged-in Hardware Bench screenshot into `docs/screenshots/hardware-bench.png` (and `docs/screenshots/side-by-side.png` with live STECS `Mode 1 B3` highlight).

## 2. RAM-Only RGB LED Lab (`0xA5 0x0A`) Bitfield Verification
*Zero NVRAM/flash writes — all changes vanish on replug.*
- [x] Verified dual-controller RAM-only `0xA5 0x0A` fan-out (`devices_updated=2`, `ram_only=True`, `RID 0x59 / 129 B`) across both `/dev/hidraw20` and `/dev/hidraw21` (`shift` cyan, `mode_dial_1` green, `idle` dim blue).
- [x] Visually confirmed RGB channel order (`R=bits 0..2`, `G=bits 3..5`, `B=bits 6..8`) on live video (`IMG_1369.MOV`) across both **Gladiator EVO R** (grip top LED) and **STECS Mini** (front-left base LED), and fixed the `pack_led_entry` 24-bit contiguous bit layout (`u24 = r1 | g1<<3 | b1<<6 | r2<<9 | g2<<12 | b2<<15 | led_mode<<18 | color_mode<<21` per `0x436881..0x43694a`) so `constant` (`led_mode=1`) is rock-solid non-blinking and `b1 >= 4` renders true blue:

| Test RGB `(r1,g1,b1)` | Mode | Expected Color | Observed Color / Notes |
| --- | --- | --- | --- |
| `(7, 0, 0)` | `constant` | Pure Red | Verified Red on both Gladiator EVO R & STECS Mini |
| `(0, 7, 0)` | `constant` | Pure Green | Verified Green on both Gladiator EVO R & STECS Mini |
| `(0, 0, 7)` | `constant` | Pure Blue | Verified Blue on both Gladiator EVO R & STECS Mini |
| `(7, 4, 0)` | `fast_blink` | Amber fast blink | Verified Amber/Red on both sticks; fixed 24-bit `led_mode` bits `18..20` in `v0.3.14` |

- [x] Decoded `+0x3B0`/`+0x3B8` hardware NVRAM LED event table (`port/nvram.py`), verified live read-only **Restore Factory LEDs** (`scripts/led-watch-test.py --factory-restore`) and **Import Factory Palette** across both controllers (importing 6 factory states including two-color Shift), and added **Independent STECS Mode Dial LED (`#2`) Sync** + **Per-Device Routing**.
- [x] Scanned mounted Windows drive (`/dev/sda3`, `0470EC5170EC4ACE`) read-only via `scripts/scan-windows-vkb.py`: parsed `VKBDevCfg-C_v0.93.89/zconfig.ini` (`Type=6`, `PID=012B`, `Version=2199`) and all 54 official `.vkb` firmware headers (`port/firmware_vkb.py`) comparing Gladiator EVO R (`v2.20.C`, up to date) and STECS Mini (`v2.19.9` vs `_STECS_Unified_v2_20_C.vkb`).

## 3. Bridge Feel, Profiler & Overlay
- [x] Verified all 3 virtual output modes spawn real Linux kernel devices cleanly with both VKB controllers connected: `Microsoft X-Box 360 pad` (`uinput`), `Thrustmaster T.Flight Hotas 4` (`/dev/uhid`), and `VKB FlightDeck Combined HOTAS` (`0x231d:0xf001`, `uinput`) with `EVIOCGRAB` active (`grabbed=True`) and zero self-capture (`aux=""`).
- [ ] Open **Axis Monitor** and **Tester** — move stick & throttle to record real hall-sensor polling rate (**Hz**), peak **Jitter %**, and suggested deadzone for Gladiator `ABS_X`/`ABS_Y` and STECS `ABS_X`/`ABS_Y`.
- [ ] Test **A1 Ministick 3-way toggle** (`analog → hat → mouse → analog`) and tune `mouse_speed`.
- [ ] Test **Software Trim** (`TRIM_PITCH_UP/DOWN/RESET`), **Axis Bands**, and **Button Ramps** (`RAMP_1_INC/DEC/RESET`).
- [ ] Open `http://127.0.0.1:47892/hud?transparent=1` in a browser or OBS Browser Source while moving stick & throttle.

## 4. Real In-Game Test Flight
- [ ] Launch one sim via Steam/Proton with **Grab Raw VKB** enabled (or `--steam-launch %command%`) to verify zero double-inputs.
- [ ] If testing Elite Dangerous or DCS World, enable **Sim Telemetry Sync** and confirm `/hud` **Cockpit Annunciators** light up live.

## 5. Phase 2 Write Capture (Windows + USBPcap)
- [ ] Record one short session in Windows `VKBDevCfg-C.exe`: connect → change one reversible setting → **Set** (write) → read back → save `.pcapng`.
- [ ] Drop the `.pcapng` into **Hardware Bench Tab 4 ("Import USBPcap / usbmon .pcap / .pcapng")** and verify the Phase 2 write readiness summary before lifting any `[Experimental]` guard.
