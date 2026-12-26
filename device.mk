PRODUCT_SHIPPING_API_LEVEL := 28
PRODUCT_CHARACTERISTICS := tablet
$(call inherit-product, $(SRC_TARGET_DIR)/product/languages_default.mk)
PRODUCT_AAPT_CONFIG := normal large xlarge hdpi xhdpi
PRODUCT_AAPT_PREF_CONFIG := hdpi
PRODUCT_BUILD_BOOT_IMAGE := false
PRODUCT_BUILD_RECOVERY_IMAGE := $(if $(filter lineage_gtactivexlwifi_recovery,$(TARGET_PRODUCT)),true,false)
PRODUCT_BUILD_USERDATA_IMAGE := false
PRODUCT_BUILD_RAMDISK_IMAGE := true
PRODUCT_BUILD_VBMETA_IMAGE := true
T540_FSTAB := $(if $(filter lineage_gtactivexlwifi_vm,$(TARGET_PRODUCT)),vm/)fstab.gtactivexlwifi
ifeq ($(TARGET_PRODUCT)-$(TARGET_BUILD_VARIANT),lineage_gtactivexlwifi_gki-userdebug)
T540_FSTAB := tablet/gki/fstab.gtactivexlwifi
endif
ifeq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_dev)
T540_FSTAB := tablet/dev/fstab.gtactivexlwifi
endif
ifneq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_vm)
PRODUCT_PACKAGES += vendor_firmware_mnt_mountpoint
PRODUCT_COPY_FILES += device/samsung/gtactivexlwifi/tablet/init.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/hw/init.gtactivexlwifi.rc
endif
PRODUCT_COPY_FILES += \
    device/samsung/gtactivexlwifi/$(T540_FSTAB):$(TARGET_COPY_OUT_RAMDISK)/first_stage_ramdisk/fstab.gtactivexlwifi \
    device/samsung/gtactivexlwifi/$(T540_FSTAB):$(TARGET_COPY_OUT_VENDOR)/etc/fstab.gtactivexlwifi \
    frameworks/native/data/etc/tablet_core_hardware.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/tablet_core_hardware.xml

# Initial software rendering path. Adreno acceleration requires a Mesa Android build.
PRODUCT_PACKAGES += \
    android.hardware.composer.hwc3-service.drm \
    android.hardware.graphics.allocator-service.minigbm \
    mapper.minigbm \
    android.hardware.health-service.example \
    libEGL_angle libGLESv1_CM_angle libGLESv2_angle vulkan.pastel
PRODUCT_VENDOR_PROPERTIES += \
    ro.hardware.egl=angle \
    ro.hardware.vulkan=pastel \
    ro.hardware.gralloc=minigbm \
    ro.sf.lcd_density=240

# API 28 defaults to a mandatory legacy schedtune controller. Linux 7 uses
# uclamp. Use the platform's optional schedtune descriptor for this vendor.
PRODUCT_COPY_FILES += \
    system/core/libprocessgroup/profiles/cgroups_30.json:$(TARGET_COPY_OUT_VENDOR)/etc/cgroups.json

# Use Android 17's early APEX mount path. Linux 7 drops the old PID 1
# filesystem view after unshare(CLONE_NEWNS), including property workers.
PRODUCT_COMPRESSED_APEX := false

# Mainline kernels no longer provide /dev/ashmem.
PRODUCT_SYSTEM_PROPERTIES += sys.use_memfd=true
$(call inherit-product, frameworks/native/build/tablet-10in-xhdpi-2048-dalvik-heap.mk)
