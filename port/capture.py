"""Record, replay and analyse real HID sessions — the tool that answers §6.

Everything still open in the spec (numeric report IDs, the reply-side decoration,
the first payload byte per command, the units of HDR+4, and above all the
command-byte table of §6 item 5) is a *capture* question: the values are not in
the image (`cmd_Partial_Write` at 0xdac636 is a log label, and a UTF-16 string
scan of the whole EXE yields no command mnemonics at all), they arrive at run
time from `zconfig*.ini` / the per-device string records. So the port needs a
recording format before it needs any more protocol guessing.

Format v1 is JSON Lines: a header record, then one record per feature report.
Chosen because a half-written capture still parses line-by-line, greps with
plain `grep`, diffs in any text tool, and round-trips with stdlib only.

    {"kind":"header","v":1,"producer":"port.capture","wall_ts":1764...,"cfg":{...}}
    {"kind":"frame","i":0,"t":0.0,"dir":"tx","n":64,"hex":"00a5...","rc":1}
    {"kind":"frame","i":1,"t":0.014,"dir":"rx","n":64,"hex":"005a..."}
    {"kind":"frame","i":2,"t":0.024,"dir":"rx","n":0,"hex":null}   # empty poll

`t` is seconds since the first frame (the poll cadence is itself evidence for
the Read_Delay1/2 tuning of §10). `rc` is what `send_feature` reported (§9).
"""
from __future__ import annotations

import json
import time
from collections import Counter
from dataclasses import dataclass, field

from .crc import crc16
from .frame import (CMD_MASK, HDR_SIZE, MARKER_REPLY, MARKER_REQUEST,
                    PARTIAL_PARAM_CLASSIC, PARTIAL_PARAM_NG, Header, parse_hdr)

CAPTURE_VERSION = 1


class CaptureError(ValueError):
    pass


# ---------------------------------------------------------------------------
# reading / writing
# ---------------------------------------------------------------------------

@dataclass
class Record:
    index: int
    t: float                 # seconds after the first frame
    direction: str           # "tx" = SetFeature, "rx" = GetFeature
    data: bytes
    rc: int | None = None    # send_feature return value (1 = accepted, §9)
    empty: bool = False      # a poll that answered nothing


@dataclass
class Capture:
    path: str
    header: dict
    records: list[Record] = field(default_factory=list)

    @property
    def tx(self) -> list[Record]:
        return [r for r in self.records if r.direction == "tx" and not r.empty]

    @property
    def rx(self) -> list[Record]:
        return [r for r in self.records if r.direction == "rx" and not r.empty]


class CaptureWriter:
    """Append-only writer; one JSON object per line, flushed per frame so a
    crash or a Ctrl-C still leaves a readable file."""

    def __init__(self, path, *, header: dict | None = None,
                 clock=time.monotonic) -> None:
        self.path = str(path)
        self._clock = clock
        self._t0 = clock()
        self._index = 0
        self._fh = open(self.path, "w", encoding="utf-8")
        meta = {"kind": "header", "v": CAPTURE_VERSION,
                "producer": "port.capture", "wall_ts": round(time.time(), 3)}
        meta.update(header or {})
        self._fh.write(json.dumps(meta, sort_keys=True) + "\n")
        self._fh.flush()

    def record(self, direction: str, data: bytes | None,
               rc: int | None = None) -> int:
        if direction not in ("tx", "rx"):
            raise CaptureError(f"unknown direction {direction!r}")
        row = {"kind": "frame", "i": self._index,
               "t": round(self._clock() - self._t0, 6), "dir": direction}
        if data is None:
            row.update(n=0, hex=None)
        else:
            blob = bytes(data)
            row.update(n=len(blob), hex=blob.hex())
        if direction == "tx":
            row["rc"] = rc
        self._fh.write(json.dumps(row, sort_keys=True) + "\n")
        self._fh.flush()
        self._index += 1
        return self._index - 1

    def close(self) -> None:
        if not self._fh.closed:
            self._fh.close()

    def __enter__(self) -> "CaptureWriter":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()



