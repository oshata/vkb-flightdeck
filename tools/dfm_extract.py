#!/usr/bin/env python3
"""Extract embedded Delphi form resources (DFM text blobs) from VKBDevCfg-C.exe.

Delphi stores each form as an RCDATA resource holding a serialized component
tree in text DFM form. Those blobs carry object class names, control names,
captions and property values, which is direct evidence of the program's UI
model and its configurable value ranges.
"""
import sys
import re

data = open(sys.argv[1], "rb").read()

# A DFM text blob starts with the object header line.
START = re.compile(rb"^(inherited |)\w+: T[A-Za-z0-9_]+\(\)\r?\n", re.M)
END = re.compile(rb"^end\r?\n", re.M)

out_dir = sys.argv[2]
import os
os.makedirs(out_dir, exist_ok=True)

forms = []
for m in START.finditer(data):
    # Find the matching final 'end' by tracking nesting of object blocks.
    i = m.end()
    depth = 0
    blob_start = m.start()
    pos = m.start()
    text_end = None
    while True:
        om = re.search(rb"\r?\n(\s*)(inherited |)\b[A-Za-z0-9_]+: T[A-Za-z0-9_]*\(", data[pos:])
        em = re.search(rb"\r?\n(\s*)end\b", data[pos:])
        if om and (not em or pos + om.start() < pos + em.start()):
            depth += 1
            pos += om.end()
            continue
        if em:
            if depth == 0:
                text_end = pos + em.end()
                break
            depth -= 1
            pos += em.end()
            continue
        break
    if text_end is None or text_end - blob_start > 400000:
        continue
    blob = data[blob_start:text_end]
    # Reject blobs that are not really DFMs: require a property line.
    if b"=" not in blob[:4000] and b"Left =" not in blob:
        continue
    try:
        txt = blob.decode("utf-8")
    except UnicodeDecodeError:
        txt = blob.decode("latin-1")
    header = txt.split("\n", 1)[0].strip()
    name = re.search(r":\s*(T[A-Za-z0-9_]+)", header)
    forms.append((blob_start, header, txt))

print(f"candidate form/DFM blobs: {len(forms)}")
index = []
for off, header, txt in forms:
    cls = re.search(r":\s*(T[A-Za-z0-9_]+)", header)
    cls = cls.group(1) if cls else "Unknown"
    safe = re.sub(r"[^A-Za-z0-9_]", "_", f"{cls}_{off}")
    p = os.path.join(out_dir, safe + ".dfm")
    open(p, "w").write(txt)
    index.append({"offset": off, "class": cls, "path": p, "bytes": len(txt)})

import json
json.dump(index, open(os.path.join(out_dir, "_index.json"), "w"), indent=1)
for e in index:
    print(f"  {e['class']:28s} @{e['offset']:>9} {e['bytes']:>7}B")
