"""Extract the pinned CWJ1 NON-HLOS image into a new regular file for QEMU."""
import hashlib
from pathlib import Path
import subprocess as sp
import sys

stock, image = map(Path, sys.argv[1:])
archive, = stock.glob("BL_T540XXS4CWJ1*.tar.md5")
with image.open("xb") as out, sp.Popen(["tar", "-xOf", archive, "NON-HLOS.bin.lz4"],
                                      stdout=sp.PIPE) as tar:
    sp.run(["lz4", "-dq"], stdin=tar.stdout, stdout=out, check=True)
    if tar.wait():
        sys.exit("Failed to read CWJ1 bootloader archive")
if hashlib.sha256(image.read_bytes()).hexdigest() != "0f8b1a9574f10c49fa85b68bc70a7664159fbd17aab175cd57bd484f91fae1f4":
    sys.exit("Unexpected NON-HLOS image")
for suffix in ["mdt"] + [f"b{i:02}" for i in range(8)]:
    path = "::/image/skeymast." + suffix
    data = sp.check_output(["mtype", "-i", image, path])
    if not data:
        sys.exit(f"Empty firmware component {path}")
    print(hashlib.sha256(data).hexdigest(), " /vendor/firmware_mnt/image/skeymast." + suffix)
