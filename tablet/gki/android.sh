#!/bin/bash
set -eo pipefail
device=$(cd "$(dirname "$0")/../.." && pwd)
cd "$device/../../.."
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
lunch lineage_gtactivexlwifi_gki cp2a userdebug
m -j16 ramdisk checkvintf apexd_host systemimage vendorimage productimage vbmetaimage
cd "$device"
python3 tablet/gki/check-product.py
bash vm/check-vintf.sh gki
cmp work/gki-ram/modules.load "$ANDROID_PRODUCT_OUT/ramdisk/lib/modules/modules.load"
while read -r ko; do
    cmp "work/gki-ram/$ko" "$ANDROID_PRODUCT_OUT/ramdisk/lib/modules/$ko"
done <work/gki-ram/modules.load
bash entry.sh --gki-product "$ANDROID_PRODUCT_OUT/ramdisk.img"
python3 pack.py
bash images.sh
