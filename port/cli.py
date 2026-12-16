"""Command-line front end for the port — stdlib only (spec §6 UI policy).

The reference app's windows are *evidence*, not a layout to copy (§6 "UI
policy"), so this is our own surface: it exposes what `port/` can honour today —
the link, the two block engines, the short-frame path, and the profile-section
masks of §10/§10.2/§10.3. It deliberately does not pretend to edit profiles,
curves, buttons or LED events: nothing here decodes that content, and several
short-command bytes are still unresolved (§6 item 5), so those buttons would be
lies.

    python3 -m port --help
    python3 -m port --mock --ng sections                   # label table, no device
    python3 -m port --mock --ng mask --on Curves --on Buttons
    python3 -m port --mock --partial-write --partial-mask 3F partial
    python3 -m port --partial-write --partial-mask 3F partial --dry-run
    python3 -m port --vid 0x007e --pid 0x05a4 read 0x0f 0 64 --out dump.bin
    python3 -m port --mock short 0x12 --word 0x2211        # raw §4 frame

The settings (link geometry, section masks) are global, so they go *before* the
verb; only the verb's own arguments follow it.
Exit codes: 0 = the operation happened, 1 = device/transfer/argument error.
Flags that name a setting reuse the §10.1 INI key names one-for-one
(`--partial-write` ↔ `PartialWrite`, `--partial-mask` ↔ `PartialWriteMask`, …) so
a future INI reader can be wired in without renaming anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time

from .block_io import (MASK_BITS_CLASSIC, MASK_BITS_NG, PARTIAL_SECTIONS_GLOBAL,
                       PARTIAL_SECTIONS_PROFILE, PartialOutcome, TransferError,
                       block_read, block_write, effective_partial_mask,
                       negotiate_read_block, partial_sections,
                       partial_write_report, send_partial_mask)
from .capture import (CaptureError, CaptureWriter, TappingLink, analyse_capture,
                      classify, load_capture, summarise, transactions)
from .config import Config, parse_block_mask
from .crc import crc32_image
from .frame import MARKER_REPLY, FrameError
from .hid_link import DeviceNotFound, HidLink
from .mock import MockLink
from .nvram import diff_nvram, inspect_nvram
from .replay import ReplayError, ReplayLink
from .short_cmd import build_short_frame, short_cmd

# Labels for the calibration mask. TFORM18 has no section names: eight boxes
# captioned " #1".." #8" (dfm_text/TFORM18.dfm.txt:158..:137), which is why §10.3
# says that mask carries no labels. The box numbers are a UI convenience; the
# wire value is still one unnamed byte.
CALIBRATION_LABELS = tuple(f"calibration box #{i + 1}" for i in range(8))


# ---------------------------------------------------------------------------
# argument parsing
# ---------------------------------------------------------------------------

def _num(text: str) -> int:
    """Accept 64, 0x40 and 0b1010 — used for addresses, sizes, command bytes."""
    try:
        return int(text, 0)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number: {text!r}")


def _mask_arg(text: str) -> int | None:
    """An INI mask literal the way the profiles INI stores one (§10.1 defaults
    are the strings 'FF', 'FFFF', 'FF'), or 'none' for "no mask loaded"."""
    if text.strip().lower() in ("none", "-"):
        return None
    try:
        return parse_block_mask(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a hex mask: {text!r}")


def _link_options() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False)
    g = p.add_argument_group("link / geometry (§1, §8, §10)")
    g.add_argument("--mock", action="store_true",
                   help="talk to port.mock.MockLink instead of a real device")
    g.add_argument("--from-capture", dest="from_capture", default=None,
                   metavar="FILE", help="answer from a recorded session "
                   "(port/replay.py) instead of a device: rehearse a real "
                   "capture offline, or replay it to check your settings")
    g.add_argument("--tap", default=None, metavar="FILE",
                   help="record every feature report of this run to a capture "
                   "file; read it back with `analyse`")
    g.add_argument("--yes", action="store_true",
                   help="confirm a state-changing verb against a real device "
                   "(required for write / restore / partial / mask --send / "
                   "short unless --mock or --from-capture is in play)")
    g.add_argument("--vid", type=_num, default=None, help="device VID, e.g. 0x007e")
    g.add_argument("--pid", type=_num, default=None, help="device PID, e.g. 0x05a4")
    g.add_argument("--path", default=None, help="hidapi path (wins over --vid/--pid)")
    g.add_argument("--report-id", dest="report_id", type=_num, default=None,
                   help="report ID byte in buffer[0] (DFM default 0, §10.1)")
    g.add_argument("--input-id", dest="input_id", type=_num, default=None,
                   help="Input_ID (§10.1); the engines do not use it, recorded only")
    g.add_argument("--report-size", dest="report_size", type=_num, default=None,
                   help="FeatureReportByteLength, ID included (default 64)")
    g.add_argument("--fw-report-size", dest="fw_report_size", type=_num, default=None,
                   help="fw/bootloader report size (default 969)")
    g.add_argument("--report-id-mode", dest="report_id_mode",
                   choices=("prepend", "inline"), default=None,
                   help="how buffer[0] maps onto hidapi's report ID (§6 item 1)")
    g.add_argument("--header-offset", dest="header_offset", type=_num, default=None,
                   help="where the 8-byte HDR sits in a request (default 1)")
    g.add_argument("--reply-header-offset", dest="reply_header_offset", type=_num,
                   default=None, help="where the reply HDR is read (default 1, §8)")
    g.add_argument("--long-write-header-offset", dest="long_write_header_offset",
                   type=_num, default=None, help="HDR offset for engine B (default 1)")
    g.add_argument("--max-read-chunk", dest="max_read_chunk", type=_num, default=None,
                   help="the 0xf08a60 ceiling")
    g.add_argument("--max-call-bytes", dest="max_call_bytes", type=_num, default=None,
                   help="the 0x111 clamp of §3 step 10")
    g.add_argument("--buffer-bytes", dest="buffer_bytes", type=_num, default=None,
                   help="engine B buffer size (FillChar 0x41a)")
    g.add_argument("--advance-addr-per-chunk", action="store_true",
                   help="emit an advancing HDR+4; the binary repeats the address")
    g.add_argument("--no-verify-crc", action="store_true",
                   help="skip the reply payload CRC check (§3 step 7)")
    g.add_argument("--reply-crc-scope", dest="reply_crc_scope",
                   choices=("payload", "cumulative"), default=None,
                   help="§3 step 7: the unresolved CRC scope, kept as a knob")
    g.add_argument("--poll-ms", dest="poll_ms", type=_num, default=None)
    g.add_argument("--first-reply-polls", dest="first_reply_polls", type=_num,
                   default=None)
    g.add_argument("--reply-timeout-ms", dest="reply_timeout_ms", type=_num,
                   default=None)
    g.add_argument("--write-retries", dest="write_retries", type=_num, default=None)
    g.add_argument("--inter-chunk-delay-ms", dest="inter_chunk_delay_ms", type=_num,
                   default=None, help="Misc\\Read_Delay2")
    g.add_argument("--read-delay1-ms", dest="read_delay1_ms", type=_num, default=None,
                   help="Misc\\Read_Delay1")
    return p


def _partial_options() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False)
    g = p.add_argument_group("section-list mask (§10.1, §10.2, §10.3)")
    g.add_argument("--ng", action="store_true",
                   help="next-gen device class: the mask is the WORD at 0xf086e4 "
                        "(16 bits, both panels) instead of the byte at 0xf086e3")
    g.add_argument("--partial-write", action="store_true", help="INI PartialWrite")
    g.add_argument("--partial-mask", dest="partial_write_mask", type=_mask_arg,
                   default=None, help="INI PartialWriteMask, hex literal like 'FF'")
    g.add_argument("--partial-mask-ng", dest="partial_write_mask_ng", type=_mask_arg,
                   default=None,
                   help="INI PartialWriteMaskNG, hex literal like 'FFFF'")
    g.add_argument("--partial-calibration", action="store_true",
                   help="INI PartialCalibration")
    g.add_argument("--calibration-mask", dest="partial_calibration_mask",
                   type=_mask_arg, default=None,
                   help="INI PartialCalibrationMask (8 bits, no section names)")
    g.add_argument("--force-keys", action="store_true",
                   help="model the right Alt / right Ctrl override (§10.2: "
                        "GetAsyncKeyState 0xa4 / 0xa5 @ 0x410a32 / 0x410a41)")
    g.add_argument("--no-force-keys", action="store_true",
                   help="force that override off even though a mask was given")
    g.add_argument("--partial-cmd", dest="partial_cmd", type=_num, default=None,
                   help="short-frame command byte (not statically resolvable, "
                        "§6 item 5; default is the report ID)")
    g.add_argument("--partial-ack-polls", dest="partial_ack_polls", type=_num,
                   default=None, help="ACK probe window, app default 5")
    g.add_argument("--partial-settle-ms", dest="partial_settle_ms", type=_num,
                   default=None, help="settle after an ACK, app default 1000")
    return p


def build_parser() -> argparse.ArgumentParser:
    # The link/geometry and section-mask settings are global (they configure the
    # same Config for every verb), so they are declared once on the root parser:
    # put them before the verb, e.g. `port --mock --partial-mask 3F partial`.
    link, partial = _link_options(), _partial_options()
    ap = argparse.ArgumentParser(
        prog="python3 -m port",
        parents=[link, partial],
        description="Linux front end for the VKBDevCfg HID protocol "
                    "(docs/protocol_spec.md): our own surface, faithful wire "
                    "semantics.",
        epilog="Pass --mock to run any of this with no device attached. "
               "Settings that mirror an INI key take the key's own name.")
    ap.add_argument("--print-config", action="store_true",
                    help="print the resolved settings as §10.1 INI key=value "
                         "lines and exit")
    sub = ap.add_subparsers(dest="command", required=True)

    sub.add_parser("scan", help="list the HID devices hidapi sees")

    sp = sub.add_parser("sections",
                        help="print the mask bit -> profile-section table (§10.3)")
    sp.add_argument("mask", nargs="?", type=_mask_arg, default=None,
                    help="mask to describe (hex, e.g. 3F); default: the resolved one")

    sp = sub.add_parser("mask",
                        help="show or build a section-list mask; --send transmits it")
    sp.add_argument("--on", action="append", default=[], metavar="SECTION",
                    help="set bits whose label matches (case-insensitive, inner "
                         "spaces collapsed)")
    sp.add_argument("--off", action="append", default=[], metavar="SECTION",
                    help="clear bits whose label matches")
    sp.add_argument("--bits", default=None, metavar="LIST",
                    help="explicit bit list, e.g. '0,2,10'")
    sp.add_argument("--set", dest="set_mask", type=_mask_arg, default=None,
                    help="raw mask value, hex literal")
    sp.add_argument("--calibration", action="store_true",
                    help="work on the 8-bit calibration mask instead")
    sp.add_argument("--send", action="store_true",
                    help="send the result; the gate at 0x410a59 only opens with "
                         "--partial-write or --force-keys")

    sp = sub.add_parser("partial",
                        help="run the §10.2 section-list pre-pass on the device")
    sp.add_argument("--calibration", action="store_true",
                    help="use the calibration gate and mask instead")
    sp.add_argument("--dry-run", action="store_true",
                    help="print the frame that would go out; do not touch a link")
    sp.add_argument("--tolerate-fault", action="store_true",
                    help="return the `fault` outcome instead of raising, which is "
                         "all the binary itself does (§10.2)")

    sp = sub.add_parser("read", help="engine A block read (port of sub_4e4e30)")
    sp.add_argument("cmd", type=_num, help="command byte (see §6 item 5)")
    sp.add_argument("addr", type=_num, help="the HDR+4 address field")
    sp.add_argument("size", type=_num, help="bytes to fetch")
    sp.add_argument("--fw", action="store_true",
                    help="use the fw/bootloader size in the chunk ladder")
    sp.add_argument("--out", default=None, help="write the payload to a file")

    sp = sub.add_parser("write", help="engine B long write (port of sub_4e5514)")
    sp.add_argument("cmd", type=_num, help="command byte")
    sp.add_argument("file", help="payload file, or '-' for stdin")
    sp.add_argument("--addr", type=_num, default=0)
    sp.add_argument("--no-ack", action="store_true",
                    help="advance by the chunk instead of by the reply's size field")

    sp = sub.add_parser("short", help="send one headerless short frame (§4)")
    sp.add_argument("cmd", type=_num, help="command byte (per device class)")
    sp.add_argument("--byte", type=_num, default=0, help="byte param at frame[2]")
    sp.add_argument("--word", type=_num, default=0, help="LE word param at frame[3:5]")
    sp.add_argument("--no-reply", action="store_true", help="do not read a reply back")

    sp = sub.add_parser("analyse",
                        help="read a capture file and answer the open questions "
                             "of §6 from it")
    sp.add_argument("capture", help="capture file written by --tap")
    sp.add_argument("--json", action="store_true",
                    help="dump the findings as JSON instead of prose")
    sp.add_argument("--frames", action="store_true",
                    help="also print the per-frame table")

    sp = sub.add_parser("monitor",
                        help="poll feature reports and print what answers "
                             "(combine with --tap to keep a recording)")
    sp.add_argument("--cmd", type=_num, default=None,
                    help="send this short command byte first, then poll (§4); "
                         "needs --yes on a real device")
    sp.add_argument("--byte", type=_num, default=0)
    sp.add_argument("--word", type=_num, default=0)
    sp.add_argument("--polls", type=_num, default=20,
                    help="reports to collect before stopping")
    sp.add_argument("--interval-ms", dest="interval_ms", type=_num, default=50,
                    help="sleep between polls")
    sp.add_argument("--max-ms", dest="max_ms", type=_num, default=5000,
                    help="wall-clock budget for the loop")
    sp.add_argument("--no-drain", action="store_true",
                    help="keep whatever is already waiting instead of flushing it")

    sp = sub.add_parser("backup",
                        help="engine A read into a file plus a checksum manifest")
    sp.add_argument("cmd", type=_num, help="command byte (see §6 item 5)")
    sp.add_argument("addr", type=_num)
    sp.add_argument("size", type=_num)
    sp.add_argument("--out", required=True, help="where to write the bytes")
    sp.add_argument("--fw", action="store_true")

    sp = sub.add_parser("restore",
                        help="engine B write of a file taken by `backup`")
    sp.add_argument("cmd", type=_num)
    sp.add_argument("file", help="payload file; its .json manifest is honoured")
    sp.add_argument("--addr", type=_num, default=None,
                    help="default: the address recorded by `backup`")
    sp.add_argument("--no-ack", action="store_true")

    sp = sub.add_parser("diff",
                        help="compare a device region against a file, byte by byte")
    sp.add_argument("cmd", type=_num)
    sp.add_argument("addr", type=_num)
    sp.add_argument("size", type=_num, help="0 = the file's own length")
    sp.add_argument("--file", required=True)
    sp.add_argument("--fw", action="store_true")

    sp = sub.add_parser("ui",
                        help="launch the Phase 1 local web bench UI "
                             "(scan, backup/diff/restore, masks, capture analyser)")
    sp.add_argument("--host", default="127.0.0.1",
                    help="bind address (default 127.0.0.1)")
    sp.add_argument("--port", type=int, default=8765,
                    help="TCP port (default 8765, 0 = ephemeral)")
    sp.add_argument("--no-open", action="store_true",
                    help="do not auto-open a browser tab")
    sp.add_argument("--captures-dir", default="captures",
                    help="directory for tap/imported .jsonl captures")
    sp.add_argument("--backups-dir", default="backups",
                    help="directory for saved .bin backups and manifests")

    sp = sub.add_parser("inspect-nvram",
                        help="[Experimental] read-only Phase 2 NVRAM / .cfg layout inspector")
    sp.add_argument("file", help="binary dump (.bin / .cfg) to inspect")
    sp.add_argument("--rc4-key", dest="rc4_key", default=None,
                    help="optional hex RC4 key for Classic encrypted NVRAM")
    sp.add_argument("--json", action="store_true",
                    help="print full inspection payload as JSON")

    sp = sub.add_parser("diff-nvram",
                        help="[Experimental] compare two NVRAM / .cfg dumps across tables and bytes")
    sp.add_argument("file_a", help="first binary dump (.bin / .cfg)")
    sp.add_argument("file_b", help="second binary dump (.bin / .cfg)")
    sp.add_argument("--rc4-key", dest="rc4_key", default=None,
                    help="optional hex RC4 key for Classic encrypted NVRAM")
    sp.add_argument("--json", action="store_true",
                    help="print full diff payload as JSON")
    return ap


def config_from_args(a: argparse.Namespace) -> Config:
    """Build a Config from the flags. Options the subcommand does not offer are
    simply absent from the namespace, so they keep their §-pinned defaults."""
    cfg = Config()
    for name in ("vid", "pid", "path", "report_id", "input_id", "report_size",
                 "fw_report_size", "report_id_mode", "header_offset",
                 "reply_header_offset", "long_write_header_offset",
                 "max_read_chunk", "max_call_bytes", "buffer_bytes",
                 "reply_crc_scope", "poll_ms", "first_reply_polls",
                 "reply_timeout_ms", "write_retries", "inter_chunk_delay_ms",
                 "read_delay1_ms", "partial_write_mask", "partial_write_mask_ng",
                 "partial_calibration_mask", "partial_ack_polls",
                 "partial_settle_ms"):
        val = getattr(a, name, None)
        if val is not None:
            setattr(cfg, name, val)
    if getattr(a, "advance_addr_per_chunk", False):
        cfg.advance_addr_per_chunk = True
    if getattr(a, "no_verify_crc", False):
        cfg.verify_reply_crc = False
    # The section flags carry the §10.1 key names one-for-one.
    cfg.partial_write = getattr(a, "partial_write", False) or cfg.partial_write
    cfg.partial_calibration = (getattr(a, "partial_calibration", False)
                               or cfg.partial_calibration)
    if getattr(a, "force_keys", False):
        cfg.partial_force_keys = True
    if getattr(a, "no_force_keys", False):
        cfg.partial_force_keys = False
    return cfg


_TAPS: list[CaptureWriter] = []

# The verbs that put bytes on a device that could then act on them. `read`,
# `analyse`, `sections`, `mask` (without --send), `scan` and `monitor`'s polls are
# read-only by comparison; a short command or a section-list frame can change
# device state, and engine B is a plain write.
STATE_CHANGING = ("write", "restore", "partial", "short")

_CFG_SNAPSHOT = ("report_id", "input_id", "report_size", "fw_report_size",
                 "report_id_mode", "header_offset", "reply_header_offset",
                 "long_write_header_offset", "advance_addr_per_chunk",
                 "reply_crc_scope", "poll_ms", "first_reply_polls",
                 "reply_timeout_ms", "inter_chunk_delay_ms", "read_delay1_ms")


def open_link(a: argparse.Namespace, cfg: Config):
    """Mock > recorded session > real device, optionally wrapped in a tap."""
    if getattr(a, "from_capture", None):
        link = ReplayLink.from_capture(a.from_capture)
    elif getattr(a, "mock", False):
        link = MockLink()
    else:
        link = HidLink.open(cfg)
    tap = getattr(a, "tap", None)
    if tap:
        cap = CaptureWriter(tap, header={
            "verb": a.command, "argv": getattr(a, "argv", sys.argv[1:]),
            "cfg": {name: getattr(cfg, name) for name in _CFG_SNAPSHOT}})
        _TAPS.append(cap)
        link = TappingLink(link, cap)
    return link


def close_taps() -> None:
    """Called from main() so a capture survives an error path or Ctrl-C."""
    for cap in _TAPS:
        cap.close()
    _TAPS.clear()


def needs_yes(a: argparse.Namespace) -> bool:
    """A real link plus an unconfirmed state-changing verb. A replay or a mock
    cannot hurt anything, so they stay friction-free (and testable)."""
    return not (getattr(a, "mock", False) or getattr(a, "from_capture", None)
                or getattr(a, "yes", False))


def refuse(a: argparse.Namespace, what: str) -> int:
    print(f"refused: {what} changes device state and the link is a real device.\n"
          "  re-run with --yes to confirm, or with --mock / --from-capture FILE "
          "to rehearse the same command first. A `backup` of the region you are "
          "about to overwrite costs one read.", file=sys.stderr)
    return 2


# ---------------------------------------------------------------------------
# mask table helpers (§10.3)
# ---------------------------------------------------------------------------

def _label_table(ng: bool, calibration: bool = False) -> tuple[str, ...]:
    """The label table for the mask width in play. Calibration has no names in
    the .dfm at all, so it gets box numbers (UI-only, §10.3)."""
    if calibration:
        return CALIBRATION_LABELS
    return (PARTIAL_SECTIONS_PROFILE + PARTIAL_SECTIONS_GLOBAL
            if ng else PARTIAL_SECTIONS_PROFILE)


def _width(ng: bool, calibration: bool = False) -> int:
    """8 bits for a classic (byte at 0xf086e3) or calibration mask, 16 for the
    next-gen word at 0xf086e4."""
    return MASK_BITS_NG if (ng and not calibration) else MASK_BITS_CLASSIC


def _norm(name: str) -> str:
    """Fold a label for matching: case-insensitive, inner spaces collapsed — so
    'external devices' matches the .dfm's 'External  Devices' (two spaces)."""
    return " ".join(name.split()).casefold()


