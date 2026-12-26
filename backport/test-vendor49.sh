#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
a=$(realpath ../../..)
w=$PWD/work/los-system49
v=$w/system12
cc -Wall -Wextra -I"$a/external/selinux/libsepol/include" backport/check-graphics49.c \
    "$a/out/soong/.intermediates/external/selinux/libsepol/libsepol/linux_glibc_x86_64_static/libsepol.a" -o "$v/check"
tmp=$(mktemp -d "$v/test.XXXXXXXX")
trap 'rm -f "$tmp"/{vendor.raw,policy,init,fstab,diagnostic.rc,diag,test,expected,actual,ueventd,minigbm,abi,abi.c,policy04,hwc,build.prop}; rmdir "$tmp"' EXIT
cat >"$tmp/abi.c" <<'ABI'
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include "msm_drm.h"
int main(void) {
    printf("%lx %lx %x %zu %zu %zu %zu\n", (unsigned long)DRM_IOCTL_MSM_GEM_NEW,
           (unsigned long)DRM_IOCTL_MSM_GEM_INFO, MSM_BO_WC | MSM_BO_SCANOUT,
           offsetof(struct drm_msm_gem_new, flags), offsetof(struct drm_msm_gem_new, handle),
           offsetof(struct drm_msm_gem_info, handle), offsetof(struct drm_msm_gem_info, offset));
}
ABI
for headers in work/s5e24/include/uapi/drm "$a/external/libdrm/include/drm"; do
    cc -D__user= -I"$headers" "$tmp/abi.c" -o "$tmp/abi"
    [[ $("$tmp/abi") == "c0106442 c0106443 20001 8 12 0 8" ]]
done
echo 'PASS MSM GEM_NEW and GEM_INFO ABI'
cc -Wall -Wextra -Werror -DHOST_TEST backport/gfxdiag/gfxdiag.c -o "$tmp/test"
"$tmp/test" >"$tmp/actual" <<'CASES'
signal 6 (SIGABRT), private thread name
Abort message: 'EGL private text'
     #01 pc 000000000001abcd  /system/lib64/libhwui.so (private text)
     #02 pc 0000000000001234  /data/private/libhwui.so
     #03 pc 0000000000001234  /vendor/lib64/unknown.so
     #04 pc 00000001deadbeef  /system/lib64/libui.so
     #05 pc 0000000000225510  /system/bin/surfaceflinger (private text)
