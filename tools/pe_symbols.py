#!/usr/bin/env python3
"""Parse PE32 exports/imports/sections of VKBDevCfg-C.exe into a symbol map.

Delphi emits an export table whose names are fully qualified mangled units,
e.g. "@Acalphahints@TsAlphaHints@HideAll$qqrv". Recovering name -> VMA turns a
stripped PE into a nominally analysable one.
"""
import struct
import sys
import json
import re
from collections import defaultdict

path = sys.argv[1]
data = open(path, "rb").read()


def u16(o):
    return struct.unpack_from("<H", data, o)[0]


def u32(o):
    return struct.unpack_from("<I", data, o)[0]


e_lfanew = u32(0x3C)
assert data[e_lfanew:e_lfanew + 4] == b"PE\0\0"
coff = e_lfanew + 4
nsec = u16(coff + 2)
size_opt = u16(coff + 16)
opt = coff + 20
magic = u16(opt)
image_base = u32(opt + 28)
# Data directories begin after the standard+optional fields.
dd_off = opt + (96 if magic == 0x10B else 112)
dirs = [(u32(dd_off + 8 * i), u32(dd_off + 8 * i + 4)) for i in range(16)]

sec_off = opt + size_opt
sections = []
for i in range(nsec):
    s = sec_off + 40 * i
    name = data[s:s + 8].rstrip(b"\0").decode("latin1")
    sections.append({
        "name": name,
        "vsize": u32(s + 8),
        "vaddr": u32(s + 12),
        "rawsize": u32(s + 16),
        "rawptr": u32(s + 20),
    })


def rva_to_off(rva):
    for s in sections:
        if s["vaddr"] <= rva < s["vaddr"] + max(s["vsize"], s["rawsize"]):
            return s["rawptr"] + (rva - s["vaddr"])
    return None


def cstr(off):
    end = data.find(b"\0", off)
    return data[off:end].decode("latin1", "replace")


exports = []
export_rva, export_size = dirs[0]
if export_rva:
    eo = rva_to_off(export_rva)
    # IMAGE_EXPORT_DIRECTORY: +20 NumberOfFunctions, +24 NumberOfNames,
    # +28 AddressOfFunctions, +32 AddressOfNames, +36 AddressOfNameOrdinals.
    n_funcs = u32(eo + 20)
    n_names = u32(eo + 24)
    func_rva = u32(eo + 28)
    name_rva = u32(eo + 32)
    ord_rva = u32(eo + 36)
    fo, no_, oo = rva_to_off(func_rva), rva_to_off(name_rva), rva_to_off(ord_rva)
    for i in range(n_names):
        nm = cstr(rva_to_off(u32(no_ + 4 * i)))
        ordinal = u16(oo + 2 * i)
        addr_rva = u32(fo + 4 * ordinal)
        exports.append({"name": nm, "ordinal": ordinal, "rva": addr_rva,
                        "vma": image_base + addr_rva})
    print(f"export dir hdr: nfuncs={n_funcs} nnames={n_names}")

imports = defaultdict(list)
imp_rva, _ = dirs[1]
if imp_rva:
    p = rva_to_off(imp_rva)
    while True:
        ilt, name_rva_i, iat = u32(p), u32(p + 12), u32(p + 16)
        if name_rva_i == 0 and ilt == 0:
            break
        dll = cstr(rva_to_off(name_rva_i))
        t = ilt or iat
        q = rva_to_off(t)
        k = 0
        while True:
            ent = u32(q + 8 * k) if False else u32(q + 4 * k)
            if ent == 0:
                break
            if ent & 0x80000000:
                imports[dll].append({"ordinal": ent & 0xFFFF})
            else:
                imports[dll].append({"name": cstr(rva_to_off(ent + 2))})
            k += 1
        p += 40

# Delphi name mangling: @A<unit>@T<Class>@<method><mangling>
UNIT_RE = re.compile(r"^@A(?P<unit>[A-Za-z0-9_]+)@(?P<cls>[TS][A-Za-z0-9_]*)?(?:@(?P<rest>.*))?$")
units = defaultdict(int)
for e in exports:
    m = UNIT_RE.match(e["name"])
    if m:
        e["unit"] = m.group("unit")
        e["class"] = m.group("cls")
        units[m.group("unit")] += 1
    else:
        e["unit"] = None

out = {
    "file": path,
    "image_base": hex(image_base),
    "magic": hex(magic),
    "sections": sections,
    "export_count": len(exports),
    "exports": exports,
    "imports": {k: len(v) for k, v in imports.items()},
    "units": dict(sorted(units.items(), key=lambda kv: -kv[1])),
}
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(f"image_base={hex(image_base)} sections={[s['name'] for s in sections]}")
print(f"exports={len(exports)} imported_dlls={len(imports)} units={len(units)}")
top = sorted(units.items(), key=lambda kv: -kv[1])[:30]
for u, c in top:
    print(f"  {c:6d}  {u}")