def _label_index(table: tuple[str, ...]) -> dict[str, list[int]]:
    """label -> bit indices. One label can name two bits: the global panel
    repeats Common / Physical AXES / External  Devices / LED Events at Tag 0/4,
    1/5, 2/6, 3/7, and those are separate switches that merely share a caption
    (§10.3), so every bit stays individually addressable."""
    out: dict[str, list[int]] = {}
    for bit, name in enumerate(table):
        out.setdefault(_norm(name), []).append(bit)
    return out


def _fmt_mask(mask: int | None, ng: bool, calibration: bool = False) -> str:
    """Render a mask the way the INI stores it: uppercase hex, zero-padded to
    the mask width ('FF' / 'FFFF', §10.1)."""
    if mask is None:
        return "none"
    return f"{mask:0{_width(ng, calibration) // 4}X}"


def _selected(mask: int, ng: bool, calibration: bool = False) -> list[tuple[int, str]]:
    """(bit, label) for every set bit, using the label table for the mask in
    play. `partial_sections` only knows the profile/global captions, so the
    calibration mask (which has no captions at all in TFORM18) is listed here."""
    if not calibration:
        return partial_sections(mask, limit=len(_label_table(ng)))
    return [(bit, CALIBRATION_LABELS[bit])
            for bit in range(len(CALIBRATION_LABELS)) if (mask >> bit) & 1]


