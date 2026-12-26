#!/bin/bash
# Compare the actual certificate bytes in the archived system and recovery.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=$PWD/work/lineage-recovery
tmp=$(mktemp -d "$d/ota.XXXXXXXX")
trap 'rm -f "$tmp"/{system.raw,system.zip,recovery.zip,system.der,recovery.der}; rmdir "$tmp"' EXIT
case ${1:-gki-dev} in
    gki-dev)
        (cd work/gki-dev && sha256sum -c ../../reports/SHA256SUMS-development)
        initrd=$d/initrd.gz ;;
    avb-r03-dev|avb-r03-gki)
        python3 -B tablet/avb/verify.py "$1"
        img=$PWD/work/recovery-r03-layout/recovery.img
        avbtool verify_image --key work/avb-lab/public.pem --image "$img"
        initrd=$PWD/work/recovery-r03-layout/verified/ramdisk
        python3 - "$img" "$initrd" <<'PY'
from pathlib import Path
import struct
import sys
raw, disk = [Path(p).read_bytes() for p in sys.argv[1:]]
kernel, _, size = struct.unpack_from("<3I", raw, 8)
start = 4096 + ((kernel + 4095) & ~4095)
if size != len(disk) or raw[start:start+size] != disk:
    sys.exit("Signed recovery ramdisk mismatch")
PY
        ;;
    *) exit 2 ;;
esac
simg2img "work/${1:-gki-dev}/system.img" "$tmp/system.raw"
debugfs -R 'stat /system/system_ext/priv-app/Updater/Updater.apk' "$tmp/system.raw" 2>/dev/null | grep 'Type: regular'
debugfs -R "dump /system/etc/security/otacerts.zip $tmp/system.zip" "$tmp/system.raw"
gzip -dc "$initrd" | cpio --quiet -i --to-stdout system/etc/security/otacerts.zip >"$tmp/recovery.zip"
test "$(unzip -Z1 "$tmp/system.zip" | wc -l)" = 1
unzip -p "$tmp/system.zip" | openssl x509 -outform DER >"$tmp/system.der"
unzip -Z1 "$tmp/recovery.zip" >"$d/ota-certificates.txt"
while read -r cert; do
    unzip -p "$tmp/recovery.zip" "$cert" | openssl x509 -outform DER >"$tmp/recovery.der"
    if cmp -s "$tmp/system.der" "$tmp/recovery.der"; then
        echo "Recovery trusts system development certificate $cert"
        exit 0
    fi
done <"$d/ota-certificates.txt"
echo "Recovery missing system OTA certificate" >&2
exit 1
