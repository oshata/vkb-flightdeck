#!/usr/bin/env python3
"""Find every call site of a target VA and attribute it to an app method.

Delphi emits `call <jmp-thunk>` for imported APIs and `call <method>` for
published methods, so resolving relative calls (E8 rel32) plus the RTTI method
map gives a caller map without a decompiler.

Usage: call_sites.py EXE METHOD_MAP TARGET_VA [TARGET_VA ...]
"""
import bisect
import json
import struct
import sys

exe, mmap = sys.argv[1], sys.argv[2]
targets = [int(t, 16) for t in sys.argv[3:]]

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
    secs.append((name, va, vsz, rawptr, rawsz))

text = next(s for s in secs if s[0] == ".text")
_, tva, _, trawptr, trawsz = text
blob = data[trawptr:trawptr + trawsz]
text_base = image_base + tva

mm = json.load(open(mmap))
by_addr = {}
for k, v in mm.items():
    iv = int(v, 16)
    if iv not in by_addr:
        by_addr[iv] = k
addrs = sorted(by_addr)


def owner(va):
    i = bisect.bisect_left(addrs, va)
    if i < len(addrs) and addrs[i] == va:
        return by_addr[va], 0
    if i == 0:
        return "?", va
    return by_addr[addrs[i - 1]], va - addrs[i - 1]


for t in targets:
    rel = t - (text_base + 5)
    hits = []
    j = 0
    while True:
        j = blob.find(b"\xe8" + struct.pack("<i", rel), j)
        if j < 0:
            break
        va = text_base + j
        nm, off = owner(va)
        hits.append((f"{va:#x}", f"{nm}+{off}" if nm != "?" else "?"))
        j += 1
    print(f"== calls to {t:#x}: {len(hits)}")
    for h in hits[:40]:
        print("   ", h[0], h[1])
