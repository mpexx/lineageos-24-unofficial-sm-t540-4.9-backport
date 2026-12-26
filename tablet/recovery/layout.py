#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and check isolated v1 recovery fixtures. No device I/O."""
from datetime import datetime, timezone
import gzip
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import tempfile
import zlib

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "tablet/avb"))
from verify import gki_id, key_id, lab, require, vm_floor

work = root / "work"
entry = work / "recovery-entry"
source = work / "lineage-recovery"
stock = Path(os.environ.get("T540_LINUX", root.parent.parent.parent.parent / "sm-t540-linux")) / "work/stock"
reference = root.parents[2] / "kernel/prebuilts/6.18/arm64/kernel-6.18"
size = 72744960


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check_image(folder, key, payload, disk, overlay, base, vm):
    image = folder / "recovery.img"
    sp.run(["avbtool", "verify_image", "--key", lab / "public.pem", "--image", image], check=True)
    index, length, digest = sp.check_output(
        [lab / "verify-slot", key, str(vm_floor), "recovery"], cwd=folder, text=True).split()
    require(int(index) == vm_floor, "Unexpected recovery version")
    data = image.read_bytes()
    require(len(data) == size and data[:8] == b"ANDROID!", "Unexpected partition layout")
    footer, _, _, _, start, count = struct.unpack_from(">4sIIQQQ", data, size - 64)
    require(footer == b"AVBf" and count == int(length) and
            sha(data[start:start+count]) == digest, "Recovery digest mismatch")
    fields = struct.unpack_from("<10I", data, 8)
    require(fields[1:] == (0x8000, len(disk), 0x2000000, 0, 0, 0x1e00000,
                           4096, 1, 17 << 25), "Unexpected Android v1 fields")
    require(data[48:64].rstrip(b"\0") == (b"T540-VM-ONLY" if vm else b"SRPSF17A004"),
            "Recovery product mismatch")
    out = folder / "verified"
    with (folder / "header.txt").open("w") as log:
        sp.run(["unpack_bootimg", "--boot_img", image, "--out", out], stdout=log, check=True)
    require((out / "ramdisk").read_bytes() == disk and
            (out / "recovery_dtbo").read_bytes() == overlay, "Packed data mismatch")
    stream = zlib.decompressobj(31)
    blob = stream.decompress((out / "kernel").read_bytes())
    require(stream.eof and stream.unused_data == base and blob == payload, "Payload mismatch")
    (out / "entry.bin").write_bytes(blob)
    (out / "avb.txt").write_text(f"{length} {digest}\n")
    (folder / "SHA256SUMS").write_text(sha(data) + "  recovery.img\n")
    print(f"PASS {folder.name}: index {index}, signed recovery metadata {length} bytes, GKI + DTBO")


def pack(vm, key, overlay, base, index):
    folder = work / ("recovery-vm-layout" if vm else "recovery-r03-layout")
    folder.mkdir(exist_ok=True)
    disk = (source / ("virt.gz" if vm else "initrd.gz")).read_bytes()
    payload = (entry / ("virt-recovery.bin" if vm else "r03-recovery.bin")).read_bytes()
    kernel = reference.read_bytes()
    require(sha(kernel) == gki_id and
            payload[0x1000000:] == kernel.ljust(struct.unpack_from("<Q", kernel, 16)[0], b"\0"),
            "GKI mismatch")
    require(payload[56:60] == b"ARMd" and
            struct.unpack_from("<QQQ", payload, 8) == (0x80000, len(payload), 10) and
            0x8011c000 + len(payload) + len(disk) <= 0x85700000, "r03 size budget")
    image = folder / "recovery.img"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        tmp = Path(tmp)
        (tmp / "kernel").write_bytes(gzip.compress(payload, mtime=0) + base)
        (tmp / "ramdisk").write_bytes(disk)
        (tmp / "overlay").write_bytes(overlay)
        sp.run(["mkbootimg", "--header_version", "1", "--os_version", "17.0.0",
                "--base", "0", "--kernel_offset", "0x8000", "--tags_offset", "0x1e00000",
                "--ramdisk_offset", "0x2000000", "--second_offset", "0", "--pagesize", "4096",
                "--board", "T540-VM-ONLY" if vm else "SRPSF17A004", "--kernel", tmp / "kernel",
                "--ramdisk", tmp / "ramdisk", "--recovery_dtbo", tmp / "overlay",
                "--output", tmp / "recovery.img"], check=True)
        with (tmp / "recovery.img").open("ab") as f:
            f.write(b"SEANDROIDENFORCE")
        sp.run(["avbtool", "add_hash_footer", "--partition_name", "recovery",
                "--partition_size", str(size), "--algorithm", "SHA256_RSA4096",
                "--hash_algorithm", "sha256", "--key", work / "avb.pem",
                "--rollback_index", str(index), "--image", tmp / "recovery.img"], check=True)
        (tmp / "recovery.img").replace(image)
    check_image(folder, key, payload, disk, overlay, base, vm)


