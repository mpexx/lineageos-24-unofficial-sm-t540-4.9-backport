DEVICE_PATH := device/samsung/gtactivexlwifi
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_VARIANT := generic
TARGET_BOARD_PLATFORM := sdm670
TARGET_BOOTLOADER_BOARD_NAME := sdm710
TARGET_NO_BOOTLOADER := true
TARGET_NO_RADIOIMAGE := true
# The r03 handoff embeds the first-stage ramdisk in the ARM64 payload.
# build.sh compiles and packages it after m ramdisk.
TARGET_NO_KERNEL := true
ifeq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_recovery)
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 72744960
TARGET_RECOVERY_PIXEL_FORMAT := BGRX_8888
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/tablet/recovery/sepolicy
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/tablet/recovery/recovery.fstab
BOARD_RECOVERY_KERNEL_MODULES := $(addprefix $(DEVICE_PATH)/work/gki-ram/,$(shell cat $(DEVICE_PATH)/work/gki-ram/modules.load))
BOARD_RECOVERY_KERNEL_MODULES += $(DEVICE_PATH)/work/dev-drm/t540_drm.ko
BOARD_DO_NOT_STRIP_RECOVERY_MODULES := true
BOARD_AVB_RECOVERY_KEY_PATH := $(DEVICE_PATH)/work/avb.pem
BOARD_AVB_RECOVERY_ALGORITHM := SHA256_RSA4096
# Match the platform counter used by the independent r03 recovery packaging.
BOARD_AVB_RECOVERY_ROLLBACK_INDEX := $(PLATFORM_SECURITY_PATCH_TIMESTAMP)
BOARD_AVB_RECOVERY_ROLLBACK_INDEX_LOCATION := 6
else
TARGET_NO_RECOVERY := true
endif
TARGET_SCREEN_DENSITY := 240
TARGET_USERIMAGES_USE_EXT4 := true
BOARD_BOOTIMAGE_PARTITION_SIZE := 67108864
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 4932501504
BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_PRODUCTIMAGE_PARTITION_SIZE := 629145600
BOARD_PRODUCTIMAGE_FILE_SYSTEM_TYPE := ext4
TARGET_COPY_OUT_PRODUCT := product
BOARD_VENDORIMAGE_PARTITION_SIZE := 939524096
BOARD_VENDORIMAGE_FILE_SYSTEM_TYPE := ext4
TARGET_COPY_OUT_VENDOR := vendor
BOARD_AVB_ENABLE := true
BOARD_AVB_KEY_PATH := $(DEVICE_PATH)/work/avb.pem
BOARD_AVB_ALGORITHM := SHA256_RSA4096
ifneq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_vm)
BOARD_AVB_SYSTEM_ADD_HASHTREE_FOOTER_ARGS += --hash_algorithm sha256
BOARD_AVB_VENDOR_ADD_HASHTREE_FOOTER_ARGS += --hash_algorithm sha256
BOARD_AVB_PRODUCT_ADD_HASHTREE_FOOTER_ARGS += --hash_algorithm sha256
endif
DEVICE_MANIFEST_FILE := $(DEVICE_PATH)/manifest.xml

BOARD_USES_METADATA_PARTITION := true
ifeq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_vm)
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/vm/sepolicy
endif
ifeq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_dev)
VENDOR_SECURITY_PATCH := 2023-10-01
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/tablet/dev/sepolicy
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/vm/sepolicy
endif
ifeq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_vm)
VENDOR_SECURITY_PATCH := $(PLATFORM_SECURITY_PATCH)
BOOT_SECURITY_PATCH := $(PLATFORM_SECURITY_PATCH)
else ifneq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_dev)
# CWJ1 vendor SPL is independently recorded in Samsung vbmeta and vendor/build.prop.
VENDOR_SECURITY_PATCH := 2023-10-01
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/tablet/sepolicy
endif

ifeq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_storage)
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/tablet/test-sepolicy
endif

ifeq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_gki)
# Real HIDL Keymaster 4.0 on an upgraded API 28 tablet. The Android 17
# kernel FCM is determined independently from the Google kernel release.
DEVICE_MANIFEST_FILE := $(DEVICE_PATH)/tablet/gki/manifest.xml
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/tablet/gki/sepolicy
endif
ifneq ($(filter lineage_gtactivexlwifi_gki lineage_gtactivexlwifi_dev,$(TARGET_PRODUCT)),)
# Keep the platform's signed release counter through the r03 packaging step.
BOARD_AVB_ROLLBACK_INDEX := $(PLATFORM_SECURITY_PATCH_TIMESTAMP)
T540_MODULE_DIR := $(DEVICE_PATH)/work/gki-ram
BOARD_VENDOR_RAMDISK_KERNEL_MODULES := $(addprefix $(T540_MODULE_DIR)/,$(shell cat $(T540_MODULE_DIR)/modules.load))
ifeq ($(TARGET_PRODUCT),lineage_gtactivexlwifi_dev)
BOARD_VENDOR_RAMDISK_KERNEL_MODULES += $(DEVICE_PATH)/work/dev-drm/t540_drm.ko
endif
BOARD_DO_NOT_STRIP_GENERIC_RAMDISK_MODULES := true
endif
