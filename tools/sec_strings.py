#!/usr/bin/env python3
"""Print the ASCII strings inside a VA range of a PE image.

Protocol log labels and format strings live in .data next to the code that
logs them, so dumping a VA window around a known literal (for example the
"CRC ERROR!! ..." format string) recovers the neighbouring messages.

Usage: sec_strings.py EXE START_VA END_VA [minlen]
"""
import re
import struct
import sys

exe, lo, hi = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)
minlen = int(sys.argv[4]) if len(sys.argv) > 4 else 4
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


def region(start, stop):
    out = bytearray()
    for name, sva, vsz, rawptr, rawsz in secs:
        a, b = max(start, sva), min(stop, sva + vsz)
        if a < b:
            out += data[rawptr + (a - sva):rawptr + (b - sva)]
    return bytes(out)


for m in re.finditer(rb"[\x20-\x7e]{%d,}" % minlen, region(lo, hi)):
    print(hex(lo + m.start()), m.group().decode("latin1"))
