#!/usr/bin/env python3
"""Summarize the decoded DFM tree: components per form, tabs, enumerations,
checkbox flags, and slider/trackbar ranges. This is the UI/parameter surface
of the configurator, which mirrors the device configuration model."""
import glob
import re
import sys
import collections

comp_re = re.compile(r"^(\s*)([A-Za-z_][\w.]*):\s*(T[A-Za-z0-9_]+)\s*$")
prop_re = re.compile(r"^\s+([A-Za-z_.]+)\s*=\s*(.+)$")


def main(d):
    forms = []
    for f in sorted(glob.glob(d + "/*.dfm.txt")):
        root = None
        stack = {}
        cur = None
        comps = []
        for ln in open(f):
            m = comp_re.match(ln.rstrip("\n"))
            if m:
                depth = len(m.group(1)) // 2
                cls, name = m.group(3), m.group(2)
                if depth == 0:
                    root = (cls, name)
                comps.append((depth, cls, name))
                cur = (cls, name)
                continue
            m = prop_re.match(ln.rstrip("\n"))
            if m and cur:
                comps.append((99, cur[0], (cur[1], m.group(1), m.group(2))))
        forms.append((f.split("/")[-1], root, comps))

    print("=== FORMS ===")
    for f, root, comps in forms:
        n = sum(1 for c in comps if c[0] != 99)
        print(f"{f:28s} root={root[0] if root else '?':18s} components={n}")

    print("\n=== ENUMERATIONS (combo box items) ===")
    for f, root, comps in forms:
        for c in comps:
            if c[0] == 99 and c[1] in ("TsComboBox", "TComboBox") and c[2][1].startswith("Items"):
                print(f"{f:24s} {c[2][0]:16s} {c[2][2][:200]}")

    print("\n=== SLIDER / TRACKBAR RANGES ===")
    for f, root, comps in forms:
        if c is None:
            continue
    props_by_comp = collections.defaultdict(dict)
    for f, root, comps in forms:
        for c in comps:
            if c[0] == 99:
                props_by_comp[(f, c[2][0])][c[2][1]] = c[2][2]
    for f, root, comps in forms:
        for depth, cls, name in comps:
            if depth == 99 or not re.search(r"(ScrollBar|TrackBar|SpinEdit|UpDown)", cls):
                continue
            p = props_by_comp.get((f, name), {})
            keys = [k for k in ("MinValue", "MaxValue", "Position", "Frequency") if k in p]
            if keys:
                print(f"{f:22s} {name:22s} " + " ".join(f"{k}={p[k]}" for k in keys))

    print("\n=== CHECKBOX CAPTIONS (flag bits) ===")
    n = 0
    for f, root, comps in forms:
        for c in comps:
            if c[0] == 99 and c[1] in ("TsCheckBox", "TCheckBox") and c[2][1] == "Caption":
                cap = c[2][2]
                if len(cap) < 60:
                    print(f"{f:22s} {c[2][0]:20s} {cap}")
                    n += 1
    print("total checkboxes with captions:", n)


if __name__ == "__main__":
    main(sys.argv[1])
