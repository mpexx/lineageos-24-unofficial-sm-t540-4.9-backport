PRODUCT_SOONG_NAMESPACES += hardware/qcom-caf/sdm845 vendor/qcom/opensource/display vendor/qcom/opensource/commonsys-intf/display
$(call soong_config_set_bool,libui,legacy_gralloc,true)
$(call soong_config_set_bool,libion,legacy_impl,true)
$(call soong_config_set,qtidisplay,drmpp,true)
include hardware/qcom-caf/sdm845/stock.mk
PRODUCT_VENDOR_PROPERTIES += \
    ro.hardware.egl=adreno \
    ro.hardware.vulkan=adreno \
    ro.hardware.gralloc=sdm710 \
    ro.hardware.hwcomposer=qcom \
    ro.opengles.version=196610 \
    debug.renderengine.backend=skiaglthreaded \
    debug.hwui.renderer=skiagl \
    ro.surface_flinger.primary_display_orientation=ORIENTATION_180 \
    ro.surface_flinger.force_hwc_copy_for_virtual_displays=true \
    ro.surface_flinger.max_frame_buffer_acquired_buffers=3 \
    vendor.display.disable_dynamic_fps=1
$(call soong_config_set,qtidisplay,target_uses_aligned_ycbcr_height,true)
$(call soong_config_set,qtidisplay,target_uses_ycrcb_camera_preview,true)
PRODUCT_PACKAGES += \
    android.hardware.graphics.composer@2.3-service \
    android.hardware.graphics.mapper@2.0-impl-qti-display \
    vendor.qti.hardware.display.allocator@1.0-service \
    gralloc.sdm710 hwcomposer.qcom
