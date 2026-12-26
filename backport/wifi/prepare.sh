# Sourced by the CAF build with an exclusively owned temporary namespace.
set -eo pipefail
python3 -B "$wifi/extract.py" "$PWD/../sm-t540-linux/work/stock/raw/vendor.img" "$stage"
if [[ $profile =~ ^system(1[6-9]|2[0146])$ ]]; then
    bash "$wifi/trial/compose.sh" "$profile" >"$stage/t540-wifi.rc"
    sed -i 's/ t540_wifi_rmt_storage\b//g' "$stage/wifi-stock.mk"
    echo 'PRODUCT_PACKAGES += t540-radio-watch t540-rmtfs' >"$stage/t540-trial.mk"
    if [[ $profile =~ ^system(1[7-9]|2[0146])$ ]]; then
        # Android SystemServer starts UsbService only for an advertised USB feature.
        for feature in accessory host; do
            file=android.hardware.usb.$feature.xml
            echo "PRODUCT_COPY_FILES += frameworks/native/data/etc/$file:\$(TARGET_COPY_OUT_VENDOR)/etc/permissions/$file" >>"$stage/t540-trial.mk"
        done
    fi
    echo 'include hardware/qcom-caf/sdm845/t540-trial.mk' >>"$stage/wifi-stock.mk"
else
    cp "$wifi/init.wifi.rc" "$stage/t540-wifi.rc"
fi
cat "$device/backport/fstab.qcom" "$wifi/fstab.extra" >"$stage/fstab.qcom"
cat "$caf/ueventd.rc" "$wifi/ueventd.extra" >"$stage/ueventd.rc"
# Keep the boot-tested first-stage fstab. Add VFAT only to vendor mount_all.
sed -e 's@^+BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/caf/sepolicy$@&\n+include $(DEVICE_PATH)/backport/wifi/board.mk@' \
    -e 's@^+$(call inherit-product, device/samsung/gtactivexlwifi/backport/caf/display.mk)$@&\n+$(call inherit-product, device/samsung/gtactivexlwifi/backport/wifi/product.mk)@' \
    -e '/^+/s@device/samsung/gtactivexlwifi/$(T540_FSTAB):$(TARGET_COPY_OUT_VENDOR)@hardware/qcom-caf/sdm845/fstab.qcom:$(TARGET_COPY_OUT_VENDOR)@' \
    -e 's@device/samsung/gtactivexlwifi/backport/caf/ueventd.rc@hardware/qcom-caf/sdm845/ueventd.rc@' \
    "$caf/image.patch" >"$stage/wifi.patch"
grep -q 'wifi/board.mk' "$stage/wifi.patch"
grep -q 'wifi/product.mk' "$stage/wifi.patch"
# Account for the extra includes before applying and reversing the patch.
sed -i 's/^@@ -53,8 +56,7 @@/@@ -53,8 +56,8 @@/;s/^@@ -78,10 +80,4 @@/@@ -78,10 +81,4 @@/;s/^@@ -3,6 +3,7 @@/@@ -3,6 +3,8 @@/;s/^@@ -10,18 +11,12 @@/@@ -10,18 +12,12 @@/' "$stage/wifi.patch"
patches[2]=$stage/wifi.patch
dirs+=("$tree/hardware/qcom-caf/common")
patches+=("$wifi/rfs.patch")
if [[ $profile == system2[0146] ]]; then
    # Match the S5e legacy kernel. Keep the mainline product unchanged.
    dirs+=("$device")
    patches+=("$caf/ashmem.patch")
fi
if [[ $profile == system21 ]]; then
    cat >>"$stage/t540-trial.mk" <<'MAKE'
PRODUCT_COPY_FILES += \
    device/samsung/gtactivexlwifi/backport/peripherals/gpio_keys.kl:$(TARGET_COPY_OUT_VENDOR)/usr/keylayout/gpio_keys.kl \
    device/samsung/gtactivexlwifi/backport/peripherals/init.t540-adsp.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/init.t540-adsp.rc
MAKE
    touch "$stage/t540-adsp.enabled"
fi
if [[ $profile == system26 ]]; then
    touch "$stage/t540-rpc.enabled"
    cat "$device/backport/peripherals/sensors/rpc/ueventd.extra" >>"$stage/ueventd.rc"
    echo 'PRODUCT_COPY_FILES += device/samsung/gtactivexlwifi/backport/peripherals/sensors/rpc/init.t540-sscrpc.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/init.t540-sscrpc.rc' >>"$stage/t540-trial.mk"
fi
if [[ $profile == system2[46] ]]; then
    python3 -B "$device/backport/peripherals/sensors/stage.py" "$PWD/../sm-t540-linux/work/stock/raw/vendor.img" "$stage" "$w/hardware_samsung"
    cat >>"$stage/t540-trial.mk" <<'MAKE'
PRODUCT_COPY_FILES += \
    device/samsung/gtactivexlwifi/backport/peripherals/gpio_keys.kl:$(TARGET_COPY_OUT_VENDOR)/usr/keylayout/gpio_keys.kl \
    device/samsung/gtactivexlwifi/backport/peripherals/sensors/hals.conf:$(TARGET_COPY_OUT_VENDOR)/etc/sensors/hals.conf \
    device/samsung/gtactivexlwifi/backport/peripherals/sensors/init.t540-sensors.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/init.t540-sensors.rc
MAKE
    touch "$stage/t540-adsp.enabled" "$stage/t540-sensors.enabled"
fi
