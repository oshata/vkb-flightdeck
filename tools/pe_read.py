#!/usr/bin/env python3
"""Print the bytes/strings stored at given virtual addresses in a PE image.

Usage: pe_read.py EXE VA [VA ...]           # strings + hexdump
       pe_read.py --dwords EXE START END    # dump dwords over a VA range
"""
import string
import struct
import sys

PRINTABLE = set(string.printable) - set("\r\n\v\f")


def load(path):
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    sos = struct.unpack_from("<H", d, pe + 20)[0]
    ib = struct.unpack_from("<I", d, pe + 24 + 28)[0]
    secs = []
    for i in range(nsec):
        o = pe + 24 + sos + 40 * i
        name = d[o:o + 8].rstrip(b"\x00").decode("latin1")
        vsz, va, rsz, rptr = struct.unpack_from("<IIII", d, o + 8)
        secs.append((name, ib + va, vsz, rsz, rptr))
    return d, ib, secs


def v2o(secs, va):
    for name, v, vsz, rsz, rptr in secs:
        if v <= va < v + min(vsz, rsz):
            return name, rptr + (va - v)
    for name, v, vsz, rsz, rptr in secs:
        if v <= va < v + max(vsz, rsz):
            return name + " (unaligned/BSS)", None
    return None, None


def main():
    args = sys.argv[1:]
    d, ib, secs = load(args[0])
    if args[1] == "--dwords":
        lo, hi = int(args[2], 16), int(args[3], 16)
        _, o = v2o(secs, lo)
        for a in range(lo, hi, 4):
            if o is None or o + (a - lo) + 4 > len(d):
                print("%#010x  <not in file>" % a)
                continue
            v = struct.unpack_from("<I", d, o + (a - lo))[0]
            print("%#010x -> %#010x" % (a, v))
        return
    for spec in args[1:]:
        va = int(spec, 16) if spec.lower().startswith("0x") else int(spec)
        name, o = v2o(secs, va)
        if o is None:
            print("%#x [%s]: not stored in the file (BSS / runtime-only)"
                  % (va, name))
            continue
        raw = d[o:o + 120]
        z = raw.find(b"\x00")
        asc = raw[:z if z >= 0 else 120]
        u16 = b""
        for i in range(0, min(len(raw), 240), 2):
            if raw[i:i + 2] == b"\x00\x00":
                break
            u16 += raw[i:i + 2]
        txt = asc.decode("latin1")
        print("%#x [%s]:" % (va, name))
        print("  ansi  %r" % txt if all(c in PRINTABLE for c in txt)
              else "  ansi  %s" % asc.hex())
        if len(u16) >= 4:
            try:
                ws = u16.decode("utf-16-le")
                if all(c in PRINTABLE for c in ws):
                    print("  utf16 %r" % ws)
            except UnicodeDecodeError:
                pass
        print("  hex   %s" % raw[:48].hex())


if __name__ == "__main__":
    main()