def load_capture(path) -> Capture:
    fh = open(path, "r", encoding="utf-8")
    try:
        first = fh.readline()
        if not first.strip():
            raise CaptureError(f"{path}: empty capture file")
        try:
            meta = json.loads(first)
        except json.JSONDecodeError as exc:
            raise CaptureError(f"{path}: unreadable header line: {exc}") from exc
        if meta.get("kind") != "header":
            raise CaptureError(f"{path}: first line is not a capture header")
        if meta.get("v") != CAPTURE_VERSION:
            raise CaptureError(f"{path}: capture version {meta.get('v')!r} "
                               f"unsupported (this build reads v{CAPTURE_VERSION})")
        records: list[Record] = []
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("kind") != "frame":
                continue
            hexlit = row.get("hex")
            records.append(Record(
                index=row.get("i", len(records)),
                t=float(row.get("t", 0.0)),
                direction=row.get("dir", "rx"),
                data=bytes.fromhex(hexlit) if hexlit else b"",
                rc=row.get("rc"),
                empty=hexlit is None or row.get("n", 0) == 0))
        return Capture(str(path), meta, records)
    finally:
        fh.close()


class TappingLink:
    """Wrap any link (HidLink, MockLink, ReplayLink) and log both directions.

    `drain()` is delegated untouched: the app's pre-command flush (§3 step 1)
    would otherwise bury the interesting frames in a wall of empty polls.
    """

    def __init__(self, inner, capture: CaptureWriter) -> None:
        self.inner = inner
        self.capture = capture
        self.frames = 0

    def send_feature(self, buf: bytes) -> int:
        rc = self.inner.send_feature(buf)
        self.capture.record("tx", buf, rc=rc)
        self.frames += 1
        return rc

    def get_feature(self, length=None, timeout_ms=None):
        data = self.inner.get_feature(length, timeout_ms)
        self.capture.record("rx", data)
        self.frames += 1
        return data

    def poll_feature(self, length, polls, poll_ms):
        """Mirrors HidLink's loop but goes through *this* get_feature, so the
        polls are recorded too — the empty ones are what pin the reply latency."""
        for _ in range(polls):
            data = self.get_feature(length)
            if data:
                return data
            time.sleep(poll_ms / 1000.0)
        return None

    def wait_feature(self, length, timeout_ms, poll_ms):
        deadline = time.monotonic() + timeout_ms / 1000.0
        while time.monotonic() < deadline:
            data = self.get_feature(length)
            if data:
                return data
            time.sleep(poll_ms / 1000.0)
        return None

    def drain(self) -> None:
        self.inner.drain()

    def close(self) -> None:
        close = getattr(self.inner, "close", None)
        if close is not None:
            close()

    def __getattr__(self, name):
        return getattr(self.inner, name)


@dataclass
class Transaction:
    """One request plus everything the device said before the next request.

    Kept only for reporting: the read engine's chunk ladder posts two requests
    before the first answer (§3 step 4), so this grouping is *not* how replies get
    delivered — `port/replay.py` replays the raw tx/rx tape instead.
    """
    index: int
    t: float
    tx: bytes
    rc: int | None
    replies: list[Record] = field(default_factory=list)


def transactions(capture: Capture) -> list[Transaction]:
    out: list[Transaction] = []
    for rec in capture.records:
        if rec.empty:
            if out and rec.direction == "rx":
                out[-1].replies.append(rec)
            continue
        if rec.direction == "tx":
            out.append(Transaction(rec.index, rec.t, rec.data, rec.rc))
        elif out:
            out[-1].replies.append(rec)
    return out


# ---------------------------------------------------------------------------
# classification
# ---------------------------------------------------------------------------

# The partial (section-list) forms have to be tested before the transfer-header
# scan, for the same reason `MockLink._partial_mask_of` does: a classic
# section-list request also carries 0xA5 at +1, and its parameter byte at +2
# would otherwise be read as a transfer command byte. Transfer command bytes are
# decorated by the engines (`| 0x80` / `| 0xC0`), which keeps the two apart in
# practice — but that is also the §6 item 5 ambiguity, so `header_offsets` stays
# explicit and every frame keeps its raw bytes in the capture for re-analysis.
KINDS = ("partial-request", "partial-ack", "header", "short-reply", "short",
         "truncated", "blank")


