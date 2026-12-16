#!/usr/bin/env python3
"""Disassemble one application method and annotate its references.

Uses the already-dumped objdump listing, resolves:
  * Delphi short-string / literal addresses (mov reg, 0xXXXXXXXX into .rdata)
  * call targets -> app method names from method_map.json
  * immediates that look like protocol command bytes / report IDs
Usage: fn_extract.py EXE TEXT_ASM METHOD_MAP START_VA [END_VA | -n LINES]
"""
import bisect
import json
import re
import struct
import sys

HEADERS = []


def parse_sections(exe):
    data = open(exe, "rb").read()
    dos = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, dos + 6)[0]
    opt = struct.unpack_from("<H", data, dos + 20)[0]
    image_base = struct.unpack_from("<I", data, dos + 24 + 28)[0]
    secs = []
    for i in range(nsec):
        o = dos + 24 + opt + 40 * i
        name = data[o:o + 8].rstrip(b"\0").decode()
        vsz, va, rawsz, rawptr = struct.unpack_from("<IIII", data, o + 8)
        secs.append((name, image_base + va, vsz, rawptr, rawsz))
    return data, secs


def va2off(secs, va):
    for _, sva, vsz, rawptr, rawsz in secs:
        if sva <= va < sva + max(vsz, rawsz):
            return rawptr + (va - sva)
    return None


def delphi_str(data, secs, va):
    """Delphi literal: pointer points at chars; int32 length + word codepage precede."""
    off = va2off(secs, va)
    if off is None or off < 8:
        return None
    ln = struct.unpack_from("<i", data, off - 4)[0]
    if not (0 < ln <= 400):
        return None
    raw = data[off:off + ln]
    if not all(0x20 <= c < 0x7F or c in (0x0A, 0x0D, 0x09) for c in raw):
        return None
    return raw.decode("latin1")


def main(exe, asm, mm_path, start, stop=None, nlines=140):
    data, secs = parse_sections(exe)
    mm = json.load(open(mm_path))
    by_addr = {int(v, 16): k for k, v in mm.items()}
    addrs = sorted(by_addr)
    start = int(start, 16)
    if not stop:
        i = bisect.bisect_right(addrs, start)
        stop = addrs[i] if i < len(addrs) else start + 0x600
    else:
        stop = int(stop, 16)
    out = []
    lit_re = re.compile(r"0x([0-9a-f]{6,8})")
    in_asm = False
    for ln in open(asm):
        m = re.match(r"^\s+([0-9a-f]+):\s+(.*)$", ln)
        if not m:
            continue
        a = int(m.group(1), 16)
        if a < start:
            continue
        if a >= stop:
            break
        body = m.group(2)
        note = ""
        if a in by_addr:
            note = f"   <-- {by_addr[a]}"
        for hexv in lit_re.findall(body):
            v = int(hexv, 16)
            if v == a:
                continue
            s = delphi_str(data, secs, v)
            if s:
                note += f'   ; str 0x{v:x} = "{s}"'
                break
            nm = by_addr.get(v)
            if nm:
                note += f"   ; -> {nm}"
                break
        out.append(f"{a:08x}  {body}{note}")
        if len(out) >= nlines:
            break
    print("\n".join(out))


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], a[3], a[4], a[5] if len(a) > 5 else None,
         int(a[6]) if len(a) > 6 else 140)
