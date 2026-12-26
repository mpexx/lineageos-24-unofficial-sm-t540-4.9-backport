"""Check the real product tree used by checkvintf and the signed ramdisk inputs."""
from pathlib import Path
import subprocess as sp
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
product = root.parents[2]/"out/target/product/gtactivexlwifi"
vendor = product/"vendor"
etc = vendor/"etc"
modules = product/"ramdisk/lib/modules"

def require(ok, message):
    if not ok:
        raise SystemExit(message)

props = (product/"system/build.prop").read_text().splitlines()
for prop in ("ro.product.system.name=lineage_gtactivexlwifi_gki", "ro.build.type=userdebug",
             "ro.build.version.release=17", "ro.product.locale=en-US"):
    require(prop in props, prop)
require(ET.parse(etc/"vintf/manifest.xml").getroot().get("target-level") == "7", "FCM")
feature = ET.parse(etc/"permissions/android.software.verified_boot.xml").find("feature")
require(feature is not None and feature.get("name") == "android.software.verified_boot",
        "Missing Verified Boot hardware capability")
km = ET.parse(etc/"vintf/manifest/manifest-keymaster.xml").find("hal")
require(km is not None and km.get("format") == "hidl" and
        km.findtext("name") == "android.hardware.keymaster" and
        km.findtext("transport") == "hwbinder" and
        km.findtext("fqname") == "@4.0::IKeymasterDevice/default", "Keymaster declaration")
for path in ("bin/hw/t540-keymaster-service", "etc/init/t540-keymaster-service.rc",
             "lib64/libcrypto-v33.so", "lib64/libQSEEComAPI.so",
             "lib64/libkeymaster_helper.so", "lib64/libskeymaster4device.so"):
    require((vendor/path).is_file(), path)
for path in ("libkeymaster_helper.so", "libskeymaster4device.so"):
    require((vendor/"lib64"/path).read_bytes() == (root/"work/keymint/staged"/path).read_bytes(), path)
fstab = (root/"tablet/gki/fstab.gtactivexlwifi").read_bytes()
for out in (etc, product/"ramdisk/first_stage_ramdisk"):
    require((out/"fstab.gtactivexlwifi").read_bytes() == fstab, "fstab differs")
entries = {line.split()[1]: line.split()[-1].split(",") for line in fstab.decode().splitlines()
           if line.startswith("/")}
require(not any(x.startswith("avb") for x in entries["/system"]) and
        "avb=vbmeta" in entries["/vendor"] and "avb" in entries["/product"] and
        any(x.startswith("fileencryption=") for x in entries["/data"]), "verity/FBE")
names = (modules/"modules.load").read_text().splitlines()
require(len(names) == len(set(names)) == 44, "module count")
require(set(names) == {p.name for p in modules.glob("*.ko")}, "module inventory")
for name in names:
    require(sp.check_output(["modinfo","-F","signer",modules/name]).strip(), name)
print("GKI product tree verified: Keymaster 4.0, firmware transport, 44 signed modules, fstab")
