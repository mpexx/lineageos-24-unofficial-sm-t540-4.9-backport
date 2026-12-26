"""Verify dependencies from the local SM-T540 stock package and the ACK build."""
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

root = Path(__file__).resolve().parents[2]
os.chdir(root)
lab = Path(os.environ.get("T540_LINUX", "../../../../sm-t540-linux"))
stock = lab / "work/stock"
vendor = stock / "raw/vendor.img"
ack = root / "work/tablet618"

def run(*args):
    return sp.check_output(args, text=True, errors="replace")

def check(condition, message):
    if not condition:
        raise SystemExit(message)

with tempfile.TemporaryDirectory(dir="work/qsee") as tmp:
    for source, library in (
        ("bin/hw/android.hardware.keymaster@4.0-service", "libskeymaster4device.so"),
        ("lib64/libskeymaster4device.so", "libkeymaster_helper.so"),
        ("lib64/libkeymaster_helper.so", "libQSEEComAPI.so"),
        ("lib64/hw/gatekeeper.mdfpp.so", "libQSEEComAPI.so"),
        ("lib64/libQSEEComAPI.so", None),
    ):
        elf = Path(tmp) / Path(source).name
        sp.run(["debugfs", "-R", f"dump /{source} {elf}", vendor], check=True)
        if library:
            check(f"[{library}]" in run("readelf", "-d", elf), "Unexpected ELF linkage")
            print(source, "->", library)
        if library == "libQSEEComAPI.so":
            imports = run("readelf", "-Ws", elf)
            for fn in ("start_app", "set_bandwidth", "send_cmd", "shutdown_app"):
                check("UND QSEECom_" + fn in imports, "Missing QSEECom import " + fn)
            check({"skeymast", "/vendor/firmware_mnt/image/"} <= set(run("strings", elf).splitlines()),
                  "Unexpected TA name or path")
        if not library:
            check({"/dev/ion", "/dev/qseecom"} <= set(run("strings", elf).splitlines()),
                  "Unexpected device paths")
    sp.run(["python3", "tablet/qsee/firmware.py", stock, Path(tmp)/"nonhlos.img"], check=True)
    print("Both clients reference skeymast. MDT and eight segments present.")

exports = {row.split()[1] for row in Path("work/tablet-obj/vmlinux.symvers").read_text().splitlines()}
kmi = set(Path("../../../kernel/prebuilts/6.18/arm64/abi_symbollist").read_text().split())
for symbol in ["qcom_scm_qseecom_app_get_id", "qcom_scm_qseecom_app_send",
               "qcom_scm_qseecom_call", "qtee_shmbridge_allocate_shm",
               "mem_buf_dma_buf_exclusive_owner"]:
    print(f"{symbol} ACK export={symbol in exports} platform KMI={symbol in kmi}")
module = Path("work/qsee/securemsm")
if module.is_dir():
    check(run("git", "-C", module, "rev-parse", "HEAD").strip() ==
          "cfcbd3dd57d40fc42acaa945857cbeeba5fcd7d1", "Unexpected SecureMSM revision")
    includes = re.findall(r"^#include <(.*?)>", (module / "qseecom/qseecom.c").read_text(), re.M)
    for name in sorted(set(includes) & {"linux/msm_ion.h", "linux/qtee_shmbridge.h",
                                       "linux/mem-buf.h", "soc/qcom/qseecom_scm.h"}):
        if not any((base / name).is_file() for base in
                   (ack / "include", module, module / "include", module / "include/uapi")):
            print("Unavailable downstream header:", name)
