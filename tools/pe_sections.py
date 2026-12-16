#!/usr/bin/env python3
"""Print PE headers: sections, data directories, flags.

Usage: pe_sections.py EXE
"""
import struct
import sys

d = open(sys.argv[1], "rb").read()
pe = struct.unpack_from("<I", d, 0x3C)[0]
nsec = struct.unpack_from("<H", d, pe + 6)[0]
ts = struct.unpack_from("<I", d, pe + 4)[0]
sos = struct.unpack_from("<H", d, pe + 20)[0]
magic = struct.unpack_from("<H", d, pe + 24)[0]
ib = struct.unpack_from("<I", d, pe + 24 + 28)[0]
dd = pe + 24 + (96 if magic == 0x10B else 112)
dirs = ["export", "import", "resource", "exception", "cert", "basereloc",
        "debug", "arch", "globalptr", "tls", "loadcfg", "boundimp",
        "delayimp", "clr", "native", "reserved"]
print("pe=%#x time=%#x nsec=%d magic=%#x imagebase=%#x sizeopt=%d"
      % (pe, ts, nsec, magic, ib, sos))
print("linker %d.%d  sizeofimage=%#x  subsystem=%d  dllchars=%#x" % (
    d[pe + 26], d[pe + 27],
    struct.unpack_from("<I", d, pe + 24 + 56)[0],
    struct.unpack_from("<H", d, pe + 24 + 68)[0],
    struct.unpack_from("<H", d, pe + 24 + 70)[0]))
for i, n in enumerate(dirs):
    rva, sz = struct.unpack_from("<II", d, dd + 8 * i)
    if rva or sz:
        print("  dir %-9s rva=%#x size=%#x" % (n, rva, sz))
for i in range(nsec):
    o = pe + 24 + sos + 40 * i
    name = d[o:o + 8].rstrip(b"\x00").decode("latin1")
    vsz, va, rsz, rptr = struct.unpack_from("<IIII", d, o + 8)
    chars = struct.unpack_from("<I", d, o + 36)[0]
    print("  sec %-8s va=%#010x vsz=%#8x raw=%#8x@%#8x chars=%#010x"
          % (name, ib + va, vsz, rsz, rptr, chars))