@dataclass
class Frame:
    kind: str
    offset: int | None = None          # where the 8-byte HDR sits, for "header"
    header: Header | None = None       # frame.Header for "header"
    payload: bytes = b""
    crc_ok: bool | None = None
    ng: bool | None = None             # next-gen vs classic form
    mask: int | None = None            # section-list mask, when present
    note: str = ""


def classify(data: bytes, header_offsets=(1, 0)) -> Frame:
    if not data or not any(data):
        return Frame("blank")
    if len(data) >= 5 and data[1] == MARKER_REQUEST:
        if data[2] == MARKER_REPLY and data[3] == PARTIAL_PARAM_CLASSIC:
            return Frame("partial-request", ng=False, mask=data[4])
        if data[2] == PARTIAL_PARAM_NG:
            return Frame("partial-request", ng=True,
                         mask=data[3] | (data[4] << 8))
    if len(data) >= 3 and data[2] == MARKER_REQUEST and data[1] in (
            MARKER_REPLY, PARTIAL_PARAM_NG):
        # the two ACK pairs of §10.2: (0x5A,0xA5) classic, (0x55,0xA5) next-gen
        return Frame("partial-ack", ng=data[1] == PARTIAL_PARAM_NG)
    for off in header_offsets:
        if 0 <= off < len(data) and data[off] in (MARKER_REQUEST, MARKER_REPLY):
            if len(data) < off + HDR_SIZE:
                # A marker with no complete header behind it: a truncated capture
                # frame, or a short frame whose parameter byte happens to be
                # 0xA5/0x5A. There is nothing to parse either way, and raising
                # here would cost the whole rest of the session.
                return Frame("truncated", offset=off,
                             note=f"marker at +{off}, only {len(data) - off} "
                                  "byte(s) from there to the end of the report")
            head = parse_hdr(data[off:off + HDR_SIZE])
            rest = data[off + HDR_SIZE:]
            if head.marker == MARKER_REPLY and head.size > len(rest):
                # A reply to a §4 short command is validated by the same 0x5A at
                # +1 that the read engine checks, and carries no transfer header
                # at all. A reply whose size field cannot be covered by this
                # report is therefore not a §3 header; calling it one would be a
                # guess, and the whole point of this module is not to guess.
                # The limit of the heuristic: a §4 reply whose two param bytes
                # happen to form a *plausible* size stays "header", because
                # without the command byte (§6 item 5) the two forms are not
                # separable and the honest answer is "undecided".
                return Frame("short-reply", offset=off, header=head,
                             note=f"0x5A at +{off}, size {head.size} > "
                                  f"{len(rest)} payload byte(s) in the report")
            if not head.crc16:
                crc_ok = None                     # a 0 field is legal, §5
            elif head.size > len(rest):
                crc_ok = None                     # truncated report, cannot check
            else:
                crc_ok = crc16(rest[:head.size]) == head.crc16
            return Frame("header", offset=off, header=head,
                         payload=rest[:head.size], crc_ok=crc_ok)
    if len(data) >= 2 and data[1] == MARKER_REQUEST:
        return Frame("short")
    return Frame("blank", note="no marker at any tested offset")


# ---------------------------------------------------------------------------
# analysis: what a capture can settle, per open question in §6
# ---------------------------------------------------------------------------