def _print_mask(cfg: Config, mask: int | None, *, ng: bool,
                calibration: bool = False) -> None:
    width = _width(ng, calibration)
    key = ("PartialCalibrationMask" if calibration
           else "PartialWriteMaskNG" if ng else "PartialWriteMask")
    where = ("a separate 8-bit calibration mask (§10.1)" if calibration
             else "the 0xf086e4 word" if width == MASK_BITS_NG
             else "the 0xf086e3 byte")
    print(f"mask width   : {width} bits ({where})")
    print(f"INI literal  : {key}={_fmt_mask(mask, ng, calibration)}")
    if mask is None:
        print("               no mask loaded -> the §10.2 pre-pass never runs")
        return
    if mask == (1 << width) - 1:
        print("               all ones -> no-op: the app jumps past the whole "
              "partial path (cmp $0xffff @ 0x410b1c)")
        return
    print(f"effective    : {effective_partial_mask(cfg, ng=ng, calibration=calibration):#06x}")
    for bit, name in _selected(mask, ng, calibration):
        print(f"  bit {bit:2d}  {name}")


def _resolve_bits(a: argparse.Namespace, base: int | None,
                  table: tuple[str, ...], width: int) -> int:
    """Apply --set / --bits / --on / --off to a starting mask, refusing anything
    that would need bits the chosen global cannot carry."""
    mask = base if base is not None else 0
    if a.set_mask is not None:
        mask = a.set_mask
    if a.bits:
        wanted = {int(t, 0) for t in a.bits.replace(",", " ").split()}
        over = sorted(b for b in wanted if b >= width)
        if over:
            raise SystemExit(
                f"error: bits {over} do not exist in a {width}-bit mask; bits 8-15 "
                "only survive on a next-gen connection (the classic builder masks "
                "them off, `and $0xff` @ 0x410bee) — pass --ng for the word form")
        mask = 0
        for bit in wanted:
            mask |= 1 << bit
    index = _label_index(table)
    for name in a.on:
        hits = index.get(_norm(name))
        if not hits:
            raise SystemExit(f"error: no section named {name!r}. "
                             f"Known: {', '.join(sorted(set(table)))}")
        for bit in hits:
            mask |= 1 << bit
        if len(hits) > 1:
            print(f"note: {name!r} names {len(hits)} separate bits "
                  f"{'/'.join(str(h) for h in hits)} — the .dfm repeats that "
                  "caption, and each bit stays an individual switch (§10.3)")
    for name in a.off:
        hits = index.get(_norm(name))
        if not hits:
            raise SystemExit(f"error: no section named {name!r}")
        for bit in hits:
            mask &= ~(1 << bit)
    if mask >> width:
        raise SystemExit(
            f"error: mask {mask:#x} needs more than {width} bits — bits 8-15 are "
            "dropped on a classic connection (`and $0xff` @ 0x410bee); pass --ng")
    return mask & ((1 << width) - 1)


