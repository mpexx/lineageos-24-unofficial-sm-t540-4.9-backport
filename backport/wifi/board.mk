BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/wifi/sepolicy
ifneq (,$(wildcard hardware/qcom-caf/sdm845/t540-trial.mk))
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/wifi/trial/sepolicy
endif
BOARD_WLAN_DEVICE := qcwcn
BOARD_WPA_SUPPLICANT_DRIVER := NL80211
BOARD_WPA_SUPPLICANT_PRIVATE_LIB := lib_driver_cmd_$(BOARD_WLAN_DEVICE)
BOARD_HOSTAPD_DRIVER := NL80211
BOARD_HOSTAPD_PRIVATE_LIB := lib_driver_cmd_$(BOARD_WLAN_DEVICE)
WIFI_DRIVER_FW_PATH_STA := "sta"
WIFI_DRIVER_FW_PATH_AP := "ap"
WIFI_DRIVER_FW_PATH_P2P := "p2p"
WIFI_DRIVER_OPERSTATE_PATH := "/sys/class/net/wlan0/operstate"
WIFI_HIDL_FEATURE_DUAL_INTERFACE := true
WIFI_HIDL_UNIFIED_SUPPLICANT_SERVICE_RC_ENTRY := true
WPA_SUPPLICANT_VERSION := VER_0_8_X
ifneq (,$(wildcard hardware/qcom-caf/sdm845/t540-adsp.enabled))
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/peripherals/sepolicy
endif
ifneq (,$(wildcard hardware/qcom-caf/sdm845/t540-sensors.enabled))
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/peripherals/sensors/sepolicy
endif
ifneq (,$(wildcard hardware/qcom-caf/sdm845/t540-rpc.enabled))
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/peripherals/sensors/rpc
endif
ifneq (,$(wildcard hardware/qcom-caf/sdm845/t540-audio32.mk))
include $(DEVICE_PATH)/backport/audio/board.mk
endif
ifneq (,$(wildcard hardware/qcom-caf/sdm845/t540-bt.enabled))
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/bluetooth/sepolicy
endif
ifneq (,$(wildcard hardware/qcom-caf/sdm845/t540-camera.enabled))
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/peripherals/camera/sepolicy
endif
ifneq (,$(wildcard hardware/qcom-caf/sdm845/auth.targets))
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/backport/peripherals/fingerprint/sepolicy
DEVICE_FRAMEWORK_COMPATIBILITY_MATRIX_FILE += $(DEVICE_PATH)/backport/peripherals/fingerprint/matrix.xml
endif
