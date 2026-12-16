"""Re-export of the validated reference CRCs (tools/crc16.py, spec §5).

CRC-16/MODBUS covers the *payload only*; the 8-byte header is never covered
(§5). The header field is legitimately 0 on engine-B transfers (§5, §3 step 3).
"""
import importlib.util
import pathlib

_TOOLS = pathlib.Path(__file__).resolve().parents[1] / "tools" / "crc16.py"
_spec = importlib.util.spec_from_file_location("_vkb_crc16", _TOOLS)
_impl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_impl)

crc16 = _impl.crc16                # bit loop, init 0xFFFF, no final XOR
crc16_fast = _impl.crc16_fast      # table-driven, proven equal to the bit loop
crc32_image = _impl.crc32_image    # == zlib.crc32, firmware-image integrity