def _ini_lines(cfg: Config) -> list[str]:
    """The resolved settings as §10.1 INI key=value lines (what a future
    zconfig_GNX_profiles.ini writer would emit; masks stay hex strings)."""
    def hexlit(value: int | None, bits: int) -> str:
        return "none" if value is None else f"{value:0{bits // 4}X}"
    return [
        f"ReportID={cfg.report_id}",
        f"Input_ID={cfg.input_id}",
        f"FeatureReportByteLength={cfg.report_size}",
        f"Misc\\Read_Delay1={cfg.read_delay1_ms}",
        f"Misc\\Read_Delay2={cfg.inter_chunk_delay_ms}",
        f"PartialWrite={1 if cfg.partial_write else 0}",
        f"PartialWriteMask={hexlit(cfg.partial_write_mask, MASK_BITS_CLASSIC)}",
        f"PartialWriteMaskNG={hexlit(cfg.partial_write_mask_ng, MASK_BITS_NG)}",
        f"PartialCalibration={1 if cfg.partial_calibration else 0}",
        "PartialCalibrationMask="
        f"{hexlit(cfg.partial_calibration_mask, MASK_BITS_CLASSIC)}",
        "# right Alt (0xa4) / right Ctrl (0xa5) override = "
        f"{1 if cfg.partial_force_keys else 0}",
    ]


