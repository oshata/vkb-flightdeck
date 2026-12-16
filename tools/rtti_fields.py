#!/usr/bin/env python3
"""Recover Delphi record/class RTTI field tables from a compiled binary.

Delphi (classic, $M+) emits, for every type with published fields, a field list
that looks like this in .text/.data:

    dd  field_table_ptr          ; <- the slot we anchor on
    dw  0x0000 or 0x0010         ; FieldDefs / Cases offset marker
    dw  field_count
    (dd name_ptr, dw caseNo, dw offset) * field_count
    dd  0                        ; terminator

`caseNo` is 0 for ordinary fields, in which case `offset` is the byte offset of
the field inside the record.  When the field is itself a record/set the 4-byte
variant slot holds a pointer to that type's RTTI instead, which we recurse into.

Usage: rtti_fields.py EXE [CLASS_FILTER_REGEX]
"""
import re
import struct
import sys

exe = sys.argv[1]
filt = re.compile(sys.argv[2]) if len(sys.argv) > 2 else None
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
    secs.append((name, image_base + va, vsz, rawptr, rawsz))


def off(va):
    for _, sv, vsz, rawptr, rawsz in secs:
        if sv <= va < sv + max(vsz, rawsz):
            return rawptr + (va - sv)
    return None


def rd32(va):
    o = off(va)
    return None if o is None or o + 4 > len(data) else struct.unpack_from("<I", data, o)[0]


def rd16(va):
    o = off(va)
    return None if o is None or o + 2 > len(data) else struct.unpack_from("<H", data, o)[0]


def printable(bs):
    return bs and all(0x20 <= c < 0x7F for c in bs)


def shortstr(va):
    """Return the short string at va (length-prefixed Pascal string)."""
    ln = data[off(va)] if off(va) is not None else 0
    if not 1 <= ln <= 63:
        return None
    b = data[off(va) + 1:off(va) + 1 + ln]
    return b.decode("latin1") if printable(b) else None


def strptr_record(va):
    """True if va holds (ptr -> short string) i.e. a Delphi string const record."""
    p = rd32(va)
    if p is None:
        return None
    s = shortstr(p)
    ln = data[off(p)]
    end = rd16(p + 1 + ln)          # the word after the string body
    if s is None or end not in (0, 1):
        return None
    return s


def field_table(p, depth=0):
    """Parse a field list starting at p; return (fields, size_consumed) or None."""
    if p is None or off(p) is None:
        return None
    marker = rd16(p - 6)
    cnt = rd16(p - 4)
    if marker not in (0, 0x10) or not 1 <= cnt <= 500:
        return None
    fields, ok = [], True
    q = p
    for _ in range(cnt):
        namep, variant = rd32(q), rd32(q + 4)
        nm = shortstr(namep) if namep and off(namep) is not None else None
        if nm is None or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", nm):
            ok = False
            break
        case = variant & 0xFFFF
        ofs = (variant >> 16) & 0xFFFF
        fields.append((nm, case, ofs, variant))
        q += 8
    if not ok or rd32(q) != 0:
        return None
    return fields, q + 4 - (p - 6)


def class_name_for(p):
    """Walk back from a field table to the nearest (ptr -> short string) record
    whose string looks like a type name."""
    for back in range(4, 0x140, 4):
        s = strptr_record(p - back)
        if s and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]{1,62}", s):
            return s
    return None


def dump(p, name, seen, depth=0):
    r = field_table(p)
    if not r:
        return
    fields, _ = r
    out = []
    for nm, case, ofs, variant in fields:
        if case == 0:
            out.append(f"{'  '*(depth+1)}+{ofs:<5} {nm}")
        else:
            out.append(f"{'  '*(depth+1)}?????? {nm}  (case {case}, raw {variant:#010x})")
            sub = variant if variant > 0x400000 else None
            if sub and sub not in seen and depth < 4:
                seen.add(sub)
                subdump = dump(sub, nm, seen, depth + 1)
                if subdump:
                    out.extend(subdump)
    if depth == 0:
        print(f"### {name or '?'}   field_table=0x{p:08x}  fields={len(fields)}")
    return out


# ---- main scan -------------------------------------------------------------
anchors = []
for name, sv, vsz, rawptr, rawsz in secs:
    if name.startswith(".bss") or vsz == 0:
        continue
    end = min(rawptr + rawsz, len(data) - 8)
    i = rawptr
    while i < end:
        p = image_base + (i - rawptr) + sv - image_base
        # slot at file i holds a pointer; check the marker/count signature
        marker = struct.unpack_from("<H", data, i + 4)[0]
        cnt = struct.unpack_from("<H", data, i + 6)[0]
        if marker in (0, 0x10) and 3 <= cnt <= 500:
            ptr = struct.unpack_from("<I", data, i)[0]
            if ptr == sv + (i + 8 - rawptr):
                ft = field_table(ptr)
                if ft:
                    anchors.append((sv + (i - rawptr), ptr, ft[0]))
        i += 4

print(f"# {len(anchors)} field tables found")
for slot, ptr, fields in anchors:
    nm = class_name_for(slot)
    if filt and not (nm and filt.search(nm)):
        continue
    print(f"### {nm or '?'}  slot=0x{slot:08x} table=0x{ptr:08x} n={len(fields)}")
    for f in fields:
        nm2, case, ofs, variant = f
        kind = f"+{ofs}" if case == 0 else f"case{case}"
        print(f"    {kind:<8} {nm2}")
