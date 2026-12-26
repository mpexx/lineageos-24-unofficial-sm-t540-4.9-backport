"""Restrict the software credential experiment to the intended development target."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
out = root.parents[2]/"out/target/product/gtactivexlwifi"
vendor = out/"vendor"
props = (out/"system/build.prop").read_text().splitlines()
for prop in ("ro.product.system.name=lineage_gtactivexlwifi_dev", "ro.build.type=userdebug",
             "ro.build.version.release=17", "ro.product.locale=en-US",
             "ro.config.avoid_gfx_accel=true"):
    if prop not in props:
        raise SystemExit("Missing " + prop)
features = ET.parse(vendor/"etc/permissions/gtactivexlwifi-dev.xml").getroot()
if [(f.tag, f.get("name")) for f in features] != [("unavailable-feature", "android.hardware.bluetooth")]:
    raise SystemExit("Incorrect development Bluetooth declaration")
for path in ("bin/hw/android.hardware.security.keymint-service.nonsecure",
             "apex/com.android.hardware.gatekeeper.nonsecure.apex"):
    if not (vendor/path).is_file():
        raise SystemExit("Missing software service " + path)
if ET.parse(vendor/"etc/vintf/manifest.xml").getroot().get("target-level") != "202604":
    raise SystemExit("Unexpected framework compatibility level")
for pattern in ("**/*keymaster*", "**/*QSEECom*", "etc/init/t540-storage.rc"):
    files = list(vendor.glob(pattern))
    if files:
        raise SystemExit(f"Unexpected hardware or lab files: {files}")
if b"backend_t540drm" not in (vendor/"lib64/libminigbm_gralloc.so").read_bytes():
    raise SystemExit("Missing minigbm display backend")
fstab = Path(__file__).with_name("fstab.gtactivexlwifi").read_bytes()
for path in (vendor/"etc", out/"ramdisk/first_stage_ramdisk"):
    if (path/"fstab.gtactivexlwifi").read_bytes() != fstab:
        raise SystemExit("fstab mismatch")
if b"formattable" in fstab or b"fileencryption=aes-256-xts:aes-256-cts:v2" not in fstab:
    raise SystemExit("Unexpected data policy")
print("SM-T540 userdebug software services, display and storage policy verified")
