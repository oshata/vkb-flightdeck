#!/usr/bin/env python3
"""Parse the PE import directory and report code references to IAT thunks.

Delphi (old-style imports) references the FirstThunk (IAT) slots, while
`objdump -p` prints the lookup-table (hint thunk) addresses - so the IAT must
be parsed from the import data directory directly.
"""
import struct
import sys

exe = sys.argv[1]
want = [w.lower() for w in sys.argv[2:]] or ["createfile", "readfile", "writefile",
                                             "deviceiocontrol", "hid", "setupapi",
                                             "loadlibrary", "getprocaddress"]
data = open(exe, "rb").read()
pe = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
sizeofopt = struct.unpack_from("<H", data, pe + 20)[0]
image_base = struct.unpack_from("<I", data, pe + 24 + 28)[0]
imports_rva, imports_size = struct.unpack_from("<II", data, pe + 24 + 104)

secs = []
for i in range(nsec):
    o = pe + 24 + sizeofopt + 40 * i
    name = data[o:o + 8].rstrip(b"\0").decode()
    vsz, va, rawsz, rawptr = struct.unpack_from("<IIII", data, o + 8)
    secs.append((name, va, vsz, rawptr, rawsz))


def r2o(rva):
    for _, sva, vsz, rawptr, rawsz in secs:
        if sva <= rva < sva + max(vsz, rawsz):
            return rawptr + (rva - sva)
    raise KeyError(hex(rva))


def rd_cstr(off):
    end = data.index(b"\0", off)
    return data[off:end].decode("latin1")


entries = []
d = r2o(imports_rva)
while True:
    orig, ts, fwd, namerva, first = struct.unpack_from("<IIIII", data, d)
    if orig == 0 and first == 0 and namerva == 0:
        break
    dll = rd_cstr(r2o(namerva))
    look = orig or first
    lo = r2o(look)
    i = 0
    names = []
    while True:
        ent = struct.unpack_from("<I", data, lo + 4 * i)[0]
        if ent == 0:
            break
        if ent & 0x80000000:
            names.append(f"#{ent & 0xFFFF}")
        else:
            names.append(rd_cstr(r2o(ent) + 2))
        i += 1
    io = r2o(first)
    for k, n in enumerate(names):
        entries.append((n, dll, image_base + first + 4 * k))
    d += 20

print(f"# {len(entries)} imported functions; IAT slots:")
code_blob = b"".join(data[r2o(s[1]):r2o(s[1]) + s[4]] for s in secs if s[0] == ".text")
text_va = next(s[1] for s in secs if s[0] == ".text")
for n, dll, slot in sorted(entries):
    if not any(w in n.lower() or w in dll.lower() for w in want):
        continue
    le = struct.pack("<I", slot)
    hits = []
    for op, label in ((b"\xff\x15", "call[ ]"), (b"\xff\x25", "jmp[ ]"), (b"\x8b\x05", "mov eax,[ ]")):
        j = 0
        while True:
            j = code_blob.find(op + le, j)
            if j < 0:
                break
            hits.append((hex(image_base + text_va + j), label))
            j += 1
    print(f"{n:28s} {dll:16s} slot={slot:#08x} refs={len(hits)} {hits[:6]}")
