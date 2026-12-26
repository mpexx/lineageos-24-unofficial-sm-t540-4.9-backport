#!/bin/bash
# Isolated Android 17 / Qualcomm display experiment. Local build only.
set -eo pipefail
caf=$(cd "$(dirname "$0")" && pwd)
device=$(cd "$caf/../.." && pwd)
w="$device/work/los-system49"
mode=${1:-modules}
profile=system13
wifi=$device/backport/wifi
case "$mode" in
    wifi) profile=system14 ;;
    wifi-usb) profile=system15; mode=wifi ;;
    wifi-trial) profile=system16; mode=wifi ;;
    wifi-framework) profile=system17; mode=wifi ;;
    wifi-watch) profile=system18; mode=wifi ;;
    sensors) profile=system24; mode=wifi ;;
    audio32|audio-image|audio-bt|audio-providers|audio-camera) profile=system26; mode=wifi ;;
    sensors-rpc) profile=system26; mode=wifi ;;
    peripherals) profile=system21; mode=wifi ;;
    wifi-ashmem) profile=system20; mode=wifi ;;
    wifi-auto) profile=system19; mode=wifi ;;
esac
out=$w/$profile
if [[ ${1:-} == audio32 ]]; then out=$w/system27; fi
if [[ ${1:-} == audio-image ]]; then out=$w/system28c; fi
if [[ ${1:-} == audio-bt ]]; then out=$w/system31d; test ! -e "$out/flash.log" || exit 1; fi
if [[ ${1:-} == audio-providers ]]; then
    out=$w/providers-build
    if [[ ${2:-} == auth ]]; then out=$w/auth-audit; fi
fi
if [[ ${1:-} == audio-camera && ${2:-} == auth ]]; then
    out=$w/system35
    if [[ ${3:-} == integrated ]]; then out=$w/system37; export T540_INTEGRATED=1; fi
    if [[ ${3:-} == release ]]; then out=$w/system36; fi
    test ! -e "$out/flash.log" || exit 1
elif [[ ${1:-} == audio-camera && ${2:-} == aperture ]]; then
    out=$w/aperture-build
elif [[ ${1:-} == audio-camera ]]; then out=$w/system32c; test ! -e "$out/flash.log" || exit 1; fi
mkdir -p "$out"
exec 9>"$w/android.lock"
flock -n 9
cd "$device/../../.."
tree=$PWD
case "$mode" in
    modules) patches=("$caf/config.patch"); dirs=("$device") ;;
    images|wifi)
        patches=("$device/backport/patches/core.patch" "$device/backport/patches/vold.patch"
                 "$caf/image.patch" "$caf/renderer.patch")
        dirs=("$tree/system/core" "$tree/system/vold" "$device" "$tree/frameworks/native")
        ;;
    *) exit 2 ;;
