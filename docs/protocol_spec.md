# VKB device protocol (recovered from `VKBDevCfg-C.exe` v0.93.89)

> Reverse-engineering notes toward a native-Linux reimplementation of the
> VKBDevCfg / EnTech Configurator USB HID protocol.
>
> Every statement is tied to an address in
> `VKBDevCfg-C_v0.93.89/VKBDevCfg-C.exe` (image base `0x400000`, `.text`
> `0x401000..0xdb1000`). Evidence: `disasm/text.asm` (objdump),
> `decompiled/*.c` (Ghidra), `tools/crc16.py` (validated reference code).
>
> Confidence legend — **A**: read directly from the disassembly.
> **B**: inferred from argument flow, verify against real hardware.
> **C**: hypothesis / open question.
>
> Sample under analysis (`VKBDevCfg-C_v0.93.89/crc.txt`): 24 024 064 bytes,
> CRC32 `CE2CE2E8`, SHA-256
> `4575BE3DD2946447A6A0190320265FE77A4CF513A20B78B83848D255ECF8F5E6`.


## 1. Transport

* The Win32 HID API is **not** in the import table: the `Hid_jedi` unit
  (`@@Hid_jedi@Initialize` @ `0x4e5a50`) resolves it at run time, and the API
  names are stored as UTF-16 literals (recover with
  `grep -aoP 'H\x00i\x00d\x00D\x00_…'`). Resolved set:
  `HidD_Hello, GetHidGuid, GetPreparsedData, FreePreparsedData, GetAttributes,
  GetProductString, GetManufacturerString, GetSerialNumberString,
  GetIndexedString, GetPhysicalDescriptor, GetConfiguration,
  SetConfiguration, GetNumInputBuffers, SetNumInputBuffers, FlushQueue,
  GetFeature, SetFeature, GetInputReport, SetOutputReport` (+ the full
  `HidP_*` set). `CreateFileW/A` on the device path stores the handle at
  *device-object*`+0xc`; `sub_9de724` @ `0x9de724` is the unplug path:
  `CloseHandle(obj+0xc)`, `obj+0xc = INVALID_HANDLE_VALUE` (`-1`),
  `obj+0x68 = 0`.
* The call sites are indirect through global pointer slots
  (`0xf0777c`, `0xf07780`, `0xf07784`, `0xf07794`, `0xf077b0`, …), e.g.
  `sub_9de7e0` @ `0x9de7e0` = `push len; push buf; push [obj+0xc]; call
  *[0xf07784]` — the buffer+length+handle shape matches
  `HidD_SetFeature`/`HidD_SetOutputReport`, and the app's own log label for
  it is `"CurrentDevice_SetFeature ---"` (`0xdfc79b`) → the block-write
  engine sends **feature reports**.
  `0x9de124`/`0x9de151` (`mov $0x1fc,%edx; call *[0xf07794]`, then a 254-byte
  copy to `obj+0x50`) is instead a lazy *string* getter
  (`HidD_GetProductString`-class), not the poll primitive.
* Device-object global: `DAT_00f08b84`. Every I/O helper first checks
  `obj != 0 && *(uint8_t*)(obj+8) != 0` (validity check `FUN_009ddcc4` @
  `0x9ddcc4`).
* I/O wrappers (all thin, all indirect through a resolved pointer slot):
  * `sub_9de7ac` @ `0x9de7ac` → `push len; push buf; push [obj+0xc]; call
    *[0xf07780]` — called as `write(obj, buffer, length)` (see `0x4e4de8`).
  * `sub_9de7e0` @ `0x9de7e0` → same shape through slot `0xf07784`; used by
    `LongTransferWrite` (`call` @ `0x4e5722`) and by the short-command layer.
  * Both are preceded by the validity check `call 0x9ddcc4` and return `AL`
    (`0` = failure), which is what the engines branch on.
  * `0x9de118` / `0x9de188` (the range Ghidra cut as `FUN_009de13c`) are
    **not** the poll primitive: they lazily fetch a UTF-16 string with a
    `0x1fc`-byte buffer and store `254` chars into `obj+0x50` / `obj+0x54`
    (`HidD_GetProductString`/`GetManufacturerString`-class). The poll/read
    wrapper is reached through a different slot; the read side of the engines
    calls a mid-level helper rather than a `0x9de…` wrapper directly.
  * `0x9de5c8` stores two dwords to `obj+0x98` / `obj+0x9c` and then calls
    `0x9de640` — the report-ID / feature-length configuration pair (see the
    published field names `FEATURE_REPORT_ID` `0xdbaea2` and `FeatureLen`
    `0xdc09c3`).
* Report size (input and output) is the global `DAT_00f0819e`. Engines treat
  it as a byte count **including the leading Report-ID byte**, so
  `usable_chunk = ReportSize - 1`
  (`lea -0x1(%edx),%eax` @ `0x4e4e81`; `sub $0x1,%eax` @ `0x4e4ef5`;
  `lea 0x1(,%edx,1),%esi` @ `0x4e4f74`).
* Firmware/bootloader transfers use a second, larger report size
  `DAT_00f08a5c = 0x3c9` (969), tested against `0x400` at `0x4e4f80/0x4e4f92`,
  with buffer base `0xfbae99` (= `SBUF-1`). Absolute ceiling of one logical
  transfer: `0x41a = 1050` bytes (`cmp $0x41a,%edi` @ `0x4e547a`).
* Per-poll pacing: `Sleep(10)` between polls; poll budgets of 10 iterations
  (`0x4e4ef5`) and a wall-clock timeout of `1000 ms`
  (`GetTickCount` @ `0x4e5098`, `cmp $0x3e8`).

* Pacing/retry knobs are configuration values, not constants: INI keys
  `Read_Delay1` (`0xdabf6d`) and `Read_Delay2` (`0xdabf7e`) feed the read
  loop, and the write loop sleeps via `call 0xda939c` with `push $0x4`
  (`0x4e5775`) or `push [0xf086cd]` (`0x4e5788`).

**Linux mapping:** `hidapi`. The Windows side drives the protocol over
**feature reports** (`HidD_SetFeature` / `HidD_GetFeature` /
`HidD_GetInputReport` — `HidD_SetOutputReport` is also resolved), *not*
`WriteFile`/`ReadFile` on the interrupt endpoint, so the portable equivalent
is `hid_send_feature_report()` / `hid_get_feature_report()` (or
`HIDIOCSETREPORT`/`HIDIOCGETREPORT` on `/dev/hidrawN`) with the report ID
from `FEATURE_REPORT_ID` as byte 0. `ReportSize` comes from the HID report
descriptor (`hid_get_report_descriptor` + `HidP`-equivalent parse, or
`/sys/class/hidraw/…/device/report_descriptor`). Preserve the `chunk =
ReportSize - 1` convention and drain-then-read behaviour.


## 2. Wire state globals

| VA | role | conf |
|---|---|---|
| `0xfbaa80` | short-command frame buffer (§4) | A |
| `0xfbae9a` | `SBUF` – block-transfer payload (TX and RX) | A |
| `0xfbbeac` | `HDR` – 8-byte staging header for block transfers | A |
| `0xf0819e` | `ReportSize` (bytes/report, incl. Report-ID) — A; loaded at open from the capabilities record, `caps[+0x8]` → `0x4156ac` (FeatureReportByteLength) — B | A/B |
| `0xfbbea8` | running byte counter of the running block transfer (not a header offset — that one is `esi`) | B |
| `0xfbbea4` | running byte counter of the block **read**: advanced by the bytes staged (`add %edi,0xfbbea4` @ `0x4e50ad`), tested against the remaining total (`cmp -0x50(%ebp),%edx` / `jl 0x4e4ebd` @ `0x4e50db`–`0x4e50e4`), and used to offset the payload buffer when a chunk is copied (`mov $0xfbae9a,%ecx; add 0xfbbea4,%ecx` @ `0x4e5094`–`0x4e5099`). It sits immediately *before* the staging header, which is why it looks like a header field | A |
| `0xf08192` | device state byte — every command path gates on `== 6` (ready), e.g. `0x404a4c`, `0x40fe13`, `0x41031d`; forced to `0xff` on teardown/error (`0x4113ee`, `0x40e05e`), also compared with `0x64` (`0x4126cb`) | A |
| `0xf08a5c` | `FwReportSize` = `0x3c9` (969) in bootloader/fw mode | A |
| `0xf08a60` | negotiated chunk size for the running transfer | A |
| `0xf08a58` | "CRC tables built" flag (set by `sub_4e94a8` @ `0x4e94a8`) | A |
| `0xe01e58` | CRC-32 table, 256 × `uint32` (built by `sub_4e9468` @ `0x4e9468`) | A |
| `0xf08b84` | pointer to the connected device object | A |
| `0xf0f752`, `0xf0f754`, `0xf0897b` | mode/flag bytes used as the sub-command of some reads | B |

### `HDR` layout (8 bytes, staged at `0xfbbeac`)

Written by `sub_4e5260` @ `0x4e5260` (`0x4e5355`–`0x4e5419`) and by
`sub_4e5514` @ `0x4e5514`:

| Off | bytes | value | evidence |
|---|---|---|---|
| 0 | 1 | `0xa5` marker | `movb $0xa5,0xfbbeac` @ `0x4e53fb`, `0x4e56c5` |
| 1 | 1 | `cmd \| 0x80` (engine A) / `cmd \| 0xc0` (engine B) | `or $0x80,%dl` @ `0x4e5402`; `or $0xc0,%dl` @ `0x4e56c2`; then `mov %dl,0xfbbead` @ `0x4e5408`, `0x4e56cc` |
| 2 | 2 | `size` (LE word) | `mov %bx,0xfbbeae` @ `0x4e5414`; `mov %cx,0xfbbeae` @ `0x4e56d8` (after `sub %di,%cx` @ `0x4e56bf`); zeroed @ `0x4e502a` |
| 4 | 2 | `addr` (LE word, 16-bit address in device space) | `mov %cx,0xfbbeb0` @ `0x4e5420`; `mov %dx,0xfbbeb0` @ `0x4e56e4` |
| 6 | 2 | `crc16` (LE word); written as a real value in engine A (`mov %ax,0xfbbeb2` @ `0x4e5427`) but hard-zeroed in engine B (`movw $0x0,0xfbbeb2` @ `0x4e56f1`) | see left |

The header is exactly **8 bytes**: `0xfbbeb4` is the first byte *after* it
(payload / scratch — `subl $0x1,0xfbbeb4` @ `0x4e5a53` uses it as a dword),
and what this spec calls the *selector* byte is simply `payload[0]`
(`movb $0,0xfbbeb4` = "selector = 0").

Transmitted report = `[Report-ID][HDR][payload][zero padding to ReportSize]`.
The device replies with the same layout: the read engine copies the 8 reply
bytes verbatim into `HDR` **from a literal address** —
`push $0x8; push $0xfbaa81; push $0xfbbeac; call 0xbde264` @
`0x4e4f49`–`0x4e4f55` — and then uses `HDR+2` as a length
(`movzwl 0xfbbeae,%eax` @ `0x4e4f5d`, and again @ `0x4e500f`). The source is
the constant `0xfbaa81`, *not* `0xfbaa80 + esi` like the request side: the
reply header sits at `buffer + 1` always, whatever offset the request used
(**A**). `Config.reply_header_offset` carries that asymmetry.

**Reply marker differs from the request marker.** The read engine validates
the first byte of the *reply* against `0x5A` (nibble-swapped `0xA5`) and logs
`"Read fault - prefix 0x5A error"` (`0xdfc70e`) when it does not match. The
byte it tests is the literal `0xfbaa81` (`mov 0xfbaa81,%al` @ `0x4e4f39`,
`cmp $0x5a,%eax` @ `0x4e4f41`) — `buffer + 1`, the byte right after the
reply's report-ID slot (**A**; an earlier revision left this as "which offset,
confirm on hardware"). The reply's *command* byte, by contrast, is never
looked at: `0xfbbead` (the staged HDR+1) has exactly one writer in the whole
unit — `mov %dl,0xfbbead` @ `0x4e5408`, on the request-building side — and no
reader, and the received byte at `0xfbaa82` is not read anywhere either. The
only validation applied to a reply is the `0x5A` marker and the CRC
(§6 item 2).

## 3. Block-read engine — `sub_4e4e30` @ `0x4e4e30`

Single call site: `0x4e57aa`. Register convention (best effort, **B** — the
unit has no symbol and its locals are reused): the ACK call site leaves
`EAX = size` (`movzwl 0xfbbeae,%eax` @ `0x4e57a0`) and `DL = report ID`
(`mov 0x8(%ebp),%dl` @ `0x4e57a7`), and the entry matches that —
`mov %dl,-0x51(%ebp)` @ `0x4e4e52` saves the report-ID byte that later sets
`esi`, while `mov -0x4(%ebp),%eax` @ `0x4e4e43` → `mov %eax,-0x50(%ebp)` @
`0x4e4e55` seeds the remaining-byte counter from a stack argument. An earlier
revision had `EDX = size`; that is wrong, `DL` is the report ID.

1. `mov $0xffff,%eax` @ `0x4e4e3e` — sentinel; **`0xFFFF` is also the failure
   return value** for the length.
2. `0x4e4e4a`–`0x4e4e54`: `size <= max` else bail; `remaining = size`.
3. `0x4e4e43`–`0x4e4e9a`: locals are initialised — remaining counter
   (`-0x50(%ebp)`), saved report-ID byte (`-0x51(%ebp)`), then
   `cmpb $0x0,-0x51(%ebp)` / `mov $0x1,%si` @ `0x4e4e94`–`0x4e4e9a` sets the
   header offset. An earlier revision of this step read a
   `(ReportSize-1) < remaining` test into `0x4e4e68`–`0x4e4e8c` and claimed the
   opening request goes out with `addr := 0` at `0x4e4e5a`; that was a
   misreading — those addresses hold the Delphi string-locals initialisation
   (`call 0x4047d8` guarded by the `-0x3c(%ebp)` size writes) and `0x4e4e5a` is
   not an instruction boundary. There is **no address special case**: `HDR+4`
   (`0xfbbeb0`) has exactly one writer in this unit (`mov %cx,0xfbbeb0` @
   `0x4e5420`, fed by `-0x44(%ebp)`, itself written once @ `0x4e5267`), so the
   caller's address is repeated unchanged in every request of the transfer and
   the device advances its own pointer (**A**); the only per-chunk variation is
   the size field (`bx = ReportSize − 8 − esi`, clamped to the remaining
   counter @ `0x4e506f`–`0x4e5088`). The first reply is fetched by the
   10 × 10 ms poll loop @ `0x4e4ef5`, its header copied in from the literal
   `0xfbaa81` (`0x4e4f49`–`0x4e4f55`, §2) and its `HDR_reply+2` checked @
   `0x4e4f5d`.
