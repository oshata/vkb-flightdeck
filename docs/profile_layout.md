# VKB Phase 2 NVRAM & `.cfg` Profile Layout Notes (Static RE)

> Extracted from Ghidra decompilation of `VKBDevCfg-C.exe` v0.93.89 (`decompiled/*.c`).
>
> **Experimental Status:** Frame layouts, RC4 key handling, block sizes, and table base offsets below are Grade **A/B** from disassembly, while the exact inner struct fields of the Next-Gen tables (`+0x6c0`, `+0x800`, `+0x9e0`) remain Grade **C (Experimental)** until validated against a real controller backup dump. All flash write, restore, partial mask, and short-command operations remain gated behind `[Experimental]` warnings and explicit confirmation dialogs.

## 1. Classic vs. Next-Gen (NG) Split (`DAT_00f081a3`)

- **Classic NVRAM (`DAT_00f081a3 == 0`):**
  - Parameter size is driven by `DAT_00f08dd4` (commonly `0x400` = 1024 B fallback in `ShortCMD_X` @ `0x4117xx` when `DAT_00f081a4 == 0`), stored around in-memory base `0xf08de8`.
  - Reads (`sub_411e40.c`) and writes (`sub_41015c.c`) run in-place XOR encryption (`FUN_004e9a58`, logged as `"SYS_Encode"`) when `DAT_00f0897b != 0`, keyed by a 16-byte (`0x10`) CPUID-derived buffer `DAT_00f08b5e` populated by `ReadCPUID_N_times` (which requests `0x78` = 120 bytes via Engine B and checks CRC-32 via `FUN_004e9468`).
- **Next-Gen NVRAM (`DAT_00f081a3 != 0` — Gladiator EVO / STECS / GNX / BlackBox Mk3):**
  - **Hardware-Verified Update (`2026-12-30` on real Gladiator EVO R `v2.20.C` & STECS Mini `v2.19.9`):** On live `RID=0x59` NJoy32 `Type=6` reads (`cmd=0x02`, `3072 B`), wire payloads **are** `SYS_Encode` RC4-encrypted using the 15-byte per-device key derived from `cmd_READ_CPUID` (`0x0B`, `120 B`) bytes `[0x58:0x68]` RC4-encrypted with the 13-byte master key `f9 14 62 a0 d2 6c 8d 4e 88 c6 b0 4c 29` (`0x411050` / `0x41107c`). Decrypting yields a `0xFFFF`-headed `3072 B` plaintext block with the little-endian BCD firmware version at `+0x008..+0x009` (`0x220C` = `v2.20.C`, `0x2199` = `v2.19.9`).

## 2. Cryptographic Routine (`sub_4e9a58.c`)

`FUN_004e9a58(byte *buf, int len)` is standard **RC4**:
1. Calls `FUN_004e99e8` (KSA over `local_108[256]` using the `DAT_00f08b5e` CPUID key).
2. Loops `i = 1..255 mod 256`, `j = (j + S[i]) mod 256`, swaps `S[i], S[j]`, and XORs `*buf++ ^= S[(S[i] + S[j]) & 0xff]`.

## 3. Next-Gen Two-Block Transfer Map (`sub_41015c.c`, `ShortCMD_X.c`, `btnWriteParamClick.c`)

When reading or writing on Next-Gen hardware:
1. **Block 0 (`PAR` / Global Parameters):**
   - Device transfer address: `0x0000`
   - Size: `DAT_00f08dd4` (commonly `0x0C00` = 3072 B, requested in `ShortCMD_X.c` line 178)
   - Staging buffer in EXE: `0xf09de8` (`0xf08db8` pointer)
   - Write skipped if mask bit `0x20` is set in `param_2`.
2. **Block 1+ (`PROFILE` slot `N`):**
   - Device transfer address: `N * 0x0C00 + DAT_00f08dd4` (`sub_41015c.c` line 182; `ShortCMD_X.c` line 183)
   - Size: fixed **`0x0C00` (3072 bytes)** per profile slot
   - Staging buffer in EXE: **`0xf0c5e8`** (`local_70 = DAT_00f08dd4 + 0xc00` in `btnWriteParamClick.c`)
   - Write skipped if mask bit `0x10` is set in `param_2`.

### Verified Sub-Tables Inside Each `0xC00` Next-Gen Profile Block (`ShortCMD_X.c`, `btnWriteParamClick.c`, `sub_427a48.c`, `sub_428060.c`)

