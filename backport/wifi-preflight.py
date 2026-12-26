"""Offline inventory for the T540 Android 17 / Samsung 4.9 port.

Run python3 -B backport/wifi-preflight.py [system12] [--strict].
Requires Linux, debugfs and simg2img. No mounts, device access or extraction
to disk. Missing bring-up components are reported, not a test failure unless
--strict is used. Bad input images or firmware are always an error.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET


DEVICE = Path(__file__).resolve().parents[1]
WORK = DEVICE / "work/los-system49"
STOCK = DEVICE.parents[3] / "sm-t540-linux/work/stock/raw/vendor.img"
SIZE = 939524096
CWJ1 = "7f572e19d4c916345f5878b0623241f8fbf01a73998766e2af08c1478a165025"
HELPERS = ("cnss-daemon", "irsc_util", "pd-mapper", "pm-service", "pm-proxy", "rmt_storage", "tftp_server")
FW = {
    "/firmware/wlanmdsp.mbn": "0f990cc343fecaf55b9d9a880560738775cc939fdf6299f7b092661aac3ddcec",
    "/firmware/wlan/qca_cld/bdwlan.bin": "48d29ff5177d7c969dbaf34208502f5a3b0a8b69e8f0d5c0944d5a8b71af7fb8",
    "/firmware/wlan/qca_cld/regdb.bin": "913fc13d6c4a94884ad84fc72d9d5446a17332b3623b103382840f0b5fe2b22a",
    "/firmware/wlan/qca_cld/WCNSS_qcom_cfg.ini": "f0d56db0c2262eeb9640ac63a1028238e264d6445f8f47d1479b33d41f9b7ead",
}


def verify(path, expected):
    if not path.is_file():
        raise ValueError(f"Missing regular file: {path.name}")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"SHA256 mismatch: {path.name}")


def debugfs(image, command, fds=()):
    p = subprocess.run(["debugfs", "-R", command, image], pass_fds=fds,
                       capture_output=True, check=True, env={**os.environ, "LC_ALL": "C"})
    # debugfs may return status zero for a failed lookup.
    errors = [s for s in p.stderr.splitlines() if not s.startswith(b"debugfs ")]
    if errors:
        if all(b"File not found by ext2_lookup" in s for s in errors):
            return b""
        raise ValueError("debugfs failed to read filesystem")
    return p.stdout


def report(observed, name):
    print("  OK     " if observed else "  MISSING", name)
    return bool(observed)


def kernel(directory):
    print("Kernel build artefacts (not a device readback)")
    config = (directory / ".config").read_text().splitlines()
    symbols = (directory / "System.map").read_text().split()
    checks = [report("CONFIG_" + name + "=y" in config, "CONFIG_" + name + "=y")
              for name in ("WLAN", "CFG80211", "QCA_CLD_WLAN", "ICNSS",
                           "MSM_QMI_INTERFACE", "MSM_PIL_MSS_QDSP6V5", "FW_LOADER")]
    checks.extend(report(name in symbols, name) for name in ("wlan_boot_cb", "icnss_probe"))
    print("  FW_LOADER_USER_HELPER_FALLBACK:",
          "enabled" if "CONFIG_FW_LOADER_USER_HELPER_FALLBACK=y" in config else "disabled")
    return all(checks)


def target(fd, trial=False):
    if os.fstat(fd).st_size != SIZE:
        raise ValueError("Wrong SM-T540 VENDOR geometry")

    def read(command):
        return debugfs(f"/proc/self/fd/{fd}", command, (fd,))

    def files(directory, suffix):
        for line in read("ls -p " + directory).splitlines():
            fields = line.split(b"/")
            if len(fields) >= 7 and fields[2].startswith(b"10"):
                name = fields[5].decode()
                if name.endswith(suffix) and re.fullmatch(r"[a-zA-Z0-9._@+-]+", name):
                    yield read(f"cat {directory}/{name}")

    print("Target VENDOR, Android 17")
    checks = []
    features = {e.get("name") for xml in files("/etc/permissions", ".xml")
                for e in ET.fromstring(xml).iter("feature")}
    checks.append(report("android.hardware.wifi" in features, "android.hardware.wifi feature"))
    xmls = [read("cat /etc/vintf/manifest.xml"), *files("/etc/vintf/manifest", ".xml")]
    hals = {h.findtext("name") for xml in xmls if xml for h in ET.fromstring(xml).iter("hal")
            if h.get("format") == "aidl"}
    rc = b"\n".join([*files("/etc/init", ".rc"), *files("/etc/init/hw", ".rc")])
    services = set(re.findall(rb"(?m)^\s*service\s+\S+\s+(/(?:system/)?vendor/\S+)", rc))
    for binary, suffix in (("android.hardware.wifi-service", ""), ("wpa_supplicant", ".supplicant"),
                           ("hostapd", ".hostapd")):
        checks.append(report("android.hardware.wifi" + suffix in hals, "AIDL android.hardware.wifi" + suffix))
        path = "/bin/hw/" + binary
        checks.append(report(read("cat " + path).startswith(b"\x7fELF"), path))
        checks.append(report(("/vendor" + path).encode() in services, "init service " + binary))
    triggers = re.findall(rb"(?m)^[ \t]*write[ \t]+/sys/kernel/boot_wlan/boot_wlan[ \t]+(\S+)", rc)
    checks.append(report(triggers == [b"1"], "one built-in qcacld trigger in vendor init"))
    print("Qualcomm support (reference layout, alternatives require manual review)")
    for name in HELPERS:
        if trial and name == "rmt_storage":
            checks.append(report(not read("stat /bin/rmt_storage"), "legacy RMT storage absent"))
            name = "t540-rmtfs"
        path = "/bin/" + name
        checks.append(report(read("cat " + path).startswith(b"\x7fELF"), path))
        checks.append(report(any(s.endswith(("/vendor" + path).encode()) for s in services),
                             "init service " + name))
    fstab = read("cat /etc/fstab.qcom")
    for partition, mountpoint in (("apnhlos", "firmware_mnt"), ("modem", "firmware-modem")):
        rows = [line.split() for line in fstab.decode().splitlines() if not line.lstrip().startswith("#")]
        checks.append(report(any(len(row) >= 4 and row[0].endswith("/" + partition)
                                 and row[1] == "/vendor/" + mountpoint and row[2] == "vfat"
                                 and "ro" in row[3].split(",") and "rw" not in row[3].split(",")
                                 for row in rows), "read-only " + partition))
    for leaf, target_path in (("readwrite", "/data/vendor/rfs/msm/mpss"),
                              ("shared", "/data/vendor/rfs/shared"),
                              ("hlos", "/data/vendor/hlos_rfs/shared"),
                              ("readonly/firmware", "/vendor/firmware-modem"),
                              ("readonly/vendor/firmware", "/vendor/firmware")):
        want = ('Fast link dest: "' + target_path + '"').encode()
        checks.append(report(want in read("stat /rfs/msm/mpss/" + leaf), "RFS " + leaf))
    for path, digest in FW.items():
        # S5e uses a symlink to /vendor/etc/wifi instead of a regular file.
        if path.endswith(".ini") and b'Fast link dest: "/vendor/etc/wifi/WCNSS_qcom_cfg.ini"' in read("stat " + path):
            data = read("cat /etc/wifi/WCNSS_qcom_cfg.ini")
        else:
            data = read("cat " + path)
        exact = hashlib.sha256(data).hexdigest() == digest
        checks.append(report(exact, path + (" (different from CWJ1)" if data and not exact else "")))
    return all(checks)


def logs(path, label):
    if not path.is_file():
        print(label, "no log")
        return
    data = path.read_bytes()
    print(label, "aggregate markers only, absence does not prove a service failed")
    for name in ("wificond", "vendor.wifi_hal_legacy", "wpa_supplicant", "cnss-daemon"):
        print("  init started", name, data.count(f"started service '{name}'".encode()))
    for token in ("com.android.wifi.apex", "wlan0", "FW_READY"):
        print("  mentions", token, data.count(token.encode()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", nargs="?", default="system12", type=str)
    parser.add_argument("--kernel", type=Path, help="Override the kernel build directory")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"system[0-9]+[a-z]?", args.stage):
        parser.error("Expected a systemNN stage")
    stage = WORK / args.stage
    # Only explicitly named VENDOR-only builds inherit another stage's kernel.
    kernel_stage = {"system11": "system10", "system12": "system10",
                    "system15": "system14", "system16": "system14", "system17": "system14", "system18": "system14", "system19": "system14", "system20": "system14", "system21": "system14", "system24": "system25", "system26": "system25", "system28": "system25", "system28b": "system25", "system28c": "system25", "system28d": "system25", "system28e": "system25", "system28f": "system25", "system28g": "system25", "system28h": "system25", "system28i": "system25", "system31": "system25", "system31b": "system25", "system31c": "system25", "system31d": "system25", "system32": "system25", "system32b": "system25", "system32c": "system25", "system32d": "system33", "system34": "system33", "system34b": "system33", "system34c": "system33", "system34d": "system33", "system34e": "system33", "system36": "system33", "system35": "system33"}.get(args.stage, args.stage)
    checks = [kernel(args.kernel or WORK / kernel_stage / "kernel")]
    verify(STOCK, CWJ1)
    print("SM-T540 CWJ1 raw VENDOR SHA256 verified")
    for path, digest in FW.items():
        data = debugfs(STOCK, "cat " + path)
        if not report(hashlib.sha256(data).hexdigest() == digest, f"{path} ({len(data)} bytes)"):
            raise ValueError("Unexpected stock firmware")
    for name in HELPERS:
        checks.append(report(debugfs(STOCK, "cat /bin/" + name).startswith(b"\x7fELF"),
                             "stock /bin/" + name))
    checksum = re.search(r"(?m)^([a-f0-9]{64})\s+\*?vendor\.img$", (stage / "SHA256SUMS").read_text())
    if not checksum:
        raise ValueError("No vendor.img checksum in stage manifest")
    image = stage / "vendor.img"
    verify(image, checksum[1])
    print(args.stage, "sparse VENDOR SHA256 verified against stage manifest")
    fd = os.memfd_create("t540-offline-vendor")
    try:
        subprocess.run(["simg2img", image, f"/proc/self/fd/{fd}"], pass_fds=(fd,), check=True)
        checks.append(target(fd, trial=args.stage in {"system16", "system17", "system18", "system19", "system20", "system21", "system24", "system26", "system28", "system28b", "system28c", "system28d", "system28e", "system28f", "system28g", "system28h", "system28i", "system31", "system31b", "system31c", "system31d", "system32", "system32b", "system32c", "system32d", "system34", "system34b", "system34c", "system34d", "system34e", "system35","system36","system37"}))
    finally:
        os.close(fd)
    logs(stage / "disk.log", "VM " + args.stage)
    logs(WORK / ("lastboot-" + args.stage + ".txt"), "Hardware " + args.stage)
    print("Reference layout:", "complete" if all(checks) else "incomplete")
    return 1 if args.strict and not all(checks) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError, ET.ParseError) as error:
        sys.exit(f"Preflight error: {error}")
