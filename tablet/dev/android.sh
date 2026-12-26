#!/bin/bash
set -eo pipefail
device=$(cd "$(dirname "$0")/../.." && pwd)
cd "$device"
python3 tablet/gki/stage.py
bash tablet/dev/drm.sh
cd "$device/../../.."
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
lunch lineage_gtactivexlwifi_dev cp2a userdebug
test "$TARGET_BUILD_VARIANT" = userdebug
(
git -C external/minigbm apply "$device/vm/minigbm.patch" "$device/tablet/dev/minigbm.patch"
trap 'git -C external/minigbm apply -R "$device/vm/minigbm.patch" "$device/tablet/dev/minigbm.patch"' EXIT
m -j16 ramdisk checkvintf apexd_host systemimage vendorimage productimage vbmetaimage
)
cd "$device"
python3 tablet/dev/check.py
bash vm/check-vintf.sh dev
if [[ ${T540_VM_LOGCAT:-0} == 1 ]]; then
    cmp tablet/dev/vm-logcat.rc "$ANDROID_PRODUCT_OUT/system/etc/init/t540-vm-logcat.rc"
    echo "VM-only log build, omitting tablet packaging"
    exit 0
fi
test ! -e "$ANDROID_PRODUCT_OUT/system/etc/init/t540-vm-logcat.rc"
cmp <(cat work/gki-ram/modules.load; echo t540_drm.ko) "$ANDROID_PRODUCT_OUT/ramdisk/lib/modules/modules.load"
while read -r ko; do
    cmp "work/gki-ram/$ko" "$ANDROID_PRODUCT_OUT/ramdisk/lib/modules/$ko"
done <work/gki-ram/modules.load
cmp work/dev-drm/t540_drm.ko "$ANDROID_PRODUCT_OUT/ramdisk/lib/modules/t540_drm.ko"
T540_DEV=1 bash entry.sh --gki-product "$ANDROID_PRODUCT_OUT/ramdisk.img"
python3 pack.py
bash images.sh
