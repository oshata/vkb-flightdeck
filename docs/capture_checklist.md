# Capture checklist — how §6 gets closed

Everything still open in `docs/protocol_spec.md` §6 needs one of two things: two
config files that only exist on a Windows install, or one logged session with a
real device. This is the list to work through so a single trip to the hardware
answers as much as possible.

Grades used below: **(1)** numeric report IDs and sizes (§6 item 1), **(2)** the
device's own bits 6/7 of `HDR+1` (§6 item 2), **(3)** the first payload byte per
command (§6 item 3), **(4)** whether `HDR+4` is a byte or a word offset to the
device (§6 item 4), **(5)** the command-byte table (§6 item 5).

## A. Artifacts to copy off a Windows machine with the Configurator installed

The binary names both files; neither is in this repo. Static recovery is a dead
end (see §6 item 5: zero `cmd_*` UTF-16 literals, and the only ASCII ones are log
labels), so these files are the cheapest possible unlock — copy them before
touching a device.

- [x] `zconfig.ini` — recovered from Windows VKBDevCfg v0.93.89 (`[Device] Type=6` = VKB NJoy32)
- [ ] `zconfig_GNX_profiles.ini` — optional per-device profile file if present on Windows install
- [x] device model + firmware versions verified live via read-only `0x02`/`0x0B`: **STECS Mini (`v2.19.9`)** & **Gladiator EVO R (`v2.20.C`)**

What each key answers, once we have the files: `ReportID` / `FeatureLen` → **(1)**;
the per-device command-name table → **(5)**; `PartialWrite*` → confirms §10.1
fallback literals against a real profile.

Copy the raw files, do not hand-transcribe: the mask values are hex *strings*
(`FF`, `FFFF`, `FF` at `0xdac0eb` / `0xdac106` / `0xdac13f`) and an
editing slip turns `FFFF` into a full-mask no-op (the app itself skips the whole
partial path on all-ones, `0x410b1c`).

## B. Linux bench setup

- [x] Linux `hidraw` Feature report geometry auto-detected (`RID=0x59`, `129 B` incl. ReportID)
- [x] `udev` rule `70-vkb-flightdeck.rules` installed & verified (`R=True W=True` on both `/dev/hidraw20` EVO R and `/dev/hidraw21` STECS Mini)
- [x] `NJoy32 Type=6` read-only commands (`0x02` Profile 3072 B w/ `CRC-16/MODBUS ok=True`, `0x0B` CPUID 120 B) + `SYS_Encode` RC4 master key (`f91462a0d26c8d4e88c6b04c29`) verified live
- [x] RAM-only LED packet wire format disassembled from `ProfileIDChange` (`0x423954`: `0xA5 0x0A`, `crc16_fast` over `count*3 + 3` bytes) — implemented in `port/led.py`
- [ ] Remaining open item for flashing: capture one Windows `USBPcap` **write (`Set`)** session before enabling unguarded flash writes on real controllers

      ```
      SUBSYSTEM=="hidraw", ATTRS{idVendor}=="231d", MODE="0660", TAG+="uaccess"
      SUBSYSTEM=="hidraw", ATTRS{idVendor}=="007e", MODE="0660", TAG+="uaccess"
      ```

      then `udevadm control --reload-rules && udevadm trigger --subsystem-match=hidraw --action=change` (or replug).

- [ ] report size comes from the descriptor, not from us (§8): compare
      `python3 -m port --vid 0x007e --pid 0x05a4 --print-config` against what the
      capture shows for byte 0 and the on-the-wire report length.

## C. Three capture routes, and what each one can see

**C1 — the reference app on Windows (the primary route; only route that reveals
§6 item 5).** Our port cannot observe the app: one process owns the HID handle, and
the app is not running on this box (`PE3/i386`, GUI subsystem, no Wine + no device
here — see §7). So capture at the wire layer on the Windows machine:

- [ ] install `USBPcap`, then Wireshark on that machine; filter to the device
- [ ] in the Configurator: connect → read device parameters → change one trivial,
      reversible profile value → write it → read again → disconnect
- [ ] save the capture, plus the app's own log file if it writes one, plus a
      screenshot of the version/serial panel
- [ ] import the `.pcap` / `.pcapng` directly in **Hardware Bench Tab 4 ("Import Capture → Import USBPcap .pcap/.pcapng & Analyse")** to extract HID Feature `SET_REPORT` / `GET_REPORT` frames and inspect Phase 2 write readiness automatically

One such session yields the numeric IDs **(1)**, the reply decoration **(2)**, the
selector bytes **(3)**, the `HDR+4` progression **(4)** and every command byte the
app used **(5)**. That single artifact is worth more than any amount of further
static reading.

**C2 — our own port, self-tapped (no extra tooling).** Any verb can record itself:

```
python3 -m port --vid 0x007e --pid 0x05a4 --tap captures/session.jsonl \
    read 0x0f 0x0 64 --out captures/region.bin
python3 -m port analyse captures/session.jsonl
python3 -m port --from-capture captures/session.jsonl read 0x0f 0x0 64
```

This records only traffic *we* generated, so it cannot reveal the command table —
but it does settle **(1)**, **(2)**, **(3)** and **(4)** for whatever command we
already know, and it turns a good session into a replayable fixture.

**C3 — usbmon, to cross-check our own tap against the wire.** Settles whether
byte 0 really is a report ID, and how large the on-the-wire report is:

