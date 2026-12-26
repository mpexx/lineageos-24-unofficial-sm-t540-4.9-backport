# Secondary ABI for the Samsung vendor audio service. Apps stay arm64.
TARGET_2ND_ARCH := arm
TARGET_2ND_ARCH_VARIANT := armv8-a
TARGET_2ND_CPU_ABI := armeabi-v7a
TARGET_2ND_CPU_ABI2 := armeabi
TARGET_2ND_CPU_VARIANT := generic
TARGET_2ND_CPU_VARIANT_RUNTIME := cortex-a75
BOARD_USES_ALSA_AUDIO := true
ifneq (,$(wildcard hardware/qcom-caf/sdm845/t540-cal.mk))
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/audio/sepolicy
endif
