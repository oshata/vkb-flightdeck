#!/usr/bin/env python3
"""Reference implementation of the VKB packet checksum used by VKBDevCfg-C.

Derived directly from the disassembly (no black-box guessing):

  sub_4e9528 @ 0x4e9528  -- one-byte step, cdecl (crc:Word, b:Byte) -> Word
      4e952b  movzwl 0x8(%ebp),%eax      ; crc  (param 1)
      4e9531  movzbl 0xc(%ebp),%edx      ; b    (param 2)
      4e9538  xor    %dx,%ax             ; crc ^= (b & 0xff)   (dh == 0)
      4e953b  xor    %edx,%edx           ; bit counter = 0
      4e9542  test   $1,%al
      4e9544  je     -> sar $1,%ax                         ; clear bit -> shift
      4e954a  xor    $0xffffa001,%ax                       ; set bit -> shift + xor
               -> sar $1,%ax after the xor
      4e9552  inc    %edx ; cmp $8,%edx ; jb loop
      returns %ax

  sub_4e955c @ 0x4e955c  -- block helper, cdecl (start:Pointer, len:Integer) -> Word
      4e955f  mov 0x8(%ebp),%edi         ; start
      4e9563  mov 0xc(%ebp),%esi         ; len
      4e9568  mov $0xffff,%ax            ; *** initial value 0xFFFF ***
      4e9571  cmp %esi,%edi ; jae done   ; for p in [start, start+len)
      4e957c  movzbl (%edi),%edx ; inc %edi
      4e9581  call 0x4e9528              ; ax = step(ax, *p)

Reflected polynomial 0xA001 == bit-reversed 0x8005, init 0xFFFF, no final xor,
reflected input and output => this is **CRC-16/MODBUS** in the Rocksoft /
crccatalogue notation (poly 0x8005, init 0xFFFF, refin/refout = true,
xorout 0x0000, check 0x4B37).

Validated by the standard check vector below ("123456789" -> 0x4B37).
"""

POLY_REFLECTED = 0xA001
INIT = 0xFFFF


def crc16_step(crc: int, byte: int) -> int:
    """Exact translation of sub_4e9528."""
    crc ^= byte & 0xFF
    for _ in range(8):
        if crc & 1:
            crc = (crc >> 1) ^ POLY_REFLECTED
        else:
            crc >>= 1
        crc &= 0xFFFF
    return crc


def crc16(data: bytes, init: int = INIT) -> int:
    """Exact translation of sub_4e955c(start, len)."""
    crc = init
    for b in data:
        crc = crc16_step(crc, b)
    return crc


def _crc16_table() -> list:
    """Standard Modbus byte table: table[b] = crc16_step(0, b); then
    crc16(crc, b) == (crc >> 8) ^ table[(crc ^ b) & 0xff]."""
    return [crc16_step(0, b) for b in range(256)]


_CRC16_TABLE = _crc16_table()


def crc16_fast(data: bytes, init: int = INIT) -> int:
    crc = init
    for b in data:
        crc = (crc >> 8) ^ _CRC16_TABLE[(crc ^ b) & 0xFF]
    return crc


def _crc32_table() -> list:
    """The table built by sub_4e9468 @ 0x4e9468 into DAT_00e01e58:
         for i in 0..255: c = i; repeat 8 { if c&1: c = (c>>1) ^ 0xEDB88320
         else: c >>= 1 }; table[i] = c
       (see `movl $0xedb88320,0xe01e58(,%ecx,4)` / `shrl` / `xorl` at
       0x4e9491-0x4e94a5)."""
    table = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
        table.append(c)
    return table


_CRC32_TABLE = _crc32_table()


def crc32_image(data: bytes) -> int:
    """CRC-32 over a firmware image, matching the table built by sub_4e9468
    (poly 0xEDB88320 == reflected 0x04C11DB7).  Equivalent to zlib.crc32()."""
    crc = 0xFFFFFFFF
    for b in data:
        crc = (crc >> 8) ^ _CRC32_TABLE[(crc ^ b) & 0xFF]
    return crc ^ 0xFFFFFFFF


if __name__ == "__main__":
    # Standard check value of CRC-16/MODBUS (crccrc / Rocksoft catalogue).
    check = crc16(b"123456789")
    print(f'crc16(b"123456789") = 0x{check:04X} (expected 0x4B37 for CRC-16/MODBUS)')
    assert check == 0x4B37, "algorithm derivation from sub_4e9528/sub_4e955c is wrong"

    # The table-driven form must agree with the byte-at-a-time loop that the
    # binary actually executes.
    for n in (0, 1, 8, 32, 257, 1050):
        data = bytes((i * 7 + 3) & 0xFF for i in range(n))
        assert crc16(data) == crc16_fast(data), n
    print("crc16_fast table form agrees with the naive loop")

    import zlib

    assert crc32_image(b"123456789") == zlib.crc32(b"123456789") == 0xCBF43926
    print("crc32_image matches zlib.crc32 (poly 0xEDB88320 table @0xe01e58)")
    print("OK")
