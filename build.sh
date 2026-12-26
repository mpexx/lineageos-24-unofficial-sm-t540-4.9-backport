#!/bin/bash
set -eo pipefail
device=$(cd "$(dirname "$0")" && pwd)
cd "$device/../../.."
test -f vendor/lineage/config/common_full_tablet_wifionly.mk
test -f build/envsetup.sh
mkdir -p "$device/work"
if [[ ! -e $device/work/avb.pem ]]; then
    (umask 077; openssl genrsa -traditional -out "$device/work/avb.pem" 4096)
fi
"$device/kernel.sh"
(cd "$device" && python3 check.py)
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
case ${1:-tablet} in
    tablet) target=lineage_gtactivexlwifi ;;
    storage) target=lineage_gtactivexlwifi_storage ;;
    *) exit 2 ;;
esac
lunch "$target" cp2a userdebug
m -j"${JOBS:-16}" ramdisk checkvintf apexd_host systemimage vendorimage productimage vbmetaimage
"$device/entry.sh" "$ANDROID_PRODUCT_OUT/ramdisk.img"
python3 "$device/pack.py"
"$device/images.sh"
"$device/vm/check-vintf.sh" "${1:-tablet}"
