# Hardware integration candidate. No software KeyMint or test Gatekeeper.
$(call inherit-product, device/samsung/gtactivexlwifi/lineage_gtactivexlwifi.mk)
PRODUCT_NAME := lineage_gtactivexlwifi_gki
PRODUCT_DEVICE := gtactivexlwifi
PRODUCT_MODEL := SM-T540
PRODUCT_PACKAGES += t540-keymaster-service
PRODUCT_COPY_FILES += device/samsung/gtactivexlwifi/tablet/gki/ueventd.rc:$(TARGET_COPY_OUT_VENDOR)/etc/ueventd.rc
# The CWJ1 hardware supports Verified Boot. This declares the capability only.
# Boot state and flash lock status belong to the bootloader.
PRODUCT_COPY_FILES += frameworks/native/data/etc/android.software.verified_boot.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.software.verified_boot.xml
