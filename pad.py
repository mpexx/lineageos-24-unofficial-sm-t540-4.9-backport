"""Reserve the ARM64 Image memory footprint before relocation, including BSS."""
from pathlib import Path
import struct
path = Path("Image")
data = path.read_bytes()
offset, size, flags = struct.unpack_from("<QQQ", data, 8)
if (data[56:60] != b"ARMd" or offset != 0 or flags != 10
        or not len(data) <= size <= 0x4e00000 or size % 4096):
    raise SystemExit(f"Unexpected ARM64 image header: {offset}, {size}, {flags}")
path.write_bytes(data.ljust(size, b"\0"))
