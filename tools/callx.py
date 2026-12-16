#!/usr/bin/env python3
"""List every call site of a function, attributed to its nearest preceding symbol.

method_map.json here is a dict {symbol_name: "0xADDRESS"}.

Usage: callx.py TEXT_ASM METHOD_MAP TARGET_VA [TARGET_VA ...]
"""
import bisect
import json
import re
import sys

asm, mmap_file = sys.argv[1], sys.argv[2]
targets = [int(a, 16) for a in sys.argv[3:]]

table = json.load(open(mmap_file))
pairs = sorted((int(v, 16), k) for k, v in table.items())
vas = [p[0] for p in pairs]


def owner(va):
    i = bisect.bisect_right(vas, va) - 1
    if i < 0:
        return "?"
    start, name = pairs[i]
    end = pairs[i + 1][0] if i + 1 < len(pairs) else 0
    return f"{name}+{va - start:#x}" if not end or va < end else f"{name}+{va - start:#x}?"


site_re = re.compile(r"^\s+([0-9a-f]{6,8}):\t.*\tcall\s+0x([0-9a-f]{6,8})")
hits = {t: [] for t in targets}
for line in open(asm, errors="replace"):
    m = site_re.match(line)
    if not m:
        continue
    site, tgt = int(m.group(1), 16), int(m.group(2), 16)
    if tgt in hits:
        hits[tgt].append((site, owner(site)))

for t in targets:
    print(f"=== callers of {t:#x} ({len(hits[t])}) ===")
    for site, name in sorted(hits[t]):
        print(f"  {site:#08x}  {name}")