@dataclass
class Findings:
    n_tx: int = 0
    n_rx: int = 0
    n_empty: int = 0
    kinds: dict = field(default_factory=dict)
    tx_byte0: dict = field(default_factory=dict)
    rx_byte0: dict = field(default_factory=dict)
    reply_offsets: dict = field(default_factory=dict)
    request_cmd_raw: dict = field(default_factory=dict)
    reply_cmd_raw: dict = field(default_factory=dict)
    rx_sizes: dict = field(default_factory=dict)
    crc: dict = field(default_factory=dict)
    commands: dict = field(default_factory=dict)      # cmd -> observations
    partial_requests: list = field(default_factory=list)
    partial_acks: dict = field(default_factory=dict)
    shorts: dict = field(default_factory=dict)        # cmd byte -> params seen
    addr_runs: list = field(default_factory=list)     # [addr, ...] per transfer
    first_reply_s: float | None = None
    empty_polls_before_first_reply: int = 0
    frames: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return dict(self.__dict__)


def _entry(commands: dict, cmd: int) -> dict:
    return commands.setdefault(
        cmd, {"requests": 0, "replies": 0, "cmd_raw": [], "addrs": [],
              "first_payload": [], "sizes": []})


def analyse_capture(capture: Capture, header_offsets=(1, 0)) -> Findings:
    f = Findings()
    kinds: Counter = Counter()
    tx0: Counter = Counter()
    rx0: Counter = Counter()
    rep_off: Counter = Counter()
    req_raw: Counter = Counter()
    rep_raw: Counter = Counter()
    sizes: Counter = Counter()
    crcs: Counter = Counter()
    acks: Counter = Counter()
    run: list[int] = []

    def flush_run() -> None:
        nonlocal run
        if len(run) > 1:
            f.addr_runs.append(list(run))
        run = []

    for rec in capture.records:
        if rec.empty:
            f.n_empty += 1
            if f.first_reply_s is None:
                f.empty_polls_before_first_reply += 1
            continue
        fr = classify(rec.data, header_offsets)
        kinds[fr.kind] += 1
        out = {"i": rec.index, "t": rec.t, "dir": rec.direction,
               "kind": fr.kind}
        if rec.direction == "tx":
            f.n_tx += 1
            tx0[rec.data[0]] += 1
        else:
            f.n_rx += 1
            rx0[rec.data[0]] += 1
            if f.first_reply_s is None:
                f.first_reply_s = rec.t

        if fr.kind == "header":
            h = fr.header
            out.update(off=fr.offset, cmd_raw=f"{h.cmd_raw:02x}",
                       cmd=f"{h.cmd:02x}", size=h.size, addr=f"{h.addr:04x}")
            ent = _entry(f.commands, h.cmd)
            ent["cmd_raw"].append(h.cmd_raw)
            if h.is_reply:
                ent["replies"] += 1
                rep_raw[h.cmd_raw] += 1
                rep_off[fr.offset] += 1
                sizes[h.size] += 1
                ent["sizes"].append(h.size)
                if h.size and fr.payload:
                    ent["first_payload"].append(fr.payload[0])
                crcs["ok" if fr.crc_ok else ("bad" if fr.crc_ok is False
                                             else "unchecked")] += 1
            else:
                ent["requests"] += 1
                req_raw[h.cmd_raw] += 1
                ent["addrs"].append(h.addr)
                if h.size and len(rec.data) > fr.offset + HDR_SIZE:
                    ent["first_payload"].append(rec.data[fr.offset + HDR_SIZE])
                if run and run[-1] == h.addr:
                    run.append(h.addr)
                else:
                    flush_run()
                    run = [h.addr]
        elif fr.kind == "partial-request":
            out.update(mask=f"{fr.mask:04x}", form="next-gen" if fr.ng else "classic",
                       cmd_byte=f"{rec.data[0]:02x}")
            f.partial_requests.append({"dir": rec.direction, "ng": bool(fr.ng),
                                       "mask": fr.mask, "cmd_byte": rec.data[0]})
        elif fr.kind == "partial-ack":
            out.update(ack="next-gen (55 A5)" if fr.ng else "classic (5A A5)")
            if rec.direction == "rx":
                acks["next-gen (55 A5)" if fr.ng else "classic (5A A5)"] += 1
        elif fr.kind == "short":
            params = rec.data[2] | (rec.data[3] << 8) if len(rec.data) >= 5 else None
            out.update(cmd_byte=f"{rec.data[0]:02x}", params=params)
            bucket = f.shorts.setdefault(rec.data[0], [])
            if params is not None and params not in bucket:
                bucket.append(params)
        if fr.note:
            out["note"] = fr.note
        f.frames.append(out)

    flush_run()
    f.kinds = dict(kinds)
    f.tx_byte0 = dict(tx0)
    f.rx_byte0 = dict(rx0)
    f.reply_offsets = dict(rep_off)
    f.request_cmd_raw = dict(req_raw)
    f.reply_cmd_raw = dict(rep_raw)
    f.rx_sizes = dict(sizes)
    f.crc = dict(crcs)
    f.partial_acks = dict(acks)
    for ent in f.commands.values():
        for key in ("cmd_raw", "addrs", "first_payload", "sizes"):
            ent[key] = sorted(set(ent[key]))
    return f


