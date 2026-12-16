import collections
import re
import sys

asm = open('/home/lrose/Dev/VKB/disasm/text.asm').read().splitlines()
# function attribution: objdump only labels .text, so attribute by nearest call target
pat = re.compile(r'^\s+([0-9a-f]+):\t(.*)$')
targets = sys.argv[1:] or ['f0819e', 'f0819f', 'f081a0', 'f081a1', 'f081a2', 'f081bc',
                           'f086ce', 'f0f749', 'f0f74d', 'f0f74e', 'fbaa80', 'fbaa81',
                           'fbaa82', 'fbbeac', 'fbbeae', 'fbbeb0', 'fbbeb2', 'fbbeb4',
                           'f08b84', 'f08192']
hits = collections.defaultdict(list)
for ln in asm:
    m = pat.match(ln)
    if not m:
        continue
    va, rest = int(m.group(1), 16), m.group(2)
    for g in targets:
        if '0x' + g in rest:
            hits[g].append((va, rest.strip()))
for g in targets:
    print(f'=== 0x{g}: {len(hits[g])} refs')
    for va, rest in hits[g][:14]:
        print(f'   {va:08x}  {rest}')