esac
stage=$PWD/hardware/qcom-caf/sdm845
mkdir "$stage" || exit 1
patched=0
restore_caf() {
    local rc=$?
    local i
    if [[ -n ${key_stage:-} ]]; then
        unlink "$key_stage/keys.mk" || :
        unlink "$key_stage/Android.bp" || :
        find "$key_stage" -maxdepth 1 -type l -delete
        rmdir "$key_stage"
    fi
    for ((i=patched-1;i>=0;i--)); do
        git -C "${dirs[i]}" apply -R "${patches[i]}" || rc=1
    done
    # Retain exactly the staged tree for inspection, outside Soong discovery.
    local archived
    archived=$(mktemp -d "$out/source.XXXXXX")
    mv "$stage" "$archived/"
    return "$rc"
}
trap restore_caf EXIT
trap 'exit 130' INT TERM
source "$caf/prepare.sh"
if [[ $mode == wifi ]]; then
    source "$wifi/prepare.sh"
    if [[ ${1:-} == audio* ]]; then source "$device/backport/audio/prepare.sh"; fi
    if [[ ${1:-} == audio-providers || ${1:-} == audio-camera ]]; then
        bash "$device/backport/peripherals/stage-providers.sh" "$stage"
        if [[ ${2:-} == auth ]]; then
            git -C "$w/hardware_samsung" archive 2a94607df4a57460302c54d4310843389430d4b2 hidl/keymaster | tar -xf - -C "$stage"
            extra=()
            if [[ ${1:-} == audio-camera ]]; then extra=(--listeners); fi
            fp="$device/backport/peripherals/fingerprint"
            python3 -B "$fp/stage.py" "$stage" "${extra[@]}"
            python3 -B "$fp/link-test.py" "$stage" "${extra[@]}"
            cat "$fp/ueventd.extra" >>"$stage/ueventd.rc"
            echo 'PRODUCT_VENDOR_PROPERTIES += ro.vendor.fingerprint.type=home ro.vendor.fingerprint.supports_gestures=false' >>"$stage/wifi-stock.mk"
            echo '$(call soong_config_set,samsungVars,target_keymaster4_library,//hardware/qcom-caf/sdm845:t540_auth_libskeymaster4device)' >>"$stage/wifi-stock.mk"
        fi
        echo 'include hardware/qcom-caf/sdm845/t540-camera.mk' >>"$stage/wifi-stock.mk"
        if [[ ${1:-} == audio-camera ]]; then
            patches+=("$device/backport/peripherals/camera/preview.patch")
            dirs+=("$tree/packages/apps/Aperture")
            touch "$stage/t540-camera.enabled"
            sed -i 's/arch="64">passthrough/arch="32+64">passthrough/' "$stage/t540-manifest.xml"
            cat "$device/backport/peripherals/camera/ueventd.extra" >> "$stage/ueventd.rc"
            echo "include device/samsung/gtactivexlwifi/backport/peripherals/camera/product.mk" >> "$stage/wifi-stock.mk"
        fi
    fi
    if [[ $profile =~ ^system(1[5-9]|2[0146])$ ]]; then
        # Pair each VENDOR with its hardware-tested BOOT.
        boot_profile=system14
        if [[ $profile == system2[46] ]]; then boot_profile=system25; fi
        (cd "$w/$boot_profile"; sha256sum -c BOOT.sha256)
        if [[ $out != "$w/system37" ]]; then cp --reflink=auto "$w/$boot_profile/"{boot.img,BOOT.sha256} "$out/"; fi
        echo 'PRODUCT_COPY_FILES += device/samsung/gtactivexlwifi/backport/wifi/init.usb.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/t540-usb.rc' >>"$stage/wifi-stock.mk"
    fi
fi
if [[ ${1:-} == audio-camera && ${2:-} == auth ]]; then
    python3 -B "$fp/integrate.py" "$stage"
    patches+=("$fp/product.patch")
    dirs+=("$device")
    (cd "$w/system33"; sha256sum -c BOOT.sha256)
    if [[ $out != "$w/system37" ]]; then cp "$w/system33/"{boot.img,BOOT.sha256} "$out/"; fi
fi
for i in "${!dirs[@]}"; do
    git -C "${dirs[i]}" apply "${patches[i]}"
    patched=$((patched+1))
done
product=lineage_gtactivexlwifi_dev
variant=userdebug
if [[ $out == "$w/system36" || $out == "$w/system37" ]]; then
    product=lineage_gtactivexlwifi
    variant=user
    export BUILD_USERNAME=android BUILD_HOSTNAME=lineage BUILD_NUMBER=$(date -u +%Y%m%d)
    mkdir -p vendor/lineage-priv
    mkdir -m700 vendor/lineage-priv/keys
    key_stage=$tree/vendor/lineage-priv/keys
    python3 "$device/backport/release/config.py" "$device" "${T540_KEYS:?}" "$key_stage" >"$out/config.patch"
    git -C "$device" apply "$out/config.patch"
    patches+=("$out/config.patch")
    dirs+=("$device")
    patched=$((patched+1))
fi
export GOCACHE="$PWD/out/go-cache"
source build/envsetup.sh
lunch "$product" cp2a "$variant"
test "$TARGET_BUILD_VARIANT" = "$variant"
if [[ ${1:-} == audio-camera && ${2:-} == aperture ]]; then
    m -j8 Aperture android.hardware.camera.provider-service_32.samsung
    cp "$ANDROID_PRODUCT_OUT/product/app/Aperture/Aperture.apk" "$out/"
    cp "$ANDROID_PRODUCT_OUT/vendor/bin/hw/android.hardware.camera.provider-service_32.samsung" "$out/"
    "$tree/out/host/linux-x86/bin/aapt2" dump xmltree "$out/Aperture.apk" \
        --file res/layout/activity_camera.xml >"$out/preview.xml"
    grep -Eq 'implementationMode\(0x[0-9a-f]+\)=1$' "$out/preview.xml"
    (cd "$out"; sha256sum Aperture.apk > APK.sha256)
    exit 0
