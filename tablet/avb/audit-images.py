# SPDX-License-Identifier: Apache-2.0
"""Read-only audit of current Android output, chained r03 images and transport."""
import hashlib
from pathlib import Path
import re
import struct
import subprocess as sp
import tempfile
import zlib

from verify import gki_id, key_id, lab, require, root, vm_floor

top = root.parents[2]
work = root / "work"
out = top / "out/target/product/gtactivexlwifi"
chain = work / "chain-r03-dev"
transport = chain / "transport"
reference = (top / "kernel/prebuilts/6.18/arm64/kernel-6.18").read_bytes()
sha = lambda b: hashlib.sha256(b).hexdigest()
require(sha(reference) == gki_id, "Unknown GKI")
length, = struct.unpack_from("<Q", reference, 16)
kernel = reference.ljust(length, b"\0")


def run(folder, *args):
    return sp.check_output(args, cwd=folder, text=True).strip()


def same(a, b):
    sp.run(["cmp", a, b], check=True)


def check_image(folder, name, *extra):
    run(folder, "avbtool", "verify_image", "--image", name, "--key", lab / "public.pem", *extra)
    info = run(folder, "avbtool", "info_image", "--image", name)
    for field, value in (("Algorithm", "SHA256_RSA4096"), ("Flags", "0")):
        require(re.findall(f"^{field}: +(.+)$", info, re.M) == [value], name + " " + field)
    return info


def parts(info):
    return sorted(re.findall("^ +Partition Name: +(.+)$", info, re.M))


with tempfile.TemporaryDirectory(dir=lab) as tmp:
    temp = Path(tmp)
    pub = temp / "public.avbpubkey"
    run(temp, "avbtool", "extract_public_key", "--key", lab / "public.pem", "--output", pub)
    require(sha(pub.read_bytes()) == key_id, "Unexpected verification key")
    base = check_image(out, "vbmeta.img")
    require(parts(base) == ["product", "system", "vendor"], "Base descriptor set")
    require(int(re.search("^Rollback Index: +(\\d+)$", base, re.M)[1]) == vm_floor, "Base index")
    same(out / "ramdisk.img", chain / "initrd.gz")
    for name in ("system.img", "vendor.img", "product.img"):
        same(out / name, chain / name)
        for folder in (chain, transport):
            run(temp, "simg2img", folder / name, temp / (folder.name + ".raw"))
        same(temp / (chain.name + ".raw"), temp / (transport.name + ".raw"))
    print("PASS Android output and expanded transport filesystems", flush=True)
    for folder in (chain, transport):
        run(folder, "sha256sum", "-c", "SHA256SUMS")
        for name, size in (("boot.img", 67108864), ("recovery.img", 72744960), ("vbmeta.img", 131072)):
            require((folder / name).stat().st_size == size, name + " partition length")
            same(chain / name, folder / name)
        info = check_image(folder, "vbmeta.img", "--expected_chain_partition",
                           "recovery:6:" + str(pub), "--follow_chain_partitions")
        require(parts(info) == ["boot", "product", "recovery", "system", "vendor"], "Chain inventory")
        expected = run(folder, "avbtool", "calculate_vbmeta_digest", "--image", "vbmeta.img",
                       "--hash_algorithm", "sha256")
        results = [run(folder, lab / "verify-slot", pub, str(vm_floor), mode).split()
                   for mode in ("chain-boot", "chain-recovery")]
        require(results[0] == results[1] and results[0][2] == expected, "libavb digest mismatch")
        print("PASS", folder.name, "signatures and chain, metadata bytes", results[0][1], flush=True)
    same(chain / "recovery.img", work / "recovery-r03-layout/recovery.img")
    for part in ("boot", "recovery"):
        name = part + ".img"
        require(parts(check_image(chain, name)) == [part], name + " descriptor")
        dest = temp / part
        run(chain, "unpack_bootimg", "--boot_img", name, "--out", dest)
        stream = zlib.decompressobj(31)
        payload = stream.decompress((dest / "kernel").read_bytes())
        require(stream.eof and payload[0x1000000:] == kernel, name + " GKI mismatch")
        require(sha(stream.unused_data) == "9a8dc09d7d62bb3f295b249c87721bcf4d9ed7de0b4d291492821a26438e3723", "DTB")
        if part == "recovery":
            same(dest / "ramdisk", work / "lineage-recovery/initrd.gz")
            require(sha((dest / "recovery_dtbo").read_bytes()) ==
                    "7b1f3796414229dcbb11c91f19acf29558ed42614999efd56b9b4ea6a478c425", "DTBO")
        else:
            require(payload[:0x1000000].count((out / "ramdisk.img").read_bytes()) == 1, "Boot ramdisk")
        print("PASS", part, "GKI 6.18, ramdisk and device tree")