| Relative Offset | Absolute VA | Byte Size | Notes / Destination | Confidence |
| --- | --- | --- | --- | --- |
| `+0x00C` | `0xf0c5f4` | `1` | Profile flags byte; bit `0` sets `DAT_00f08998` | **A** |
| `+0x040..+0x0BF` | — | `0x80` (128 B) | **8 × 8 B Hardware Axis Config (`+0x040`) + 8 × 8 B Calibration (`+0x080`)** (`cfg[0]` DZ byte, `cfg[4]` axis tag `0xB1..`, `cfg[6]` resolution bits) — verified on live `0xFFFF` dumps (`8` axes on Gladiator EVO R & STECS Mini) | **A (HW verified)** |
| `+0x0C0..+0x13F` | — | `0x80` (128 B) | **Hardware Response Curve Table** (`0x80` = 1:1 linear default) | **A (HW verified)** |
| `+0x140..+0x27F` | — | `0x140` (320 B) | **Physical-to-Logical Button Matrix** (`160 × 2 B` slots; `(b0 & 0x80) != 0` active, `logical_btn = (b0 & 0x7F) + 1`: `34` active slots on Gladiator EVO R, `32` on STECS Mini) | **A (HW verified)** |
| `+0x270` | `0xf0c858` | var (6 B/entry) | Encoders / POV-to-Buttons records (`[+0] & 7` mode, `[+4] & 0x7F` base button index) | **A** (layout) / **C** (fields) |
| `+0x2B9..+0x2BF` | `0xf0c8a1..0xf0c8a7` | `7` | Trim / SubShift / Global Shift header (`+0x2B9 >> 1` base btn, `+0x2BB & 1` enable, `+0x2BD` secondary mode) | **A** |
| `+0x2C0` | `0xf0c8a8` | var | HAT / Axis2Btn mapping table (`+0x2C1 >> 1` target button) | **A** |
| `+0x330..+0x3AF` | `0xf09118` | `0x80` (128 B) | **8 × 16-byte Axis Descriptors** (`rec[0] & 0x80` enabled, `rec[1] & 0x0F` MPL, `rec[2] & 0x1F` sensor type) — present in `0xFFFF`-headed `3072 B` NG dumps too | **A (HW verified)** |
| `+0x3B0..+0x3B7` | — | `8` | **Hardware LED Brightness Header** (`0c 40 40 00 ...` on Gladiator EVO R, `0c 7f 7f 00 ...` on STECS Mini) | **A (HW verified)** |
| `+0x3B8..+0x477` | — | `0xC0` (192 B) | **32 × 6-byte Hardware LED Event Table**: `[u24_0, u24_1, u24_2, event_id, param1, led_id_flags]` where `u24` uses the exact 24-bit bitfield in §5 (`event_id`: `0x01`=Zero/Always On, `0x04`=Sys/Cal Fault, `0x0D`=Shift Active, `0x1E`=POV/Ministick Mode, `0x26`=Rotary Mode Dial `param1=1..5`; `led_id = rec[5] & 0x7F`). Verified physical IDs: Gladiator EVO R (`0`=Base Blue, `10`=Grip Top RGB, `11`=Grip Red A1), STECS Mini (`0`=Base Status, `2`=Rotary Mode Dial RGB, `12`=Aux RGB). | **A (HW verified)** |
| `+0x470` | `0xf0ca58` | `stride = 8` | Boolean / Virtual Switch / Axis-to-Button records: `rec[3]` = target button (`0xFF` = unused), `u16_le(rec[5:7]) & 0x7C0` = function code (`!= 0` active; `0x340` multi-step), `rec[5] & 2` = virtual layer, `(rec[6] & 0x78) >> 3` = span | **A** |
| `+0x6C0..+0x7BF` | `0xf0cca8` | `0x100` (256 B) | Auxiliary / Macro table copied via `DAT_00f08ddc = 0x100` ↔ `0xf0f648` | **A** (layout) / **C** (fields) |
| `+0x800..+0x97F` | `0xf0cde8` | `0x180` (384 B) | **128 × 3-byte Physical Button Mapping Table** (`0xf0f2e8`): `opcode = b0 >> 3` (`0` std, `3` logical btn/shift/tempo, `4`/`0x0C` two-slot consuming `idx + 1`), `submode = b0 & 7`, `param = b1 & 0x7F`, `flags = b2` | **A** |
| `+0x9E0..+0xBBF` | `0xf0cfc8` | `0x1E0` (480 B) | Logical / Extended Button function table copied via `DAT_00f08dda = 0x1e0` ↔ `0xf0f468` | **A** (layout) / **C** (fields) |

## 4. Classic Layout Highlights (`ShortCMD_X.c` lines 218–244)

