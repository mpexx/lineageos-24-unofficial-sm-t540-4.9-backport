#!/bin/bash
# Offline boot container for the VM, not a Samsung ABL image.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=$PWD/work/lineage-recovery
mkdir -p "$d"
lab=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
out=$(realpath ../../../out/target/product/gtactivexlwifi)
gki=$(realpath ../../../kernel/prebuilts/6.18/arm64/kernel-6.18)
size=$(awk '/Partition Block Count:/ {n=$NF} /^Partition Name: RECOVERY$/ {print n*512}' "$lab/work/stock/pit.txt")
test "$size" = 72744960
test "$(stat -c %s "$lab/work/stock/recovery.img")" = "$size"
test -x "$out/recovery/root/system/bin/recovery"
../../../out/host/linux-x86/bin/sepolicy-analyze "$out/recovery/root/sepolicy" permissive >"$d/permissive.txt"
test ! -s "$d/permissive.txt"
for prop in ro.build.type=user ro.debuggable=0 ro.minui.pixel_format=BGRX_8888; do
    grep -Fxq "$prop" "$out/recovery/root/prop.default"
done
cmp tablet/recovery/recovery.fstab "$out/recovery/root/system/etc/recovery.fstab"
mods="$out/recovery/root/lib/modules"
cmp <(cat work/gki-ram/modules.load; echo t540_drm.ko) "$mods/modules.load.recovery"
while read -r ko; do
    cmp "work/gki-ram/$ko" "$mods/$ko"
done <work/gki-ram/modules.load
cmp work/dev-drm/t540_drm.ko "$mods/t540_drm.ko"
cp "$out/ramdisk-recovery.img" "$d/initrd.gz"
cd "$d"
gzip -t initrd.gz
gzip -n -c "$gki" >Image.gz
mkdir -p VM-ONLY
img=VM-ONLY/recovery.img
mkbootimg --header_version 1 --pagesize 4096 --os_version 17.0.0 \
    --kernel Image.gz --ramdisk initrd.gz --output "$img"
avbtool add_hash_footer --partition_name recovery --partition_size "$size" \
    --algorithm SHA256_RSA4096 --key ../avb.pem --image "$img"
avbtool verify_image --image "$img" --key ../avb.pem
test "$(stat -c %s "$img")" = "$size"
unpack_bootimg --boot_img "$img" --out extracted >header.txt
cmp extracted/ramdisk initrd.gz
gzip -dc extracted/kernel | cmp "$gki" -
sha256sum "$img" initrd.gz >SHA256SUMS
