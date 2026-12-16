#!/usr/bin/env python3
"""Cross-reference a string literal to the code that loads it.

Delphi string constants live in .text/.data as raw bytes, referenced through a
pointer record (addr, length) in .data. Code then loads that record's address.
This tool: literal substring -> literal VA -> .data pointer slots -> disasm
lines mentioning those slots (with function attribution from the method map).

Usage: xref.py EXE TEXT_ASM METHOD_MAP SUBSTRING [SUBSTRING ...]
"""
import bisect
import json
import re
import struct
import subprocess
import sys

exe, asm, mmap_file = sys.argv[1], sys.argv[2], sys.argv[3]
needles = [n.encode() for n in sys.argv[4:]]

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

mm = json.load(open(mmap_file))
by_addr = {}
for k, v in mm.items():
    iv = int(v, 16)
    if iv not in by_addr:
        by_addr[iv] = k
addrs = sorted(by_addr)


def owner(va):
    i = bisect.bisect_left(addrs, va)
    if i == 0:
        return "?"
    if i < len(addrs) and addrs[i] == va:
        return by_addr[va]
    return by_addr[addrs[i - 1]] + ""


# collect per-line (va, text) from the objdump dump
lines = []
for line in open(asm, errors="replace"):
    m = re.match(r"^\s+([0-9a-f]{6,8}):\t(.*)$", line)
    if m:
        va = int(m.group(1), 16)
        lines.append((va, m.group(2).rstrip()))

lit_vas = []
for needle in needles:
    for m in re.finditer(re.escape(needle), data):
        sec = next((s for s in secs if s[3] <= m.start() < s[3] + s[4]), None)
        if sec:
            lit_vas.append(image_base + sec[1] + (m.start() - sec[3]))

# find .data pointer slots whose value is a literal VA (or within the literal page)
slots = set()
for _, va, vsz, rawptr, rawsz in secs:
    for off in range(rawptr, rawptr + rawsz - 3, 4):
        val = struct.unpack_from("<I", data, off)[0]
        for lv in lit_vas:
            if abs(val - lv) < 0x40:
                slots.add(image_base + va + (off - rawptr))

print(f"# literals: {[hex(v) for v in lit_vas[:6]]}  pointer slots: {len(slots)}")
targets = sorted(set(slots) | set(lit_vas))
pat = re.compile("|".join(f"{s:06x}" for s in targets))
shown = 0
for va, text in lines:
    if pat.search(text):
        print(f"  {va:#08x} [{owner(va)}]  {text}")
        shown += 1
        if shown > 40:
            break
