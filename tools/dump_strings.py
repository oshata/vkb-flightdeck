#!/usr/bin/env python3
"""Dump printable strings from a file-offset range (hex offsets as args)."""
import re
import sys

lo = int(sys.argv[2], 16)
hi = int(sys.argv[3], 16)
data = open(sys.argv[1], "rb").read()
minlen = int(sys.argv[4]) if len(sys.argv) > 4 else 5
pat = re.compile(b"[\\x20-\\x7e]" + b"{%d,}" % minlen)
for m in pat.finditer(data[lo:hi]):
    print(hex(lo + m.start()), m.group().decode("latin1"))
