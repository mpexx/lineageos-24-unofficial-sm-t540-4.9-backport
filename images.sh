#!/bin/bash
# Keep the independent boot image and the system targets in one local AVB set.
set -euo pipefail
cd "$(dirname "$0")"
out=../../../out/target/product/gtactivexlwifi
dir=work/android
entry=work/entry
if [[ ${T540_VM_BUILD:-0} == 1 ]]; then
    dir=work/vm/images
    cmp "$out/ramdisk.img" "$dir/initrd.gz"
else
    if grep -Fxq 'ro.product.system.name=lineage_gtactivexlwifi_gki' "$out/system/build.prop"; then
        dir=work/gki-android
        entry=work/gki-entry
    elif grep -Fxq "ro.product.system.name=lineage_gtactivexlwifi_dev" "$out/system/build.prop"; then
        dir=work/gki-dev
        entry=work/gki-entry
    elif grep -Fxq 'ro.product.system.name=lineage_gtactivexlwifi_storage' "$out/system/build.prop"; then
        dir=work/storage-test
    else
        grep -Fxq 'ro.product.system.name=lineage_gtactivexlwifi' "$out/system/build.prop"
    fi
    if [[ ${T540_AVB_STAGE:-0} == 1 && $entry == work/gki-entry ]]; then
        entry=work/avb-entry
        if [[ $dir == work/gki-dev ]]; then dir=work/avb-r03-dev; else dir=work/avb-r03-gki; fi
    fi
    cmp "$out/ramdisk.img" "$entry/initrd.gz"
    cp "$entry/initrd.gz" "$dir/initrd.gz"
fi
test -s "$out/vbmeta.img"
for name in system product vendor; do
    cp --reflink=auto "$out/$name.img" "$dir/$name.img"
done
if [[ $entry == work/gki-entry || $entry == work/avb-entry ]]; then
    bash tablet/avb/assemble.sh "$out/vbmeta.img" "$dir"
else
    avbtool verify_image --image "$out/vbmeta.img" --key work/avb.pem
    avbtool make_vbmeta_image --algorithm SHA256_RSA4096 --key work/avb.pem \
        --include_descriptors_from_image "$out/vbmeta.img" \
        --include_descriptors_from_image "$dir/boot.img" \
        --padding_size 131072 --output "$dir/vbmeta.img"
fi
test "$(stat -c %s "$dir/vbmeta.img")" = 131072
avbtool verify_image --image "$dir/vbmeta.img" --key work/avb.pem
avbtool info_image --image "$dir/vbmeta.img" >"$dir/vbmeta.txt"
for name in system product vendor boot; do
    grep -Eq "Partition Name: +$name$" "$dir/vbmeta.txt"
done
grep -Eq '^Flags: +0$' "$dir/vbmeta.txt"
cd "$dir"
sha256sum boot.img system.img vendor.img product.img vbmeta.img >SHA256SUMS
sha256sum -c SHA256SUMS