def _hexdump(data: bytes) -> str:
    lines = []
    for at in range(0, len(data), 16):
        row = data[at:at + 16]
        hexs = " ".join(f"{b:02x}" for b in row)
        text = "".join(chr(b) if 32 <= b < 0x7f else "." for b in row)
        lines.append(f"{at:06x}  {hexs:<47}  |{text}|")
    return "\n".join(lines)


def _describe_outcome(status: str) -> str:
    return {
        "disabled": "gate closed (no enable INI key, no force key, or busy) — "
                    "the app jumps to 0x410caf",
        "no-op": "the mask selects every section, so the partial path is skipped "
                 "(0x410b1c-0x410b23) and a full write follows",
        "ok": "the device echoed the ACK pair",
        "fault": "no ACK inside the probe window -> `cmd Partial Write Fault` "
                 "(0xdac648, loaded @ 0x410c72)",
    }.get(status, status)


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------

def cmd_scan(a: argparse.Namespace, cfg: Config) -> int:
    try:
        import hid
    except ImportError:
        print("hidapi is not installed: pip install hidapi "
              "(or pass --mock to exercise the port without hardware)")
        return 1
    devices = hid.enumerate()
    if not devices:
        print("no HID devices visible")
        return 0
    for d in devices:
        path = d.get("path") or b""
        if isinstance(path, bytes):
            path = path.decode("utf-8", "replace")
        print(f"{d.get('vendor_id', 0):06x} {d.get('product_id', 0):06x} "
              f"{(d.get('product_string') or '')[:32]:<32} {path}")
    return 0


def cmd_sections(a: argparse.Namespace, cfg: Config) -> int:
    table = _label_table(a.ng)
    mask = a.mask if a.mask is not None else effective_partial_mask(cfg, ng=a.ng)
    print(f"mask width   : {len(table)} bits "
          f"({'0xf086e4 word, both panels' if a.ng else '0xf086e3 byte, profile panel only'})")
    print(f"current mask : {_fmt_mask(mask, a.ng)}")
    for bit, name in enumerate(table):
        on = "x" if mask is not None and (mask >> bit) & 1 else " "
        print(f"  [{on}] bit {bit:2d}  {name}")
    print("\nLabels are the TFORM17 checkbox captions with Tag == bit index (§10.3). "
          "The port keeps them verbatim from the .dfm as evidence; a UI of our own "
          "may rename or regroup them (§6 UI policy). What is not negotiable is the "
          "bit indices, the 8/16 split at bit 8, and which global carries the value.")
    if not a.ng:
        print("Bits 8-15 are unreachable here: the classic builder truncates what it "
              "sends (`and $0xff` @ 0x410bee). Pass --ng for the 16-bit word.")
    return 0