def _lit(value) -> str:
    return f"{value:#04x}" if isinstance(value, int) else str(value)


def _hist(counter: dict) -> str:
    return " ".join(f"{_lit(k)} x{v}" for k, v in sorted(counter.items()))


def _sizes_in(f: "Findings") -> list[int]:
    seen: set[int] = set()
    for ent in f.commands.values():
        seen.update(ent["sizes"])
    return sorted(seen)


def summarise(f: Findings) -> list[str]:
    """Turn Findings into plain statements, each tagged with the §6 item it
    settles. A line that says "no evidence" is honest bookkeeping: a capture that
    never issued that kind of frame answers nothing."""
    out: list[str] = []
    say = out.append
    say(f"frames       : {f.n_tx} sent, {f.n_rx} received, "
        f"{f.n_empty} empty poll(s)")
    say("by kind      : " + ", ".join(f"{k} x{v}"
                                      for k, v in sorted(f.kinds.items())))

    say("")
    say("§6 item 1 — report ID / marker placement")
    say(f"  request byte 0 : {_hist(f.tx_byte0) or 'no evidence'}")
    say(f"  reply HDR seen : {_hist(f.reply_offsets) or 'no reply headers'} "
        "at buffer offset")
    if f.tx_byte0 and f.reply_offsets:
        if set(f.reply_offsets) == {1} and 0 in f.tx_byte0:
            say("  -> report-ID form: buffer[0] is the ID and the header sits at "
                "+1. Use --report-id-mode prepend, --header-offset 1, "
                "--reply-header-offset 1.")
        elif set(f.reply_offsets) == {0}:
            say("  -> inline form: the 0xA5/0x5A marker IS byte 0, there is no "
                "separate ID slot. Use --report-id-mode inline, "
                "--header-offset 0, --reply-header-offset 0.")
        else:
            say("  -> mixed offsets in one capture: re-analyse with an explicit "
                "--header-offset; do not average.")

    say("")
    say("§6 item 2 — bits 6/7 of the command byte (device side)")
    say(f"  request HDR+1  : {_hist(f.request_cmd_raw) or 'no evidence'}")
    say(f"  reply HDR+1    : {_hist(f.reply_cmd_raw) or 'no evidence'}")
    req_flags = {raw & 0xC0 for raw in f.request_cmd_raw}
    rep_flags = {raw & 0xC0 for raw in f.reply_cmd_raw}
    if req_flags and rep_flags:
        say("  flags "
            f"{'/'.join(f'{v:#04x}' for v in sorted(req_flags))} in, "
            f"{'/'.join(f'{v:#04x}' for v in sorted(rep_flags))} out — "
            + ("the device mirrors the engine's decoration"
               if req_flags == rep_flags else
               "the device decorates differently, and the host ignores it "
               "(the only reply checks are 0x5A and the CRC, 0x4e4f41)"))
    say("  low 6 bits     : "
        + _hist({raw & CMD_MASK: n for raw, n in f.request_cmd_raw.items()}))

    say("")
    say("§6 item 3 — first payload byte (the selector at 0xfbbeb4)")
    if f.commands:
        for cmd in sorted(f.commands):
            ent = f.commands[cmd]
            say(f"  cmd {cmd:#04x}      : selector bytes seen "
                f"{[f'{b:#02x}' for b in ent['first_payload']]} "
                "(requests and replies pooled; separate them by hand if a "
                "capture shows both)")
    else:
        say("  no evidence (no framed transfer in this capture)")

    say("")
    say("§6 item 4 — what HDR+4 means to the device")
    if f.addr_runs:
        for run in f.addr_runs[:4]:
            uniq = sorted(set(run))
            if len(uniq) == 1:
                say(f"  HDR+4 stayed {uniq[0]:#06x} across {len(run)} request(s) "
                    "-> the device keeps its own pointer: leave "
                    "--advance-addr-per-chunk off (what the binary does)")
            else:
                deltas = sorted({b - a for a, b in zip(run, run[1:])})
                say(f"  HDR+4 walked {uniq[0]:#06x}..{uniq[-1]:#06x} "
                    f"(deltas {deltas}) — compare with the device size fields "
                    f"{_sizes_in(f)}: equal means byte units, double means word "
                    "units (which would contradict `add %ax,%di` @ 0x4e57d3)")
    else:
        say("  no evidence (no multi-request transfer in this capture)")

    say("")
    say("§6 item 5 — the command-byte table (only a capture can fill it)")
    for cmd in sorted(f.commands):
        ent = f.commands[cmd]
        say(f"  block cmd {cmd:#04x}      : {ent['requests']} request(s), "
            f"{ent['replies']} reply(ies); addrs {ent['addrs']}; "
            f"device size fields {ent['sizes']} -> `read {cmd:#x} …`")
    for byte in sorted(f.shorts):
        say(f"  short cmd {byte:#04x}      : params "
            f"{[f'{p:#06x}' for p in f.shorts[byte]]} "
            f"-> `short {byte:#x} --word 0x…`")
    for req in f.partial_requests:
        form = "next-gen" if req["ng"] else "classic"
        say(f"  section-list {req['cmd_byte']:#04x}   : {form} form, "
            f"mask {req['mask']:#06x} -> `--partial-cmd {req['cmd_byte']:#x}`")
    if not (f.commands or f.shorts or f.partial_requests):
        say("  no evidence (nothing command-bearing in this capture)")

    say("")
    say("§10.2 — the section-list ACK pairs")
    say("  " + (", ".join(f"{k} x{v}" for k, v in sorted(f.partial_acks.items()))
                or "no ACK seen (the `cmd Partial Write Fault` branch, 0xdac648)"))

    say("")
    say("§5 — reply CRC over the payload")
    say("  " + (", ".join(f"{k} x{v}" for k, v in sorted(f.crc.items()))
                or "no framed reply to check"))
    if f.crc.get("bad"):
        say("  -> some replies fail payload-scope CRC: try "
            "--reply-crc-scope cumulative. The engine itself only checks the 0x5A "
            "marker and the CRC, so a mismatch is evidence about scope, not a "
            "wire fault.")

    if f.first_reply_s is not None:
        say("")
        say(f"timing       : first reply {f.first_reply_s * 1000:.0f} ms after "
            f"start ({f.empty_polls_before_first_reply} empty poll(s) before it)"
            " — tune --poll-ms / --first-reply-polls from that")
    return out


