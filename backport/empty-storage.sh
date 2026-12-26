#!/bin/bash
# Host files only. Pass the second tablet's sector count from sysfs, never a device path.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
sectors=${1:?expected measured USERDATA size in 512-byte sectors}
[[ $sectors =~ ^[1-9][0-9]{7,8}$ ]] && ((sectors >= 80000000 && sectors <= 120000000)) || exit 2
out=$PWD/work/los-system49/empty-$sectors
mkdir "$out"
cd "$out"
for name in cache userdata; do
    count=819200
    features=^orphan_file,^metadata_csum_seed
    if [[ $name == userdata ]]; then
        count=$sectors
        features+=,encrypt,quota,project
    fi
    # Round down for the ext4 block size, leave any partial final block untouched.
    bytes=$((count/8*4096))
    truncate -s "$bytes" "$name.raw"
    mkfs.ext4 -q -F -b 4096 -L "$name" -O "$features" -E lazy_itable_init=0,lazy_journal_init=0 "$name.raw"
    dumpe2fs -h "$name.raw" 2>/dev/null | grep 'Filesystem features'
    e2fsck -fn "$name.raw"
    img2simg "$name.raw" "$name.img" 4096
    simg2img "$name.img" "$name.roundtrip"
    test "$(stat -c %s "$name.roundtrip")" = "$bytes"
    e2fsck -fn "$name.roundtrip"
    cmp "$name.raw" "$name.roundtrip"
    sha256sum "$name.img" >>SHA256SUMS
done
sha256sum -c SHA256SUMS
