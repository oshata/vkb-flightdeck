"""All device-dependent numbers live here — nothing is hardcoded (spec §6, §10)."""
from dataclasses import dataclass, field


@dataclass
class Config:
    # --- addressing -----------------------------------------------------
    vid: int | None = None
    pid: int | None = None
    path: str | None = None          # hidapi path, wins over vid/pid when set
    # --- report geometry (from the device descriptor, spec §8/§10) ------
    report_id: int = 0               # DFM default ReportID = 0 (§6 item 1)
    input_id: int = 1                # DFM default Input_ID = 1
    report_size: int = 64            # 0xf0819e FeatureReportByteLength, ID incl.
    fw_report_size: int = 969        # 0xf08a5c (bootloader/fw mode)
    # --- transfer ceilings (spec §3 step 10) ----------------------------
    max_read_chunk: int = 969        # 0xf08a60 default (0x3c9)
    max_call_bytes: int = 1050       # 0x111 clamp at 0x4e4ee9
    buffer_bytes: int = 1050         # FillChar(0xfbaa80,0,0x41a), §3 step 1
    # Index of the 8-byte HDR inside the *app-shaped* buffer (buffer[0] ==
    # 0xfbaa80[0]). Both engines put it one byte in whenever a report ID is in
    # play: engine A copies the header to 0xfbaa80 + esi where
    # esi = (arg1 != 0) (§8, 0x4e527a-0x4e5280), engine B copies it to
    # 0xfbaa80 + 1 unconditionally (`mov $0x1,%al` @ 0x4e56b0, then
    # `and $0xff,%eax; add $0xfbaa80,%eax` @ 0x4e56df/0x4e56eb — eax is *not*
    # the FillChar return value, it is overwritten at 0x4e56b0). hidapi always
    # puts the report ID in byte 0, so the default is 1 for both; set them to 0
    # only for a handle that carries ID-less reports (§6 item 1).
    header_offset: int = 1
    long_write_header_offset: int = 1
    # The reply side does *not* mirror the request side: engine A reads the
    # answer from the literal `0xfbaa81` — `mov 0xfbaa81,%al` @ 0x4e4f39
    # (marker test) and `push $0xfbaa81` @ 0x4e4f4b (8-byte header copy) —
    # never `0xfbaa80 + esi`. So a request built with header_offset = 0 still
    # gets parsed at 1 (spec §3, §8; §10.1 `reply_header_offset`).
    reply_header_offset: int = 1
    # §3 step 3 / §6 item 4: each engine writes HDR+4 exactly once per transfer
    # from a once-written local (engine A -0x44(%ebp) @ 0x4e5267 → 0xfbbeb0 @
    # 0x4e5420; engine B -0x78(%ebp) @ 0x4e5695 → 0xfbbeb0 @ 0x4e56e4), while
    # the moving counters are byte units (engine B: `add %ax,%di` @ 0x4e57d3,
    # `sub %di,%cx` @ 0x4e56bf). So the reference client repeats the caller's
    # address in every request and the device advances its own pointer. Set this
    # True to emit an advancing HDR+4 instead (an older reading of the engine,
    # kept as an escape hatch for firmwares that want it).
    advance_addr_per_chunk: bool = False
    # --- timing (config-driven: Read_Delay1/2, spec §10) ----------------
    inter_chunk_delay_ms: int = 0    # Sleep([0xf086cd]) @ 0x4e5788 (Misc\Read_Delay2)
    read_delay1_ms: int = 4          # Misc\Read_Delay1 (§10): inter-command delay
                                     # (`push 4 / call 0xda939c` @ 0x4e5773, plus
                                     # ShortCMD's pre-read Sleep)
    poll_ms: int = 10                # Sleep(10) between reply polls
    first_reply_polls: int = 10      # 10 x 10 ms, §3 step 3
    reply_timeout_ms: int = 1000     # §3 step 5
    write_retries: int = 2           # retry counter -0x54(%ebp), §3 step 5
    # --- framing ambiguity that only a live capture can settle (§6 #1) --
    # "prepend": payload passed without the ID byte, hidapi adds it
    # "inline" : buffer[0] IS the 0xA5/0x5A marker byte, length = report_size
    report_id_mode: str = "prepend"
    verify_reply_crc: bool = True
    # §5 proves the header CRC covers "the payload" but not whether that means
    # the payload of *this* report or of the transfer so far. Unresolved; the
    # scope is a knob ("payload" or "cumulative").
    reply_crc_scope: str = "payload"    # §3 step 7
    # --- section-list masks (spec §10, §10.2) -----------------------------
    # The reference app gates *which* profile sections a write touches with five
    # INI settings, read out of zconfig_GNX_profiles.ini (0xdac4c3) by
    # sub_40B04C: key "PartialWrite" at 0x40b99f (ReadInteger & 1 -> 0xf08989),
    # "PartialWriteMask" at 0x40ba1f and "PartialWriteMaskNG" at 0x40ba39
    # (HexToInt(ReadString) -> the byte at 0xf086e3 / the word at 0xf086e4,
    # written back at 0x40ba71 / 0x40ba8a), plus "PartialCalibration" at
    # 0x40ba46 and "PartialCalibrationMask" at 0x40ba60. The image carries the
    # INI fallback literals next to the keys: 'FF' (0xdac0eb), 'FFFF'
    # (0xdac106), 'FF' (0xdac13f), so the masks are hex strings, not numbers.
    partial_write: bool = False
    partial_write_mask: int | None = None
    partial_write_mask_ng: int | None = None
    partial_calibration: bool = False
    partial_calibration_mask: int | None = None
    # Right Alt / right Ctrl stand in for the INI enable switch: the app calls
    # GetAsyncKeyState(VK_RMENU 0xa4) @ 0x410a32 and GetAsyncKeyState(VK_RCONTROL
    # 0xa5) @ 0x410a41, and consults that result only when the enable global
    # 0xf08989 is *clear* (cmpb $0x0,0xf08989 @ 0x410a59, test %al,%al @ 0x410a62)
    # -- either one opens the gate. Modelled as a flag, not a live key poll.
    partial_force_keys: bool = False
    # Partial-write handshake (§10.2): the app polls the ACK report 5 times with
    # Sleep(10) between tries (`push $0xa / call 0xda939c` + `cmp $0x5,%esi` @
    # 0x410b88-0x410be4 and 0x410c08-0x410c64) and then waits 1000 ms when the
    # device answered (`mov $0x3e8,%esi` @ 0x410bdb / 0x410c5b).
    partial_ack_polls: int = 5
    partial_settle_ms: int = 1000


def parse_block_mask(text: str | None) -> int | None:
    """Parse an INI mask literal the way the profiles INI stores one.

    'FF' -> 0xFF, 'FFFF' -> 0xFFFF, '0x0f' -> 0x0F, ''/None -> None. The three
    mask defaults in the image are exactly the literals 'FF', 'FFFF' and 'FF'
    (0xdac0eb / 0xdac106 / 0xdac13f).
    """
    if text is None:
        return None
    s = text.strip().lower()
    if s.startswith("0x"):
        s = s[2:]
    if not s:
        return None
    return int(s, 16)

