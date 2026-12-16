#!/usr/bin/env python3
"""Annotate a disassembly range with the strings its immediates point at.

Delphi passes string literals as `mov $addr,%eax`, so annotating every
immediate that lands inside a mapped section reveals log/protocol messages and
field-name tables inline with the code.

Usage: annotate_asm.py EXE TEXT_ASM START_VA END_VA
"""
import re
import struct
import sys

exe, asm, lo, hi = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16)
data = open(exe, "rb").read()
pe = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
sizeofopt = struct.unpack_from("<H", data, pe + 20)[0]
image_base = struct.unpack_from("<I", data, pe + 24 + 28)[0]
secs = []
for i in range(nsec):
    o = pe + 24 + sizeofopt + 40 * i
    name = data[o:o + 8].rstrip(b"\0").decode()
    vsz, va, rawsz, rawptr = struct.unpack_from("<IIII", data, o + 8)
    secs.append((name, image_base + va, vsz, rawptr, rawsz))


def read_cstr(va, maxlen=120):
    for name, sva, vsz, rawptr, rawsz in secs:
        if sva <= va < sva + vsz:
            off = rawptr + (va - sva)
            if off >= len(data):
                return None
            end = data.find(b"\0", off, off + maxlen)
            if end < 0:
                end = off + maxlen
            raw = data[off:end]
            if len(raw) < 2 or any(c < 0x20 or c > 0x7E for c in raw):
                return None
            return raw.decode("latin1")
    return None


pat = re.compile(r"\$0x([0-9a-f]{5,8})\b")
for line in open(asm, errors="replace"):
    m = re.match(r"^\s+([0-9a-f]{6,8}):\t(.*)$", line)
    if not m:
        continue
    va = int(m.group(1), 16)
    if not (lo <= va < hi):
        continue
    text = m.group(2).rstrip()
    notes = []
    for im in pat.finditer(text):
        s = read_cstr(int(im.group(1), 16))
        if s:
            notes.append(f'"{s}"')
    print(f"{va:#08x}  {text}" + (f"   ;; {' | '.join(notes)}" if notes else ""))