def main():
    original = stock / "recovery.img"
    require(sha(original.read_bytes()) == "b1aecad4d64c834d78c0c3873aa47ec81bc523c5293d57621a2a3fd237734ee2",
            "Expected CWJ1 recovery")
    blocks, = re.findall(r"Partition Block Count: (\d+)\n(?:[^\n]*\n){2}Partition Name: RECOVERY\n",
                         (stock / "pit.txt").read_text())
    require(int(blocks) * 512 == size, "PIT size")
    initrd = (source / "initrd.gz").read_bytes()
    require(initrd == (entry / "initrd.gz").read_bytes(), "Stale recovery entry")
    ram = gzip.decompress(initrd)
    names = sp.check_output(["cpio", "--quiet", "-it"], input=ram).decode().splitlines()
    require(not any("dummy_hcd" in f or "virtio" in f or "vm-logcat" in f for f in names),
            "VM component in physical layout")
    require(sp.check_output(["cpio", "--quiet", "-i", "--to-stdout", "system/etc/recovery.fstab"],
                            input=ram) == (root / "tablet/recovery/recovery.fstab").read_bytes(),
            "Unexpected recovery fstab")
    props = sp.check_output(["cpio", "--quiet", "-i", "--to-stdout", "prop.default"],
                            input=ram).decode().splitlines()
    # Android combines property blocks. Accept repeated identical entries only.
    def value(key):
        values = {p.split("=", 1)[1] for p in props if p.startswith(key + "=")}
        require(len(values) == 1, "Missing or inconsistent " + key)
        return values.pop()

    for prop in ("ro.build.version.release=17", "ro.build.type=user", "ro.debuggable=0",
                 "ro.product.locale=en-US"):
        name, expected = prop.split("=")
        require(value(name) == expected, prop)
    patch = value("ro.build.version.security_patch")
    index = int(datetime.strptime(patch, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
    require(index == vm_floor, "Unexpected recovery platform patch for this fixture")
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        tmp = Path(tmp)
        key = tmp / "public.avb"
        sp.run(["avbtool", "extract_public_key", "--key", lab / "public.pem", "--output", key], check=True)
        require(sha(key.read_bytes()) == key_id, "Unknown lab key")
        sp.run(["unpack_bootimg", "--boot_img", original, "--out", tmp], stdout=sp.DEVNULL, check=True)
        overlay = (tmp / "recovery_dtbo").read_bytes()
        base = (stock / "base.dtb").read_bytes()
        stream = zlib.decompressobj(31)
        stream.decompress((tmp / "kernel").read_bytes())
        require(stream.eof and stream.unused_data.startswith(base) and
                sha(base) == "9a8dc09d7d62bb3f295b249c87721bcf4d9ed7de0b4d291492821a26438e3723" and
                sha(overlay) == "7b1f3796414229dcbb11c91f19acf29558ed42614999efd56b9b4ea6a478c425",
                "Unexpected CWJ1 device tree")
        for vm in (False, True):
            pack(vm, key, overlay, base, index)


if __name__ == "__main__":
    main()
