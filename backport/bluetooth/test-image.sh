# Packed VENDOR checks, called from caf/test.sh.
bt="$d/backport/bluetooth"
cat "$bt/ueventd.extra" >> "$tmp/expected"
while read -r hash file; do
    dump_file "$file" bt-asset
    printf '%s  %s\n' "$hash" "$tmp/bt-asset" | sha256sum -c --status
done < "$bt/stock.sha256"
check_label bin/hw/android.hardware.bluetooth@1.0-service-qti hal_bluetooth_default_exec
dump_file lib64/android.hardware.bluetooth@1.0.so bt-hidl
for feature in bluetooth bluetooth_le; do
    xml=android.hardware.$feature.xml
    dump_file "etc/permissions/$xml" bt-feature
    cmp "$tmp/bt-feature" "$a/frameworks/native/data/etc/$xml"
done
grep -Fq '@1.0::IBluetoothHci/default' "$tmp/device-manifest"
dump_file build.prop bt-props
grep -Fxq 'vendor.qcom.bluetooth.soc=cherokee' "$tmp/bt-props"
echo 'PASS Bluetooth HCI, stock service, dependencies, firmware and features'
if [[ $stage == system31b || $stage == system31c || $stage == system31d || $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then
    debugfs -R 'stat /etc/permissions/gtactivexlwifi-dev.xml' "$tmp/raw" >"$tmp/bt-mask" 2>&1
    grep -Fq 'File not found by ext2_lookup' "$tmp/bt-mask"
fi
if [[ $stage == system31c || $stage == system31d || $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then
    generated="$a/out/soong/.intermediates/frameworks/base/core/java/systemfeatures-gen-srcs/gen/RoSystemFeatures.java"
    test -s "$generated"
    if grep -Fq 'case PackageManager.FEATURE_BLUETOOTH: return false;' "$generated" ||
       grep -Fq 'gtactivexlwifi/tablet/dev/unavailable.xml' "$generated"; then
        echo 'Bluetooth still disabled in generated framework' >&2
        exit 1
    fi
    echo 'PASS no compile-time Bluetooth mask in generated framework'
fi
if [[ $stage == system31d || $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then
    dump_file etc/selinux/vendor_sepolicy.cil bt-cil
    grep -Fxq '(allow vendor_init_202604 vendor_t540_bt_prop (property_service (set)))' "$tmp/bt-cil"
fi
