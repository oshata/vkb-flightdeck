"""Dump a VA range of the image: hex + printable, and a list of the Pascal
short-strings found in it (length byte + body), which is how Delphi stores RTTI
type/field names."""
import string
import struct
import sys

path = '/home/lrose/Dev/VKB/VKBDevCfg-C_v0.93.89/VKBDevCfg-C.exe'
d = open(path, 'rb').read()
pe = struct.unpack_from('<I', d, 0x3c)[0]
n = struct.unpack_from('<H', d, pe + 6)[0]
so = struct.unpack_from('<H', d, pe + 20)[0]
ib = struct.unpack_from('<I', d, pe + 24 + 28)[0]
secs = []
for i in range(n):
    o = pe + 24 + so + 40 * i
    nm = d[o:o + 8].rstrip(b'\0').decode()
    vsz, va, rsz, rp = struct.unpack_from('<IIII', d, o + 8)
    secs.append((nm, ib + va, vsz, rsz, rp))


def va2off(va):
    for nm, sv, vsz, rsz, rp in secs:
        if sv <= va < sv + rsz:
            return rp + (va - sv)
    return None


lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
mode = sys.argv[3] if len(sys.argv) > 3 else 'hex'
PRINT = set(string.ascii_letters + string.digits + '._+-*/[](),:;=<>!@#$%^&~`|?{}\\ "\'')
o0, o1 = va2off(lo), va2off(hi)
buf = d[o0:o1]
if mode == 'hex':
    for i in range(0, len(buf), 16):
        row = buf[i:i + 16]
        txt = ''.join(chr(c) if c in PRINT else '.' for c in row)
        print(f'{lo+i:08x}  {row[:8].hex(" ")}  {row[8:].hex(" ")}  |{txt}|')
else:
    i = 0
    while i < len(buf):
        ln = buf[i]
        if 2 <= ln <= 60 and i + 1 + ln <= len(buf):
            body = buf[i + 1:i + 1 + ln]
            if all(c in PRINT for c in body) and any(c.isalpha() for c in body):
                after = buf[i + 1 + ln]
                if after <= 1:
                    print(f'0x{lo+i:08x}  len={ln:3d}  {body.decode("latin1")}')
                    i += 1 + ln + 1
                    continue
        i += 1
