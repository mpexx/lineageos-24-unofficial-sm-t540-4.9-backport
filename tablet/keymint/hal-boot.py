"""Pack the Android 17 RAM test using the real tablet BOOT header and OS level."""
from pathlib import Path
import shlex
import struct
import subprocess as sp
import tempfile

boot = Path("../android/boot.img")
lab = Path("NOT-FOR-FLASH.boot-lab")
with tempfile.TemporaryDirectory(dir=".") as d:
    args = shlex.split(sp.check_output(["unpack_bootimg", "--boot_img", boot,
                                      "--out", d, "--format", "mkbootimg"], text=True))
    data = lab.read_bytes()
    size, = struct.unpack_from("<I", data, 8)
    payload = data[4096:4096+size]
    if len(payload) != size or int.from_bytes(boot.read_bytes()[44:48],"little") != 17 << 25:
        raise SystemExit("Expected the tablet's Android 17 BOOT without an unverified boot SPL")
    kernel = Path(d)/"kernel"
    kernel.write_bytes(payload)
    sp.run(["mkbootimg", *args, "--output", "boot.img"], check=True)
    packed = Path("boot.img").read_bytes()
    if packed[4096:4096+size] != payload or packed[12:576] != boot.read_bytes()[12:576]:
        raise SystemExit("Unexpected Android 17 boot header or payload")
