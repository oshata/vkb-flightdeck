#!/usr/bin/env python3
"""Walk the PE resource directory of VKBDevCfg-C.exe and dump RCDATA forms.

Delphi compiles {$R *.dfm} into RT_RCDATA resources. The resource tree
(type -> name -> LANGID block) is parsed from the Data Directory entry 2 rather
than guessed from byte signatures.
"""
import struct
import sys
import os
import re
import json

path = sys.argv[1]
outdir = sys.argv[2]
data = open(path, "rb").read()

e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
coff = e_lfanew + 4
size_opt = struct.unpack_from("<H", data, coff + 16)[0]
opt = coff + 20
magic = struct.unpack_from("<H", data, opt)[0]
dd_off = opt + (96 if magic == 0x10B else 112)
rsrc_rva = struct.unpack_from("<I", data, dd_off + 16)[0]

nsec = struct.unpack_from("<H", data, coff + 2)[0]
so = opt + size_opt
secs = []
for i in range(nsec):
    s = so + 40 * i
    secs.append((
        struct.unpack_from("<I", data, s + 8)[0],
        struct.unpack_from("<I", data, s + 12)[0],
        struct.unpack_from("<I", data, s + 16)[0],
        struct.unpack_from("<I", data, s + 20)[0],
    ))


def r2o(rva):
    for vs, va, rs, rp in secs:
        if va <= rva < va + max(vs, rs):
            return rp + (rva - va)
    raise ValueError(hex(rva))


RSRC = r2o(rsrc_rva)
RES_NAMES = {}


def name_of(off):
    if off & 0x80000000:
        p = RSRC + (off & 0x7FFFFFFF)
        ln = struct.unpack_from("<H", data, p)[0]
        return data[p + 2:p + 2 + 2 * ln].decode("utf-16-le")
    return str(off)


TYPE_IDS = {10: "RT_RCDATA", 14: "RT_BITMAP", 16: "RT_ICON", 3: "RT_ICONGROUP",
            24: "RT_MANIFEST", 2: "RT_CURSOR", 19: "RT_VERSION", 12: "RT_GROUP_CURSOR"}

entries = []


def walk_dir(off, depth, names):
    chars, tstamp, maj, minr, nnamed, nid = struct.unpack_from("<IIHHHH", data, off)
    base = off + 16
    for i in range(nnamed + nid):
        ent = base + 8 * i
        n1, n2 = struct.unpack_from("<II", data, ent)
        label = name_of(n1) if depth == 0 else (name_of(n1) if (n1 & 0x80000000 or depth == 1) else str(n1))
        if n2 & 0x80000000:
            walk_dir(RSRC + (n2 & 0x7FFFFFFF), depth + 1, names + [label])
        else:
            data_off = RSRC + (n2 & 0x7FFFFFFF)
            doff, dsize, codepage, _ = struct.unpack_from("<IIHH", data, data_off)
            entries.append((names + [label], r2o(doff), dsize))


walk_dir(RSRC, 0, [])
os.makedirs(outdir, exist_ok=True)
summary = {}
for labels, doff, dsize in entries:
    tkey = labels[0]
    try:
        tname = TYPE_IDS.get(int(tkey), tkey)
    except ValueError:
        tname = tkey
    summary[tname] = summary.get(tname, 0) + 1

print(f"total resource entries: {len(entries)}")
for k, v in sorted(summary.items(), key=lambda kv: -kv[1]):
    print(f"  {k:14s} {v}")

dumped = []
for labels, doff, dsize in entries:
    tkey = labels[0]
    try:
        tname = TYPE_IDS.get(int(tkey), tkey)
    except ValueError:
        tname = tkey
    if tname != "RT_RCDATA":
        continue
    blob = data[doff: doff + dsize]
    resname = labels[1] if len(labels) > 1 else "?"
    fn = re.sub(r"[^A-Za-z0-9_.-]", "_", f"{resname}")
    p = os.path.join(outdir, fn + ".bin")
    open(p, "wb").write(blob)
    head = blob[:6]
    kind = "binary-DFM" if head[1:5] == b"TF00" else ("text-DFM" if blob[:2] == b"ob" or b": T" in blob[:200] else "unknown")
    dumped.append({"name": resname, "type": tname, "size": dsize, "path": p, "kind": kind})

json.dump(dumped, open(os.path.join(outdir, "_index.json"), "w"), indent=1)
print(f"RCDATA dumped: {len(dumped)}")
for d_ in dumped[:60]:
    print(f"  {d_['name']:34s} {d_['size']:>8}  {d_['kind']}")
