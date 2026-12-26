cat "$d/backport/peripherals/camera/ueventd.extra" >>"$tmp/expected"
camera=android.hardware.camera.provider-service_32.samsung
check_label "bin/hw/$camera" hal_camera_default_exec
for name in "bin/hw/$camera" lib/hw/camera.qcom.so lib/hw/com.samsung.chi.override.so lib/libsensorndkbridge.so; do
    dump_file "$name" camera-elf
    LC_ALL=C readelf -h "$tmp/camera-elf" >"$tmp/camera-header"
    grep -Eq 'Class: +ELF32$' "$tmp/camera-header"
    grep -Eq 'Machine: +ARM$' "$tmp/camera-header"
done
for name in firmware/CAMERA_ICP.elf lib/camera/com.samsung.sensormodule.{0_s5k3l6,1_s5k4ha}.bin lib/camera/{s5k3l6,s5k4ha}tuned.bin; do
    dump_file "$name" camera-data
    debugfs -R "cat /$name" "$a/../sm-t540-linux/work/stock/raw/vendor.img" 2>/dev/null | cmp - "$tmp/camera-data"
done
dump_file etc/vintf/manifest/android.hardware.camera.provider-service.samsung.xml camera-vintf
grep -Fq 'ICameraProvider/internal/0' "$tmp/camera-vintf"
grep -Fxq 'ro.hardware.camera=qcom' "$tmp/bt-props"
echo 'PASS Samsung ARM32 camera provider and T540-specific sensor files'
dump_file lib/libshim_sensorndkbridge.so shim
nm -D --defined-only "$tmp/shim" >"$tmp/shim-names"
for sym in ALooper_forCamera ALooper_release_forCamera ALooper_pollOnce_camera; do
    grep -Fwq "$sym" "$tmp/shim-names"
done
for lib in libsensorlistener libvdis_core; do
    dump_file "lib/$lib.so" consumer
    readelf -d "$tmp/consumer" >"$tmp/needed"
    grep -Fq '[libshim_sensorndkbridge.so]' "$tmp/needed"
done
for path in etc/vintf/manifest/android.hardware.biometrics.fingerprint-service.samsung.xml bin/hw/android.hardware.biometrics.fingerprint-service.samsung etc/permissions/android.hardware.fingerprint.xml; do
    if [[ $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then dump_file "$path" fp-present; continue; fi
    debugfs -R "stat /$path" "$tmp/raw" >"$tmp/fp-check" 2>&1
    grep -Fq 'File not found by ext2_lookup' "$tmp/fp-check"
done
if [[ $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then
    grep -Fq 'arch="32+64">passthrough' "$tmp/device-manifest"
    for file in hw/android.hardware.graphics.mapper@2.0-impl-qti-display hw/gralloc.sdm710 libgralloccore libgrallocutils libqdMetaData; do
        check_label "lib/$file.so" same_process_hal_file
    done
fi
if [[ $stage == system32d || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then
    dump_file "bin/hw/$camera" provider-elf
    if [[ $stage == system32d ]]; then cmp "$tmp/provider-elf" "$w/../aperture-build/$camera"; fi
    grep -aFq 'Cannot configure SIGPIPE' "$tmp/provider-elf"
fi