def cmd_mask(a: argparse.Namespace, cfg: Config) -> int:
    table = _label_table(a.ng, a.calibration)
    width = _width(a.ng, a.calibration)
    base = (cfg.partial_calibration_mask if a.calibration else
            cfg.partial_write_mask_ng if a.ng else cfg.partial_write_mask)
    changed = bool(a.on or a.off or a.bits or a.set_mask is not None)
    mask = _resolve_bits(a, base, table, width) if changed else base
    if changed:
        if a.calibration:
            cfg.partial_calibration_mask = mask
        elif a.ng:
            cfg.partial_write_mask_ng = mask
        else:
            cfg.partial_write_mask = mask
        if not (cfg.partial_write or cfg.partial_calibration or cfg.partial_force_keys):
            print("note: the §10.2 gate is still closed — add --partial-write "
                  "(INI PartialWrite=1) or --force-keys, or the mask is never sent")
    _print_mask(cfg, mask, ng=a.ng, calibration=a.calibration)
    if not changed:
        print("\n(no --on/--off/--bits/--set given: showing what the settings "
              "resolve to)")
    if a.send:
        if needs_yes(a):
            return refuse(a, "mask --send")
        link = open_link(a, cfg)
        r = send_partial_mask(link, cfg, ng=a.ng, calibration=a.calibration,
                              cmd=a.partial_cmd, abort_on_fault=False)
        print(f"send         : {r.status} — {_describe_outcome(r.status)}")
        return 1 if r.fault else 0
    return 0


def cmd_partial(a: argparse.Namespace, cfg: Config) -> int:
    gate = cfg.partial_calibration if a.calibration else cfg.partial_write
    if a.dry_run:
        mask = effective_partial_mask(cfg, ng=a.ng, calibration=a.calibration)
        if mask is None:
            raw = (cfg.partial_calibration_mask if a.calibration else
                   cfg.partial_write_mask_ng if a.ng else cfg.partial_write_mask)
            print("nothing would be sent: "
                  + ("no mask loaded" if raw is None
                     else "the mask is all ones -> no-op (0x410b1c)"))
            return 0
        if not (gate or cfg.partial_force_keys):
            print("note: the §10.2 gate is closed (no --partial-write and no "
                  "--force-keys, cmpb $0x0,0xf08989 @ 0x410a59), so the real "
                  "path would skip this frame")
        frame = partial_write_report(cfg, mask, ng=a.ng, cmd=a.partial_cmd)
        form = "next-gen (0x412494)" if a.ng else "classic (0x412354 @ 0x410bfe)"
        print(f"frame — {form} §4 short command, mask {mask:#06x}:")
        print(_hexdump(frame[:8]))
        src = ("given by --partial-cmd" if a.partial_cmd is not None
               else "cfg.report_id: not statically resolvable, §6 item 5")
        parts = [f"[0] {frame[0]:02x}  command byte — {src}",
                 f"[1] {frame[1]:02x}  request marker",
                 (f"[2] {frame[2]:02x}  0x55 byte param (CL)" if a.ng
                  else f"[2] {frame[2]:02x}  0x5A (the classic pair's second byte)")]
        if a.ng:
            parts += [f"[3] {frame[3]:02x}  mask low byte",
                      f"[4] {frame[4]:02x}  mask high byte (only the NG word keeps it)"]
        else:
            parts += [f"[3] {frame[3]:02x}  0x14 word-param low byte",
                      f"[4] {frame[4]:02x}  mask byte (upper half already dropped)"]
        for part in parts:
            print("  " + part)
        for bit, name in _selected(mask, a.ng, a.calibration):
            print(f"  selected bit {bit:2d}  {name}")
        return 0
    if needs_yes(a):
        return refuse(a, "partial (the section-list frame)")
    link = open_link(a, cfg)
    r: PartialOutcome = send_partial_mask(
        link, cfg, ng=a.ng, calibration=a.calibration, cmd=a.partial_cmd,
        abort_on_fault=not a.tolerate_fault)
    print(f"partial      : {r.status} — {_describe_outcome(r.status)}"
          + (f" (mask {_fmt_mask(r.mask, a.ng)}, {r.polls} ACK poll"
             f"{'s' if r.polls != 1 else ''})" if r.mask is not None else ""))
    if r.ok:
        for bit, name in _selected(r.mask, r.ng, a.calibration):
            print(f"  selected bit {bit:2d}  {name}")
    return 0 if r.ok else 1


def cmd_read(a: argparse.Namespace, cfg: Config) -> int:
    link = open_link(a, cfg)
    print(f"chunk ceiling: {negotiate_read_block(cfg, a.fw)} bytes "
          "(§3 step 4 ladder, then the §3 step 10 clamps)")
    res = block_read(link, cfg, a.cmd, a.addr, a.size, fw=a.fw)
    print(f"read         : {len(res.data)} of {a.size} bytes; last reply header "
          f"cmd_raw={res.header.cmd_raw:#04x} size={res.header.size} "
          f"addr={res.header.addr:#06x}")
    if cfg.verify_reply_crc:
        crc_note = ("not checked (device sent 0, legal per §5)"
                    if res.crc_ok is None else "ok" if res.crc_ok else "BAD")
        print(f"reply CRC    : {crc_note}")
    if a.out:
        with open(a.out, "wb") as fh:
            fh.write(res.data)
        print(f"written      : {a.out} ({len(res.data)} bytes)")
    else:
        print(_hexdump(res.data))
    return 0 if len(res.data) == a.size else 1


def cmd_write(a: argparse.Namespace, cfg: Config) -> int:
    if a.file == "-":
        data = sys.stdin.buffer.read()
    else:
        with open(a.file, "rb") as fh:
            data = fh.read()
    if needs_yes(a):
        return refuse(a, f"write {len(data)} byte(s) at addr {a.addr:#06x}")
    link = open_link(a, cfg)
    sent = block_write(link, cfg, a.cmd, data, a.addr, ack=not a.no_ack)
    print(f"write        : {sent} of {len(data)} bytes at addr {a.addr:#06x}; "
          f"engine B header at +{cfg.long_write_header_offset}, "
          f"size field counts down (§3 step 2)")
    return 0 if sent == len(data) else 1


