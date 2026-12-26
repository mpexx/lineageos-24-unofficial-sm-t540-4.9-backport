# QEMU only. Software KeyMint and Gatekeeper are unsuitable for physical devices.
TARGET_REQUIRES_HIDL_CAS_HAL := false
$(call inherit-product, device/samsung/gtactivexlwifi/lineage_gtactivexlwifi.mk)
PRODUCT_NAME := lineage_gtactivexlwifi_vm
PRODUCT_DEVICE := gtactivexlwifi
PRODUCT_MODEL := SM-T540 Virtual
PRODUCT_PACKAGES += \
    android.hardware.security.keymint-service.nonsecure \
    com.android.hardware.gatekeeper.nonsecure \
    android.hardware.power-service.example \
    android.hardware.lights-service.example
PRODUCT_COPY_FILES += device/samsung/gtactivexlwifi/vm/init.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/hw/init.gtactivexlwifi.rc
PRODUCT_VENDOR_PROPERTIES += ro.opengles.version=196608
PRODUCT_COPY_FILES += device/samsung/gtactivexlwifi/vm/ueventd.rc:$(TARGET_COPY_OUT_VENDOR)/etc/ueventd.rc
PRODUCT_SYSTEM_EXT_PROPERTIES += service.sf.prime_shader_cache=0
PRODUCT_VENDOR_PROPERTIES += ro.vendor.hwc.drm.present_fence_not_reliable=true
PRODUCT_PACKAGES += com.android.hardware.audio device_google_cuttlefish_shared_config_audio_policy
$(call soong_config_set_bool,cuttlefish_config,use_audio_policy,true)
$(call inherit-product, hardware/interfaces/audio/aidl/default/audio_effects.mk)
PRODUCT_COPY_FILES += $(foreach f,audio_policy_volumes.xml default_volume_tables.xml r_submix_audio_policy_configuration.xml bluetooth_with_le_audio_policy_configuration_7_0.xml,frameworks/av/services/audiopolicy/config/$(f):$(TARGET_COPY_OUT_VENDOR)/etc/$(f))
PRODUCT_SYSTEM_PROPERTIES += ro.hw_timeout_multiplier=6
