# Sourced only inside the temporary CAF stage.
git -C "$w/device_samsung_gts4lv-common" archive e675b4e83eb351e55f3061e2d154bb196ecd4314 audio/impl | tar -xf - -C "$stage"
if [[ ${1:-} == audio-image || ${1:-} == audio-bt || ${1:-} == audio-providers || ${1:-} == audio-camera ]]; then
    python3 -B "$device/backport/audio/integrate.py" "$tree/../sm-t540-linux/work/stock/raw/vendor.img" "$stage" "$w/device_samsung_gts4lv-common" "$device"
    sed -i "s@^+DEVICE_MANIFEST_FILE := .*backport/caf/manifest.xml@+DEVICE_MANIFEST_FILE := hardware/qcom-caf/sdm845/t540-manifest.xml@" "$stage/wifi.patch"
    cat "$device/backport/audio/ueventd.extra" >>"$stage/ueventd.rc"
    dirs+=("$device")
    patches+=("$stage/audio.patch")
fi
touch "$stage/t540-audio32.mk"
python3 -B "$device/backport/audio/stage.py" "$tree/../sm-t540-linux/work/stock/raw/vendor.img" "$stage" "$tree/prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
cp "$device/backport/audio/probe.c" "$stage/t540-audio-probe.c"
cat >>"$stage/Android.bp" <<'BP'
cc_binary {
    name: "t540-audio-probe",
    vendor: true,
    compile_multilib: "32",
    srcs: ["t540-audio-probe.c"],
    header_libs: ["libhardware_headers", "libaudio_system_headers", "libcutils_headers"],
    shared_libs: ["libdl"],
    stl: "none",
}
BP
if [[ ${1:-} == audio-bt || ${1:-} == audio-providers || ${1:-} == audio-camera ]]; then
    touch "$stage/t540-bt.enabled"
    dirs+=("$device")
    patches+=("$device/backport/bluetooth/unmask.patch")
    dirs+=("$tree/frameworks/base")
    patches+=("$device/backport/bluetooth/adapter.patch")
    python3 -B "$device/backport/audio/gain1.py" "$stage/cal/etc/mixer_paths.xml" system28i
    python3 -B "$device/backport/bluetooth/stage.py" "$tree/../sm-t540-linux/work/stock/raw/vendor.img" "$stage"
    cat "$device/backport/bluetooth/ueventd.extra" >> "$stage/ueventd.rc"
fi