def cmd_short(a: argparse.Namespace, cfg: Config) -> int:
    if needs_yes(a):
        return refuse(a, f"short command {a.cmd:#04x}")
    link = open_link(a, cfg)
    reply = short_cmd(link, cfg, a.cmd, a.byte, a.word,
                      expect_reply=not a.no_reply)
    if a.no_reply:
        print("short        : sent, no reply requested (§4 `push 1` clear)")
        return 0
    if reply is None:
        print("short        : no reply inside the poll budget "
              "(or the send failed)")
        return 1
    print(f"short        : reply marker {reply[1]:02x} "
          f"({'ok, 0x5A' if reply[1] == MARKER_REPLY else 'not 0x5A'})")
    print(_hexdump(reply[:8]))
    return 0 if reply[1] == MARKER_REPLY else 1


def _offsets(cfg: Config) -> tuple[int, ...]:
    """Offsets to probe for an 8-byte header, most likely first: the configured
    reply offset, the configured request offset, then the two plain forms."""
    return tuple(dict.fromkeys((cfg.reply_header_offset, cfg.header_offset, 1, 0)))


def cmd_analyse(a: argparse.Namespace, cfg: Config) -> int:
    cap = load_capture(a.capture)
    f = analyse_capture(cap, header_offsets=_offsets(cfg))
    if a.json:
        print(json.dumps(f.as_dict(), indent=2, sort_keys=True, default=str))
        return 0
    print(f"capture      : {a.capture} (format v{cap.header.get('v')}, "
          f"producer {cap.header.get('producer')})")
    if cap.header.get("argv"):
        print(f"recorded run : {' '.join(str(x) for x in cap.header['argv'])}")
    if cap.header.get("cfg"):
        print("recorded cfg : " + ", ".join(
            f"{k}={v}" for k, v in sorted(cap.header["cfg"].items())))
    print()
    for line in summarise(f):
        print(line)
    if a.frames:
        print("\nframe table:")
        for row in f.frames:
            detail = " ".join(f"{k}={v}" for k, v in row.items()
                              if k not in ("i", "t", "dir", "kind"))
            print(f"  {row['i']:4d} {row['t'] * 1000:9.2f}ms {row['dir']} "
                  f"{row['kind']:<16} {detail}")
        grouped = transactions(cap)
        print(f"\ntransactions : {len(grouped)} request(s) recorded, as "
              + ", ".join(f"#{t.index} -> {len(t.replies)} rep"
                          for t in grouped[:12]))
        print("               (grouping is for reading; the read engine can post "
              "two requests before the first answer, §3 step 4)")
    return 0


def cmd_monitor(a: argparse.Namespace, cfg: Config) -> int:
    if a.cmd is not None and needs_yes(a):
        return refuse(a, f"monitor probe (short command {a.cmd:#04x})")
    link = open_link(a, cfg)
    print("monitor    : polling feature reports. One process owns the HID handle "
          "on Linux, so this sees only *our* traffic; to watch the reference "
          "app, capture at the USB layer (docs/capture_checklist.md).")
    if not a.no_drain:
        link.drain()
    if a.cmd is not None:
        frame = build_short_frame(a.cmd, a.byte, a.word, cfg.report_size)
        print(f"probe      : short frame {frame[:5].hex()} (§4), "
              f"{cfg.report_size} byte report")
        link.send_feature(frame)
    deadline = time.monotonic() + a.max_ms / 1000.0
    seen = 0
    while seen < a.polls and time.monotonic() < deadline:
        data = link.get_feature(cfg.report_size)
        if data:
            fr = classify(data, _offsets(cfg))
            detail = ""
            if fr.kind == "header":
                h = fr.header
                detail = (f"off={fr.offset} cmd_raw={h.cmd_raw:02x} "
                          f"size={h.size} addr={h.addr:#06x} "
                          f"crc={'ok' if fr.crc_ok else 'unchecked/bad'}")
            elif fr.kind == "partial-ack":
                detail = "ACK " + ("55 A5 (next-gen)" if fr.ng else "5A A5 (classic)")
            elif fr.kind == "short":
                detail = f"cmd_byte={data[0]:02x}"
            print(f"  rx {len(data):4d}B {fr.kind:<16} {detail}")
            seen += 1
        time.sleep(a.interval_ms / 1000.0)
    print(f"monitor    : {seen} report(s) inside a {a.max_ms} ms budget; add "
          "--tap FILE to keep them for `analyse`")
    return 0 if seen else 1


def _digests(data: bytes) -> tuple[str, str]:
    return hashlib.sha256(data).hexdigest(), f"{crc32_image(data):08x}"


