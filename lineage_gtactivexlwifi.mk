# Android 17 FCM 202604 no longer accepts the legacy HIDL CAS service.
TARGET_REQUIRES_HIDL_CAS_HAL := false
PRODUCT_PACKAGES += com.android.hardware.cas
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/generic_ramdisk.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/handheld_system.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/handheld_system_ext.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/handheld_product.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/handheld_vendor.mk)
$(call inherit-product, vendor/lineage/config/common_full_tablet_wifionly.mk)
$(call inherit-product, device/samsung/gtactivexlwifi/device.mk)

PRODUCT_NAME := lineage_gtactivexlwifi
PRODUCT_DEVICE := gtactivexlwifi
PRODUCT_BRAND := samsung
PRODUCT_MANUFACTURER := samsung
PRODUCT_MODEL := SM-T540
