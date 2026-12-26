# Isolated Lineage Recovery build for the virtual r03 installation test.
TARGET_REQUIRES_HIDL_CAS_HAL := false
$(call inherit-product, device/samsung/gtactivexlwifi/lineage_gtactivexlwifi.mk)
PRODUCT_NAME := lineage_gtactivexlwifi_recovery
PRODUCT_DEVICE := gtactivexlwifi
PRODUCT_MODEL := SM-T540
