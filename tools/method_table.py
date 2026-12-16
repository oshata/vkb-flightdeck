#!/usr/bin/env python3
"""Extract Delphi published-method RTTI (name -> code VA) from a binary.

Record layout observed in this build:
    [u8 nameLen][name][u16 typeInfoLen][i32 codeVA]
Names are the DFM event handlers (OnClick/OnChange/...), so this yields a
symbol map for the application's own unit even though the export table only
lists a skin library.
"""
import json
import re
import struct
import sys

NAME_RE = rb"[A-Za-z_][A-Za-z0-9_.]{2,60}"


def main(exe, out="method_map.json"):
    data = open(exe, "rb").read()
    dos = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, dos + 6)[0]
    opt = struct.unpack_from("<H", data, dos + 20)[0]
    dd = dos + 24 + opt
    image_base = struct.unpack_from("<I", data, dos + 24 + 28)[0]
    secs = []
    for i in range(nsec):
        o = dos + 24 + opt + 40 * i
        name = data[o:o + 8].rstrip(b"\0").decode()
        vsz, va, rawsz, rawptr = struct.unpack_from("<IIII", data, o + 8)
        secs.append((name, image_base + va, vsz, rawptr, rawsz))
    lo = min(s[1] for s in secs)
    hi = max(s[1] + s[2] for s in secs)

    def o2v(off):
        for _, va, vsz, rawptr, rawsz in secs:
            if rawptr <= off < rawptr + max(rawsz, vsz):
                return va + (off - rawptr)
        return None

    found = {}
    # scan for: [len][name][u16][u32 va]
    for m in re.finditer(rb"[\x03-\x3f](" + NAME_RE + rb")\x00\x00", data):
        pass  # placeholder; real pass below
    off = 0
    n = len(data)
    pat = re.compile(rb"([\x03-\x40])(" + NAME_RE + rb")([\s\S]{2})([\s\S]{4})", re.ASCII)
    for m in pat.finditer(data):
        ln = m.group(1)[0]
        name = m.group(2)
        if len(name) != ln:
            continue
        va = struct.unpack("<I", m.group(4))[0]
        if not (lo <= va < hi):
            continue
        # VA must land inside an executable section
        target = None
        for nm, sva, vsz, rawptr, rawsz in secs:
            if sva <= va < sva + vsz and nm == ".text":
                target = nm
        if target is None:
            continue
        rec = name.decode()
        end = m.end()
        v = o2v(end)
        found.setdefault(rec, []).append({"va": va, "table_entry_va": v})
    print("candidate method records:", len(found))
    # keep unambiguous ones
    uniq = {k: v[0] for k, v in found.items() if len(v) == 1}
    print("unique-name methods:", len(uniq))
    json.dump({k: hex(v["va"]) for k, v in sorted(uniq.items())}, open(out, "w"), indent=1)
    print("wrote", out)
    handlers = [k for k in found if re.search(r"(Click|Change|KeyDown|MouseDown|Timer|Scan|Detect|Apply|Save|Load|Read|Write|Send|Refresh)$", k)]
    print(f"handler-like names: {len(handlers)}")
    for k in sorted(handlers)[:40]:
        vas = sorted({e["va"] for e in found[k]})
        print(f"  {k:40s} {['0x%08x' % v for v in vas][:3]}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "method_map.json")
