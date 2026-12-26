# Disposable test of the tablet boot path on QEMU. Never install on hardware.
$(call inherit-product, device/samsung/gtactivexlwifi/lineage_gtactivexlwifi.mk)
PRODUCT_NAME := lineage_gtactivexlwifi_storage
PRODUCT_DEVICE := gtactivexlwifi
PRODUCT_MODEL := SM-T540 Storage Test
PRODUCT_PACKAGES += \
    android.hardware.security.keymint-service \
    com.android.hardware.gatekeeper.nonsecure
PRODUCT_COPY_FILES += device/samsung/gtactivexlwifi/tablet/storage.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/t540-storage.rc
