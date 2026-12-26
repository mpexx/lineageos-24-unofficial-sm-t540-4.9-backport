# Sourced by caf/test.sh after VENDOR has been unpacked.
fp=$d/backport/peripherals/fingerprint
cat "$fp/ueventd.extra" >>"$tmp/expected"
check_label bin/hw/android.hardware.biometrics.fingerprint-service.samsung hal_fingerprint_default_exec
check_label bin/hw/android.hardware.keymaster@4.0-service.samsung hal_keymaster_default_exec
check_label bin/hw/android.hardware.gatekeeper@1.0-service hal_gatekeeper_default_exec
check_label bin/qseecomd tee_exec
check_label bin/hw/vendor.qti.hardware.qseecom@1.0-service tee_exec
dump_file etc/selinux/precompiled_sepolicy fp-policy
if [[ $stage == system34b ]]; then
    "$tmp/check" "$tmp/fp-policy" auth34b
elif [[ $stage == system34e || $stage == system3[567] ]]; then
    "$tmp/check" "$tmp/fp-policy" auth34e
elif [[ $stage == system34[cd] ]]; then
    "$tmp/check" "$tmp/fp-policy" auth34c
else
    "$tmp/check" "$tmp/fp-policy" auth
fi
dump_file etc/init/qseecomd.rc qsee-init
grep -Fq 'mkdir /data/vendor/gatekeeper 0770 system system' "$tmp/qsee-init"
grep -Fxq 'ro.hardware.gatekeeper=mdfpp' "$tmp/bt-props"
if [[ $stage == system34[cde] || $stage == system3[567] ]]; then grep -Fxq 'ro.hardware.keystore=mdfpp' "$tmp/bt-props"; fi
grep -Fxq 'ro.vendor.fingerprint.type=home' "$tmp/bt-props"
for path in apex/com.android.hardware.gatekeeper.nonsecure.apex etc/vintf/manifest/android.hardware.security.keymint-service.xml; do
    debugfs -R "stat /$path" "$tmp/raw" >"$tmp/absent" 2>&1
    grep -Fq 'File not found by ext2_lookup' "$tmp/absent"
done
for lib in libQSEEComAPI libbauthserver libgf_in_system_lib libdrmfs librpmb vendor.display.config@1.0 vendor.display.config@2.0 libcrypto-v33 hw/gatekeeper.mdfpp libskeymaster4device libkeymaster_helper; do
    dump_file "lib64/$lib.so" fp-lib
    if [[ $lib == libQSEEComAPI ]]; then
        debugfs -R 'cat /lib64/libQSEEComAPI.so' "$a/../sm-t540-linux/work/stock/raw/vendor.img" 2>/dev/null | cmp - "$tmp/fp-lib"
    fi
done
echo 'PASS Samsung biometric services, secure Gatekeeper and CWJ1 QSEE API'
if [[ $stage == system34[cde] || $stage == system3[567] ]]; then
    dump_file etc/selinux/vendor_hwservice_contexts fp-hws
    grep -Fq 'vendor.qti.hardware.qseecom::IQSEECom u:object_r:vendor_t540_qsee_hwservice:s0' "$tmp/fp-hws"
    dump_file etc/selinux/vendor_file_contexts fp-fc
    grep -Eq '/dev/block/mmcblk0p29[[:space:]]+u:object_r:vendor_t540_ssd_device:s0' "$tmp/fp-fc"
fi