def _manifest_for(path: str) -> dict | None:
    try:
        with open(path + ".json", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def cmd_backup(a: argparse.Namespace, cfg: Config) -> int:
    """Read a region and keep it, with the checksums recorded next to it.

    There is deliberately no read-back here: engine A repeats the caller's address
    and the device advances its own pointer (§3 step 3, §6 item 4), so a second
    read is not a second copy of the same bytes until a capture settles what
    HDR+4 means. The digests let `diff` do that comparison on purpose.
    """
    link = open_link(a, cfg)
    res = block_read(link, cfg, a.cmd, a.addr, a.size, fw=a.fw)
    data = res.data
    sha, crc32 = _digests(data)
    with open(a.out, "wb") as fh:
        fh.write(data)
    manifest = {"file": a.out, "cmd": a.cmd, "addr": a.addr, "size": len(data),
                "requested": a.size, "fw": bool(a.fw), "sha256": sha,
                "crc32": crc32,
                "last_reply_header": {"cmd_raw": res.header.cmd_raw,
                                      "size": res.header.size,
                                      "addr": res.header.addr}}
    with open(a.out + ".json", "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
    print(f"backup     : {len(data)} of {a.size} byte(s) from addr "
          f"{a.addr:#06x} -> {a.out}")
    print(f"digests    : sha256 {sha[:24]}…  crc32 {crc32}")
    print(f"manifest   : {a.out}.json (restore reads the address back from here)")
    if len(data) != a.size:
        print(f"incomplete : the device answered {len(data)} of {a.size} byte(s); "
              "the manifest records what was actually read", file=sys.stderr)
        return 1
    return 0


def cmd_restore(a: argparse.Namespace, cfg: Config) -> int:
    with open(a.file, "rb") as fh:
        data = fh.read()
    man = _manifest_for(a.file)
    addr = a.addr if a.addr is not None else (man or {}).get("addr", 0)
    if needs_yes(a):
        return refuse(a, f"restore {len(data)} byte(s) at addr {addr:#06x}")
    link = open_link(a, cfg)
    sent = block_write(link, cfg, a.cmd, data, addr, ack=not a.no_ack)
    sha, crc32 = _digests(data)
    print(f"restore    : {sent} of {len(data)} byte(s) at addr {addr:#06x}; "
          f"sha256 {sha[:24]}…  crc32 {crc32}")
    if man and man.get("sha256") and man["sha256"] != sha:
        print(f"note       : {a.file}.json says sha256 {man['sha256'][:24]}… — this "
              "payload is not the backup that manifest came from", file=sys.stderr)
    return 0 if sent == len(data) else 1


def cmd_diff(a: argparse.Namespace, cfg: Config) -> int:
    with open(a.file, "rb") as fh:
        want = fh.read()
    size = a.size or len(want)
    link = open_link(a, cfg)
    got = block_read(link, cfg, a.cmd, a.addr, size, fw=a.fw).data
    shared = min(len(got), len(want))
    at = next((i for i in range(shared) if got[i] != want[i]), None)
    if at is None and len(got) == len(want):
        print(f"diff       : identical over {len(want)} byte(s) at {a.addr:#06x}")
        return 0
    if at is None:
        print(f"diff       : equal for the first {shared} byte(s), lengths differ "
              f"(device {len(got)}, file {len(want)})")
        return 1
    differing = sum(1 for x, y in zip(got, want) if x != y)
    print(f"diff       : first difference at +{at:#06x}: device {got[at]:02x} vs "
          f"file {want[at]:02x} ({differing} differing byte(s) of {shared})")
    return 1



def cmd_ui(a: argparse.Namespace, cfg: Config) -> int:
    from .web import serve

    mode = ("replay" if getattr(a, "from_capture", None)
            else "mock" if getattr(a, "mock", False)
            else "hardware")
    return serve(
        cfg,
        host=a.host,
        port=a.port,
        mode=mode,
        ng=bool(getattr(a, "ng", False)),
        replay_file=getattr(a, "from_capture", None),
        captures_dir=a.captures_dir,
        backups_dir=a.backups_dir,
        open_browser=not a.no_open,
    )


def cmd_inspect_nvram(a: argparse.Namespace, cfg: Config) -> int:
    """[Experimental] Inspect static Phase 2 NVRAM / .cfg layout headers."""
    with open(a.file, "rb") as fh:
        blob = fh.read()
    key = bytes.fromhex(a.rc4_key.replace(" ", "")) if a.rc4_key else None
    res = inspect_nvram(blob, ng=bool(getattr(a, "ng", False)), rc4_key=key)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"experimental : {res['experimental']}")
        print(f"layout       : {res['layout']} ({res['size']} B)")
        print(f"sha256       : {res['sha256']}  crc32: {res['crc32']}")
        if res["flags"]:
            print(f"flags        : {res['flags']}")
        for reg in res["regions"]:
            print(f"region       : {reg['name']} @{reg['rel_offset']} ({reg['size']} B, nonzero={reg['nonzero']})")
        for ax in res["axes_classic"]:
            print(f"axis[{ax['index']}]      : @{ax['offset']} sensor_type={ax['sensor_type']}")
        if res.get("buttons_ng"):
            print(f"buttons_ng   : {len(res['buttons_ng'])} active physical slot(s) @+0x800")
        if res.get("booleans_ng"):
            print(f"booleans_ng  : {len(res['booleans_ng'])} active boolean/axis2btn entry(s) @+0x470")
    return 0


def cmd_diff_nvram(a: argparse.Namespace, cfg: Config) -> int:
    """[Experimental] Diff two NVRAM / .cfg dumps structurally and bytewise."""
    with open(a.file_a, "rb") as fa, open(a.file_b, "rb") as fb:
        blob_a, blob_b = fa.read(), fb.read()
    key = bytes.fromhex(a.rc4_key.replace(" ", "")) if a.rc4_key else None
    res = diff_nvram(blob_a, blob_b, ng=bool(getattr(a, "ng", False)), rc4_key=key)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"identical    : {res['identical']} ({res['diff_count']} byte diff(s))")
        print(f"button_diffs : {len(res['button_diffs'])}  boolean_diffs: {len(res['boolean_diffs'])}")
        for rd in res["region_diffs"]:
            print(f"region       : {rd['name']} @{rd['rel_offset']}: {rd['changed_bytes']}/{rd['size']} changed")
    return 0


HANDLERS = {"scan": cmd_scan, "sections": cmd_sections, "mask": cmd_mask,
            "partial": cmd_partial, "read": cmd_read, "write": cmd_write,
            "short": cmd_short, "analyse": cmd_analyse, "monitor": cmd_monitor,
            "backup": cmd_backup, "restore": cmd_restore, "diff": cmd_diff,
            "ui": cmd_ui, "inspect-nvram": cmd_inspect_nvram, "diff-nvram": cmd_diff_nvram}


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    a = ap.parse_args(argv)
    a.argv = list(sys.argv[1:] if argv is None else argv)
    cfg = config_from_args(a)
    if a.print_config:
        print("\n".join(_ini_lines(cfg)))
        return 0
    try:
        return HANDLERS[a.command](a, cfg)
    except (TransferError, FrameError, DeviceNotFound, CaptureError, ReplayError,
            OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        close_taps()


if __name__ == "__main__":
    raise SystemExit(main())