4. `0x4e4f74`–`0x4e4fbd`: chunk negotiation
   `(ReportSize-1) > 0x3ff → (FwReportSize-1) > 0x400 → … > 0x41a → 0x41a`,
   store to `DAT_00f08a60`, read into `SBUF + received`.
5. `0x4e4fc8`–`0x4e50e3`: continuation loop. Each reply header's `+2` field
   is subtracted from the remaining counter (`sub %eax,-0x50(%ebp)` @
   `0x4e500f`); break when it reaches 0 (`je` @ `0x4e503f`). Timeout
   `1000 ms` + `Sleep(10)` between polls.
6. `0x4e50e8`–`0x4e515e`: length bookkeeping — `mov $0xffff,%eax` @
   `0x4e4e3e` is the function's *error/return* sentinel (also the value
   returned on failure), and the size field `0xfbbeae` is zeroed @ `0x4e502a`
   while accumulating.
7. `0x4e5185`–`0x4e51c6`: **CRC check.** `mov 0xfbbeb2,%ax` (the CRC the
   device put in the reply header) then `cmp %ax,%bx` @ `0x4e518b` against
   the CRC just computed by `sub_4e4e00`. On inequality the code formats the
   application's own message at `0xdfc738`,
   `"CRC ERROR!!  read - %04X   calk - %04X"` (`read` = CRC from the device,
   `calk` = calculated; helper `0x4111bc` @ `0x4e51a1`), and
   `sete %al` @ `0x4e51c6` turns "computed == reported" into the boolean
   result that is pushed to the caller. The header CRC is *not* skipped by a
   sentinel value in this path — but note engine B writes `0` there
   (`0x4e56f1`), so a zero CRC field is legal on transfers that use it.
8. `0x4e51b1`–`0x4e51d2`: `rep movsb` `SBUF → dst`, `size` bytes.
9. Returns the payload length in `EAX`; `0xFFFF` on error.
10. **Chunking ceiling.** `0xf08a60` = negotiated read block size
    (`0x4e4eb4`), `0xf08a5c` = same for firmware/OTA reads (`0x4e4ea8`);
    both default to `0x3c9` = **969** (`0x4e4e53`/`0x4e4e59`).
    `0x4e4ef9`–`0x4e4f26`: if `size > block`, the request is truncated to
    `block` for this round trip (`cmpl` @ `0x4e4ef1`, `cmovb` @ `0x4e4f01`,
    `xchg` @ `0x4e4f16`) and the loop repeats — the caller's full `size` is
    satisfied only after several reports. The same clamp also caps `size` at
    `1050` (`0x111`) @ `0x4e4ee9`. So: **request ≤ 969 bytes per report, and
    never more than 1050 bytes in one call.**

### Block-write engine — `sub_4e5514` @ `0x4e5514` ("LongTransferWrite")

The application labels this routine `LongTransferWrite`; the log strings
`"LongTransferWrite Adr:"` (`0xdfc75f`), `"  Size:"` (`0xdfc776`),
`" - Start A:"` (`0xdfc78b`), `"CurrentDevice_SetFeature ---"` (`0xdfc79b`),
`"Cycle Stop"` (`0xdfc7b8`) and `"LongTransferWrite - OK"` (`0xdac5aa`) are
all referenced from it. Prologue argument slots (A): `AL → -0x71(%ebp)`
(command byte), `DX → -0x74(%ebp)`, `CX → -0x76(%ebp)`, total length at
`-0x7a(%ebp)`.

Loop shape (A, `0x4e56b2`–`0x4e582c`):

1. `FillChar(0xfbaa80, 0, 0x41a)` @ `0x4e56a0`–`0x4e56a5` clears the
   transfer buffer (**1050 bytes**, not 128 — the engine keeps a whole image
   window there). `mov 0x8(%ebp),%dl; mov %dl,0xfbaa80` @ `0x4e56ad`–`0x4e56b2`
   puts the engine's first argument in `buffer[0]` — the report-ID byte, most
   likely (the command byte travels inside the header as `cmd|0xc0`), but the
   parameter is never named, so this stays **B**.
2. `mov -0x7a(%ebp),%cx; sub %di,%cx` @ `0x4e56bf` — header size field =
   *remaining* bytes (total minus already sent).
3. `or $0xc0,%dl` @ `0x4e56c2`, then the 8 header bytes
   (`0xa5`, `cmd|0xc0`, size, addr, `crc = 0`) @ `0x4e56c5`–`0x4e56f1` —
   written into the *staging* block `0xfbbeac`–`0xfbbeb3`.
