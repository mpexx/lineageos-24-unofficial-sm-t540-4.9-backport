"""Offline normal boot gate. Only stdout is the verified size and digest."""
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import tempfile
import zlib

root = Path(__file__).resolve().parents[2]
lab = root / "work/avb-lab"
# Pinned independently of the images and of the signing key path. Lab use only.
key_id = "e44ac3b3009c836e95c70dcb148ddd3116bd573bbfc06804362ecbf6b5d3587c"
gki_id = "a887eb07724c40bdc4351c73e098367fb7404bfb3294ac9fbb8721583000124e"
vm_floor = 1796083200  # Simulated state for this VM fixture only.


def require(condition, msg):
    if not condition:
        raise SystemExit(msg)


def verify(d):
    def output(*cmd):
        return sp.check_output(cmd, cwd=d, text=True).strip()

    vm = d.name in ("avb-vm", "avb-vm-trace")
    pem = lab / "public.pem"
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        pub = Path(tmp) / "key"
        output("avbtool", "extract_public_key", "--key", pem, "--output", pub)
        require(hashlib.sha256(pub.read_bytes()).hexdigest() == key_id, "Unknown lab key")
        floor = vm_floor if vm else 0  # archived sets: no hardware floor known
        index, size, digest = output(lab / "verify-slot", pub, str(floor)).split()
    info = output("avbtool", "info_image", "--image", "vbmeta.img")
    for field, value in (("Algorithm", "SHA256_RSA4096"), ("Flags", "0"),
                         ("Rollback Index Location", "0"), ("Rollback Index", index)):
        require(re.findall(rf"^{field}: +(.+)$", info, re.M) == [value], field)
    parts = re.findall(r"^ +Partition Name: +(.+)$", info, re.M)
    require(sorted(parts) == ["boot", "product", "system", "vendor"], "Unexpected partition set")
    require(info.count("Hashtree descriptor:") == 3 and info.count("Hash descriptor:") == 1
            and re.findall(r"^ +Hash Algorithm: +(.+)$", info, re.M) == ["sha256"] * 4,
            "Expected SHA-256 descriptors for BOOT and the three filesystems")
    if d.name.startswith("avb-"):
        patch, = re.findall(r"Prop: com\.android\.build\.system\.security_patch -> '([0-9-]+)'", info)
        stamp = datetime.strptime(patch, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        require(int(index) == int(stamp.timestamp()), "Index does not match signed platform SPL")
    name = "gki" if d.name in ("gki-android", "avb-r03-gki") else "dev"
    require(f"samsung/lineage_gtactivexlwifi_{name}/gtactivexlwifi:17/" in info
            and ":userdebug/" in info, "Unexpected product")
    require(("Prop: t540.vm_only -> '1'" in info) == vm, "Incorrect VM profile")
    require((d / "vbmeta.img").stat().st_size == 131072, "Wrong VBMETA size")
    for image in ("boot.img", "vbmeta.img"):
        sp.run(["avbtool", "verify_image", "--key", pem, "--image", image],
               cwd=d, stdout=sys.stderr, check=True)
    require(digest == output("avbtool", "calculate_vbmeta_digest", "--image", "vbmeta.img",
                             "--hash_algorithm", "sha256"), "libavb digest disagrees with avbtool")
    boot = (d / "boot.img").read_bytes()
    require(len(boot) == 67108864 and boot[:8] == b"ANDROID!", "Unexpected BOOT")
    gki = (root.parents[2] / "kernel/prebuilts/6.18/arm64/kernel-6.18").read_bytes()
    require(hashlib.sha256(gki).hexdigest() == gki_id, "Unrecognized reference GKI")
    if vm:
        out = d / "verified"
        out.mkdir(exist_ok=True)
        output("unpack_bootimg", "--boot_img", "boot.img", "--out", out)
        require((out / "kernel").read_bytes() == gki, "VM kernel changed")
        require((out / "ramdisk").read_bytes() == (d / "virt.gz").read_bytes(), "VM initrd changed")
    else:
        length = struct.unpack_from("<I", boot, 8)[0]
        payload = zlib.decompress(boot[4096:4096+length], 31)
        require(payload[0x1000000:] == gki.ljust(struct.unpack_from("<Q", gki, 16)[0], b"\0"),
                "Signed r03 kernel differs from GKI")
        require(payload[:0x1000000].count((d / "initrd.gz").read_bytes()) == 1, "r03 initrd mismatch")
    print(f"PASS {d.name}: lab key, GKI 6.18, BOOT and filesystem hashes, index {index}",
          file=sys.stderr)
    print(size, digest)


if __name__ == "__main__":
    profiles = ("gki-android", "gki-dev", "avb-vm", "avb-vm-trace", "avb-r03-gki", "avb-r03-dev")
    require(len(sys.argv) == 2 and sys.argv[1] in profiles, "Unknown profile")
    verify(root / "work" / sys.argv[1])
