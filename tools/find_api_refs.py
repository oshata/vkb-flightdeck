#!/usr/bin/env python3
"""Locate direct references to imported-API IAT slots in the code sections.

Scans every executable section for `call [slot]` (FF 15) and `jmp [slot]`
(FF 25) forms, plus any 4-byte little-endian mention of the slot, and reports
the containing code VA so objdump output can be cross-referenced.
"""
import re
import struct
import subprocess
import sys

exe = sys.argv[1]
want = [w.lower() for w in sys.argv[2:]]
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

# import descriptors -> (hint-slot VA, dll, api name)
entries = []
for line in subprocess.run(["objdump", "-p", exe], capture_output=True, text=True).stdout.splitlines():
    m = re.match(r"^\s+([0-9a-f]{6,8})\s+<none>\s+\d+\s+(\S+)$", line)
    if m:
        entries.append((int(m.group(1), 16), m.group(2)))
    m2 = re.match(r"^\s+\d+ \[\s+([0-9a-f]+)\]\s+(\S+)$", line)
    if m2:
        entries.append((int(m2.group(1), 16), m2.group(2)))

# pair slot addresses with the API name list per DLL (objdump prints name list right after)
dll_names = {}
cur = None
for line in subprocess.run(["objdump", "-p", exe], capture_output=True, text=True).stdout.splitlines():
    m = re.match(r"^DLL Name: (\S+)", line)
    if m:
        cur = m.group(1)
        dll_names[cur] = []
    elif cur and re.match(r"^\s+\d+ \[\s+[0-9a-f]+\]", line):
        dll_names[cur].append(line.split()[-1])

data_sections = [s for s in secs if s[3] != 0]
out = subprocess.run(["objdump", "-p", exe], capture_output=True, text=True).stdout
slot_va = {}
cur = None
for line in out.splitlines():
    m = re.match(r"\s*DLL Name:\s*(\S+)", line)
    if m:
        cur = m.group(1)
        continue
    m = re.match(r"\s*([0-9a-f]{6,8})\s+<none>\s+([0-9a-f]{4})\s+(\S+)", line)
    if m and cur:
        slot_va[m.group(3).lower()] = (int(m.group(1), 16), cur)

for name in sorted(slot_va):
    if want and not any(w in name or w in slot_va[name][1].lower() for w in want):
        continue
    slot, dll = slot_va[name]
    le = struct.pack("<I", slot)
    hits = []
    for sname, va, vsz, rawptr, rawsz in data_sections:
        blob = data[rawptr:rawptr + rawsz]
        for op, label in ((b"\xff\x15", "call[ ]"), (b"\xff\x25", "jmp[ ]")):
            j = 0
            while True:
                j = blob.find(op + le, j)
                if j < 0:
                    break
                hits.append((image_base + va + j, label))
                j += 1
    if hits:
        print(f"{name} ({dll}) slot={slot:#x} refs={len(hits)} {hits[:10]}")
