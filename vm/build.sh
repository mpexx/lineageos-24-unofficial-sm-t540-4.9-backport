#!/bin/bash
set -eo pipefail
device=$(cd "$(dirname "$0")/.." && pwd)
cd "$device/../../.."
mkdir -p "$device/work"
if [[ ! -e $device/work/avb.pem ]]; then
    (umask 077; openssl genrsa -traditional -out "$device/work/avb.pem" 4096)
fi
if [[ ! -s $device/work/obj618/arch/arm64/boot/Image ]]; then "$device/vm/kernel.sh"; fi
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
lunch lineage_gtactivexlwifi_vm cp2a userdebug
# Only change the VM build. Restore upstream minigbm even if Soong fails.
(
git -C external/minigbm apply "$device/vm/minigbm.patch"
trap 'git -C external/minigbm apply -R "$device/vm/minigbm.patch"' EXIT
m -j14 checkvintf apexd_host ramdisk systemimage vendorimage productimage vbmetaimage
)
cd "$device"
./vm/pack.sh
./vm/check-vintf.sh
