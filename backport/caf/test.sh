#!/bin/bash
# Inspect actual packed images. No device I/O and no reliance on a live out/vendor.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=$PWD
a=$(realpath ../../..)
profile=${1:-system13}
stage=$profile
if [[ $stage == system28[bcdefghi] || $stage == system31 || $stage == system31[bcd] || $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then profile=system28; fi
[[ $profile =~ ^system(1[3-9]|2[01468])$ ]]
usb=no
if [[ $profile =~ ^system(1[5-9]|2[01468])$ ]]; then usb=yes; fi
w=$d/work/los-system49/$stage
caf=$d/backport/caf
cd "$w"
sha256sum -c built.sha256
sha256sum -c BOOT.sha256
test "$(stat -c %s boot.img)" = 67108864
avbtool verify_image --image boot.img --key "$a/../t540-build/external/avb/test/data/testkey_rsa4096.pem"
tmp=$(mktemp -d "$w/qa.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cc -Werror -Wall -Wextra -I"$a/external/selinux/libsepol/include" "$d/backport/check-graphics49.c" \
    "$a/out/soong/.intermediates/external/selinux/libsepol/libsepol/linux_glibc_x86_64_static/libsepol.a" -o "$tmp/check"
cc -Wall -Wextra -Werror -DHOST_TEST "$d/backport/gfxdiag/gfxdiag.c" -o "$tmp/diag"
"$tmp/diag" >"$tmp/actual" <<'CASES'
10001 T540GL egl_other
1000 wrong_tag egl_other
1000 T540GL egl_adreno615
1000 T540GL egl_adreno615
1000 Adreno-GSL failed private data
1000 SDM Failed to load private data
1000 qdgralloc Failed to open ion device
1000 T540GL egl_other
CASES
printf 'T540GFX stage=%s\n' egl_adreno615 adreno_driver_error sdm_load_failed ion_open_failed egl_other | cmp - "$tmp/actual"
echo 'PASS renderer codes, duplicate suppression and output filter'
dump_file() {
    local path=$1 name=$2
    debugfs -R "dump /$path $tmp/$name" "$tmp/raw" 2>/dev/null
    test -s "$tmp/$name"
}
check_label() {
    debugfs -R "ea_get /$1 security.selinux" "$tmp/raw" 2>/dev/null | grep -Fa "u:object_r:$2:s0" >/dev/null
}
for spec in product:1228800 system:9633792 vendor:1835008; do
    part=${spec%:*}
    if [[ $stage == system37 && $part == product ]]; then continue; fi
    simg2img "$part.img" "$tmp/raw"
    test "$(stat -c %s "$tmp/raw")" = "$((512*${spec#*:}))"
    e2fsck -fn "$tmp/raw"
    if [[ $usb == yes && $part == product ]]; then
        # /adb_keys links here. Android must prompt for a new debugging host.
        debugfs -R 'stat /etc/security/adb_keys' "$tmp/raw" >"$tmp/key-stat" 2>&1
        grep -Fq 'File not found by ext2_lookup' "$tmp/key-stat"
    fi
    prefix=
    if [[ $stage == system37 && $part == system ]]; then
        prefix=system/product/
        debugfs -R 'stat /product' "$tmp/raw" 2>/dev/null | grep -E 'link dest: "/?system/product"'
        debugfs -R 'stat /system/product' "$tmp/raw" 2>/dev/null | grep 'Type: directory'
        debugfs -R 'stat /system/product/etc/security/adb_keys' "$tmp/raw" 2>&1 | grep -F 'File not found'
    fi
    if [[ $stage == system3[56] && $part == product || -n $prefix ]]; then
        dump_file "${prefix}app/Aperture/Aperture.apk" Aperture.apk
        "$a/out/host/linux-x86/bin/aapt2" dump xmltree "$tmp/Aperture.apk" \
            --file res/layout/activity_camera.xml >"$tmp/preview.xml"
        grep -Eq 'implementationMode\(0x[0-9a-f]+\)=1$' "$tmp/preview.xml"
        echo 'PASS integrated Aperture compatible preview'
    fi
    if [[ $part == system ]]; then
        dump_file system/build.prop system-props
        if [[ $profile == system2[01468] ]]; then
            if grep -q '^sys\.use_memfd=' "$tmp/system-props"; then
                echo 'Expected libcutils to select the shared memory backend' >&2
                exit 1
            fi
        else
            grep -Fxq sys.use_memfd=true "$tmp/system-props"
        fi
        if [[ $usb == yes ]]; then
            dump_file system/system_ext/etc/build.prop system-ext-props
            grep -Fxq ro.adb.secure=1 "$tmp/system-ext-props"
        fi
        if [[ $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then
            dump_file system/lib/bootstrap/libc.so camera-libc
            readelf -Ws "$tmp/camera-libc" >"$tmp/camera-libc.syms"
            for symbol in __aeabi_memcpy __aeabi_memset __gnu_Unwind_Find_exidx; do
                grep -Fq "$symbol@LIBC_PRIVATE" "$tmp/camera-libc.syms"
            done
        fi
        dump_file system/bin/surfaceflinger sf
        grep -aq egl_adreno615 "$tmp/sf"
        dump_file system/lib64/libion.so ion
        grep -aq /dev/ion "$tmp/ion"
    fi
    if [[ $part != vendor ]]; then rm "$tmp/raw"; fi
done
dump_file etc/fstab.qcom fstab
if [[ $profile == system21 ]]; then
    for path in usr/keylayout/gpio_keys.kl etc/init/init.t540-adsp.rc; do
        dump_file "$path" peripheral
        cmp "$tmp/peripheral" "$d/backport/peripherals/${path##*/}"
    done
    "$a/out/host/linux-x86/bin/host_init_verifier" "$tmp/peripheral"
    echo 'PASS T540 GPIO layout and manual ADSP request'
fi
if [[ $profile == system2[468] ]]; then
    sensors="$d/backport/peripherals/sensors"
    dump_file usr/keylayout/gpio_keys.kl keys
    cmp "$tmp/keys" "$sensors/../gpio_keys.kl"
    dump_file etc/init/init.t540-sensors.rc sensors.rc
    cmp "$tmp/sensors.rc" "$sensors/init.t540-sensors.rc"
    "$a/out/host/linux-x86/bin/host_init_verifier" "$tmp/sensors.rc"
    dump_file etc/sensors/hals.conf hals.conf
    cmp "$tmp/hals.conf" "$sensors/hals.conf"
    check_label bin/hw/android.hardware.sensors-service.samsung-multihal hal_sensors_default_exec
    check_label bin/sensors.qti vendor_t540_sensors_exec
    while read -r hash file; do
        dump_file "$file" sensor-file
        printf '%s  %s\n' "$hash" "$tmp/sensor-file" | sha256sum -c --status
    done < "$sensors/stock.sha256"
    echo 'PASS Samsung sensor bridge, SSC firmware configuration and GPIO layout'
fi
dump_file etc/ueventd.rc ueventd
if [[ $profile =~ ^system(1[7-9]|2[01468])$ ]]; then
    for mode in host accessory; do
        file=android.hardware.usb.$mode.xml
        dump_file "etc/permissions/$file" "$file"
        cmp "$a/frameworks/native/data/etc/$file" "$tmp/$file"
        grep -Fq "feature name=\"android.hardware.usb.$mode\"" "$tmp/$file"
    done
    echo "PASS framework USB feature declarations in packed VENDOR"
fi
if [[ $usb == yes ]]; then
    boot_profile=system14
    if [[ $profile == system2[468] ]]; then boot_profile=system25; fi
    if [[ $stage == system32d || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then boot_profile=system33; fi
    if [[ $stage == system37 ]]; then
        cmp kernel/system.cpio.gz ramdisk.gz
        zcat ramdisk.gz | cpio --quiet -i --to-stdout first_stage_ramdisk/fstab.qcom > "$tmp/early-fstab"
        sed '\|^/dev/block/by-name/product |d' "$d/backport/fstab.qcom" | cmp - "$tmp/early-fstab"
        grep -Fq '4.9.337-t540-los24-system37' kernel/include/config/kernel.release
    else
        cmp boot.img "$d/work/los-system49/$boot_profile/boot.img"
    fi
    dump_file etc/init/t540-usb.rc usb-init
    cmp "$d/backport/wifi/init.usb.rc" "$tmp/usb-init"
    "$a/out/host/linux-x86/bin/host_init_verifier" "$tmp/usb-init"
    grep -Fq 'mount functionfs adb /dev/usb-ffs/adb ' "$tmp/usb-init"
    if grep -Eq '^[[:space:]]*(setprop|start adbd|symlink|write [^ ]*/UDC)' "$tmp/usb-init"; then exit 1; fi
    echo 'PASS matching BOOT and Android-managed USB configuration'
fi
if [[ $profile != system13 ]]; then
    wifi=$d/backport/wifi
    if [[ $stage == system37 ]]; then
        sed '\|^/dev/block/by-name/product |d' "$d/backport/fstab.qcom" "$wifi/fstab.extra" | cmp - "$tmp/fstab"
    else
        cat "$d/backport/fstab.qcom" "$wifi/fstab.extra" | cmp - "$tmp/fstab"
    fi
    cat "$caf/ueventd.rc" "$wifi/ueventd.extra" > "$tmp/expected"
    if [[ $profile == system2[68] ]]; then
        cat "$sensors/rpc/ueventd.extra" >> "$tmp/expected"
        dump_file etc/init/init.t540-sscrpc.rc rpc.rc
        cmp "$tmp/rpc.rc" "$sensors/rpc/init.t540-sscrpc.rc"
        "$a/out/host/linux-x86/bin/host_init_verifier" "$tmp/rpc.rc"
        check_label bin/adsprpcd vendor_t540_sscrpc_exec
        while read -r hash file; do
            dump_file "$file" rpc-file
            printf '%s  %s\n' "$hash" "$tmp/rpc-file" | sha256sum -c --status
        done < "$sensors/rpc.sha256"
    fi
    if [[ $profile == system28 ]]; then
        cat "$d/backport/audio/ueventd.extra" >> "$tmp/expected"
        source "$d/backport/audio/test-image.sh"
        if [[ $stage == system31 || $stage == system31[bcd] || $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then source "$d/backport/bluetooth/test-image.sh"; fi
        if [[ $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then source "$d/backport/peripherals/fingerprint/test-image.sh"; fi
        if [[ $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then source "$d/backport/peripherals/camera/test-image.sh"; fi
    fi
    cmp "$tmp/expected" "$tmp/ueventd"
    dump_file etc/init/t540-wifi.rc wifi-init
    if [[ $profile =~ ^system(1[6-9]|2[01468])$ ]]; then
        bash "$wifi/trial/compose.sh" "$profile" | cmp - "$tmp/wifi-init"
        "$a/out/host/linux-x86/bin/host_init_verifier" "$tmp/wifi-init"
        dump_file bin/t540-radio-watch watch
        dump_file bin/t540-rmtfs rmtfs
        check_label bin/t540-radio-watch vendor_t540_watch_exec
        check_label bin/t540-rmtfs vendor_t540_rmt_exec
        dump_file etc/selinux/vendor_property_contexts vendor-props
        grep -Fq 'vendor.t540.radio.live ' "$tmp/vendor-props"
        grep -Fq 'vendor.t540.rmt.ready ' "$tmp/vendor-props"
        if [[ $profile == system19 || $profile == system2[01468] ]]; then
            ! grep -Eq 'radio.request=once|timeout_period 120' "$tmp/wifi-init" || exit 1
        else
            grep -Fq 'on property:debug.t540.radio.request=once && property:vendor.t540.radio.state=idle' "$tmp/wifi-init"
            grep -Fq 'timeout_period 120' "$tmp/wifi-init"
        fi
        python3 -B "$wifi/trial/test-start.py" "$tmp/wifi-init"
        cc -Wall -Wextra -Werror "$wifi/trial/test-watch.c" -o "$tmp/test-watch"
        (cd "$tmp" && ./test-watch)
    else
        cmp "$wifi/init.wifi.rc" "$tmp/wifi-init"
    fi
    while read -r hash file; do
        if [[ $profile =~ ^system(1[6-9]|2[01468])$ && $file == bin/rmt_storage ]]; then continue; fi
        dump_file "$file" "cw-${file##*/}"
        printf '%s  %s\n' "$hash" "$tmp/cw-${file##*/}" | sha256sum -c --status
    done < "$wifi/stock.sha256"
    check_label bin/cnss-daemon vendor_t540_cnss_exec
    if [[ ! $profile =~ ^system(1[6-9]|2[01468])$ ]]; then check_label bin/rmt_storage vendor_t540_rmt_exec; fi
    check_label firmware/wlan/qca_cld/bdwlan.bin vendor_t540_wifi_fw
    dump_file lib64/libcld80211.so cld80211
    echo 'PASS stock WLAN files, service labels, configuration and read-only mounts'
else
    cmp "$d/backport/fstab.qcom" "$tmp/fstab"
    cmp "$caf/ueventd.rc" "$tmp/ueventd"
fi
dump_file etc/selinux/vndservice_contexts vnd
grep -Eq '^display\.qservice[[:space:]]+u:object_r:vendor_t540_qdisplay_service:s0' "$tmp/vnd"
dump_file build.prop props
for prop in ro.hardware.egl=adreno ro.hardware.gralloc=sdm710 ro.hardware.hwcomposer=qcom \
            ro.surface_flinger.primary_display_orientation=ORIENTATION_180 debug.hwui.renderer=skiagl; do
    grep -Fxq "$prop" "$tmp/props"
done
dump_file etc/vintf/manifest.xml manifest
grep -Fq '@2.3::IComposer/default' "$tmp/manifest"
grep -Fq '@2.1::IMapper/default' "$tmp/manifest"
grep -Fq '@2.0::IAllocator/default' "$tmp/manifest"
if [[ $stage == system3[67] ]]; then
    debugfs -R "stat /bin/t540-gfxdiag" "$tmp/raw" >"$tmp/diag-stat" 2>&1
    grep -Fq "File not found" "$tmp/diag-stat"
else
    dump_file bin/t540-gfxdiag gfxdiag
    grep -aq egl_adreno615 "$tmp/gfxdiag"
    check_label bin/t540-gfxdiag vendor_t540_gfxdiag_exec
fi
check_label bin/hw/android.hardware.graphics.composer@2.3-service hal_graphics_composer_default_exec
check_label bin/hw/vendor.qti.hardware.display.allocator@1.0-service hal_graphics_allocator_default_exec
check_label lib64/hw/gralloc.sdm710.so same_process_hal_file
check_label lib64/hw/android.hardware.graphics.mapper@2.0-impl-qti-display.so same_process_hal_file
dump_file lib64/hw/hwcomposer.qcom.so hwc
grep -aq display.qservice "$tmp/hwc"
while read -r hash file; do
    path=lib64/$file
    case $file in
        libEGL*|libGLES*|eglSub*) path=lib64/egl/$file; check_label "$path" same_process_hal_file ;;
        vulkan.adreno.so) path=lib64/hw/$file; check_label "$path" same_process_hal_file ;;
    esac
    dump_file "$path" "$file"
    printf '%s  %s\n' "$hash" "$tmp/$file" | sha256sum -c --status
done <"$caf/cwj1-display.sha256"
test "$(wc -l < "$caf/cwj1-display.sha256")" -eq 15
echo 'PASS CWJ1 graphics files and packaged graphics services'
dump_file etc/selinux/precompiled_sepolicy policy
domains=$("$a/out/host/linux-x86/bin/sepolicy-analyze" "$tmp/policy" permissive | LC_ALL=C sort)
if [[ $stage == system3[67] ]]; then [[ -z $domains ]]; else [[ $domains == $'backuptool\nsu' ]]; fi
"$tmp/check" "$tmp/policy" "$profile"
cat BOOT.sha256 built.sha256 > "$tmp/checksums"
sha256sum --status -c "$tmp/checksums"
mv "$tmp/checksums" SHA256SUMS
if [[ $profile != system13 ]]; then
    python3 -B "$d/backport/wifi-preflight.py" "$stage" --strict
fi
echo "PASS $stage offline image checks"