# ---------------------------------------------------------------------------
# Direct USBPcap (.pcap / .pcapng) importer (stdlib-only)
# ---------------------------------------------------------------------------

def _iter_pcap_packets(raw: bytes):
    """Yield (ts_sec, linktype, pkt_bytes) from classic PCAP or PCAPNG bytes."""
    import struct

    if len(raw) < 24:
        raise CaptureError("Capture file too short (< 24 bytes)")
    magic_le = struct.unpack_from("<I", raw, 0)[0]

    # Classic PCAP
    if magic_le in (0xA1B2C3D4, 0xA1B23C4D, 0xD4C3B2A1, 0x4D3CB2A1):
        endian = "<" if magic_le in (0xA1B2C3D4, 0xA1B23C4D) else ">"
        is_ns = magic_le in (0xA1B23C4D, 0x4D3CB2A1)
        _magic, _maj, _min, _tz, _sig, _snap, linktype = struct.unpack_from(f"{endian}IHHiIII", raw, 0)
        off = 24
        while off + 16 <= len(raw):
            ts_sec, ts_sub, incl_len, _orig_len = struct.unpack_from(f"{endian}IIII", raw, off)
            off += 16
            if off + incl_len > len(raw):
                break
            pkt = raw[off:off + incl_len]
            off += incl_len
            ts = ts_sec + ts_sub / (1e9 if is_ns else 1e6)
            yield ts, linktype, pkt
        return

    # PCAPNG (Section Header Block 0x0A0D0D0A)
    if magic_le == 0x0A0D0D0A:
        off = 0
        endian = "<"
        if_linktypes: list[int] = []
        while off + 12 <= len(raw):
            btype = struct.unpack_from("<I", raw, off)[0]
            if btype == 0x0A0D0D0A:
                if off + 16 > len(raw):
                    break
                bom = struct.unpack_from("<I", raw, off + 8)[0]
                if bom == 0x1A2B3C4D:
                    endian = "<"
                elif bom == 0x4D3C2B1A:
                    endian = ">"
                blen = struct.unpack_from(f"{endian}I", raw, off + 4)[0]
                if blen < 28 or off + blen > len(raw):
                    break
                if_linktypes = []
                off += blen
                continue
            blen = struct.unpack_from(f"{endian}I", raw, off + 4)[0]
            if blen < 12 or off + blen > len(raw):
                break
            body = raw[off + 8:off + blen - 4]
            if btype == 0x00000001 and len(body) >= 8:  # IDB
                lt = struct.unpack_from(f"{endian}H", body, 0)[0]
                if_linktypes.append(lt)
            elif btype == 0x00000006 and len(body) >= 20:  # EPB
                if_id, ts_hi, ts_lo, cap_len, _orig_len = struct.unpack_from(f"{endian}IIIII", body, 0)
                pkt = body[20:20 + cap_len]
                lt = if_linktypes[if_id] if if_id < len(if_linktypes) else 249
                ts = ((ts_hi << 32) | ts_lo) / 1e6
                yield ts, lt, pkt
            off += blen
        return

    raise CaptureError("Unrecognized capture format (expected classic PCAP or PCAPNG)")


