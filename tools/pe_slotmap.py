#!/usr/bin/env python3
"""Resolve a pointer table in .data to the API each slot finally reaches.

The HID wrapper layer calls through a block of function pointers in .data
(`0xf07740`+).  Nothing in the disassembly writes that block, so the values
are link-time constants; this tool walks them (and one level of
indirection through jump stubs / import thunks) and prints the API name for
each slot, so the wrapper slots can be labelled with certainty.

Usage: pe_slotmap.py EXE START_VA END_VA
"""
import string
import struct
import sys

PRINTABLE = set(string.printable) - set("\r\n\v\f")


def main():
    exe, lo, hi = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16)
    d = open(exe, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    sos = struct.unpack_from("<H", d, pe + 20)[0]
    ib = struct.unpack_from("<I", d, pe + 24 + 28)[0]
    magic = struct.unpack_from("<H", d, pe + 24)[0]
    dd = pe + 24 + (96 if magic == 0x10B else 112)

    secs = []
    for i in range(nsec):
        o = pe + 24 + sos + 40 * i
        name = d[o:o + 8].rstrip(b"\0").decode()
        vsz, va, rsz, rptr = struct.unpack_from("<IIII", d, o + 8)
        secs.append((name, ib + va, max(vsz, rsz), rsz, rptr))

    def v2o(va):
        for name, v, span, rsz, rptr in secs:
            if v <= va < v + span:
                off = rptr + (va - v)
                if off < len(d):
                    return name, off
        return None, None

    def sect(va):
        for name, v, span, rsz, rptr in secs:
            if v <= va < v + span:
                return name
        return "?"

    # Standard import directory: IAT slot VA -> (dll, api)
    iat = {}
    imp_rva, _ = struct.unpack_from("<II", d, dd + 8)
    o = v2o(ib + imp_rva)[1] if imp_rva else None
    while o:
        lookup, name_rva, thunks = struct.unpack_from("<III", d, o)[:3]
        if not lookup:
            break
        dll = d[v2o(ib + name_rva)[1]:].split(b"\0")[0].decode("latin1")
        src = lookup or thunks
        so = v2o(ib + src)[1]
        slot = ib + thunks if thunks else ib + lookup
        k = 0
        while True:
            ent = struct.unpack_from("<I", d, so + 4 * k)[0]
            if not ent:
                break
            if ent & 0x80000000:
                api = "#%d" % (ent & 0xFFFF)
            else:
            # ordinal/name thunk
                no = v2o(ib + (ent & 0x7FFFFFFF))[1]
                api = d[no + 2:].split(b"\0")[0].decode("latin1")
            iat[slot + 4 * k] = (dll, api)
            k += 1
        o += 20

    def deref(va):
        _, off = v2o(va)
        if off is None:
            return None
        return struct.unpack_from("<I", d, off)[0]

    def as_str(va, maxlen=64):
        _, off = v2o(va)
        if off is None:
            return None
        raw = d[off:off + maxlen].split(b"\0")[0]
        txt = raw.decode("latin1")
        if len(txt) >= 2 and all(c in PRINTABLE for c in txt):
            return txt
        return None

    print("slot            target         lvl2         lvl3/final     api")
    for a in range(lo, hi, 4):
        tgt = deref(a)
        if tgt is None:
            continue
        lvl2 = deref(tgt)
        cur, note = tgt, ""
        seen = lvl2
        hops = 0
        while seen is not None and hops < 4:
            _, off = v2o(seen)
            if off is None:
                break
            if sect(seen) == ".text" and d[off:off + 2] == b"\xff\x25":
                nxt = struct.unpack_from("<I", d, off + 2)[0]
                got = deref(nxt)
                note += "jmp(%#x)->%#x " % (nxt, got)
                seen = got
                hops += 1
                continue
            break
        api = iat.get(seen) or iat.get(cur) or iat.get(tgt) or iat.get(lvl2)
        s = as_str(tgt) or as_str(lvl2) or as_str(seen)
        print("%#09x  %#010x  %#010x  %#010x  %s%s%s" % (
            a, tgt, lvl2 if lvl2 is not None else 0,
            seen if seen is not None else 0,
            "%s!%s" % api if api else "",
            " str=%r" % s if s and not api else "",
            note))


if __name__ == "__main__":
    main()
