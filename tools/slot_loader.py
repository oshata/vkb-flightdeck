#!/usr/bin/env python3
"""Recover the late-bound API table of the HID wrapper unit.

In VKBDevCfg the HID unit's API pointers are filled at runtime by a long
straight-line init routine: for every entry the code loads the name VA into
edx, calls the API resolver (0x9e7270 = GetProcAddress wrapper) and stores
the result into a BSS dword.  A second .data block (0xf07740+) holds
pointers *to those BSS dwords*, and the call sites use
`mov slot,%eax; mov (%eax),%eax; call *%eax`.

This tool walks the disassembly, extracts (BSS dword <- name) pairs, joins
them with the .data slot block, and prints slot -> API name.

Usage: slot_loader.py EXE text.asm DATA_SLOT_LO DATA_SLOT_HI [RESOLVER]
"""
import re
import struct
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from pe_read import load, v2o  # noqa: E402

MOV_NAME = re.compile(r"mov\s+\$0x([0-9a-f]+),%edx")
CALL_RES = re.compile(r"call\s+0x([0-9a-f]+)")
STORE = re.compile(r"mov\s+%eax,0x([0-9a-f]+)")


def main():
    exe, asm, lo, hi = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16)
    resolver = sys.argv[5] if len(sys.argv) > 5 else "9e7270"
    d, ib, secs = load(exe)

    def cstr(va, ansi=None):
        _, o = v2o(secs, va)
        if o is None:
            return "<unreadable %#x>" % va
        raw = d[o:o + 200]
        end = raw.find(b"\x00")
        if ansi is None:
            ansi = not (len(raw) > 1 and raw[1] == 0)
        if ansi and end >= 0 and all(32 <= b < 127 for b in raw[:end]):

            return raw[:end].decode("latin1")
        u = bytearray()
        for i in range(0, len(raw) - 1, 2):
            if raw[i:i + 2] == b"\x00\x00":
                break
            u += raw[i:i + 2]
        try:
            return u.decode("utf-16-le")
        except UnicodeDecodeError:
            return "<%s>" % raw[:end if end >= 0 else 32].hex()

    name_of = {}
    pending = None
    skipped = 0
    with open(asm, "r", errors="replace") as f:
        for line in f:
            m = MOV_NAME.search(line)
            if m:
                pending = int(m.group(1), 16)
                continue
            m = CALL_RES.search(line)
            if m and pending is not None:
                if m.group(1) != resolver:
                    pending = None
                continue
            m = STORE.search(line)
            if m and pending is not None:
                name_of[int(m.group(1), 16)] = pending
                pending = None
    print("resolved %d BSS entries by %s()" % (len(name_of), resolver))

    print("\n%-12s %-12s %-12s %s" % ("data slot", "BSS dword", "name VA", "API name"))
    for a in range(lo, hi, 4):
        _, o = v2o(secs, a)
        if o is None:
            continue
        bss = struct.unpack_from("<I", d, o)[0]
        nva = name_of.get(bss)
        print("%-12s %-12s %-12s %s" % (
            "0x%07x" % a, "0x%07x" % bss,
            "0x%07x" % nva if nva else "-",
            cstr(nva) if nva else "<not bound by this routine>"))


if __name__ == "__main__":
    main()