def _looks_like_vkb_feature(payload: bytes) -> bool:
    if len(payload) < 8:
        return False
    return (
        payload[1] in (MARKER_REQUEST, MARKER_REPLY, 0x55)
        or payload[0] in (MARKER_REQUEST, MARKER_REPLY, 0x55)
    )


def parse_usbpcap_bytes(raw: bytes) -> list[dict]:
    """Extract HID Feature Report tx/rx records from USBPcap .pcap / .pcapng bytes."""
    import struct

    out: list[dict] = []
    pending_get: dict[int, bool] = {}
    fallback: list[dict] = []

    for ts, linktype, pkt in _iter_pcap_packets(raw):
        if linktype == 249 and len(pkt) >= 28:
            hdr_len = struct.unpack_from("<H", pkt, 0)[0]
            if hdr_len < 27 or hdr_len > len(pkt):
                continue
            irp_id = struct.unpack_from("<Q", pkt, 2)[0]
            transfer = pkt[22]  # 2 = control
            stage = pkt[27] if hdr_len >= 28 else 0
            data = pkt[hdr_len:]
            if transfer != 2:
                continue
            if stage == 0 and len(data) >= 8:
                bm_req, b_req, w_val = struct.unpack_from("<BBH", data, 0)
                report_type = (w_val >> 8) & 0xFF
                payload = data[8:]
                if bm_req == 0x21 and b_req == 0x09 and report_type == 3 and payload:
                    out.append({"dir": "tx", "t": ts, "data": payload})
                    continue
                if bm_req == 0xA1 and b_req == 0x01 and report_type == 3:
                    pending_get[irp_id] = True
                    continue
            elif stage == 1 and data:
                if pending_get.pop(irp_id, False):
                    out.append({"dir": "rx", "t": ts, "data": data})
                    continue
                if _looks_like_vkb_feature(data):
                    fallback.append({"dir": "rx", "t": ts, "data": data})
            elif stage == 0 and data and _looks_like_vkb_feature(data[8:] if len(data) > 8 else data):
                cand = data[8:] if len(data) > 8 else data
                direction = "tx" if (cand[1] == MARKER_REQUEST or cand[0] == MARKER_REQUEST) else "rx"
                fallback.append({"dir": direction, "t": ts, "data": cand})
        elif linktype == 220 and len(pkt) >= 64:
            # USB Linux mmapped (usbmon) 64-byte header + data
            transfer = pkt[9]
            if transfer != 2:
                continue
            ev_type = pkt[8]
            bm_req, b_req, w_val = struct.unpack_from("<BBH", pkt, 40)
            payload = pkt[64:]
            report_type = (w_val >> 8) & 0xFF
            if not payload:
                continue
            if ev_type == ord("S") and bm_req == 0x21 and b_req == 0x09 and report_type == 3:
                out.append({"dir": "tx", "t": ts, "data": payload})
            elif ev_type == ord("C") and bm_req == 0xA1 and b_req == 0x01 and report_type == 3:
                out.append({"dir": "rx", "t": ts, "data": payload})

    return out if out else fallback


