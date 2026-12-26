PRODUCT_SOONG_NAMESPACES += hardware/qcom-caf/wlan hardware/qcom-caf/wlan/qcwcn
include hardware/qcom-caf/sdm845/wifi-stock.mk
$(call soong_config_set,rfs,mpss_firmware_symlink_target,firmware_modem)
$(call soong_config_set,rfs,persist_symlink_target,t540_data)
PRODUCT_PACKAGES += \
    vendor_firmware-modem_mountpoint \
    rfs_msm_mpss_hlos_symlink rfs_msm_mpss_shared_symlink rfs_msm_mpss_readwrite_symlink \
    rfs_msm_mpss_readonly_firmware_symlink \
    rfs_msm_mpss_readonly_vendor_firmware_symlink \
    android.hardware.wifi-service \
    hostapd libwifi-hal-qcom wpa_supplicant wpa_supplicant.conf
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.wifi.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.wifi.xml \
    hardware/qcom-caf/sdm845/t540-wifi.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/t540-wifi.rc \
    device/samsung/gtactivexlwifi/backport/wifi/wpa_supplicant_overlay.conf:$(TARGET_COPY_OUT_VENDOR)/etc/wifi/wpa_supplicant_overlay.conf
