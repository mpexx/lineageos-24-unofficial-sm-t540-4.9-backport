"""Reject config drift and mismatched PIT sizes for the SM-T540."""
import os
from pathlib import Path
import re
import sys

lab = Path(os.environ.get("T540_LINUX", "../../../../sm-t540-linux"))
pit = (lab / "work/stock/pit.txt").read_text()
board = Path("BoardConfig.mk").read_text()
for name in ("BOOT", "SYSTEM", "VENDOR", "PRODUCT"):
    count, = re.findall(r"Partition Block Count: (\d+)\n[^\n]*\n[^\n]*\nPartition Name: " + name + r"\n", pit)
    size, = re.findall(r"BOARD_" + name + r"IMAGE_PARTITION_SIZE := (\d+)", board)
    if int(size) != 512 * int(count):
        sys.exit(f"{name} partition size mismatch")
    print(name, size)
config = Path("work/tablet-obj/.config").read_text().splitlines()
for line in Path("android.config").read_text().splitlines():
    if line.endswith("=n"):
        line = "# " + line[:-2] + " is not set"
    if line.startswith(("CONFIG_", "# CONFIG_")) and line not in config:
        sys.exit(f"Unresolved kernel config: {line}")
for name in ("panel-t540", "t540-input"):
    if f"kernel/drivers/gtactivexlwifi/{name}.ko" not in Path("work/tablet-obj/modules.builtin").read_text().splitlines():
        sys.exit(f"Missing built-in {name}")
print("Kernel configuration, panel and touch drivers OK")
release = Path("work/tablet-obj/include/config/kernel.release").read_text().strip()
if release.rstrip("+") != "6.18.39-gtactivexlwifi":
    sys.exit(f"Unexpected tablet ACK release: {release}")
for option in ("DRM_MSM", "DRM_MSM_DSI", "DRM_MSM_DPU", "PINCTRL_SDM670",
               "INTERCONNECT_QCOM_SDM670", "I2C_QCOM_GENI", "MMC_SDHCI_MSM",
               "USB_DWC3_QCOM", "USB_CONFIGFS_F_FS", "FS_ENCRYPTION"):
    if f"CONFIG_{option}=y" not in config:
        sys.exit(f"Missing built-in {option}")
print("Tablet ACK", release)

# CACHE is a lab-only substitute for absent METADATA, not a second /cache.
for name, blocks in {"APNHLOS":196608, "CACHE":819200, "USERDATA":0, "VBMETA":256}.items():
    counts = re.findall(r"Partition Block Count: (\d+)\n[^\n]*\n[^\n]*\nPartition Name: " + name + r"\n", pit)
    if counts != [str(blocks)] or "Partition Name: METADATA\n" in pit:
        sys.exit(f"Review r03 mapping for {name}")
entries = [line.split() for line in Path("fstab.gtactivexlwifi").read_text().splitlines()
           if line.strip() and not line.startswith("#")]
for name, target, required in [
        ("system", "/system", {"first_stage_mount", "avb=vbmeta"}),
        ("vendor", "/vendor", {"first_stage_mount", "avb"}),
        ("product", "/product", {"first_stage_mount", "avb"}),
        ("cache", "/metadata", {"first_stage_mount", "check"}),
        ("userdata", "/data", {"latemount", "check", "quota",
                               "fileencryption=aes-256-xts:aes-256-cts:v2"})]:
    source = "/dev/block/by-name/" + name
    row, = [e for e in entries if e[0] == source or e[1] == target]
    flags = set(row[4].split(","))
    if (row[:3] != [source, target, "ext4"] or not required <= flags or
            "formattable" in flags or "wait" not in flags):
        sys.exit(f"Invalid fstab for {target}")
print("PIT, FBE and AVB configuration OK")
fw, = [e for e in entries if e[0] == "/dev/block/by-name/apnhlos" or e[1] == "/vendor/firmware_mnt"]
if (fw[:3] != ["/dev/block/by-name/apnhlos", "/vendor/firmware_mnt", "vfat"] or
        fw[4:] != ["wait"] or "rw" in fw[3].split(",") or not
        {"ro", "noexec", "nosuid", "nodev", "context=u:object_r:vendor_t540_firmware_file:s0"}
        <= set(fw[3].split(","))):
    sys.exit("Invalid firmware mount")
for option in ("VFAT_FS", "NLS_CODEPAGE_437"):
    if f"CONFIG_{option}=y" not in config:
        sys.exit(f"Missing built-in {option}")
print("Read-only APNHLOS firmware mount configuration OK")