CASES
printf '%s\n' 'T540GFX token=SIGABRT' 'T540GFX token=EGL' 'T540GFX #01 libhwui.so+0x1abcd' 'T540GFX #05 surfaceflinger+0x225510' >"$tmp/expected"
cmp "$tmp/expected" "$tmp/actual"
"$tmp/test" >"$tmp/actual" <<'CASES'
1000 SurfaceFlinger HWC failed to report an active mode that is supported: activeModeHwcId=unknown, hwcModes={}
1000 SurfaceFlinger HWC failed to report an active mode that is supported: activeModeHwcId=unknown, hwcModes={}
1000 drmhwc Failed to commit pset ret=-22 errno=22 strerror=private text
1000 drmhwc Composite failed for pipeline DSI-1
1000 drmhwc Blocking config failed.
1000 SurfaceFlinger Failed to hotplug private text
1000 unrelated Disabling display mode
1000 drmhwc Failed to reconnect unknown
10001 SurfaceFlinger produced a duplicate display ID
1000 drmhwc private text errno=221
1000 drmhwc Skipping legacy SDE writeback connector
1000 drmhwc Using legacy 8-bit plane alpha
CASES
printf 'T540GFX stage=%s\n' no_active_id empty_modes mode_mismatch atomic einval dsi_fail blocking hotplug sde_wb_skipped alpha8 >"$tmp/expected"
cmp "$tmp/expected" "$tmp/actual"
echo 'PASS limited display events, duplicate suppression and private output filter'
# out/target is a mutable build directory and may already contain the CAF
# stack. Compare archived binaries with their measured system09 digests.
check_archived() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --check --status
}
# system10 changed only BOOT, continuing to use system09 VENDOR.
for stage in system0{1..9} system11 system12; do
    img=$w/vendor.img
    if [[ $stage != system01 ]]; then img=$w/$stage/vendor.img; fi
    simg2img "$img" "$tmp/vendor.raw"
    test "$(stat -c %s "$tmp/vendor.raw")" = 939524096
    e2fsck -fn "$tmp/vendor.raw"
    debugfs -R "dump /etc/selinux/precompiled_sepolicy $tmp/policy" "$tmp/vendor.raw"
    debugfs -R "dump /etc/init/hw/init.qcom.rc $tmp/init" "$tmp/vendor.raw"
    debugfs -R "dump /etc/fstab.qcom $tmp/fstab" "$tmp/vendor.raw"
    cmp backport/init.qcom.rc "$tmp/init"
    cmp backport/fstab.qcom "$tmp/fstab"
    if [[ $stage == system12 ]]; then
        debugfs -R "dump /build.prop $tmp/build.prop" "$tmp/vendor.raw"
        grep -Fxq 'debug.sf.ignore_hwc_physical_display_orientation=true' "$tmp/build.prop"
        grep -Fxq 'ro.surface_flinger.primary_display_orientation=ORIENTATION_180' "$tmp/build.prop"
        echo "PASS primary panel mounting override in $stage"
    fi
    if [[ $stage == system0[7-9] || $stage == system1[12] ]]; then
        hwc=bin/hw/android.hardware.composer.hwc3-service.drm
        debugfs -R "dump /$hwc $tmp/hwc" "$tmp/vendor.raw"
        test -s "$tmp/hwc"
        if [[ $stage != system07 ]]; then
            grep -aq 'Skipping legacy SDE writeback connector' "$tmp/hwc"
        elif grep -aq 'Skipping legacy SDE writeback connector' "$tmp/hwc"; then
            exit 1
        fi
        if [[ $stage == system09 || $stage == system1[12] ]]; then
            check_archived 6104e04ea80eb3d668d5ca8655a313c1f96db0251a989ecf9c8dc268b568d296 "$tmp/hwc"
            grep -aq 'Using legacy 8-bit plane alpha' "$tmp/hwc"
            echo "PASS writeback and alpha corrections in $stage"
        elif grep -aq 'Using legacy 8-bit plane alpha' "$tmp/hwc"; then
            exit 1
        fi
        rm -f "$tmp/hwc"
    fi
    if [[ $stage == system09 || $stage == system1[12] ]]; then
        debugfs -R "dump /etc/init/t540-gfxdiag.rc $tmp/diagnostic.rc" "$tmp/vendor.raw"
        cmp backport/gfxdiag/t540-gfxdiag.rc "$tmp/diagnostic.rc"
        debugfs -R "dump /bin/t540-gfxdiag $tmp/diag" "$tmp/vendor.raw"
        check_archived 4b98cc103b135648e32883d224bf3528cfe1af0fb396bc3e1fa5e4f3e1fd9523 "$tmp/diag"
        debugfs -R 'ea_get /bin/t540-gfxdiag security.selinux' "$tmp/vendor.raw" | grep -aFq 'vendor_t540_gfxdiag_exec'
        rm -f "$tmp/diagnostic.rc" "$tmp/diag"
    fi
    if [[ $stage == system04 ]]; then
        cp "$tmp/policy" "$tmp/policy04"
    elif [[ $stage == system0[5-9] || $stage == system1[12] ]]; then
        if [[ $stage == system1[12] ]]; then
            if cmp -s "$tmp/policy04" "$tmp/policy"; then exit 1; fi
        else
            cmp "$tmp/policy04" "$tmp/policy"
        fi
        debugfs -R "dump /etc/ueventd.rc $tmp/ueventd" "$tmp/vendor.raw"
        cmp backport/ueventd.rc "$tmp/ueventd"
        debugfs -R "dump /lib64/libminigbm_gralloc.so $tmp/minigbm" "$tmp/vendor.raw"
        check_archived c4e59121647009ece9097a93ad10f17990a1783b8fe63bb5756af6229eb69b2a "$tmp/minigbm"
        grep -aq 'DRM_IOCTL_MSM_GEM_NEW' "$tmp/minigbm"
        grep -aq 'msm_drm' "$tmp/minigbm"
        echo "PASS unchanged MSM gralloc in $stage"
        rm -f "$tmp/minigbm" "$tmp/ueventd"
    fi
    domains=$("$a/out/host/linux-x86/bin/sepolicy-analyze" "$tmp/policy" permissive | LC_ALL=C sort)
    printf "Permissive domains (%s): %s\n" "$stage" "$domains"
    [[ $domains == $'backuptool\nsu' ]]
    "$v/check" "$tmp/policy" "$stage"
    rm -f "$tmp"/{vendor.raw,policy,init,fstab}
done
(cd "$v"; sha256sum vendor.img >SHA256SUMS; sha256sum -c SHA256SUMS)
