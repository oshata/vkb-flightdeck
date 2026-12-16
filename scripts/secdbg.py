#!/usr/bin/env python3
"""PE section helper + VA translator for VKBDevCfg-C.exe.

  secdbg.py sec                 print the section table
  secdbg.py v2o VA [...]        virtual address -> file offset
  secdbg.py o2v OFF [...]       file offset -> virtual address
  secdbg.py hex VA LEN          hex dump LEN bytes at VA
  secdbg.py str VA [LEN]        print Pascal-short-string / ASCIZ contents in range
  secdbg.py word VA [N]         print N little-endian u16 at VA
  secdbg.py byte VA [N]         print N bytes at VA
"""
import struct
import sys

EXE = "/home/lrose/Dev/VKB/VKBDevCfg-C_v0.93.89/VKBDevCfg-C.exe"
data = open(EXE, "rb").read()
pe = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
sizeofopt = struct.unpack_from("<H", data, pe + 20)[0]
image_base = struct.unpack_from("<I", data, pe + 24 + 28)[0]
sections = []
for i in range(nsec):
    o = pe + 24 + sizeofopt + 40 * i
    name = data[o:o + 8].rstrip(b"\0").decode()
    vsz, va, rawsz, rawptr = struct.unpack_from("<IIII", data, o + 8)
    sections.append((name, image_base + va, vsz, rawsz, rawptr))


def v2o(va):
    for name, sva, vsz, rawsz, rawptr in sections:
        if sva <= va < sva + max(vsz, rawsz):
            return rawptr + (va - sva), name
    return None, None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "sec":
        print(f"{'name':8} {'VMA':>10} {'VIRTSZ':>10} {'RAWOFF':>10} {'RAWSZ':>10}")
        for name, sva, vsz, rawsz, rawptr in sections:
            print(f"{name:8} {sva:10x} {vsz:10x} {rawptr:10x} {rawsz:10x}")
    elif cmd == "v2o":
        for a in sys.argv[2:]:
            va = int(a, 0)
            off, name = v2o(va)
            print(f"VA {va:#x} -> off {off:#x} ({name})" if off else f"VA {va:#x} unmapped")
    elif cmd == "o2v":
        for a in sys.argv[2:]:
            off = int(a, 0)
            for name, sva, vsz, rawsz, rawptr in sections:
                if rawptr <= off < rawptr + rawsz:
                    print(f"off {off:#x} -> VA {sva + off - rawptr:#x} ({name})")
                    break
            else:
                print(f"off {off:#x} not mapped")
        return
    va = int(sys.argv[2], 16)
    off, name = v2o(va)
    if off is None:
        print(f"VA {va:#x} unmapped")
        return
    if cmd == "hex":
        n = int(sys.argv[3], 16)
        for i in range(0, n, 16):
            chunk = data[off + i:off + i + 16]
            hx = " ".join(f"{b:02x}" for b in chunk)
            asc = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
            print(f"{va + i:08x}  {hx:<48} |{asc}|")
    elif cmd == "str":
        n = int(sys.argv[3], 16) if len(sys.argv) > 3 else 512
        i = 0
        while i < n:
            b = data[off + i]
            if 1 <= b <= 80 and off + i + b + 1 < len(data):
                cand = data[off + i + 1:off + i + 1 + b]
                if all(32 <= c < 127 for c in cand) and data[off + i + b + 1] in (0, 1):
                    print(f"{va + i:08x}  len {b:3d}  {cand.decode('ascii')!r}")
                    i += b + 2
                    continue
            i += 1
    elif cmd == "word":
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 8
        print(" ".join(f"{data[off + 2 * i] | (data[off + 2 * i + 1] << 8):5d}"
                       f"({data[off + 2 * i] | (data[off + 2 * i + 1] << 8):#06x})" for i in range(n)))
    elif cmd == "byte":
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 16
        print(" ".join(f"{data[off + i]:3d}({data[off + i]:#04x})" for i in range(n)))
    else:
        print(__doc__)


main()
