include hardware/qcom-caf/sdm845/t540-audio32.mk
include hardware/qcom-caf/sdm845/t540-cal.mk
PRODUCT_PACKAGES += android.hardware.audio.service \
    android.hardware.audio@6.0-impl.gts4lv:32 android.hardware.audio.effect@6.0-impl:32 \
    audio.r_submix.default:32 audio.usb.default:32 tinymix
PRODUCT_VENDOR_PROPERTIES += ro.hardware.audio=qcom \
    vendor.audio.feature.spkr_prot.enable=true persist.vendor.audio.spv3.enable=true \
    vendor.audio.feature.deepbuffer_as_primary.enable=true vendor.audio.feature.snd_mon.enable=true \
    vendor.audio.hal.boot.timeout.ms=20000 persist.vendor.audio.avs.afe_api_version=2
PRODUCT_COPY_FILES += $(foreach f,audio_policy_volumes.xml default_volume_tables.xml r_submix_audio_policy_configuration.xml bluetooth_audio_policy_configuration.xml,frameworks/av/services/audiopolicy/config/$(f):$(TARGET_COPY_OUT_VENDOR)/etc/$(f)) \
    frameworks/av/media/libeffects/data/audio_effects.xml:$(TARGET_COPY_OUT_VENDOR)/etc/audio_effects.xml
