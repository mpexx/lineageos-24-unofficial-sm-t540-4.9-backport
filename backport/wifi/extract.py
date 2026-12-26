"""Append CWJ1 WLAN packages to the disposable CAF stage. No mounts or device access."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


CWJ1 = "7f572e19d4c916345f5878b0623241f8fbf01a73998766e2af08c1478a165025"
BIN = ("cnss-daemon", "irsc_util", "pd-mapper", "pm-service", "pm-proxy", "rmt_storage", "tftp_server")
CONFIG = ("etc/sec_config", "firmware/wlanmdsp.mbn", "firmware/wlan/qca_cld/bdwlan.bin",
          "firmware/wlan/qca_cld/regdb.bin", "firmware/wlan/qca_cld/WCNSS_qcom_cfg.ini")
IMPLICIT = {"libc.so", "libm.so", "libdl.so", "libc++.so"}
SOURCE = {name + ".so": name for name in ("libbinder", "libcutils", "libjson", "liblog", "libnl", "libutils")}
SOURCE["libcld80211.so"] = "//hardware/qcom-caf/wlan:libcld80211"


def package(path):
    return "t540_wifi_" + Path(path).stem.replace("-", "_")


def read_stock(image, path, digest):
    proc = subprocess.run(["debugfs", "-R", f"cat /{path}", image], check=True, capture_output=True)
    # debugfs may return zero for a failed lookup.
    if not proc.stdout or hashlib.sha256(proc.stdout).hexdigest() != digest:
        raise ValueError(f"Missing file or checksum mismatch for {path}")
    return proc.stdout


def elf_module(path, file, libraries):
    info = subprocess.check_output(["readelf", "-hd", file], text=True, env={**os.environ, "LC_ALL": "C"})
    name = file.name
    binary = path.startswith("bin/")
    if file.read_bytes()[:6] != b"\x7fELF\x02\x01" or "AArch64" not in info:
        raise ValueError(f"Expected ARM64 ELF: {path}")
    if not binary and re.findall(r"\(SONAME\).*?\[([^]]+)\]", info) != [name]:
        raise ValueError(f"Unexpected SONAME: {path}")
    deps = re.findall(r"\(NEEDED\).*?\[([^]]+)\]", info)
    if "libc++.so" not in deps:
        raise ValueError(f"Unexpected C++ runtime: {path}")
    shared = [libraries[d] for d in deps if d not in IMPLICIT]
    kind = "binary" if binary else "library_shared"
    return f"""
cc_prebuilt_{kind} {{
    name: "{package(path)}",
    vendor: true,
    compile_multilib: "64",
    stem: "{file.name if binary else file.stem}",
    srcs: ["wifi-stock/{path}"],
    strip: {{ none: true }},
    shared_libs: {json.dumps(shared)},
    stl: "libc++",
}}
""", deps


def config_module(path):
    kind, rel = path.split("/", 1)
    subdir = str(Path(rel).parent) if "/" in rel else ""
    return f"""
prebuilt_{kind} {{
    name: "{package(path)}",
    vendor: true,
    src: "wifi-stock/{path}",
    filename: "{Path(rel).name}",
    relative_install_path: "{subdir}",
}}
"""


def main(image, stage):
    bp = stage / "Android.bp"
    if not bp.is_file() or "t540_wifi_" in bp.read_text():
        raise ValueError("Expected a fresh CAF stage")
    if not image.is_file() or image.stat().st_size != 939524096:
        raise ValueError("Expected regular raw CWJ1 VENDOR image")
    with image.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != CWJ1:
            raise ValueError("Unrecognized CWJ1 VENDOR image")
    files = {}
    libraries = SOURCE.copy()
    for line in Path(__file__).with_name("stock.sha256").read_text().splitlines():
        sha, path = line.split()
        if path in files:
            raise ValueError(f"Duplicate path: {path}")
        if re.fullmatch(r"lib64/lib[a-z0-9_]+\.so", path):
            name = Path(path).name
            if name in libraries or name in IMPLICIT:
                raise ValueError(f"Conflicting library: {name}")
            libraries[name] = package(path)
        elif path not in CONFIG and path not in {"bin/" + s for s in BIN}:
            raise ValueError(f"Unexpected path: {path}")
        files[path] = sha
    if not set(CONFIG).issubset(files) or not all("bin/" + s in files for s in BIN):
        raise ValueError("Incomplete CWJ1 allowlist")
    root = stage / "wifi-stock"
    root.mkdir(mode=0o700)
    modules, needed = [], {}
    for path, digest in files.items():
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(read_stock(image, path, digest))
        if path in CONFIG:
            modules.append(config_module(path))
        else:
            module, needed[file.name] = elf_module(path, file, libraries)
            modules.append(module)
    # Each staged .so must be reachable from an actual helper.
    reachable = set(BIN)
    pending = list(BIN)
    while pending:
        for dep in needed[pending.pop()]:
            if dep in needed and dep not in reachable:
                reachable.add(dep)
                pending.append(dep)
    if reachable != set(needed):
        raise ValueError("Unused CWJ1 library")
    with bp.open("a") as out:
        out.write("".join(modules))
    packages = " ".join(package(p) for p in files)
    (stage / "wifi-stock.mk").write_text(f"PRODUCT_PACKAGES += {packages}\n")
    print(f"Checked {len(files)} CWJ1 WLAN files, {len(needed)} ARM64 ELFs including dependencies.")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
