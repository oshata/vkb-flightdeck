# Live Hardware Shakeout & Phase 2 Checklist

Use this quick 5-minute guide once your **Gladiator EVO** and **STECS Mini** are plugged in (and optionally after capturing a short Windows USBPcap write trace).

## 1. Safe Read-Only Check & Plugged-In Screenshot
- [ ] Open **Hardware Bench `[Experimental]` → Check My VKB Hardware (Safe)** and confirm both controllers report `PASS` on `/dev/hidraw*`.
- [ ] Confirm **Read Live Profile (Safe)** still reads `3072 B` with `CRC-16/MODBUS ok=True` on both devices.
- [ ] Capture a fresh plugged-in Hardware Bench screenshot into `docs/screenshots/hardware-bench.png`.

## 2. RAM-Only RGB LED Lab (`0xA5 0x0A`) Bitfield Verification
*Zero NVRAM/flash writes — all changes vanish on replug.*
- [ ] Open **Hardware Bench → Raw & Config `[Experimental]` → Live RGB LED Lab**.
- [ ] Test LED IDs (try `10`, `11`, `0`, `1`) with pure channels to confirm the `byte1`/`byte2`/`byte3` layout in `port/led.py`:

| Test RGB `(r1,g1,b1)` | Mode | Expected Color | Observed Color / Notes |
| --- | --- | --- | --- |
| `(7, 0, 0)` | `constant` | Pure Red | _TBD on hardware_ |
| `(0, 7, 0)` | `constant` | Pure Green | _TBD on hardware_ |
| `(0, 0, 7)` | `constant` | Pure Blue | _TBD on hardware_ |
| `(7, 4, 0)` | `fast_blink` | Amber fast blink | _TBD on hardware_ |

- [ ] Enable **Reactive LEDs `[Exp]`** in Tuning and verify Pause, Shift, Afterburner detent, A1 Mouse mode, and Mode Dial `1–5` transitions.

## 3. Bridge Feel, Profiler & Overlay
- [ ] Open **Axis Monitor** and **Tester** — record real hall-sensor polling rate (**Hz**), peak **Jitter %**, and suggested deadzone for Gladiator `ABS_X`/`ABS_Y` and STECS `ABS_X`/`ABS_Y`.
- [ ] Test **A1 Ministick 3-way toggle** (`analog → hat → mouse → analog`) and tune `mouse_speed`.
- [ ] Test **Software Trim** (`TRIM_PITCH_UP/DOWN/RESET`), **Axis Bands**, and **Button Ramps** (`RAMP_1_INC/DEC/RESET`).
- [ ] Open `http://127.0.0.1:47892/hud?transparent=1` in a browser or OBS Browser Source while moving stick & throttle.

## 4. Real In-Game Test Flight
- [ ] Launch one sim via Steam/Proton with **Grab Raw VKB** enabled (or `--steam-launch %command%`) to verify zero double-inputs.
- [ ] If testing Elite Dangerous or DCS World, enable **Sim Telemetry Sync** and confirm `/hud` **Cockpit Annunciators** light up live.

## 5. Phase 2 Write Capture (Windows + USBPcap)
- [ ] Record one short session in Windows `VKBDevCfg-C.exe`: connect → change one reversible setting → **Set** (write) → read back → save `.pcapng`.
- [ ] Drop the `.pcapng` into **Hardware Bench Tab 4 ("Import USBPcap / usbmon .pcap / .pcapng")** and verify the Phase 2 write readiness summary before lifting any `[Experimental]` guard.
