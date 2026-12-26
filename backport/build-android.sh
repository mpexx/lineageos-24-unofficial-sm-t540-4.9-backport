#!/bin/bash
# Build the isolated 4.9 userspace variant. Never flash or format a device.
set -eo pipefail
device=$(cd "$(dirname "$0")/.." && pwd)
w="$device/work/los-system49"
mkdir -p "$w"
exec 9>"$w/android.lock"
flock -n 9
cd "$device/../../.."
dirs=("$PWD/system/core" "$PWD/system/vold" "$PWD/external/minigbm" "$PWD/external/minigbm" "$device")
patches=(backport/patches/core.patch backport/patches/vold.patch vm/minigbm.patch backport/patches/msm-render.patch backport/patches/product.patch)
dirs+=("$PWD/external/drm_hwcomposer")
patches+=(backport/patches/msm-writeback.patch)
dirs+=("$PWD/external/drm_hwcomposer")
patches+=(backport/patches/msm-alpha.patch)
applied=0
restore() {
    local i status=$?
    for ((i=applied-1;i>=0;i--)); do
        git -C "${dirs[i]}" apply -R "$device/${patches[i]}" || { echo "Restore failed: ${dirs[i]}" >&2; status=1; }
    done
    return "$status"
}
trap restore EXIT
trap 'exit 130' INT TERM
for i in "${!dirs[@]}"; do
    git -C "${dirs[i]}" apply "$device/${patches[i]}"
    applied=$((i+1))
done
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
lunch lineage_gtactivexlwifi_dev cp2a userdebug
test "$TARGET_BUILD_VARIANT" = userdebug
if [[ ${1:-} == --vendor-only ]]; then
    m -j16 vendorimage
    cd "$ANDROID_PRODUCT_OUT"
    mkdir -p "$w/system12"
    cmp "$device/backport/fstab.qcom" vendor/etc/fstab.qcom
    cmp "$device/backport/init.qcom.rc" vendor/etc/init/hw/init.qcom.rc
    grep -aq msm_drm vendor/lib64/libminigbm_gralloc.so
    cmp "$device/backport/ueventd.rc" vendor/etc/ueventd.rc
    grep -aq DRM_IOCTL_MSM_GEM_NEW vendor/lib64/libminigbm_gralloc.so
    cmp "$device/backport/gfxdiag/t540-gfxdiag.rc" vendor/etc/init/t540-gfxdiag.rc
    test -x vendor/bin/t540-gfxdiag
    grep -aq 'Skipping legacy SDE writeback connector' vendor/bin/hw/android.hardware.composer.hwc3-service.drm
    grep -aq 'Using legacy 8-bit plane alpha' vendor/bin/hw/android.hardware.composer.hwc3-service.drm
    grep -Fxq 'debug.sf.ignore_hwc_physical_display_orientation=true' vendor/build.prop
    grep -Fxq 'ro.surface_flinger.primary_display_orientation=ORIENTATION_180' vendor/build.prop
    cp --reflink=auto vendor.img "$w/system12/"
    exit 0
fi
m -j16 ramdisk checkvintf apexd_host systemimage vendorimage productimage
cd "$ANDROID_PRODUCT_OUT"
grep -aq msm_drm vendor/lib64/libminigbm_gralloc.so
cmp "$device/backport/fstab.qcom" ramdisk/first_stage_ramdisk/fstab.qcom
cmp "$device/backport/fstab.qcom" vendor/etc/fstab.qcom
cmp "$device/backport/init.qcom.rc" vendor/etc/init/hw/init.qcom.rc
test ! -e system/etc/init/t540-vm-logcat.rc
cp --reflink=auto system.img vendor.img product.img "$w/"
cp ramdisk.img "$w/android.gz"
python3 -B "$device/backport/system-ramdisk.py"