def write_usbpcap_to_jsonl(raw: bytes, out_path, *, source_name: str = "usbpcap") -> tuple[int, Capture]:
    """Parse USBPcap/usbmon bytes, write JSONL tap to out_path, and reload as Capture."""
    records = parse_usbpcap_bytes(raw)
    if not records:
        raise CaptureError("No HID Feature SET_REPORT/GET_REPORT frames found in capture")
    t0 = records[0]["t"]
    with CaptureWriter(out_path, header={"source": source_name, "format": "usbpcap"}) as writer:
        for rec in records:
            writer.record(rec["dir"], rec["data"], rc=1 if rec["dir"] == "tx" else None)
    cap = load_capture(out_path)
    # Preserve relative timestamps when available
    if t0 >= 0 and len(cap.records) == len(records):
        for r, src in zip(cap.records, records):
            r.t = round(max(0.0, src["t"] - t0), 6)
    return len(records), cap


def summarise_write_findings(findings: Findings) -> dict:
    """Assess Phase 2 write-capture readiness from analysed Findings."""
    tx_count = sum(1 for fr in findings.frames if fr.get("dir") == "tx" and not fr.get("empty"))
    rx_count = sum(1 for fr in findings.frames if fr.get("dir") == "rx" and not fr.get("empty"))
    has_write_frames = bool(tx_count > 0 and (findings.commands or findings.partial_requests or findings.shorts))
    has_ack_pairs = bool(findings.partial_acks)
    cmds = sorted(findings.commands.keys())
    commands_hex = [f"0x{c:02x}" for c in cmds]
    has_good_reply = bool(has_ack_pairs or findings.crc.get("ok", 0) > 0 or any(v.get("replies", 0) > 0 for v in findings.commands.values()))
    phase2_ready = bool(has_write_frames and has_good_reply)
    if phase2_ready:
        summary = (
            f"Phase 2 write trace looks ready: {tx_count} tx / {rx_count} rx frame(s), "
            f"commands={commands_hex or ['none']}, ACKs={dict(findings.partial_acks)}."
        )
    elif has_write_frames:
        summary = (
            f"Found {tx_count} tx command frame(s) ({commands_hex or ['none']}), "
            f"but no paired ACK / reply yet ({rx_count} rx frame(s))."
        )
    else:
        summary = f"No command-bearing write frames detected ({tx_count} tx / {rx_count} rx)."
    return {
        "has_write_frames": has_write_frames,
        "has_ack_pairs": has_ack_pairs,
        "commands_hex": commands_hex,
        "tx_count": tx_count,
        "rx_count": rx_count,
        "phase2_ready": phase2_ready,
        "summary": summary,
    }