fi
if [[ ${1:-} == audio-providers ]]; then
    # Compile only. Do not expose biometrics with the software Gatekeeper.
    if [[ ${2:-} == auth ]]; then
        mapfile -t targets <"$stage/auth.targets"
        test "${#targets[@]}" -ge 15
        m -j8 -k 12 precompiled_sepolicy vendor_file_contexts android.hardware.biometrics.fingerprint-service.samsung \
            android.hardware.gatekeeper@1.0-impl android.hardware.gatekeeper@1.0-service \
            android.hardware.keymaster@4.0-service.samsung "${targets[@]}"
        bash "$fp/test-build.sh"
        python3 -B "$fp/link-test.py" "$stage" --services
        exit 0
    fi
    mapfile -t camera_libs < <(awk '/^PRODUCT_PACKAGES .*t540_camera_/ {print $3}' "$stage/t540-camera.mk")
    test "${#camera_libs[@]}" -eq 57
    m -j8 -k 8 android.hardware.camera.provider-service_32.samsung \
        android.hardware.biometrics.fingerprint-service.samsung "${camera_libs[@]}"
    exit 0
fi
if [[ ${1:-} == audio32 ]]; then
    read -ra audio_modules < <(cut -d" " -f3- "$stage/t540-audio32.mk")
    m -j8 -k 8 android.hardware.audio@6.0-impl.gts4lv_32 android.hardware.audio.effect@6.0-impl_32 \
        android.hardware.audio.service linker_32 libc.bootstrap_32 libdl.bootstrap_32 libm.bootstrap_32 \
        libdl_android.bootstrap_32 liblog_32 libvndksupport_32 libapexsupport_32 libbinder_ndk_32 libz_32 \
        t540-audio-probe "${audio_modules[@]}"
    exit 0
fi
if [[ $mode == images || $mode == wifi ]]; then
    images=(system vendor)
    if [[ $out == "$w/system37" ]]; then
        sed -i '\|^/dev/block/by-name/product |d' "$stage/fstab.qcom"
        # ln -sf would otherwise create root/product/product inside a stale mountpoint.
        if [[ -d "$ANDROID_PRODUCT_OUT/root/product" && ! -L "$ANDROID_PRODUCT_OUT/root/product" ]]; then
            rmdir "$ANDROID_PRODUCT_OUT/root/product"
        fi
        if [[ $(readlink "$ANDROID_PRODUCT_OUT/system/product") == /product ]]; then unlink "$ANDROID_PRODUCT_OUT/system/product"; fi
    else
        images+=(product)
    fi
    m -j14 -k 16 checkvintf apexd_host "${images[@]/%/image}"
    cd "$ANDROID_PRODUCT_OUT"
    if [[ $mode == wifi ]]; then
        cmp "$stage/fstab.qcom" vendor/etc/fstab.qcom
        cmp "$stage/ueventd.rc" vendor/etc/ueventd.rc
        cmp "$stage/t540-wifi.rc" vendor/etc/init/t540-wifi.rc
        if [[ $profile != system14 ]]; then
            cmp "$wifi/init.usb.rc" vendor/etc/init/t540-usb.rc
        fi
        test -s vendor/bin/hw/android.hardware.wifi-service
    else
        cmp "$device/backport/fstab.qcom" vendor/etc/fstab.qcom
        cmp "$caf/ueventd.rc" vendor/etc/ueventd.rc
    fi
    grep -Fxq 'ro.hardware.egl=adreno' vendor/build.prop
    test -s vendor/lib64/hw/hwcomposer.qcom.so
    test -s vendor/lib64/hw/gralloc.sdm710.so
    test ! -e vendor/etc/vintf/manifest/hwc3-drm.xml
    test ! -e system/etc/init/t540-vm-logcat.rc
    cp --reflink=auto "${images[@]/%/.img}" "$out/"
    (cd "$out"; sha256sum "${images[@]/%/.img}" >built.sha256)
    exit 0
fi
read -ra extras < <(cut -d' ' -f3- "$stage/stock.mk")
m -j16 -k 12 hwcomposer.qcom gralloc.sdm710 android.hardware.graphics.mapper@2.0-impl-qti-display \
    vendor.qti.hardware.display.allocator@1.0-service android.hardware.graphics.composer@2.3-service "${extras[@]}"