| Relative Offset | Absolute VA | Notes | Confidence |
| --- | --- | --- | --- |
| `+0x002` | `0xf08dea` | Compatibility / device profile signature byte (`DAT_00f08194`) | **A** |
| `+0x00B` | `0xf08df3` | Classic profile flags byte (bit `0` checked after read) | **A** |
| `+0x00E` | `0xf08df6` | Extended flags byte (`(val & 0xc0) != 0` → `DAT_00f08998`) | **A** |
| `+0x010` | `0xf08df8` | Mode byte (`bit 7` selects `'t'` vs `'g'` in `DAT_00f081de`) | **A** |
| `+0x01D` | `0xf08e05` | Active profile byte (`DAT_00dab43c`) | **A** |
| `+0x330..+0x3AF` | `0xf09118` | **8 × 16-byte axis descriptor records** (`byte[+2] & 0x1F` = sensor/source code) | **A** |

## 5. Live LED Test Command (`Test_Leds_Packet_Setup.c` @ `0x423a98` → `ProfileIDChange` @ `0x423954`)

RAM-only (zero flash writes). Disassembled directly from `VKBDevCfg-C.exe` v0.93.89 (`0x423954..0x423a96`):

- **Feature Report Layout (`port/led.py`):**
  - `buf[0]` = `ReportID` (`0x59` on STECS Mini & Gladiator EVO R)
  - `buf[1]` = `0xA5`, `buf[2]` = `0x0A`
  - `buf[3..4]` = `crc16_fast(buf[5 : 5 + count * 3 + 3])` (little-endian; exact length formula `lea (%ebx,%ebx,2),%ecx; add $3,%cx` @ `0x423a42`)
  - `buf[5..6]` = 2-byte nonce (`rand() % 0xFF`)
  - `buf[7]` = `count` (number of packed LED entries, `0..12`)
  - `buf[8..]` = `count` × 4-byte entries `[led_id & 0x7F, u24[7:0], u24[15:8], u24[23:16]]` (up to 12 entries from `0x4d78 + i*6` Classic / `0x4f58 + i*6` NG when `(entry[3] & 0x10) != 0`).
  - **24-bit LED Entry Bitfield** (disassembled from `0x436881..0x43694a` & `LedNTestChange` @ `0x4298bc`, confirmed visually on real Gladiator EVO R + STECS Mini hardware):
    - `u24` bits `0..2`: `r1` (`0..7`), bits `3..5`: `g1` (`0..7`), bits `6..8`: `b1` (`0..7`, MSB in `entry[2]` bit 0)
    - `u24` bits `9..11`: `r2` (`0..7`), bits `12..14`: `g2` (`0..7`), bits `15..17`: `b2` (`0..7`)
    - `u24` bits `18..20`: `led_mode` (`0=off, 1=constant, 2=slow_blink, 3=fast_blink, 4=ultra_fast`)
    - `u24` bits `21..23`: `color_mode` (`0=color1, 1=color2, 2=color1/2, 3=color1+2, 4=color1-2`)

## 6. `.vkb` Firmware Container Header Layout (`0x00..0x4F`, Grade A — Verified across 54 Official VKB Bundles)

Read-only parser implemented in `port/firmware_vkb.py` (FlightDeck never enters bootloader mode or flashes firmware). Verified across all 54 official `.vkb` files in `VKBDevCfg-C_v0.93.89/v2_20_C/`:

| Offset | Size | Field | Observed Examples |
| --- | --- | --- | --- |
| `0x00..0x0A` | `11 B` | ASCII device / MCU family tag | `GLADIATORG4`, `S_TECS G4  `, `NXT MODULE `, `GLADIATOR  `, `Black_Mamba` |
| `0x0B` | `1 B` | Copyright marker | `0xA9` (`©`) |
| `0x0C..0x0F` | `4 B` | Null-terminated vendor tag | `NXT\0` or `VKB\0` |
| `0x10..0x11` | `2 B` | Little-endian BCD firmware version (matches NVRAM `+0x008`) | `0x220C` → `v2.20.C` |
| `0x12..0x1D` | `12 B` | Null-terminated ASCII build date | `Mar 26 2026`, `Jan  9 2026` |
| `0x1E..0x27` | `10 B` | Null-terminated ASCII build time | `23:22:57`, `19:33:43` |
| `0x28..0x4F` | `40 B` | Null-terminated copyright / URL | `(c) Alex Oz 2012 www.vkb-pro.com` |
| `0x50..EOF` | var | Encrypted firmware payload (16-byte aligned) | `82,528 B` (`_Gladiator_EVO_v2_20_C.vkb`), `84,704 B` (`_STECS_Unified_v2_20_C.vkb`) |
