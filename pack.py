"""Create an offline-only Android boot target from the verified r03 handoff."""
from pathlib import Path
import gzip
import hashlib
import os
import struct
import subprocess as sp
import zlib

os.chdir(Path(__file__).resolve().parent)
lab = Path(os.environ.get("T540_LINUX", "../../../../sm-t540-linux"))
work = Path("work")
entry = work / "entry"
props = Path("../../../out/target/product/gtactivexlwifi/system/build.prop").read_text().splitlines()
product, = [line.split("=", 1)[1] for line in props if line.startswith("ro.product.system.name=")]
if product in ("lineage_gtactivexlwifi_gki", "lineage_gtactivexlwifi_dev"):
    entry = work/"gki-entry"
    if os.environ.get("T540_AVB_STAGE") == "1":
        entry = work/"avb-entry"
    if os.environ.get("T540_CHAIN_STAGE") == "1":
        if product != "lineage_gtactivexlwifi_dev":
            raise ValueError("Chained fixture requires the development product")
        entry = work/"chain-entry"
    google = Path("../../../kernel/prebuilts/6.18/arm64/kernel-6.18").read_bytes()
    if (entry/"Image").read_bytes() != google.ljust(struct.unpack_from("<Q", google, 16)[0], b"\0"):
        raise ValueError("GKI mismatch")
out = work / {"lineage_gtactivexlwifi": "android",
              "lineage_gtactivexlwifi_gki": "gki-android",
              "lineage_gtactivexlwifi_dev": "gki-dev",
              "lineage_gtactivexlwifi_storage": "storage-test"}[product]
if entry == work/"avb-entry":
    out = work/("avb-r03-" + product.rsplit("_", 1)[1])
if entry == work/"chain-entry":
    out = work/"chain-r03-dev"
out.mkdir(exist_ok=True)
ramdisk = Path("../../../out/target/product/gtactivexlwifi/ramdisk.img").read_bytes()
payload = (entry / "r03-lab.bin").read_bytes()
dtb = (lab / "work/stock/base.dtb").read_bytes()
if hashlib.sha256(dtb).hexdigest() != "9a8dc09d7d62bb3f295b249c87721bcf4d9ed7de0b4d291492821a26438e3723":
    raise ValueError("Unexpected bootloader DTB")
if payload.count(ramdisk) != 1 or b"ro.bootimage.build.version.release=17\n" not in gzip.decompress(ramdisk):
    raise ValueError("Expected the Android 17 ramdisk")
if payload[0x1000000:] != (entry / "Image").read_bytes():
    raise ValueError("Kernel mismatch")
kernel = out / "Image.gz-dtb"
kernel.write_bytes(gzip.compress(payload, mtime=0) + dtb)
target = out / "boot.img"
# Do not claim a device security patch level before the vendor/kernel audit.
sp.run(["mkbootimg", "--header_version", "1", "--os_version", "17.0.0",
        "--base", "0", "--kernel_offset", "0x8000", "--tags_offset", "0x1e00000",
        "--ramdisk_offset", "0", "--second_offset", "0", "--pagesize", "4096",
        "--board", "SRPSF17A004", "--kernel", kernel, "--output", target], check=True)
with target.open("ab") as f:
    f.write(b"SEANDROIDENFORCE")
key = work / "avb.pem"
sp.run(["avbtool", "add_hash_footer", "--partition_name", "boot", "--partition_size",
        "67108864", "--algorithm", "SHA256_RSA4096", "--key", key, "--image", target], check=True)
sp.run(["avbtool", "verify_image", "--image", target, "--key", key], check=True)
data = target.read_bytes()
fields = struct.unpack_from("<10I", data, 8)
if len(data) != 67108864 or data[:8] != b"ANDROID!" or fields != (
        kernel.stat().st_size, 32768, 0, 0, 0, 0, 31457280, 4096, 1, 17 << 25):
    raise ValueError(fields)
stream = zlib.decompressobj(31)
if stream.decompress(data[4096:4096+fields[0]]) != payload or not stream.eof or stream.unused_data != dtb:
    raise ValueError("Boot image verification failed")
print(hashlib.sha256(data).hexdigest(), target)
