"""Locate literals in the image and report their VA + section, then parse any
Delphi RTTI field table that references them."""
import re
import struct
import sys

d = open('/home/lrose/Dev/VKB/VKBDevCfg-C_v0.93.89/VKBDevCfg-C.exe', 'rb').read()
pe = struct.unpack_from('<I', d, 0x3c)[0]
n = struct.unpack_from('<H', d, pe + 6)[0]
so = struct.unpack_from('<H', d, pe + 20)[0]
ib = struct.unpack_from('<I', d, pe + 24 + 28)[0]
secs = []
for i in range(n):
    o = pe + 24 + so + 40 * i
    nm = d[o:o + 8].rstrip(b'\0').decode()
    vsz, va, rsz, rp = struct.unpack_from('<IIII', d, o + 8)
    secs.append((nm, ib + va, vsz, rsz, rp))


def off2va(o):
    for nm, sv, vsz, rsz, rp in secs:
        if rp <= o < rp + rsz:
            return nm, sv + (o - rp)
    return None, None


needles = [s.encode() for s in sys.argv[1:]]
for nd in needles:
    pos, hits = 0, []
    while True:
        i = d.find(nd, pos)
        if i < 0:
            break
        hits.append(i)
        pos = i + 1
        if len(hits) > 40:
            break
    print(f'== {nd!r}: {len(hits)} hits')
    for i in hits[:12]:
        nm, va = off2va(i)
        print(f'   file=0x{i:07x} va={hex(va) if va else None} sect={nm}')
