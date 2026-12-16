#!/usr/bin/env python3
"""Decode Delphi binary DFM (TPF0) resources into readable text.

Value type codes are version specific; this table is derived empirically from
the sample blobs in this binary (int8/int16/string/ident/bool/set/list).
"""
import os
import sys
import struct


class Reader:
    def __init__(self, b):
        self.b = b
        self.p = 0
        self.warn = []

    def byte(self):
        v = self.b[self.p]
        self.p += 1
        return v

    def int(self, n, sign=False):
        v = int.from_bytes(self.b[self.p:self.p + n], "little", signed=sign)
        self.p += n
        return v

    def string(self):
        n = self.byte()
        if n == 0xFF:
            n = self.int(4)
        elif n == 0xFE:
            n = self.int(4)
            raw = self.b[self.p:self.p + n]
            self.p += n
            return raw.decode("utf-8", "replace")
        raw = self.b[self.p:self.p + n]
        self.p += n
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("latin-1")

    def peek(self):
        return self.b[self.p] if self.p < len(self.b) else None


def read_value(r, depth=0):
    t = r.byte()
    if t == 0x00:
        return None
    if t == 0x01:  # list
        items = []
        while r.peek() != 0x00:
            items.append(read_value(r, depth + 1))
        r.byte()
        return ("list", items)
    if t == 0x02:
        return ("int8", r.int(1, True))
    if t == 0x03:
        return ("int16", r.int(2, True))
    if t == 0x04:
        return ("int32", r.int(4, True))
    if t == 0x05:
        return ("int64", r.int(8, True))
    if t == 0x06:
        return ("string", r.string())
    if t == 0x07:
        return ("ident", r.string())
    if t == 0x08:
        return ("bool", False)
    if t == 0x09:
        return ("bool", True)
    if t == 0x0A:  # binary blob: int32 length + raw bytes
        n = r.int(4)
        r.p += n
        return ("binary", f"{n} bytes")
    if t == 0x0B:
        items = []
        while r.peek() != 0x00:
            items.append(r.string())
        r.byte()
        return ("set", items)
    if t == 0x0C:
        return ("wstr", r.string())
    if t == 0x12:  # TStrings: int32 count, strings, int32 codepage
        n = r.int(4)
        items = [r.string() for _ in range(n)]
        r.int(4)
        return ("strings", items)
    r.warn.append(f"unknown type 0x{t:02x} @ {r.p}")
    return ("raw", t)


def parse_component(r, out, depth=0):
    cls = r.string()
    name = r.string()
    out.append("  " * depth + f"{name}: {cls}")
    while True:
        if r.peek() == 0x00:
            r.byte()
            break
        if r.p >= len(r.b):
            break
        pn = r.string()
        if not pn:
            break
        v = read_value(r)
        if v is None:
            r.p -= 1  # nil terminates the property list; step back for caller
            break
        kind, val = v
        out.append("  " * (depth + 1) + f"{pn} = {val!r}")
    # child components
    while r.peek() not in (None, 0x00):
        parse_component(r, out, depth + 1)
    if r.peek() == 0x00:
        r.byte()


def main(indir, outdir):
    os.makedirs(outdir, exist_ok=True)
    stats = []
    for fn in sorted(os.listdir(indir)):
        if not fn.endswith(".bin"):
            continue
        blob = open(os.path.join(indir, fn), "rb").read()
        if blob[:4] != b"TPF0":
            continue
        r = Reader(blob[4:])
        out = []
        try:
            parse_component(r, out)
            ok = r.p >= len(blob) - 8
        except Exception as e:  # noqa: BLE001
            out.append(f"!! parse error: {e} at {r.p}/{len(blob)}")
            ok = False
        txt = "\n".join(out)
        open(os.path.join(outdir, fn[:-4] + ".dfm.txt"), "w").write(txt)
        nobjs = sum(1 for l in out if l.rstrip().endswith(("T", ")")) and ":" in l)
        stats.append((fn, len(blob), len(out), ok, len(r.warn)))
    stats.sort(key=lambda s: -s[1])
    print(f"{'resource':18s} {'bytes':>9} {'lines':>7} {'clean':>6} {'warns':>6}")
    for s in stats[:25]:
        print(f"{s[0]:18s} {s[1]:>9} {s[2]:>7} {str(s[3]):>6} {s[4]:>6}")
    print(f"decoded {len(stats)} forms; clean={sum(1 for s in stats if s[3])}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