4. The staging block is then copied into the report by helper `0xbde264`
   @ `0x4e5700`, whose arguments are `(dest, source, count)` — confirmed from
   its body: `0xbde27c` compares `edx`/`eax`, then moves FPU dwords read from
   `(%eax)` (= arg 2) into `(%edx)` (= arg 1). The call is
   `Move(dest = 0xfbaa80 + (eax & 0xff), src = 0xfbbeac, count = 8)`. `eax`
   *looks* like the value left by the `FillChar(0xfbaa80, 0, 0x41a)` above,
   which would make `eax & 0xff = 0x80` and put the header at `0xfbab00` —
   but `mov $0x1,%al` @ `0x4e56b0` overwrites the low byte with `1` and
   `and $0xff,%eax` @ `0x4e56df` clears everything above it, so `eax = 1` and
   `add $0xfbaa80,%eax` @ `0x4e56eb` gives **`dest = 0xfbaa81`: the header is
   always at `buffer + 1`**, a fixed skew, not a per-transfer offset (**A**).
   Byte 0 is filled separately by `mov 0x8(%ebp),%dl; mov %dl,0xfbaa80`
   @ `0x4e56ad`–`0x4e56b2` — the engine's first argument, i.e. the report ID,
   which is exactly what the `+ 1` leaves room for (engine A makes the same
   choice conditional on that argument, §8 `0x4e527a`). An earlier revision
   of this step read the `0x80` literally and claimed `buffer + 0x80`; that
   was wrong (`0x80` is `0xfbaa80`'s low byte, never an offset here).
   The transfer itself is `sub_9de7e0(edx = 0xfbaa80, ecx = [0xf0819e])`
   @ `0x4e5717`–`0x4e5722`.
5. If the write wrapper returns `0`: log, `Sleep(4)` @ `0x4e5775`, retry
   counter at `-0x54(%ebp)` (incremented, then `subl $0x2`), error code
   `0x24` (`36`) written to `-0x60(%ebp)` @ `0x4e573c`.
6. On success the engine **reads the reply back with the read engine**:
   `movzwl 0xfbbeae,%eax; mov 0x8(%ebp),%dl; call 0x4e4e30` @
   `0x4e57a0`–`0x4e57aa` — the same command byte, so a write is
   write-report → ACK-read, per chunk.
7. Advance and iterate: `mov 0xfbbeae,%ax; inc %esi; add %ax,%di;
   cmp -0x7a(%ebp),%di; jb …` @ `0x4e57cc`–`0x4e57da` — the device's reply
   size field drives the pointer advance (so the device dictates the actual
   chunk size). On exit `"Cycle Stop"` is logged; error code `0x30` (`48`)
   on the loop-limit path (`0x4e57e2`).
8. `Sleep([0xf086cd])` @ `0x4e5788` is the inter-chunk delay.

**Linux port rule:** implement `block_write(cmd, addr, data)` as
per-chunk `{header(size = remaining, addr = the caller's address — the engines
never advance it, §3 step 3 and `mov %dx,0xfbbeb0` @ `0x4e56e4` fed by the
once-written `-0x78(%ebp)` @ `0x4e5695`), payload} → feature
report`, then `block_read(cmd, …)` for the ACK, advance by the ACK's
`HDR+2` value, and only treat the transfer as done when the accumulated
count reaches the total. Never assume the ACK echoes the requested size.

## 4. Short (register-level) commands — `ShortCMD` @ `0x412494`

Register call: `EAX = owner/form object`, `EDX = word value`, `CL = byte
value`. A separate, *headerless* framing used for one-shot pokes (A):

1. `0x4124a5`–`0x4124e7` — the **command byte is looked up**, not inlined:
   a per-device-class string table (`0xdb06c4` for this form,
   `[owner+0x3cc]` selects the class row) is indexed and the resulting hex
   string is converted by `FUN_004e958c` @ `0x4e958c` (string → integer;
   `0x4e958c` receives the string pointer, `push %edx; call 0x4e958c` @
   `0x4124e0`, result `EAX`, `0` = "no such command" → the frame is not sent).
2. `0x41250a`–`0x41251b` — `FillChar(0xfbaa80, 0x80, 0)`: the 128-byte short
   frame buffer is zeroed first.
3. Frame bytes, written with an incrementing index (`B` = 0,1,2,3,4):

| Off | value | evidence |
|---|---|---|
| `0xfbaa80` | command byte (low byte of the looked-up value) | `0x412522`–`0x412529` |
| `0xfbaa81` | `0xa5` marker | `movb $0xa5,0xfbaa80(%ebx)` @ `0x41252b` |
| `0xfbaa82` | byte parameter (`CL`) | `0x412533`–`0x41253c` |
| `0xfbaa83` | low byte of the word parameter (`EDX`) | `0x41253d`–`0x412546` |
| `0xfbaa84` | high byte of the word parameter | `0x412549`–`0x412552` |

Note the byte order differs from the block header: short frame is
`[cmd][0xa5][b][w_lo][w_hi]`, block header is `[0xa5][cmd\|0xc0][size][addr][crc16][sub]`.
There is **no CRC in the short frame** (A) — hence the reply validation
(`FUN_004e9a58` @ `0x4e9a58`, called as
`push 4; push 0xfbaa81; push 0x78; push 0xfbaa85` @ `0x412578`–`0x412586`)
which only runs when `DAT_00f08192 == 6` **and** `DAT_00f0897b != 0`.

4. Send: `EAX = DAT_00f08b84`, `EDX = 0xfbaa80`, `ECX = ReportSize`,
   `call 0x9de7e0` @ `0x4125a8`. On success, receive into the *same* buffer:
   `EAX = owner`, `EDX = 0xfbaa80`, `CX = ReportSize`, `push 1`,
   `call 0x40fae8` @ `0x4125c1` (the `1` = "expect reply" flag).


### Block-transfer wrappers and observed commands

| wrapper | VA | args (reg call) | observed call sites |
|---|---|---|---|
| `sub_4e5514` | `0x4e5514` | `EAX = cmd`, `EDX = size`, `ECX = addr`, `stack = dst / sub` | `0x411044` (`cmd 0x78`, size from `0xf0f752`), `0x412069` (`cmd 0x59`), `0x41ffbb` (`cmd = [0xf0f754]`, size `0x400`), `0x43aa3e` (`cmd 0x19`, size `0x50`, `addr 0`) |
| `sub_4e5260` | `0x4e5260` | same, stages `cmd \| 0xc0` then calls `sub_4e4e30` | `0x4e57aa` |
| `sub_4e4e30` | `0x4e4e30` | §3 | one caller only |

Concrete command bytes seen in the binary (before the `| 0xc0` / `| 0x80`
decoration): `0x19` (read 0x50 bytes at addr 0 — "read parameter block"),
`0x59`, `0x78`, `0x400`-byte read (profile/axis dump), plus dynamic command
bytes kept in globals `0xf0f752` / `0xf0f754` / `0xf081de` (`0x67` / `0x74`
are assigned in `ShortCMD_X` @ `0x41133c`). `ResetBootloader` composes
`(x & 7) << 8 | 0x17` → command `0x17` with a profile selector in the high
byte (`ShortCMD_X` line 100 / 320).

## 5. Checksums — validated reference implementation

`tools/crc16.py` (run `python3 tools/crc16.py` — all self-tests pass):

* **Packet CRC: CRC-16/MODBUS.** `sub_4e9528` @ `0x4e9528` is the byte step
  (`crc ^= byte`, 8 × `if (crc & 1) crc = (crc >> 1) ^ 0xA001 else crc >>= 1`),
  `sub_4e955c` @ `0x4e955c` is the block loop with **init `0xFFFF`**
  (`mov $0xffff,%eax` @ `0x4e9568`) and no final XOR. Rocksoft parameters:
  poly `0x8005`, init `0xFFFF`, refin/refout = true, xorout `0`,
  check (`"123456789"`) = `0x4B37` — verified.
  Scope: the value at `HDR+6..7` is compared against a CRC computed over the
  **payload** (`SBUF`, `size`) — the header itself is never covered. Engine A
  stores a computed CRC there (`0x4e5427`), engine B stores `0` (`0x4e56f1`),
  so on the wire you must accept a zero header CRC from transfers that use
  engine B rather than treating it as "invalid".
* **Image CRC: CRC-32 (zlib).** `sub_4e9468` @ `0x4e9468` builds the standard
  reflected table (poly `0xEDB88320`) into `0xe01e58`; `sub_4e94a8` @
  `0x4e94a8` is the one-time initialiser guarded by `DAT_00f08a58`. Used for
  firmware-image integrity (compared against a value read from the device in
  `ShortCMD_X` line 143), not per-packet framing. Matches `zlib.crc32`.

## 6. Porting plan (Linux) and open questions

Proposed module layout:

```
config        VID/PID-or-path, report IDs, report sizes, chunk size,
              Read_Delay1/2, PartialWriteMask (§10) — nothing hardcoded
hid_link      open/vid-pid match, send_feature_report, get_feature_report,
              get_input_report, drain-then-read, ReportSize from descriptor
frame         HDR pack/parse (A5 | cmd|C0 | size | addr | crc16) + 0x5A
              reply-marker check
block_read    port of sub_4e4e30  (§3)  — chunking + continuation + CRC
block_write   port of sub_4e5514 (§3)  — chunk loop + per-chunk ACK read
short_cmd     port of ShortCMD (§4) — 5-byte frame at 0xfbaa80
crc           tools/crc16.py verbatim (crc16 = MODBUS, crc32 = zlib)
```

**UI policy (decided 2026-11-29): the port does not have to copy the reference
app's GUI.** `dfm_text/`, `resources/*.bin` and `ui_spec.txt` are *evidence* for
the protocol — they pin which value maps to which bit and which INI key holds it —
not a layout to reproduce. A front end of our own may regroup, rename, re-order
and re-skin anything a form shows (panels, tab order, button pairs, captions,
including typographer accidents like the doubled space in `External  Devices`).
What must stay faithful is what the transfer path does with those values: the mask
widths (8 classic / 16 next-gen, §10.1), the bit→section mapping (§10.3), the
enable + right-Alt/right-Ctrl gate (§10.2), the INI key names and their fallback
literals (§10.1), and the two ACK pairs (`5A A5` / `55 A5`, §10.2). The front end
written under this policy is the stdlib CLI in `port/cli.py` (see §7): it exposes
only what the port can honour — the link, the two block engines, the short-frame
path and the section masks — and deliberately offers no profile / curve / button /
LED editing, because nothing in the port decodes that content yet and a button for
it would be a lie.

Open questions to settle with a real device (all **C**):

1. Report ID byte: the *length* is no longer an open question (it comes from
   the device's own report descriptor — see §8), but the ID is
   configuration-driven: `FEATURE_REPORT_ID` is a published field name
   (`0xdbaea2`) set from the profile INI together with `FeatureLen`
   (`0xdc09c3`), stored via `0x9de5c8` → `obj+0x98` / `obj+0x9c`, and the DFM
   panel defaults are `ReportID = 0`, `Input_ID = 1` (§10). Capture one live
   report (`hidrd`/`usbmon`/`hidapitester`) to learn the actual IDs before
   hard-coding. The **direction is settled (A)**: the block engines fetch the
   answer through `sub_9de7ac` = `HidD_GetFeature` and send through
   `sub_9de7e0` = `HidD_SetFeature` (§9), and the
   `HidD_GetInputReport`/`HidD_SetOutputReport` wrappers are never called.
   What a capture still has to tell us is the *numeric* IDs: statically the
   layout now points one way, because both engines keep byte 0 for the report
   ID (engine B writes its first argument there @ `0x4e56b2`, engine A skips
   the slot only when that argument is `0`, §8) and put the header at
   `buffer + 1` — so `0xA5`/`0x5A` are the first *payload* byte, not the
   report ID, and the app's buffer already matches the `HidD_SetFeature`
   convention (§3 step 4). `hid_link.Config.report_id_mode` keeps the choice
   explicit until a capture confirms it. Two things narrow it without
   hardware: the *request* offset is not a free parameter but
   `esi = (report_id != 0)` (§8, `0x4e4e94`–`0x4e4e9a`,
   `0x4e527a`–`0x4e5280`), and the *reply* header is always read at
   `buffer + 1` (§3). A profile that passes `report_id = 0` therefore puts the
   `0xA5` marker in the report-ID slot — under `HidD_SetFeature` that means
   report ID `0xA5`. Which of the two forms the shipped profiles use remains
   the capture question (B).
   **Live descriptor check (2026-12-22, Gladiator EVO R `231d:0200` + STECS Mini `231d:012b`) — A:**
   Both physical controllers expose the identical 313-byte HID report descriptor:
   - **Feature Report ID = `0x59` (`89`)**, payload = **`128` bytes** (**`129` bytes including Report-ID byte**), matching the literal `0x59` in `decompiled/sub_411e40.c` line 92.
   - Input Report IDs: `1`, `8`, `11`, `12` (`63` B payload / `64` B with RID); Output Report ID: `88` (`0x58`, `63` B payload / `64` B with RID).
   - Read-only `GET_FEATURE(0x59, 129)` on `/dev/hidraw21` (EVO R) returns 129 bytes (`59 00 00 … 00`) when idle — confirming `drain()` must bound reads and stop on all-zero payloads. A 10-poll tap (`monitor --polls 10 --max-ms 1000 --tap captures/evo_r_idle.jsonl`) analysed cleanly as `0 sent, 10 received, 0 empty poll(s)` (`blank x10`, first reply `5 ms`).
   - Live `evdev` check on both controllers confirms identical **79-button** numbering: `288..303` → `1..16` and `704..766` → `17..79` (`min=1, max=79, unique=79`).

2. **Closed for the reply side (A); still open for the device (B).** The
   `| 0x80` (engine A `sub_4e5260`) vs `| 0xc0` (engine B `sub_4e5514`)
   decoration is *request-side only*: in the read engine the staged command
   byte `0xfbbead` is written once (`mov %dl,0xfbbead` @ `0x4e5408`) and never
   read, the received command byte at `0xfbaa82` is never read either, and the
   only check on a reply is `cmp $0x5a,%eax` @ `0x4e4f41` plus the CRC. So a
   port may accept any value there; what bits 6/7 mean to the *device* is not
   derivable statically.
3. Semantics of the first payload byte (the selector written at `0xfbbeb4`,
   observed `0`, `[0xf0f752]`, `[0xf0f754]`) per command.
4. **Half closed (A).** Host-side the address field is inert: each engine writes
   `HDR+4` exactly once per transfer from a once-written local (engine A
   `0x4e5267` → `0x4e5420`, engine B `0x4e5695` → `0x4e56e4`), while the
   counters that *do* move are plainly byte units — engine B's `di` is
   incremented by the reply's `HDR+2` (`add %ax,%di` @ `0x4e57d3`) and
   subtracted straight from the size field (`sub %di,%cx` @ `0x4e56bf`). The
   host therefore never rescales or advances `HDR+4`; whether the device
   interprets it as a byte or word offset is invisible to the host and remains
   a capture question (B). The port keeps both shapes selectable
   (`Config.advance_addr_per_chunk`, default `False` = what the binary does).
5. The command byte of the short framing is resolved at run time from
   Unicode-string records (global record `0xdb06c4` for `ShortCMD`,
   `0xdb0468` for `ShortCMD_X`, plus the per-device row at
   `[owner+0x3cc]`); those slots are zero in the image and filled at
   start-up, so the *static* command table is not in `.rdata`. Only three
   command mnemonics appear as literals — `cmd_Partial_Write` (`0xdac636`),
   `cmd_READ_CPUID` (in the log template `** CMD[cmd_READ_CPUID] :` at
   `0xdac689`) and `BootloaderCMD` (`0xdac7e7`) — so the table is
   profile-driven. Recover the rest by tracing the initialiser (call sites
   that assign to `0xdb06c4`) or by watching a live session
   (`hidrd`/`usbmon`) and correlating with the parsed hex values. The
   block-list command of §10.2 is an instance of the problem: its *parameters*
   are pinned (`CL = 0x55` with `EDX = mask16` @ `0x410b7c`;
   `EDX = (mask8 << 8) | 0x14` @ `0x410bfe`) but its command byte is read from
   the `0xdb06c4` / `0xdb0690` records at run time, which are zero in the image,
   so the port accepts it as `cmd=` and leaves it unset.
   **The static route is now closed — re-checked 2026-11-29 so nobody re-mines
   it:** an exhaustive string scan finds no table to recover. `strings -e l`
   (UTF-16) over the whole EXE yields **zero** `cmd_*` literals; `strings -e s`
   yields only `cmd_Partial_Write`, twice, at file `0x9abc36`/`0x9abc48`
   (= VA `0xdac636`), and `tools/pe_read.py` there shows a log label rather than a
   table row (`cmd_Partial_Write\0cmd_Partial_Write Fault\0btnRea…`), while the
   `cmd_READ_CPUID` hit at `0xdac689` is the log template
   ` ** CMD[cmd_READ_CPUID] :`. The numbers therefore come from
   `zconfig.ini` / `zconfig_GNX_profiles.ini` (named at `0xdaba96` / `0xdac4c3`) or
   from the wire, and neither file is in this repo. Item 5 is an artifact question
   and a capture question, which is what `python3 -m port analyse` and
   `docs/capture_checklist.md` exist to answer.
   **Resolved for `[Device] Type=6` (VKB NJoy32) — 2026-12-23 (A):**
   The real Windows `zconfig.ini` (`VKBDevCfg-C_v0.93.89/zconfig.ini`) confirmed
   `[Device] Type=6`, `VID=231D`, `PID=012B`, `Version=2199`, `CurrentProfileN=0`,
   `[Misc] Read_Delay1=0`, `Read_Delay2=0`, `[User] PartialWrite=0`,
   `PartialCalibration=0`. Tracing `DAT_00f08192 == 6` in
   `decompiled/sub_415600.c:2115-2122` yields the hardcoded NJoy32 command table:
   - `DAT_00f0f74d = 0x02` — `cmd_READ_PARAM` (`ReadParam` `0xC00`/`0x400`, `ShortCMD_X.c:132,182`)
   - `DAT_00f0f74e = 0x03` — `cmd_READ_PARAM_ALT`
   - `DAT_00f0f74f = 0x04` — `cmd_WRITE_PARAM`
   - `DAT_00f0f750 = 0x05` — `cmd_WRITE_PARAM_ALT`
   - `DAT_00f0f754 = 0x06` — `cmd_READ_400`
   - `DAT_00f0f755 = 0x07` — `cmd_WRITE_400`
   - `DAT_00f0f752 = 0x0B` — `cmd_READ_CPUID` (`0x78` = 120 B @ addr 0, `ReadCPUID_N_times.c:90`)
   And `decompiled/sub_4e5514.c:71-101` + `decompiled/sub_4e4e30.c:40-100` confirm
   the exact read framing (`port.block_io.njoy32_read_block`): ONE `SET_FEATURE`
   with `flags=0xC0` (`cmd | 0xC0`, `crc=0`), reply header (`0x5A`) + up to 120 B
   payload on the first 129-byte report, **raw continuation packets (no header,
   128 B/packet)** thereafter, and full-payload `CRC-16/MODBUS` in the first
   reply header.
   **Live hardware verification (2026-12-23, strictly read-only, zero writes) — A:**
   Both physical controllers answered both verified NJoy32 `Type=6` read commands
   on the first try with exact `CRC-16/MODBUS` matches (`crc_ok=True`):
   - **Probe #1 — `cmd_READ_CPUID` (`0x0B`, `size=0x78` = 120 B @ addr 0):**
     - STECS Mini (`/dev/hidraw21`, `231d:012b`): `marker=0x5a`, `cmd_raw=0xcb`, `120 B`, `crc16=0x4c77`, **`crc_ok=True`**, `119/120` nonzero (raw CPUID redacted).
     - Gladiator EVO R (`/dev/hidraw20`, `231d:0200`): `marker=0x5a`, `cmd_raw=0xcb`, `120 B`, `crc16=0x1fc1`, **`crc_ok=True`**, `120/120` nonzero (raw CPUID redacted).
   - **Probe #2 — `cmd_READ_PARAM` (`0x02`, `size=0x0C00` = 3072 B @ addr 0):**
     - STECS Mini (`/dev/hidraw21`): `1` sub-block, `marker=0x5a`, `cmd_raw=0xc2`, `3072 B`, `crc_hdr=crc_calc=0xfc06`, **`crc_ok=True`**, `256/256` unique bytes (`zeros=19`, `0xff=14` — consistent with wire-level `SYS_Encode` RC4 encryption, `sub_411e40.c:128-132`).
     - Gladiator EVO R (`/dev/hidraw20`): `1` sub-block, `marker=0x5a`, `cmd_raw=0xc2`, `3072 B`, `crc_hdr=crc_calc=0x20e1`, **`crc_ok=True`**, `256/256` unique bytes (`zeros=12`, `0xff=13` — likewise encrypted on the wire).
   - **`SYS_Encode` RC4 key derivation verified (2026-12-23, `port.nvram.derive_njoy32_rc4_key`) — A:**
     - From `VKBDevCfg-C.exe` `ReadCPUID_N_times` (`DAT_00dab588` + `0x411050` `dw3 >>= 3` + `0x41107c` `dw1 = 0x4e8d6cd2`): 13-byte master key decrypts `cpuid_120[0x58:0x68]` via RC4 (`FUN_004e9a58`) to produce the 15-byte per-device key (`dev_key_16[:15]`).
     - Decrypting the live 3072 B dumps yields clean plaintext with `0xFFFF` header magic and LE16 firmware version at `+0x008`:
       - **STECS Mini**: **`v2.19.9 (0x2199)`**, `2193/3072` zero bytes (`~71%`), `98/256` unique bytes (`0x040..0x0BF` axes, `0x0C0..0x10B` curves, `0x140..0x30B` button slots).
       - **Gladiator EVO R**: **`v2.20.C (0x220c)`**, `2241/3072` zero bytes (`~73%`), `105/256` unique bytes (matching structure).
     - Raw CPUID bytes and derived per-device RC4 keys are kept strictly in memory and never logged or committed.
6. **Closed (A).** `0xf07780` = `HidD_GetFeature` and `0xf07784` =
   `HidD_SetFeature` — the slot loader resolved both names, and
   `HidD_GetInputReport` / `HidD_SetOutputReport` (slots `0xf077a8` /
   `0xf077ac`) have **zero** call sites, so the reply is a feature report on
   the same handle. `hid_link.py` therefore maps to
   `hid_get_feature_report` / `hid_send_feature_report` (§9).

**How these get closed (added 2026-11-29).** Items 1, 2 (device side), 3, 4 and 5
all need the same thing: one logged session with a real device, plus the two
`zconfig*.ini` files from a Windows install. The tooling for that is in §7 —
`--tap FILE` records any verb's traffic, `analyse FILE` prints an answer per item
(or "no evidence"), and `--from-capture FILE` replays the recording as a device
double so the settings can be checked against real framing without hardware.
`docs/capture_checklist.md` is the collection recipe: which files to copy, the
`udev` rule, the probes to run in what order, and what each probe buys.


## 7. Tooling notes (repo)

* **The reference GUI cannot run on the Linux analysis box** (checked, so nobody
  re-litigates it): `VKBDevCfg-C.exe` is `PE3 / i386`, subsystem `GUI`
  (opt-header `+0x44` = 2), 24 024 064 bytes, build stamp `1768756220`,
  `DllCharacteristics = 0` and an empty `BASERELOC` directory (fixed base
  `0x400000`, no ASLR/DEP opt-in), empty `SECURITY` directory (unsigned →
  SmartScreen prompt on first Windows run), and **no embedded manifest** (zero
  hits for `requestedExecutionLevel` / `asInvoker` / `requireAdministrator` /
  `dpiAware` in the whole image), so on Windows it starts *unelevated* and not
  DPI-aware. Locally there is no `wine`, no qemu/binfmt, so nothing can load it;
  Fedora 44 does package `wine` 11.0 for both arches, so a throwaway
  `WINEPREFIX` would show the panels — but with no `0x007E`/`0x05A4` device
  attached it opens in its "no device" state, and Wine's HID path is not a
  substitute for a real capture: §6 items 1 and 3 stay hardware-blocked.
* Section mapping for raw dumps: `.text` is at `VMA 0x401000` / `RAW 0x600`
  with `rawsize == vsize`, so **file offset = VA − `0x400A00`** for the whole
  code section. `tools/dump_strings.py EXE LO HI [minlen]` takes *raw* hex
  offsets, not VAs (e.g. VA `0xdb0600` → `0x9bfc00`).
* `tools/sec_strings.py EXE START_VA END_VA [minlen]` — like `dump_strings.py`
  but takes **virtual addresses** and walks only the section containing them
  (validated: `sec_strings.py … 0xdac500 0xdac700` yields
  `0xdac5aa LongTransferWrite - OK`). Useful for dumping the log-string block
  that names the protocol routines.
* UTF-16 literals (`HidD_*` API names, `HID.dll`, dialog captions) are **not**
  found by `dump_strings.py`; use `strings -t x -e l EXE | grep …` (file
  offsets, not VAs). `strings -e s -e l` covers both encodings at once.
* `tools/crc16.py` — validated CRC-16/MODBUS + CRC-32 reference; the
  `__main__` block now asserts the MODBUS check value `0x4B37`, verifies the
  table-driven variant equals the bit loop, and confirms `crc32_image` ==
  `zlib.crc32`. Run `python3 tools/crc16.py` (prints `OK`).
* `tools/annotate_asm.py EXE TEXT_ASM START_VA END_VA` — prints the objdump
  lines in a VA range and appends `;; "literal"` for every `$0x……` immediate
  that lands on a printable NUL-terminated string in a mapped section
  (Delphi passes literals as `mov $addr,%eax`).
* `tools/fn_extract.py EXE TEXT_ASM METHOD_MAP START_VA [END_VA|-n LINES]` —
  one method, with literal addresses, call targets resolved to RTTI method
  names, and immediates that look like command bytes / report IDs.
* `tools/call_sites.py EXE METHOD_MAP TARGET_VA …` — every call to a target
  (incl. `E8 rel32` and thunks), attributed to the owning method.
* `tools/xref.py EXE TEXT_ASM METHOD_MAP SUBSTRING …` — literal → its `.data`
  pointer slots → the code that loads them.
* `tools/callx.py` reads `method_map.json` as `{name: {type: …, VA: …}}` —
  regenerate with `tools/pe_symbols.py` if it looks empty; the current
* `tools/pe_read.py EXE VA [VA …]` — hex + ANSI + UTF-16 decode at a **virtual**
  address (resolves the containing section itself); `--dwords START END` dumps a
  pointer table. Prints `<not in file>` for BSS addresses, which is how the
  late-bound slots were identified as runtime-only.
* `tools/slot_loader.py EXE TEXT_ASM [START END]` — recovers the late-bound
  API table: scans `text.asm` for the `mov $nameVA,%edx / call <resolver> /
  mov %eax,BSS` triples, then walks the `.data` slot block and prints
  slot → BSS dword → API name (see §9, §11.2).

  `method_map.json` only contains the exported (`@@Unit@Initialize` etc. and
  VCL method) symbols, so internal protocol helpers show up as `sub_…`.
* `symbols.json` holds the 6387 exports with VAs + `units` histogram; the
  protocol unit boundaries are visible from the `@@Unit@Initialize` chain:
  `Local_` `0x4e2754`, `Directinput` `0x4e4524`, **`Hid_jedi` `0x4e5a50`**,
  `Led` `0x4e5e5c`, `Makedefault` `0x4e5ee4`, `Misc` `0x4eace8`,
  `Multimedia` `0x4ec080`; the device-command unit is `Devreader`
  (`@@Devreader@Initialize` `0x44e318`, `Finalize` `0x44e330`).
* `python3 -m port` (`port/cli.py`, entry point `port/__main__.py`) — the front
  end, stdlib only. Every settings flag reuses its §10.1 INI key name
  (`--partial-write` ↔ `PartialWrite`, `--partial-mask` ↔ `PartialWriteMask`,
  `--partial-mask-ng` ↔ `PartialWriteMaskNG`, …) and `--print-config` prints the
  resolved settings back as those same `key=value` lines, so an INI reader/writer
  can be wired in later without renaming anything. Settings are **global** — they
  go before the verb:

      python3 -m port --help
      python3 -m port --print-config mask
      python3 -m port --mock --ng --force-keys --partial-settle-ms 0 mask --on Curves --on Buttons --send
      python3 -m port --mock --partial-write --partial-mask 3F --partial-settle-ms 0 partial
      python3 -m port --partial-write --partial-mask 3F partial --dry-run   # prints the frame
      python3 -m port --vid 0x007e --pid 0x05a4 read 0x0f 0 64 --out dump.bin
      python3 -m port --mock write 0x0f blob.bin
      python3 -m port --mock short 0x12 --word 0x2211
      python3 -m port --mock monitor --cmd 0x12 --word 0x2211 --polls 1 --interval-ms 0
      python3 -m port --mock --tap captures/read.jsonl read 0x0f 0x0f 64
      python3 -m port analyse captures/read.jsonl --frames
      python3 -m port --from-capture captures/read.jsonl read 0x0f 0x0f 64 --out copy.bin
      python3 -m port --mock backup 0x0f 0x0f 64 --out captures/region.bin
      python3 -m port --mock restore 0x10 captures/region.bin
      python3 -m port --mock diff 0x0f 0x0f 64 --file captures/region.bin

  It refuses what the wire cannot carry: asking for bit 8 or above without `--ng`
  is an error, because the classic builder masks the upper half off
  (`and $0xff` @ `0x410bee`) and only the next-gen word at `0xf086e4` keeps it. A
  label naming two bits (`External  Devices` → 10 and 14) sets both and says so,
  since the .dfm repeats those captions but the bits stay separate switches
  (§10.3). The calibration mask gets box numbers, not section names, because
  TFORM18 has no captions (`#1`…`#8`). `--mock` runs every verb against
  `port/mock.py`, so the tool is demoable and testable without hardware; `scan` is
  the only verb that needs `hidapi` (`python3 -m pip install hidapi`, or the
  distro package if `pip` itself is missing). Section command bytes still have to
  be supplied by hand (`--partial-cmd`, and the `cmd` argument of `read`/`write`)
  — but `analyse` of a capture prints exactly those numbers back (§6 item 5), and
  `docs/capture_checklist.md` is the recipe for producing one.
  `write`, `restore`, `partial`, `mask --send`, `short` and `monitor --cmd` refuse
  to touch a real device without `--yes`: they exit 2 *before* any `hidapi` call
  (pinned by a test that passes `--vid/--pid` and asserts no `hid` import is even
  attempted). Against `--mock` or `--from-capture` they run freely, which is what
  keeps them testable. `backup` writes a payload plus a `.json` manifest holding its
  `sha256`/`crc32` and the address it came from, `restore` takes the address back
  out of that manifest, and `diff` compares a device region against a file and
  points at the first differing byte. There is deliberately no automatic read-back
  verify: engine A repeats the caller's address and the device advances its own
  pointer (§3 step 3, §6 item 4), so a second read is not a second copy of the same
  bytes until a capture settles what `HDR+4` means — `diff` does that on purpose,
  once.
* `port/capture.py` + `port/replay.py` — the capture kit, i.e. how the open
  questions of §6 are meant to get closed. `--tap FILE` wraps whatever link a verb
  opens (`TappingLink`) and writes JSON Lines: a header record with the argv and the
  resolved geometry, then one record per feature report *including the empty polls*,
  because the poll cadence is what pins the `Read_Delay1/2` tuning of §10. Flushing
  per line means a Ctrl-C still leaves a readable file. `analyse` classifies every
  frame — a §4 section-list request (both forms, before the header scan, for the
  same reason `MockLink._partial_mask_of` does), the two §10.2 ACK pairs, a §3
  transfer header with its payload-only CRC checked, a §4-style reply, a raw short
  frame — then prints, item by item, what the session settles: byte 0 of every
  request and where the reply header actually sits (item 1), request-vs-reply
  `HDR+1` decoration (item 2), the selector bytes per command (item 3), whether
  `HDR+4` repeats or walks and by how much against the device's own size fields
  (item 4), and the command bytes with their parameters — the table item 5 says is
  not in the image. Where a capture carries no such frame it prints "no evidence"
  instead of guessing, and a reply whose `size` field cannot be covered by the
  report is called `short-reply` rather than a header, because the 0x5A at +1 is
  what both forms are validated by.
  `port/replay.py` turns a capture into a device double (`ReplayLink`, same four
  methods as `HidLink`/`MockLink`) driven as an ordered tx/rx **tape**: the read
  engine posts two requests before the first answer arrives (§3 step 4), so
  "request + the replies that follow it" is not a safe grouping. Matching is
  positional, and a request that was never recorded is refused rather than answered
  with an invented reply (`strict=False` skips ahead instead, and still records the
  divergence). This is what makes a recorded session a fixture: the mock proves the
  port speaks the framing the spec proves; a replay proves it survives the framing a
  real device uses.
* `tests/test_port.py` — the protocol self-test: 44 `unittest` cases over
  `port/` (CRC vectors, header pack/parse round-trips, and both block engines
  driven against `port/mock.py`, which emulates the firmware's reply framing,
  chunking, CRC and error replies). No device and no `hidapi` needed:
  `python3 -m unittest discover -s tests -t .` or `python3 tests/test_port.py`
  (`tests/__init__.py` has to exist or `discover -s tests` silently collects
  nothing on Python 3.14).
  Running it is what caught the `buf[0]` defect — byte 0 must carry the report
  ID, not `cmd & 0xFF`, exactly the slot the engines leave empty by putting the
  header at `buffer + 1` (§3 step 4, §8) — plus the mock's over-long payload
  copy when `buffer_bytes` is smaller than the header's `size` field claims.
  The fixed-reply-offset tests also pin the §3/§8 asymmetry (a request built
  with `header_offset = 0` still has its reply parsed at
  `reply_header_offset = 1`, because the engine hard-codes `0xfbaa81`) and the
  §6 item 2 result (a reply whose HDR+1 decoration differs from the request is
  accepted, since nothing reads it). The constant-address cases pin §6 item 4:
  every request of a transfer repeats `HDR+4` and the mock device advances its
  own pointer (`MockLink.auto_advance`, the default), while the older
  running-address reading stays available behind `advance_addr_per_chunk`.
  `PartialMaskTest` pins §10.2: an all-ones or disabled mask puts nothing on the
  wire, both block-list byte maps, the swapped `5A A5` ACK probe, the 5-poll
  budget and the log-only fault branch (`MockLink(partial_ack=False)`).
* `tests/test_cli.py` — 30 cases over the front end, no device and no `hidapi`:
  label→bit selection (including one caption naming two bits and the
  space-collapsed match on `External  Devices`), the width refusal for bits 8-15
  without `--ng`, the calibration mask keeping box numbers instead of leaking
  section names, the `FF`/`FFFF` all-ones no-op, both §10.2 frame layouts as
  printed by `partial --dry-run` (`2a a5 5a 14 3f` and `2a a5 55 34 12`), the
  disabled gate, `read`/`write`/`short` driven against the mock, and the capture
  verbs end to end: `--tap` → `analyse` (prose and `--json`), `--from-capture`
  returning byte-identical payload to a live mock read, `backup`/`restore`/`diff`
  against a manifest, `monitor`'s probe line, and the `--yes` gate — asserted as
  exit 2 with no `hid` string anywhere, which is what proves the refusal happens
  before the device is opened rather than inside `hidapi`.
* `tests/test_capture.py` — 16 cases for the kit: the format round-trips
  (including empty polls and the `rc` of each `SetFeature`), a wrong version or a
  foreign file is a `CaptureError` not a traceback, the classification cases the
  spec calls ambiguous (a classic section-list frame is read as a mask, not as a
  `0x3F` transfer size; a reply whose `size` cannot fit the report is
  `short-reply`, while one whose params *look* like a plausible size stays
  `header` — the honest "undecided"), a frame that ends mid-header being
  `truncated` rather than a guess, that the tap records polls but not the
  pre-command drain, the per-item findings over a mocked read/partial/write
  session, and the replay contract: a recorded read replays byte-for-byte, a
  request that was never recorded is refused in strict mode and skipped-to in
  lenient mode, and a capture with no request at all raises `ReplayError`.

## 8. Frame-assembly note (what actually goes on the wire)

Both engines stage the 8-byte header at `0xfbbeac`, then `Move()` it into the
transfer buffer `0xfbaa80` (1050 bytes, cleared per transfer) immediately
before the HID write. The copy helper `0xbde264` takes
`(dest, source, count)` — verified from its body at `0xbde27c`, which
compares `edx`/`eax` and then moves FPU dwords **from `(%eax)` (arg 2) into
`(%edx)` (arg 1)**.

The header position inside the report is a runtime parameter, and it is the
**report-ID flag**:

* Engine A, `0x4e527a`–`0x4e5280`: `cmpb $0x0,0x8(%ebp)` →
  `esi = (arg1 != 0) ? 1 : 0`. Header is copied to `0xfbaa80 + esi`
  (`movzwl %si,%eax; add $0xfbaa80,%eax; push %eax` @ `0x4e542d`–`0x4e5436`),
  payload to `0xfbaa80 + esi + 8` (`lea 0x8(%esi),%eax; add $0xfbaa80,%eax`
  @ `0x4e544a`, `0x4e5486`), payload source being `SBUF (0xfbae9a) + sent`
  (`0x4e547a`–`0x4e5480`). The same rule is computed a second time from a
  local flag — `xor %esi,%esi` @ `0x4e4e62`, then
  `cmpb $0x0,-0x51(%ebp)` / `je` / `mov $0x1,%si` @
  `0x4e4e94`–`0x4e4e9a` — and the report ID itself is only stored in byte 0
  when it is non-zero (`cmpb $0x0,0x8(%ebp)` / `mov %cl,0xfbaa80` @
  `0x4e53d3`–`0x4e53dc`). The **reply** side ignores `esi` completely: the
  received header is read from the literal `0xfbaa81` (`mov 0xfbaa81,%al` @
  `0x4e4f39`, `push $0xfbaa81` @ `0x4e4f4b`), so replies are always parsed at
  `buffer + 1`.
* Engine B, `0x4e56b0` (`mov $0x1,%al`) then `and $0xff,%eax;
  add $0xfbaa80,%eax` @ `0x4e56df`–`0x4e56eb` → header dest is always
  `0xfbaa80 + 1`, and `mov 0x8(%ebp),%dl; mov %dl,0xfbaa80` @
  `0x4e56ad`–`0x4e56b2` puts the report ID in byte 0.
* The running byte counter for the read loop lives at `0xfbbea8`
  (`mov %eax,0xfbbea8` @ `0x4e5286`, `add %eax,0xfbbea8` @ `0x4e5496`) — do
  not confuse it with the header offset `esi`.

Consequently the on-the-wire report is unambiguous (**A**):

```
byte 0        : Report ID  (present only when the engine was told to use one;
                            engine B always writes it, engine A takes a flag)
byte 1        : 0xA5
byte 2        : cmd | 0x80 (engine A)  /  cmd | 0xC0 (engine B)
bytes 3-4     : payload length, LE
bytes 5-6     : device-space address, LE
bytes 7-8     : crc16_modbus(payload), LE   (0 in engine-B transfers)
bytes 9..     : payload, payload[0] often a selector/sub-command
padded with   : zeros up to ReportSize
```

`ReportSize` (global `0xf0819e`) is loaded once at open time from the HID
capabilities: `sub_9de0ec` zeroes a 64-byte `HIDP_CAPS`-shaped record, gets
the preparsed-data pointer (`call 0x9de0b8`, object in `EAX`) and calls slot
`0xf077b0`; the caller then stores `caps[+0x8]` →
`movzwl 0x8(%edx),%ecx; mov %ecx,0xf0819e` @ `0x4156ac`–`0x4156b0`. Under the
`HIDP_CAPS` layout `+0x8` is **FeatureReportByteLength** (**B**: the struct is
unnamed; the offset, the `HidP_GetCaps` name in the wrapper list and the use as
a report length all agree), and it **includes** the report-ID byte, since
engine A computes the usable payload as
`ReportSize − 8 − esi(report-ID flag)` (`mov 0xf0819e,%bx; sub $0x8,%bx;
sub %si,%bx` @ `0x4e543c`–`0x4e544d`).

So a Linux port must read the report length from the HID report descriptor
(`hid_get_report_descriptor` / `GET_REPORT_DESCRIPTOR` → feature length) or
accept it as a parameter — never hardcode it. The RX path stays unambiguous:
the reply header is copied verbatim into `0xfbbeac` and its length is read
from `HDR+2`.

Two code shapes in that neighbourhood were previously conflated with a
"shifted header"; they are unrelated to framing:

* `0x4e4de8`–`0x4e4e07` is a **thin report-transfer wrapper**: it loads the
  device object from `0xf08b84`, returns false when the object or
  `[obj+0x8]` is null, zero-extends a **word** length taken from `DX`,
  permutes to `EAX = obj`, `EDX = buffer`, `ECX = len` and tail-calls
  `0x9de7ac` (the slot-`0xf07780` wrapper of §9). Callers use it as
  `transfer(buffer = EAX, len = [0xf0819e]) → bool`, e.g.
  `mov $0xfbaa80,%eax; mov 0xf0819e,%dx; call 0x4e4de8` @
  `0x40fe20`–`0x40fe2c`.
* The loop tail at `0x4e4d98`–`0x4e4dd2` is *not* a buffer copy: it calls
  `0x4e4704` twice per iteration, and `0x4e4704` dispatches to methods
  `0x8ecdbc` / `0x8eced8` / `0x8ecf10` of the stream object at `[obj+0x44]`
  (byte / word / block emit). That is the firmware-image / LED stream path,
  and its byte layout stays **C**.

What is **A** is where the block engine looks for the answer: right after
that wrapper returns, it reads the dword at `0xfbaa81`
(`mov $0xfbaa81,%ecx; mov (%ecx),%esi` @ `0x40fe39`–`0x40fe3e`), formats it
with `IntToHex(…, 8)` for the `Write block - Errorcode:` log, and compares it
against fixed sentinels — success is `0x0088a55a`
(`cmpl $0x88a55a,(%ecx)` @ `0x40fecd`–`0x40fed5` → `Write block - OK`). The
full sentinel table is in §11.

## 9. HID wrapper layer (slot → API map)

The `Hid_jedi` unit loads `HID.dll` (UTF-16 literal, file offset `0x5df088`
and `0x5e799c`) and resolves **41** function names, each stored as a UTF-16
literal in one contiguous block at file offsets `0x5e79b8`–`0x5e8290`
(`strings -e l EXE | grep '^ *[0-9a-f]* Hid'` recovers the whole list with
offsets):

```
HidD_Hello, GetHidGuid, GetPreparsedData, FreePreparsedData,
GetConfiguration, SetConfiguration, FlushQueue, GetFeature, SetFeature,
GetNumInputBuffers, SetNumInputBuffers, GetAttributes, GetManufacturerString,
GetProductString, GetSerialNumberString, GetPhysicalDescriptor,
GetIndexedString, GetInputReport, SetOutputReport,
HidP_GetCaps, GetLinkCollectionNodes, GetSpecificButtonCaps,
GetSpecificValueCaps, GetData, SetData, MaxDataListLength, GetUsages,
GetUsagesEx, SetUsages, UnsetUsages, MaxUsageListLength, GetUsageValue,
GetScaledUsageValue, GetUsageValueArray, SetUsageValue, SetScaledUsageValue,
SetUsageValueArray, UsageListDifference, TranslateUsagesToI8042ScanCodes,
GetExtendedAttributes, InitializeReportForID
```

`hid.dll`/`HID.dll` is **absent from the import table** (A: `grep -c 'hid.dll'`
on the image returns `0` for the ASCII form; the only occurrences are the
UTF-16 names), so a static import-based audit misses the entire transport —
that is why the protocol had to be recovered from the code.

The slots are **two-level late-bound** (see §11.2 for the loader): each `.data`
slot holds the address of a BSS dword that the initialiser fills with
`GetProcAddress`; wrappers call through them as
`mov slot,%eax; mov (%eax),%eax; call *%eax`. **A** — recovered with
`tools/slot_loader.py`; the `HidD_*` names are UTF-16 literals at
`0x9e83dc`––`0x9e8c90`, the `SetupDi*`/`SetupAPI` names at `0x9e4604`–`0x9e5bxx`.

| slot | API (A) | | slot | API (A) |
|---|---|---|---|---|
| `0xf07754` | `SetupDiDestroyDeviceInfoList` | | `0xf077b0` | `HidP_GetCaps` |
| `0xf07758` | `SetupDiEnumDeviceInterfaces` | | `0xf077b4` | `HidP_GetLinkCollectionNodes` |
| `0xf0775c` | `SetupDiGetDeviceInterfaceDetailW` | | `0xf077b8` | `HidP_GetSpecificButtonCaps` |
| `0xf07760` | `SetupDiGetClassDevsW` | | `0xf077bc` | `HidP_GetSpecificValueCaps` |
| `0xf07764` | `SetupDiGetDeviceRegistryPropertyW` | | `0xf077c0` | `HidP_GetData` |
| `0xf07768` | `HidD_GetHidGuid` | | `0xf077c4` | `HidP_SetData` |
| `0xf0776c` | `HidD_GetPreparsedData` | | `0xf077c8` | `HidP_MaxDataListLength` |
| `0xf07770` | `HidD_FreePreparsedData` | | `0xf077cc` | `HidP_GetUsages` |
| `0xf07774` | `HidD_GetConfiguration` | | `0xf077d4` | `HidP_GetUsagesEx` |
| `0xf07778` | `HidD_SetConfiguration` | | `0xf077dc` | `HidP_SetUsages` |
| `0xf0777c` | `HidD_FlushQueue` | | `0xf077e4` | `HidP_UnsetUsages` |
| **`0xf07780`** | **`HidD_GetFeature`** | | `0xf077ec` | `HidP_MaxUsageListLength` |
| **`0xf07784`** | **`HidD_SetFeature`** | | `0xf077f4` | `HidP_GetUsageValue` |
| `0xf07788` | `HidD_GetNumInputBuffers` | | `0xf077f8` | `HidP_GetScaledUsageValue` |
| `0xf0778c` | `HidD_SetNumInputBuffers` | | `0xf077fc` | `HidP_GetUsageValueArray` |
| `0xf07790` | `HidD_GetAttributes` | | `0xf07800` | `HidP_SetUsageValue` |
| `0xf07794` | `HidD_GetManufacturerString` | | `0xf07804` | `HidP_SetScaledUsageValue` |
| `0xf07798` | `HidD_GetProductString` | | `0xf07808` | `HidP_SetUsageValueArray` |
| `0xf0779c` | `HidD_GetSerialNumberString` | | `0xf0780c` | `HidP_GetExtendedAttributes` |
| `0xf077a0` | `HidD_GetPhysicalDescriptor` | | `0xf07810` | `HidP_InitializeReportForID` |
| `0xf077a4` | `HidD_GetIndexedString` | | `0xf07740`––`0xf07750` | *not APIs*: they point into a record table inside `.text` (`0x9d6a04`––`0x9d6abc`) |
| `0xf077a8` | `HidD_GetInputReport` (**0 call sites**) | | | |
| `0xf077ac` | `HidD_SetOutputReport` (**0 call sites**) | | | |

(`0xf077d0`/`0xf077d8`/`0xf077e0`/`0xf077e8`/`0xf077f0` duplicate `GetUsages` /
`GetUsagesEx` / `SetUsages` / `UnsetUsages` / `MaxUsageListLength`; the
`UsageListDifference` / `TranslateUsagesToI8042ScanCodes` names in the old
string list are not bound in this block.)

### The transport primitives (A)

Everything the protocol does goes through exactly two functions, which read the
**current device object from the global `0xf08b84`** and guard on `obj != 0` and
`[obj+0x8] != 0`:

```
sub_4e4de8  READ : (EAX = buffer, EDX = length)  -> HidD_GetFeature([obj+0xc], buffer, length)
sub_4e4e0c  WRITE: (EAX = buffer, EDX = length)  -> HidD_SetFeature([obj+0xc], buffer, length)
```

(Both do `movzwl %dx,%edx` — the length is a 16-bit value — then
`xchg %edx,%ecx; xchg %eax,%edx` to reorder args for the Delphi calling
convention, and return `0` if no device is open. Wrapper bodies: `push len;
push buf; push [obj+0xc]; call *slot` at `0x9de7ac` / `0x9de7e0`.)

Call sites (A, `grep -n 'call   0x9de7ac'`): read primitive callers
`0x479ca5`, `0x4e4dfe` (inside `sub_4e4de8`), `0x4e4edd`; write primitive
callers `0x412463`, `0x4125a8` (both inside `ShortCMD`), `0x479c3e`, `0x479fa2`,
`0x4e4e22` (inside `sub_4e4e0c`), `0x4e54d9`, `0x4e5722` (both inside
`LongTransferWrite`).

Other resolved wrappers, for completeness — these are **report-descriptor**
helpers, not device I/O, so an earlier reading of them as device transfers was
wrong:

* `0x9ded30` / `0x9dee08` / `0x9deec8` / `0x9def04` → `HidP_GetUsageValue`,
  `HidP_GetScaledUsageValue`, `HidP_SetUsageValue`,
  `HidP_SetScaledUsageValue` (handle + `[obj+0x88]` report buffer +
  `[obj+0x8c]`/`[obj+0x8e]`/`[obj+0x90]` usage page/link/value).
* `0x9df0cc`––`0x9df14f` → `HidP_GetData`/`SetData`/`GetExtendedAttributes`/
  `InitializeReportForID`-class 5-arg wrappers using `[obj+0x60]`.
* `0x9df154` / `0x9df194` → `HidD_GetInputReport` / `HidD_SetOutputReport`
  wrappers (guard `call 0x9ddcc4` = “device valid”, then `cmp $1,%eax`) —
  **never called**, so the VKB protocol does not use input/output reports.
  *Live hardware confirmation (2026-12-22, `/dev/hidraw21` EVO R `231d:0200`):*
  read-only `GET_INPUT_REPORT` on RIDs `1`, `8`, `11`, and `12` all return
  `ioctl (GINPUT): Broken pipe` (`EPIPE`), confirming VKB firmware answers
  protocol traffic strictly via Feature Report `0x59`.
* `sub_9def34` @ `0x9def34` is the single `DeviceIoControl` wrapper (call site
  `0x9def6a`; the ioctl code is the caller’s `EDX`, `Overlapped = NULL`,
  `hDevice = [obj+0xc]`, result `== 1`) — it has **no direct callers** in
  `text.asm`, so the app drives the device through `HidD_*` only.

Linux mapping (A): `HidD_SetFeature(buf,len incl. report-ID byte)` →
`hid_send_feature_report`; `HidD_GetFeature` → `hid_get_feature_report`;
`CreateFile` → `hid_open`/`hid_open_path`; `ReadFile` (used for the joystick /
poll path) → `hid_read`. `obj+0x68` caches *number of input buffers*
(`HidD_{Get,Set}NumInputBuffers`, set to `0` on unplug by `sub_9de724`);
hidapi has no equivalent — emulate by re-`open`ing the device.
## 10. Configuration parameters (what a port must accept)

The transport is **not** self-configuring: every report ID, size and timing
value comes from the INI layer, which explains why no VID/PID or report-ID
constant exists anywhere in the image (**A**: no such immediates; the device
is selected by the `Device\Path` key and its identity is *stored in config*).

Two config files are referenced by name: `zconfig.ini` (`0xdaba96`) for the
application/device settings and `zconfig_GNX_profiles.ini` (`0xdac4c3`) for
the profile database; `Check_Dev_Major_Version =` (`0xdac4a3`) is the
profile/device-major-version gate that produces the
“This profile is not compatible with the selected device! Operation rejected”
rejection (`0xdac5e0`–`0xdac61d`).

INI keys appear as string pairs (`key`, `section`) in the block
`0xdabf40`–`0xdac400`; the loader pattern is
`mov $key,%edx; lea <out>,%eax; call 0xbedf20` followed by the same call with
`mov $section,%edx` (e.g. `0x40b378` = `VID`, `0x40b38e` = `Device`;
`0x40b6c3` = `Path`, `0x40b6d9` = `Device`;
`0x40afa3`–`0x40afbf` = `Misc\Read_Delay1`). Defaults are the adjacent
string literals (`FF` at `0xdac0eb`, `FFFF` at `0xdac106`).

| section | key | VA (key) | relevance |
|---|---|---|---|
| `Misc` | `Read_Delay1` | `0xdabf6d` | inter-command read delay (B) |
| `Misc` | `Read_Delay2` | `0xdabf7e` | inter-chunk read delay (B) |
| `Device` | `VID` | `0xdac034` | device VID as *stored config*, read at `0x40b378` |
| `Device` | `PID` | `0xdac041` | device PID as *stored config*, read at `0x40b45c` |
| `Device` | `Version` | `0xdac04e` | firmware version reported by the device |
| `Device` | `Type` | `0xdac05f` | device family (VKB/GTX vs. NG) |
| `Device` | `Path` | `0xdac06b` | **device selection by HID path** (`0x40b6c3`) |
| `Device` | `GNX_R_MOD` | `0xdac08e` | protocol/profile variant selector |
| `User` | `ForcedWriteID` | `0xdac0b5` | override of the write report ID |
| `User` | `PartialWrite` | `0xdac0c8` | enable of the partial/profile block write |
| `User` | `PartialWriteMask` | `0xdac0da` | which blocks are written |
| `User` | `PartialWriteMaskNG` | `0xdac0f3` | same for next-generation devices, default `FFFF` (`0xdac106`) |
| `User` | `PartialCalibration` | `0xdac110` | calibration block selection |
| `User` | `PartialCalibrationMask` | `0xdac128` | its mask, default `FF` (`0xdac13f`) |
| `User` | `PartialMask` | `0xdabfbd` | generic partial-transfer mask |
| `Common` | `PartialMask` / `PartialWrite` / `PartialCalibration` / `PartialWriteMask` / `PartialCalibrationMask` | `0xdabf68`+`0xdabfbd`…`0xdac016` | device-scoped copies of the same five settings |
| `Common` | `Internal Bootloader` | `0xdabfa4` | internal vs. external bootloader (§11) |
| `Common` | `ShowVersion` | `0xdabf91` | version handshake on open |
| `Common` | `Set After Load` | `0xdac078` | write the profile back after loading it |
| `Common` | `Autoconnect`, `Reconnect` | `0xdac292`, `0xdac2a5` | open/retry policy |
| `Common` | `DevicePath` | `0xdac3c1` | last-used device path (`0x40cc55`) |
| `Common` | `OldStyleCalibrationData` | `0xdabf50` | calibration layout variant (block size/layout, B) |
| `Common` | `Logger Delay` | `0xdac370` | button-state polling period (not transport) |
| `User` | `VirtualControllers`, `ExtendedHAT` | `0xdac09d`, `0xdac147` | feature gates that change the report layout |

Per-axis calibration keys are one contiguous NUL-separated table from
`0xdabab8` to `0xdabbca` (recovered with `tools/sec_strings.py`, no gaps):
`Rot X` (`0xdabab8`), `Rot Y` (`0xdababe`), `Rot Z` (`0xdabac4`), `Slider`,
`Dial`, `Wheel`, `Rudder` (`0xdabadc`), `Throttle` (`0xdabae3`),
`Accelerator` (`0xdabaec`), `Flaps` (`0xdabaf8`), `Aileron`, `Ailer.Trim`,
`Elevator`, `Elevat.Trim`, `Clutch`, `Shifter`, `Steering`, `Brake`,
`ToeBrake`, `DiveBrake`, `FrontBrake`, `RearBrake`, `TurretDir`, `BarrelElev`,
`DivePlane`, `BicycleCrank`, `HandelBar` (sic), `CollCtrl`, `Antitorque`,
`Volume`, `Balance`, `Bass`, `Treble` (`0xdabbca`). There are no `X1`…`X33`
keys in the image (checked with `strings`), so axis names come from this table
or from the HID report names — `Common\Test Axes HID Names` (`0xdac349`)
selects which.

Direct-manipulation (raw hex) panel in `TMAINFORM.dfm`, which is where the
IDs/sizes are typed by the operator — the DFM defaults are the only concrete
numbers in the whole binary (**A** that these are the DFM defaults, **C** how
each maps to a frame field):

* `ReportID` = `0` (hidden `TEdit`, `dfm_text/TMAINFORM.dfm.txt:261`)
* `Input_ID` = `1` — hint `Input ReportID`, max value `99` (`:325`)
* `FEATURE_REPORT_ID` = empty (`TsEdit`, `:283`; label `FeatureID`, `:166`)
* `Edit2` = `99` — the free-text size/ID box next to the `*` button (`:248`)
* `Size`, `VID`, `PID` are labels of the same panel (`:186`–`:215`), plus
  `GetFeature` / `Read` / `Write` buttons and an `Autoclear` checkbox

Consequence for the Linux scaffold: `hid_link.py` must take
`--vid/--pid` *or* `--path`, `--feature-report-id`, `--input-report-id`,
`--report-size`, `--chunk-size`, `--read-delay1/--read-delay2` as explicit
parameters with the DFM values as defaults, and the block engine must read
`PartialWriteMask`-style bitmasks rather than hardcoding block lists — which
`block_io.block_indices` / `send_partial_mask` now do (§10.2).

### 10.1 `port/config.py` — field → source map

Every device-dependent number the port needs is a `Config` field; the table
records where each one comes from and how firmly it is pinned (**A** = proven
in the image, **B** = strong inference, **C** = unresolved, must be captured
from a live device). Anything marked **C** is a command-line/INI parameter,
never a constant in code.

| `Config` field | default | source in the binary / panel | grade |
|---|---|---|---|
| `vid`, `pid` | `None` | `Device\VID` `0xdac034`, `Device\PID` `0xdac041` (stored config, read `0x40b378`/`0x40b45c`) | A |
| `path` | `None` | `Device\Path` `0xdac06b` (read `0x40b6c3`), `Common\DevicePath` `0xdac3c1` | A |
| `report_id` | `0` | DFM `ReportID` = `0` (`TMAINFORM.dfm.txt:261`); `User\ForcedWriteID` `0xdac0b5` can override it | A (value) / C (per-device) |
| `input_id` | `1` | DFM `Input_ID` = `1`, hint `Input ReportID` (`:325`) | A (value) / C (per-device) |
| `report_size` | `64` | global `0xf0819e` ← `HIDP_CAPS.FeatureReportByteLength` (`0x4156ac`–`0x4156b0`), ID byte included | A (origin) / C (value) |
| `fw_report_size` | `969` | global `0xf08a5c` (bootloader/fw mode) | B |
| `max_read_chunk` | `969` | global `0xf08a60`, default `0x3c9` | A |
| `max_call_bytes` | `1050` | `cmp $0x111` clamp @ `0x4e4ee9` | A |
| `buffer_bytes` | `1050` | `FillChar(0xfbaa80, 0, 0x41a)` @ `0x4e56a0` (engine B), `0x4e5250` (engine A) | A |
| `header_offset` | `1` | engine A: `esi = (arg1 != 0)` @ `0x4e527a`; engine B: `mov $0x1,%al` @ `0x4e56b0` → `0xfbaa81` | A |
| `reply_header_offset` | `1` | the read engine parses a reply from the *literal* `0xfbaa81` regardless of the request's `esi`: `mov 0xfbaa81,%al` @ `0x4e4f39` (marker test), `push $0xfbaa81` @ `0x4e4f4b` (header copy) | A |
| `long_write_header_offset` | `1` | same as above for `sub_4e5514` | A |
| `advance_addr_per_chunk` | `False` | `HDR+4` (`0xfbbeb0`) has one writer per engine, fed by a once-written local (engine A `0x4e5267` → `0x4e5420`, engine B `0x4e5695` → `0x4e56e4`) — the reference client repeats the address; `True` restores the superseded reading (§6 item 4) | A |
| `inter_chunk_delay_ms` | `0` | `Sleep([0xf086cd])` @ `0x4e5788` ← `Misc\Read_Delay2` `0xdabf7e` | A (origin) / C (value) |
| `read_delay1_ms` | `4` | `Misc\Read_Delay1` `0xdabf6d` (read `0x40afa3`); the literal `4` at `0x4e5773` is the fallback | A (origin) / C (value) |
| `poll_ms` | `10` | port-side poll granularity; the binary blocks inside `HidD_GetFeature` instead | C |
| `first_reply_polls` | `10` | §3 step 3 warm-up window | B |
| `reply_timeout_ms` | `1000` | port-side budget; no matching constant in the image | C |
| `write_retries` | `2` | retry counter `-0x54(%ebp)` vs. the `subl $0x2` limit @ `0x4e574f`–`0x4e5758` | B |
| `report_id_mode` | `"prepend"` | §6 item 1: byte 0 is the report ID in both engines, so `"prepend"`/`"inline"` differ only in whether the caller or hidapi supplies it — needs a capture for the numeric IDs | C |
| `verify_reply_crc` | `True` | §5 (the app validates CRCs, but the failure path is log-only) | B |
| `reply_crc_scope` | `"payload"` | §3 step 7 / §5: per-report vs. cumulative is not decidable statically | C |
| `partial_write` | `False` | `User\PartialWrite` `0xdac0c8` (read `0x40b983`); the enable bit of the whole block-list branch (`testb $0x1,-0x3e(%ebp)` @ `0x410b0b`) | A (origin) / C (value) |
| `partial_write_mask` | `None` | `User\PartialWriteMask` `0xdac0da`, INI fallback literal `'FF'` `0xdac0eb` — the 8-bit profile-section mask (§10.3) | A (origin) / C (value) |
| `partial_write_mask_ng` | `None` | `User\PartialWriteMaskNG` `0xdac0f3`, fallback `'FFFF'` `0xdac106` — the 16-bit section mask for next-generation devices (bits 8-15 only survive there) | A (origin) / C (value) |
| `partial_calibration` / `partial_calibration_mask` | `False` / `None` | `User\PartialCalibration` `0xdac110`, `User\PartialCalibrationMask` `0xdac128`, fallback `'FF'` `0xdac13f` | A (origin) / C (value) |
| `partial_force_keys` | `False` | not an INI key: the right-Alt / right-Ctrl override the binary reads with `GetAsyncKeyState` (`push $0xa4` @ `0x410a32`, `push $0xa5` @ `0x410a41`, tested only while `0xf08989` is clear @ `0x410a59`–`0x410a62`) — a CLI stand-in for holding those keys, not a live key poll | A (mechanism) / C (modelling) |
| `partial_ack_polls` | `5` | `cmp $0x5,%esi` loop limit @ `0x410be1` / `0x410c61`, each round `Sleep(10)` (`push $0xa; call 0xda939c` @ `0x410b88` / `0x410c08`) | A |
| `partial_settle_ms` | `1000` | `mov $0x3e8,%esi` after a good ACK @ `0x410bdb` / `0x410c5b` | A |

Wired since the profile-loader trace: the per-block `PartialWriteMask` /
`PartialCalibrationMask` bitmasks (§10, §10.2) — `Config` carries them and
`block_io` consumes them (`effective_partial_mask`, `block_indices`,
`partial_write_report`, `send_partial_mask`), so the engine no longer hardcodes
block lists. What is still open: the class-resolved short-command byte of
§10.2 (item 5 below). What is now closed: the bits are profile **sections**
(§10.3 — the panels' checkbox order and `Tag` values pin bit → caption), and
the geometry/mask-width selector is the high bit of the device type byte
(`0xf081a3`, §10.2) rather than a free-standing `Device\Type` setting.

### 10.2 The partial (section-list) transfer path

The app can restrict a profile transfer to *some* sections instead of the whole
profile. It then issues a one-shot **short command of the §4 form** carrying the
mask and polls up to five times for a two-byte ACK; a miss logs a fault line and
the routine carries on. What the device re-flashes for a given bit is not in the
image, so the bit-to-range mapping stays open (§10.3).

**Where the code actually is (A).** Every emission site sits in a single
routine, and the routine names itself: the log template built at its entry
`0x410814` references the string `0xdac511` = `btnReadParamClick : ReadCPUID`.
Entry `0x410814`, mask block `0x410a2a`–`0x410caf`, transfer body from
`0x410cb7`. The routine is shared — `btnWriteParamClick` (`0x4139e1`) reaches it
with `call 0x410814` @ `0x413a4a`, and once more after `Sleep(300)` @ `0x413c7d`
— which is why the literals on this path say `cmd_Partial_Write` (`0xdac636`,
`0xdac648`) while the routine's own name says ReadParam. The routine boundary
and both call sites are grade A; which button the operator pressed in a given
run is grade C.

**Gates, in execution order (A).** The mask emission sits at the end of a chain of
tests; every "closed" outcome jumps to `0x410a2a` or `0x410caf`, both of which land
on the same `test %bl,%bl`:

| gate | site | what it tests |
|---|---|---|
| profile-state nibble | `mov 0xf086d0,%cl` + `shr $0x5` + `and $0x7` (`0x4109c6`–`0x4109cf`), `cmp $0x5,%eax` (`0x4109d6`) / `jge 0x410a2a` | three bits of a device-state byte must be `< 5` |
| mode byte | `cmpb $0x6,0xf08192` (`0x4109db`) / `jne 0x410a2a` | must be 6 |
| enable byte | `cmpb $0x0,0xf08988` (`0x4109e4`) / `je 0x410a2a` | must be non-zero. The INI key `User\PartialWrite` (literal `0xdac0c8`, read `0x40b983`) parses bit 0 into the sibling global `0xf08989`, which is the *bypass* tested two rows down |
| confirm box | `push $0x34` (`0x4109ed`), `call 0xda9d2a` (`0x410a1e`), `cmp $0x6,%eax` (`0x410a23`) / `je 0x410a2a` | a Yes/No dialog (message slots `0xfb6f34` / `0xfb6f48`, fallback literals `0xdac634` / `0xdac632`); the `IDYES` answer (6) jumps to the closed target, so the emission runs on the negative answer — the wording of the box is grade C |
| key override | `push $0xa4` + `call 0xda9af6` (`0x410a32`), `push $0xa5` + `call 0xda9af6` (`0x410a41`), `mov $0x1,%eax` / `xor %eax,%eax` (`0x410a54` / `0x410a50`) | `GetAsyncKeyState` on `VK_RMENU` (0xA4) or `VK_RCONTROL` (0xA5) — **right Alt or right Ctrl**, one thunk (`0xda9af6` → IAT `0x1175450` = `USER32.DLL!GetAsyncKeyState`) |
| override exemption | `cmpb $0x0,0xf08989` (`0x410a59`) / `jne 0x410a6a`, else `test %al,%al` (`0x410a62`) / `je 0x410caf` | when the enable global is set, the keypress is not required |
| skip byte | `cmpb $0x0,-0x39(%ebp)` (`0x410a6a`) / `jne 0x410caf` | that local is a copy of `0xf0895f` (`0x4108d8` + `0x4108e5`); non-zero ⇒ closed |
| all-ones skip | `andl $0xffff` (`0x410b15`) + `cmpl $0xffff` (`0x410b1c`) / `je 0x410caf` | only reached after every gate above passed |

Shift does appear in this routine, but earlier and with the opposite effect:
`GetAsyncKeyState(0x11)` at `0x4108d1` and `0x4108fc`, and when the link is
next-gen (`0xf081a3 != 0`) with `0xf0819a == 0`, a non-zero `0xf0895f` **or** a
held Shift calls `0x411254(self, 0xff, 1)` (`0x410908`–`0x410913`), which *sets*
the skip byte to `0xff`. That is where an earlier draft's "Shift-key override"
came from: Shift is a skip override on a different block, not this entry gate.

**Which mask, which geometry (A).** `0x410a74`–`0x410a8b` pick the mask:

- `al = byte [0xf086e3]` ← `User\PartialWriteMask`, INI default literal `'FF'`
  (`0xdac0eb`; parse/store chain `0x40b9f9`–`0x40ba52`) — 8 bits;
- `dl = byte [0xf081a3]`; when that is non-zero `ax = word [0xf086e4]` ←
  `User\PartialWriteMaskNG`, default `'FFFF'` (`0xdac106`; chain
  `0x40badc`–`0x40bb2c`) — 16 bits.

`0xf081a3` is bit 7 of the device type byte (`mov -0x481(%ebp),%cl` +
`and $0x7f,%cl` → `0xf08193`; `sar $0x7` + `setne` → `0xf081a3` @
`0x40b66a`–`0x40b691`), and the *same* byte picks the frame builder at
`0x410b5e` (`cmpb $0x0,0xf081a3` / `je 0x410be8` ⇒ classic), so mask width and
geometry never disagree. Grade A for the bit test, grade B for reading bit 7 as
"next-generation".

The NG branch stores the full word back (`mov %cx,0xf086e4` @ `0x410b71`); the
classic branch truncates first (`and $0xff,%edx` @ `0x410bee`) and stores a byte
back (`mov %al,0xf086e3` @ `0x410bf4`). A 16-bit mask can therefore only reach
the wire on a next-gen link.

What is actually sent is the local `-0x40(%ebp)`, the result of the virtual call
`call *0x120(%edx)` @ `0x410abc` on an object constructed at
`0x410a8b`–`0x410a97` (class record `0xdcf980`) from those globals — the
addresses are A, the container semantics (why the value round-trips through an
object) are C.

**Two builders, two ACK pairs.** Both builders zero `0x80` bytes first
(`FillChar(0xfbaa80, 0, 0x80)` @ `0x4123d3` / `0x412516`) and put the
*looked-up* §4 command byte at offset 0, so the command byte stays grade C like
every other short command:

| Off | classic `0x412354` | next-gen `0x412494` |
|---|---|---|
| 0 | command byte (`0x4123e1`) | command byte (`0x412524`) |
| 1 | `0xA5` (`0x4123e8`) | `0xA5` (`0x41252b`) |
| 2 | `0x5A` (`0x4123f0`) | `0x55` = byte param `CL` (`0x412536`) |
| 3 | `0x14` = low byte of `EDX` (`0x4123fb`) | mask low byte (`0x412540`) |
| 4 | mask byte (`0x412404`/`0x412407`) | mask high byte (`0x412549`/`0x41254c`) |

The reply is probed at the same two offsets, and each path echoes **its own**
byte-param value — one shared `5A A5` pair would be wrong:

| path | probe sites | accepted pair |
|---|---|---|
| next-gen | `0x410bc1` (`cmp $0x55`), `0x410bcd` (`cmp $0xa5`) | `0xfbaa81 == 0x55`, `0xfbaa82 == 0xA5` |
| classic | `0x410c41` (`cmp $0x5a`), `0x410c4d` (`cmp $0xa5`) | `0xfbaa81 == 0x5A`, `0xfbaa82 == 0xA5` |

Nothing else in the reply is examined. The two builders are reached from exactly
one site each on this path (`call 0x412494` @ `0x410b7c`, `call 0x412354` @
`0x410c01`) — one call per transfer here, which is why the mock records a single
command even though `0x412494` has 36 call sites in the image overall (§4).

| Off | classic `0x412354` | next-gen `0x412494` |
|---|---|---|
| 0 | command byte (`0x4123e1`) | command byte (`0x412524`) |
| 1 | `0xA5` (`0x4123e8`) | `0xA5` (`0x41252b`) |
| 2 | `0x5A` (`0x4123f0`) | `0x55` = byte param `CL` (`0x412536`) |
| 3 | `0x14` = low byte of `EDX` (`0x4123fb`) | mask low byte (`0x412540`) |
| 4 | mask byte (`0x412404`/`0x412407`) | mask high byte (`0x412549`/`0x41254c`) |

**Retry, settle, fault (A).** One attempt = `Sleep(10)` (`push $0xa; call
0xda939c` @ `0x410b88` / `0x410c08`) → read a report into `0xfbaa80`
(`mov $0xfbaa80,%eax` + `mov 0xf0819e,%dx` + `call 0x4e4de8` @
`0x410b8f`–`0x410b9b`, again `0x410c0f`–`0x410c1b`) → probe offsets 1 and 2. The
counter runs to five (`inc %esi` / `cmp $0x5,%esi` / `jl` @ `0x410be0`–`0x410be4`
and `0x410c60`–`0x410c64`). A hit sets the success flag `-0x44(%ebp)` and loads
`0x3e8` (1000 ms) into the wait counter (`0x410bd4` + `0x410bdb`, `0x410c54` +
`0x410c5b`).

What the retry loop does **not** do is gate the rest of the routine. After the
loop every path lands on `0x410caf` (`test %bl,%bl` / `je 0x410d58`,
`0x410caf`–`0x410cb1`), and in this build `%bl` is never set — the only writes to
`%ebx` in the routine are `xor %ebx,%ebx` at `0x4108a8`, `0x410a28`, `0x410ca9`
and `0x410cad` — so the `je` is taken from every path and the block in between
(`0x410cb7`–`0x410d56`, which opens with `0xCC` padding, sets
`movb $0x1,0xf08987`, calls `0x41015c` with the skip byte and polls with
`Sleep(10)` while `0xf08984` is non-zero) is unreachable grade B at best. Control
goes to `0x410d58` either way, which is where the command-byte resolution and the
send chain start (`cmpb $0x0,0xf081a2` @ `0x410d58`, `call 0x4112f0` @ `0x410d71`).

So the fault branch is a **logged** fault: `cmd_Partial_Write Fault`
(`0xdac648`, loaded @ `0x410c72`) plus `call 0x933928` (`0x410ca4`), and the
routine carries on to the next command. The port treats it as a status, not as a
different protocol: `send_partial_mask()` returns a `PartialOutcome` with
`status == PARTIAL_FAULT` (and `bool(outcome) == False`), raising
`TransferError(ERR_PARTIAL_FAULT)` only because a port benefits from the loud
version of "the device is not answering" — `abort_on_fault=False` returns the
outcome instead. An earlier draft of this section said the fault "does not stop the
following transfer" — right conclusion — and an intermediate draft called it an
abort, which the `%ebx` invariant above shows it is not.

Two extra steps run only when `0xf08192 == 6` **and** `0xf0897b != 0`
(`0x41240d`–`0x412446`, same shape at `0x412552`–`0x41258b`): 16 bytes are copied
from `0xf08b5e` to `0xfbaad8` (offset `0x58`), then
`0x4e9a58(0xfbaa85, 0x78, 0xfbaa81, 4)` runs over the rest of the report — a
signed/encrypted profile-write variant the port does **not** model (open).

### 10.3 What the mask bits mean

The bits are profile **sections**, not transfer block indices, and the form that
edits them names them. `TFORM17` is captioned "Partial Write Settings"
(`dfm_text/TFORM17.dfm.txt:6`) and holds two eight-checkbox group boxes, each with a
panel-level checkbox of its own (`cb_Profile`, `cb_Global`):

* **GroupBox1** + `cb_Profile` (`:190`) — `sCheckBox1..8` with `Tag` 0…7 (the
  first control simply omits the `Tag` property, which in a .dfm means the
  default 0): Virtual AXES (`:70`, Tag 0), Logical AXES (`:86`, Tag 1),
  Curves (`:102`, Tag 2), Buttons (`:118`, Tag 3), POVs (`:134`, Tag 4),
  LED Events (`:150`, Tag 5), Special (A2B) (`:166`, Tag 6),
  Boolean (`:182`, Tag 7). All eight are `Checked = True` in the shipped .dfm.
* **GroupBox2** + `cb_Global` (`:317`) — `sCheckBox9..16` with `Tag` 0…7, and the
  four captions repeat: Common (`:221`, Tag 0) / Common (`:339`, Tag 4),
  Physical AXES (`:235`, Tag 1) / Physical AXES (`:277`, Tag 5),
  External  Devices — two spaces, exactly as printed (`:249`, Tag 2) / (`:293`,
  Tag 6), LED Events (`:263`, Tag 3) / LED Events (`:309`, Tag 7). The Tag 0–3
  boxes are unchecked and the Tag 4–7 boxes checked, which is why the panel needs
  a box per name twice over.

| bit | classic byte mask (`0xf086e3`) — profile panel | NG word mask (`0xf086e4`) — global panel, upper half |
|---|---|---|
| 0 | Virtual AXES | Common |
| 1 | Logical AXES | Physical AXES |
| 2 | Curves | External  Devices |
| 3 | Buttons | LED Events |
| 4 | POVs | Common |
| 5 | LED Events | Physical AXES |
| 6 | Special (A2B) | External  Devices |
| 7 | Boolean | LED Events |
| 8–15 | never reach the wire: the classic builder truncates (`and $0xff` @ `0x410bee`) and the store-back keeps only that byte (`mov %al,0xf086e3` @ `0x410bf4`) | — these *are* the second column |

Grade A for the captions, the `Tag` values, the group boxes and the two
panel-level checkboxes (`cb_Profile` `:190` inside GroupBox1, `cb_Global` `:317`
inside GroupBox2, each wired to its own handler — `OnClick = 'cb_ProfileClick'`
`:200`, `OnClick = 'cb_GlobalClick'` `:327`). The structure is .dfm-fact, not
inference: **two group boxes, eight named sections each** — `GroupBox1` (`:50`) and
`GroupBox2` (`:202`), the section boxes being `sCheckBox1..8` and
`sCheckBox9..16`. So the mask is *not* "four sections plus a second form": bits 0-7
come from GroupBox1, bits 8-15 from GroupBox2, and the panel split sits exactly at
bit 8. That is consistent with an 8-bit classic global at `0xf086e3` and a 16-bit
NG one at `0xf086e4`, and with the INI defaults `'FF'` / `'FFFF'` of §10.1; that
`Tag` is the bit index inside its panel is inference (no code in the image reads
`Tag`). Nothing in the image builds the mask from the
controls — the only writers of `0xf086e3` are the INI loader (`0x40ba71`) and the
transfer path's store-back (`0x410bf4`) — so what a selected section makes the
device *do* is still open.

This table is evidence about the wire, not a UI spec (§6 UI policy): a port front
end may label or group these sections however it likes. It may *not* merge the
duplicated global-panel captions into one control, though: bits 0 and 4 are
separate switches that merely share a name (the shipped .dfm leaves Tag 0–3
unchecked and Tag 4–7 checked), so all 16 bits have to stay individually
addressable. What is fixed regardless of layout: the bit indices, the 8/16 split
at bit 8, and which global carries the value (`0xf086e3` byte vs. `0xf086e4`
word).

`TFORM18` is the calibration twin: captioned "Partial Calibration Settings"
(`dfm_text/TFORM18.dfm.txt:10`). It is *not* the same layout: one `sPanel1`
(`TsPanel`, `:63`) holding eight `sCheckBox1..8` boxes whose captions are just
` #1` … `#8` (`:137`, `:117`, `:75`, `:96`, `:221`, `:200`, `:179`, `:158`) with
`Tag` 0…7, plus `Start` / `Cancel` (`:33`, `:51`, `ModalResult` 1 / 2) and a
"Set all" / "Clear all" pair (`:241`, `:257`). Eight boxes, no names, one byte —
which is exactly the width of `CalibrationBlocks` (`'FF'`, §10.1). The form is
still wired up: `btnReadParamClick` opens it at `0x410a0e`, after the
`cmp $0x6,-0x20(%ebp)` mode gate at `0x410a00` — so the calibration mask really is
a separate 8-bit mask, it simply has no section labels, which is why the port's
calibration mask carries no labels.

**Port mapping.** `Config.partial_write` / `partial_write_mask` /
`partial_write_mask_ng` (§10.1) → `effective_partial_mask(cfg, ng=…)` takes the
width from the `ng` argument and applies the all-ones skip,
`partial_sections(mask, limit)` names the bits with the table above
(`partial_sections_global(mask8)` is the same panel on its own, its bit 0 lining up
with bit 8), `partial_write_report()` builds either byte map, `partial_ack_ok()`
accepts
`5A A5` (classic) or `55 A5` (NG), and `send_partial_mask()` runs gate → send →
5 × (Sleep 10, read, probe) → settle. It returns a `PartialOutcome` whose `status`
is `disabled` / `no-op` / `ok` / `fault`, and `bool(outcome)` is False for anything
but `ok`; `cfg.partial_force_keys` models the right Alt / right Ctrl override. The
one place the port is deliberately *not* faithful: a fault raises
`TransferError(ERR_PARTIAL_FAULT)` unless the caller passes `abort_on_fault=False`,
because a silent device in a port is nearly always a wiring bug — the binary
merely logs it (§10.2). `MockLink` recognises both forms (`partial_masks` records
what the device saw, `partial_ng` which builder it came from, `partial_ack=False`
models the fault branch). `block_indices()` remains as the numeric view of a mask
when you only care which bits are set; it names no sections.

---

## 11. Log strings that pin the transfer semantics

These literals sit next to the code that logs them (ASCII, not UTF-16 — the
`Hid_*` names of §9 are UTF-16, these are single-byte), so
`sec_strings.py EXE 0xdac400 0xdb0800` recovers the whole block. They are the
cheapest cross-check for a re-implementation, because each one marks a
decision point in the state machine.

Block write (`WriteParam`, engine B — §8's `cmd|0xc0` engine):

| VA | literal | meaning |
|---|---|---|
| `0xdac577` | `WriteParam - Start` | entry of the profile write |
| `0xdac58a` | `SIZE_OF_PAR: ` | profile size as stored in the profile header |
| `0xdac598` | `sizeof(PROFILE): ` | profile size as compiled into the app — the two are compared (`0xdac5e0` “This profile is not compatible with the selected device!”, `0xdac61d` “Operation rejected”) |
| `0xdac5aa` | `LongTransferWrite - OK` | confirms §8's engine B *is* `LongTransferWrite` |
| `0xdac50a` | `Write block - Errorcode:` | the device answers every block write with a 4-byte status word (decoded in §11.1) |
| `0xdac528` | `CRC Error !!!` | status `0x22222222` |
| `0xdac536` | `Erase FLASH Error !!!` | status `0x31dead31` |
| `0xdac54c` | `Write FLASH Error !!!` | status `0x33dead33` |
| `0xdac566` | `Write block - OK` | block accepted |
| `0xdac5c2` | `WriteParam - End` | exit |
| `0xdac636` / `0xdac648` | `cmd_Partial_Write` / `cmd_Partial_Write Fault` | the only literal `cmd_*` mnemonic of the partial path (`User\PartialWrite*`, §10) |

Block read (`ReadParam`, engine A — §8's `cmd|0x80` engine):

| VA | literal | meaning |
|---|---|---|
| `0xdac73c` | `ReadParam Begin A:` | start, with the start address |
| `0xdac724` | `Wait for Sheet.Busy... ` | the app waits for the device-side busy flag between chunks |
| `0xdac758` | `Data is Read...` | chunk accepted |
| `0xdac768` | `Controller.Type==VKB_NJoy32` | family gate that selects the address map |
| `0xdac784` | `SYS.Encode` | the read is of the encoded/system block |
| `0xdac78f` | `ReadParam is Done... REZ=` | completion code |
| `0xdac7a9` | `Data Read is prohibited...` | device refuses reads of protected ranges |
| `0xdac6ba` / `0xdac6da` | `Read Param - OK` / ` !!! ReadParam Failed !!! ` | result |
| `0xdac689` | ` ** CMD[cmd_READ_CPUID] :` | CPU-ID command name (runtime string, §8 step 6) |
| `0xdac680` / `0xdac6a3` | `CPU ID: ` / `0x%08X, ` | 32-bit CPU ID printed as one dword → the CPU-ID reply is 4 bytes |
| `0xdac7ca` / `0xdac7db` | `Default [Mask ` / `Default PAR` | the mask-driven default-parameter path |

Bootloader handoff (§7) — the “Internal Bootloader” toggle of §10 selects
between two paths, and the external one is a separate executable:

| VA | literal |
|---|---|
| `0xdac7e7` | `BootloaderCMD - End ` |
| `0xdac7fd` | `BootloaderStart` |
| `0xdac829` / `0xdac83a` | `ZBootloader2.exe` / `C:\Projects\!STM32\Utility\ZBootloader-2.exe` |
| `0xdac867` / `0xdac879` | `ZBootloader-C.exe` / `C:\Projects\!STM32\Utility\ZBootloader-C.exe` |

Device enumeration / hot-plug layer (the `HidCtl*` component, §9):

| VA | literal | meaning |
|---|---|---|
| `0xdac983` | `HidCtlDeviceUnplug` | unplug event → `obj+0x68 = 0` path of §9 |
| `0xdac9ac` | `HidCtlDeviceChange` | arrival/removal |
| `0xdac9ce` | `HidCtlDeviceCreateError` | open failed |
| `0xdac9e9` | `PnPInfo->DeviceDescr == NULL ` | the filter reads the PnP description first |
| `0xdaca07` | `Timer2->Enabled - ms` | polling timer period |
| `0xdaca1c` / `0xdaca48` | `TrueDeviceInit : *** Start/End *** ` | device (re)init, i.e. the version handshake of §6 |
| `0xdaca3b` | `Size, Max = ` | report size and maximum chunk, logged at init |
| `0xdacb58` | `Firmware version: ` | version reply display |

Identification strings — the Windows build filters on product-name fragments
(`0xdacc73` `VKB NJoy32`, `0xdacc88` ` PRO`, `0xdacc8d` ` FFB`, `0xdacc92`
`Ultimate`, `0xdacca2` `VKB-Bootloader`, `0xdaccb1` `Zero Controller`,
`0xdac968` `NJoy32`, `0xdacc01`/`0xdacc40`/`0xdacc55` “NJoy32 Virtual
Keyboard / Virtual Mouse / Virtual Control Device”) and on the device-class
GUIDs `{4D36E96B-E325-11CE-BFC1-08002BE10318}` (`0xdacbd4`, keyboard class)
and `{4D36E96F-E325-11CE-BFC1-08002BE10318}` (`0xdacc19`, mouse class). The
capability flags it parses out of the name are `T-Link` (`0xdacabf`),
`FFB-emulation supported` (`0xdacad5`), `Next Generation` (`0xdacb0b`),
`Multidevice` (`0xdacb1f`), `Hidden` / `EVALUATE` (`0xdaca96`, `0xdacaac`).
`Vid_` (`0xdacb8b`) and `&Pid_` (`0xdacb90`) are the format fragments used to
compose the Windows device path — on Linux the equivalent selection is
`hid_enumerate()` + `path`, and `Device\Path` in §10 is where the chosen path
is remembered.

### 11.1 The `WriteParam` ACK word (FLASH-write status sentinels)

The parameter/FLASH write path — the function that emits the
`Write block - …` logs (`0x40fexx`–`0x4100ff`, alongside the
`cmd_Partial_Write` label and the `WriteParam` / `ReadParam` logs above) —
fetches a report
after each block (`mov $0xfbaa80,%eax; mov 0xf0819e,%dx; call 0x4e4de8` @
`0x40fe20`–`0x40fe2c`, gated on `[0xf08192] == 6` @ `0x40fe13`) and then
reads the **little-endian dword at buffer+1**
(`mov $0xfbaa81,%ecx; mov (%ecx),%esi` @ `0x40fe39`–`0x40fe3e`).
It logs that dword as hex (`IntToHex(code, 8)` @ `0x40fe46`–`0x40fe6a`,
format `[0xfb6e88]`) under `Write block - Errorcode:`, then runs a sorted
compare/subtract chain (`0x40ff0e`–`0x4100a4`; the labels reached after the
second `sub` are cumulative, which is how the values below were recovered):

| dword at `0xfbaa81` | bytes in memory order | meaning | branch |
|---|---|---|---|
| `0x0088a55a` | `5a a5 88 00` | **OK** | `cmpl $0x88a55a` @ `0x40fecd` → `Write block - OK` (`0x4100ff`) |
| `0x22222222` | `22 22 22 22` | **CRC error** | `0x40ff2c` → `CRC Error !!!` (`0x40ff4c`) |
| `0x31dead31` | `31 ad de 31` | **erase FLASH error** | `0x40ff18` → `Erase FLASH Error !!!` (`0x40ff84`) |
| `0x33dead33` | `33 ad de 33` | **write FLASH error** | `0x40ff45` → `Write FLASH Error !!!` (`0x40ffbc`) |
| `0x11a55a11` | `11 5a a5 11` | non-fatal; the engine re-reads 16 bytes | `0x4100a4` → `0x4100eb` → `0x40fc34(obj, 0xfbaa80, cx = 0x10, bl = 0)` |
| `0x33a55a33` | `33 5a a5 33` | non-fatal; message from a runtime string (`[0xfb6ec4]`) | `0x40fff4` |
| anything else | — | unknown, logged as `???` + `IntToHex(code, 8)` | `0x410029` |

Read as a frame, the OK value is `0x5a` (the inverse of the `0xa5` request
marker) followed by `a5 88 00 …` — a request-style header carrying
`0x88` = command 8 with the `0x80` reply bit and status `0x00` (**B**: one
live capture will confirm it). The four error values are deliberately shaped
so they cannot collide with a real reply header, which is why the app can
get away with comparing a whole dword instead of parsing.

Linux implementation notes:

1. the whole command path is gated on the device state byte `0xf08192 == 6`
   (**A**: 68 `cmpb $0x6,0xf08192` sites image-wide); the only values ever
   *written* to it are `0x00`, `0x06`, `0x08`, `0x09`, `0x0a`, `0x21`, `0x64`,
   `0xff` plus one dynamic `mov %cl,0xf08192` (`0x40e05e`), and the upgrade
   path tests `0x21`/`0x64` (`0x4126cb`, `0x4126e8`, `0x414948`, `0x418c00`), so
   `6` is “device connected / ready”, `0xff` “detached” (`0x4113ee`, `0x414806`)
2. after each block write, read a report of `ReportSize` bytes into the same
   buffer and compare the 4 bytes starting at `buf[1]` with `5a a5 88 00`;
3. on `0x22222222` re-transmit the block (CRC mismatch), on `0x31dead31` /
   `0x33dead33` abort — the device-side FLASH step that failed is named by
   the sentinel itself;
4. `0x11a55a11` and `0x33a55a33` are warnings: continue the transfer;
5. do **not** confuse this with the generic block engine's ACK: engine B
   (§3, step 6) acknowledges by reading back with the read engine and takes
   its chunk size from the reply header, while this FLASH/parameter path
   compares one status dword.

### 11.2 Resolved: how the slots are filled (was the strongest open lead)

The loader **is** inside the disassembled extent; it was missed earlier because
the stores are `mov %eax,<BSS dword>` (register-indirect *loads* through the
`.data` slots hide it) and because the API names are not referenced by
`GetProcAddress` directly. Two-level scheme (**A**):

1. `sub_9e1xxx` (a single straight-line initialiser) emits, for every API:
   `mov $nameVA,%edx; mov <module obj>,%ecx; call 0x9e7270; mov %eax,<BSS dword>`
   — 574 such triples exist image-wide; `0x9e7270` is the `LoadLibrary`+
   `GetProcAddress` wrapper (it raises `EException` with `"Failed to get
   address of <name>"` when the lookup fails, which is what makes the name
   literal and the module provable).
2. The `.data` block `0xf07740`–`0xf07810` holds the **addresses of those BSS
   dwords** (`0x116c51c`–`0x116c874`), i.e. pointer-to-pointer, and wrappers
   call through it as `mov slot,%eax; mov (%eax),%eax; call *%eax`.

Recovered with `tools/slot_loader.py EXE disasm/text.asm 0xf07740 0xf07820`
(prints slot -> BSS dword -> name) and cross-checked with
`tools/pe_read.py EXE --dwords START END`. This turns every **B** API label in
§9 into **A** and closes §6 item 6 (reply direction) and the
`GetFeature` vs `GetInputReport` question: see §9.

### 11.3 Hardware-verified Linux `RID=0x59` summary (`2026-12-30`)

Verified read-only on real **Gladiator EVO R (`0x231d:0x0200`, `v2.20.C`)** and
**STECS Mini (`0x231d:0x012b`, `v2.19.9`)** controllers plus Windows
`VKBDevCfg-C_v0.93.89/zconfig.ini` (`[Device] Type=6`, `Read_Delay1=0`,
`Read_Delay2=0`, `PartialWrite=0`):

- Feature report geometry on Linux `hidraw`: `ReportID=0x59`, `FeatureReportLen=129 B`.
- NJoy32 `Type=6` read-only commands confirmed live with `CRC-16/MODBUS ok=True`:
  `cmd_READ_CPUID=0x0B` (`120 B`) and `cmd_READ_PARAM=0x02` (`3072 B`), with
  in-memory `SYS_Encode` RC4 decryption (`port/nvram.py`) recovering `+0x008`
  BCD firmware version, `+0x330` axes, `+0x3B0/+0x3B8` hardware LED event table,
  `+0x470` booleans, and `+0x800` physical buttons (see `docs/profile_layout.md`).
- RAM-only LED control (`0xA5 0x0A`, `ProfileIDChange` @ `0x423954`, zero flash
  writes) confirmed visually on both controllers using the exact contiguous
  24-bit entry bitfield from `0x436881..0x43694a` (`port/led.py`).