```
sudo modprobe usbmon
ls /sys/kernel/debug/usb/usbmon            # pick the bus of the 007e:05a4 device
sudo tcpdump -i usbmon1 -w captures/vkb.pcap
```

Expect HID `GET_REPORT` / `SET_REPORT` control transfers (`bmRequestType 0xA1` in
/ `0x21` out, `bRequest 0x01`) with the *report type* in the high byte of `wValue`
— type 3 is feature (§9 concluded feature reports from the `HidD_GetFeature` /
`HidD_SetFeature` slot resolution, §6 item 6). Treat that as the shape to confirm,
not an assumption: if the answers instead arrive on an interrupt-IN endpoint, that
is a finding about our side of the mapping and belongs in §9.

## D. Probe order once the device is on the bench

Read-only first; nothing below `--yes`-gated until you have read it.

1. `scan` → the real VID/PID and paths.
2. `monitor --polls 20` (add `--tap captures/idle.jsonl`) → does the device push
   reports unprompted? It should not: the engines never call
   `HidD_GetInputReport` / `HidD_SetOutputReport` (§6 item 6), so an unsolicited
   report here would be news.
3. `read <cmd> <addr> 64 --tap captures/read.jsonl` with the smallest command byte
   that §A produced → this one exchange settles **(1)**, **(2)**, **(3)**, **(4)**
   and confirms the command byte for **(5)**.
4. `--partial-write --partial-mask 3F --partial-cmd <cmd> --tap captures/partial.jsonl partial`
   (needs `--yes` on hardware) → which ACK pair this device class answers,
   classic `5A A5` or next-gen `55 A5` (§10.2), and the section-list command byte.
5. `short <cmd>` for a query that cannot change state — `cmd_READ_CPUID` is named
   in the log template at `0xdac689`, and its command byte is in the profile INI.
   This pins whether a §4 reply carries a header at all (the `short-reply` case the
   analyser separates).

6. `backup <cmd> <addr> <len> --out captures/region.bin`, then after any write,
   `diff <cmd> <addr> <len> --file captures/region.bin`. Whether `diff` is
   meaningful depends on **(4)**: if the device treats `HDR+4` as authoritative, a
   re-read is a true second copy; if it keeps its own pointer, you must re-read
   from a fresh command, and only then compare.

## E. Turning a wire log into the port's capture format

`analyse` reads JSON Lines: one record per report, in order, with an empty poll as
`null`. A pcap is not accepted directly on purpose — the interesting part is the
report payload after the USB metadata is stripped, and that transcription is a
judgement call a script should not make for you. Write the frames out one per line
(`tx`/`rx`, `-` meaning "polled, answered nothing"; spaces inside the hex are
ignored) and feed them through the writer:

```
# frames.txt, oldest first:
#   tx 00 a5 8f 40 00 …
#   rx -
#   rx 00 5a 8f 20 00 …
python3 - <<'PY'
from port.capture import CaptureWriter
with open("frames.txt") as fh, \
        CaptureWriter("captures/from_pcap.jsonl", header={"source": "wireshark"}) as cap:
    for line in fh:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        direction, _, hexlit = line.partition(" ")
        hexlit = hexlit.strip().replace(" ", "")
        cap.record(direction, None if hexlit == "-" else bytes.fromhex(hexlit))
PY
python3 -m port analyse captures/from_pcap.jsonl
```

Keep byte 0 exactly as the capture shows it: byte 0 is the thing §6 item 1 is about,
so trimming it destroys the evidence. A frame that ends mid-header is reported as
`truncated` rather than guessed at, so an incomplete transcription shows up as a
count instead of a wrong answer.

## F. What "done" looks like

- [ ] every `analyse` line prints a value instead of "no evidence"
- [ ] the settled numbers go into `port/config.py` (`report_id`, `report_size`,
      `report_id_mode`, `header_offset`, `reply_header_offset`,
      `advance_addr_per_chunk`) and the §10.1 default table in the spec
- [ ] the "not statically resolvable, §6 item 5" hedges come out of the CLI help
      and §6/§10 wording, replaced by the recovered command bytes
- [ ] the capture is replayed as a fixture: `--from-capture` of a real session
      under the same settings reproduces the recorded payload byte for byte
      (`python3 -m pytest -q tests` still green, currently 90 cases)
- [ ] §6 items 1-5 re-graded: **(B)** capture-confirmed, **(A)** proven statically,
      and anything the capture failed to answer stays **(C)** rather than drifting
      into the code as a guess

## G. Safety notes for a real device

- `write`, `restore`, `partial`, `mask --send`, `short` and `monitor --cmd` exit 2
  without `--yes` on a real link. That gate runs before `hidapi` is touched, so a
  forgotten `--yes` cannot half-open a device.
- `backup` before every write, and keep the `.json` manifest: `restore` reads the
  address back from it, and `diff` is the only honest comparison — there is no
  automatic read-back verify, because until §6 item 4 is settled a second read is
  not guaranteed to be a second copy of the same bytes.
- Never mix bootloader/fw geometry (`--fw`, report size 969 per §10.1) with a
  normal-mode device.
- Do not write an address you cannot name. Nothing in the port models what a
  region means; it only moves bytes (§6 UI policy).
- Captures can contain a device serial. Keep them in `captures/` (gitignored);
  commit only a synthetic excerpt after reading it yourself.

