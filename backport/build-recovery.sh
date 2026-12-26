#!/bin/bash
# Local builds only. No tablet access.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
w="$PWD/work/losrec49"
mkdir -p "$w"
exec 7>"$w/.build.lock"
flock -n 7
python3 -B backport/recovery-ramdisk.py
bash backport/build.sh recovery >"$w/build.log" 2>&1
cp "$w/kernel/arch/arm64/boot/Image.gz" "$w/external-Image.gz"
cp "$w/kernel/.config" "$w/external.config"
bash backport/build.sh recovery-boot >"$w/build-boot.log" 2>&1
python3 -B backport/pack-recovery.py
(cd "$w" && sha256sum -c SHA256SUMS)
bash backport/test-recovery.sh
