"""Check both ARM64 headers and reproduce observed loader offsets in QEMU."""
from pathlib import Path
import struct
import sys

image = Path("Image").read_bytes()
payload = bytearray(Path(sys.argv[1]).read_bytes())
for blob, text_offset in ((image, 0), (payload, 0x80000)):
    if blob[56:60] != b"ARMd" or struct.unpack_from("<QQQ", blob, 8) != (text_offset, len(blob), 10):
        raise SystemExit("Incorrect ARM64 layout")
if payload[0x1000000:] != image or payload.count(Path("initrd.gz").read_bytes()) != 1:
    raise SystemExit("Unexpected kernel or ramdisk")
for start in (0x80080000, 0x8011C000, 0x8010C000):
    if start + len(payload) > 0x85700000:
        raise SystemExit("Image exceeds the unreserved region")
if len(sys.argv) == 3:
    offset = int(sys.argv[2], 16)
    struct.pack_into("<Q", payload, 8, offset)
    Path("shifted.bin").write_bytes(payload)
    print(f"QEMU load offset {offset:#x}")
