from pathlib import Path
import difflib, sys, os
device, keys, dest = map(Path,sys.argv[1:])
assert dest.stat().st_mode & 0o077 == 0
for f in keys.iterdir():
    if f.suffix in ('.pk8','.pem','.avbpubkey'):
        assert f.is_file() and not f.stat().st_mode & 0o077
        (dest/f.name).symlink_to(f)
assert (dest/'releasekey.pk8').is_file()
# Lineage SELinux names the RELEASE certificate testkey, including for user builds.
(dest/'testkey.x509.pem').symlink_to(keys/'releasekey.x509.pem')
# The vendor CAS module uses the shared hardware payload key name.
for ext in ('.avbpubkey', '.pem'):
    (dest/('com.android.hardware'+ext)).symlink_to(keys/('com.android.hardware.cas'+ext))
bp=''
mk='PRODUCT_DEFAULT_DEV_CERTIFICATE := vendor/lineage-priv/keys/releasekey\nPRODUCT_EXTRA_OTA_KEYS += vendor/lineage-priv/keys/ota\nPRODUCT_OTA_PUBLIC_KEYS += vendor/lineage-priv/keys/ota.x509.pem\n'
for k in sorted(keys.glob('*.avbpubkey')):
    n=k.stem
    bp+=f'android_app_certificate {{ name: "t540_cert_{n}", certificate: "{n}", }}\n'
    mk+=f'PRODUCT_CERTIFICATE_OVERRIDES += {n}:t540_cert_{n}\n'
(dest/'Android.bp').write_text(bp)
(dest/'keys.mk').write_text(mk)
for fn in ['AndroidProducts.mk','BoardConfig.mk','device.mk','lineage_gtactivexlwifi_dev.mk']:
    src=(device/fn).read_text()
    if fn=='AndroidProducts.mk':
        new='PRODUCT_MAKEFILES := lineage_gtactivexlwifi:$(LOCAL_DIR)/lineage_gtactivexlwifi_dev.mk\n'
    else:
        new=src.replace('lineage_gtactivexlwifi_dev','lineage_gtactivexlwifi').replace('SM-T540 Development','SM-T540').replace('ifeq ($(TARGET_BUILD_VARIANT),userdebug)','ifeq ($(TARGET_BUILD_VARIANT),user)')
    if fn=='BoardConfig.mk' and os.environ.get('T540_INTEGRATED')=='1':
        new=''.join(line for line in new.splitlines(True) if not line.startswith(('BOARD_PRODUCTIMAGE_', 'BOARD_AVB_PRODUCT_')))
        new=new.replace('TARGET_COPY_OUT_PRODUCT := product','TARGET_COPY_OUT_PRODUCT := system/product')
    sys.stdout.writelines(difflib.unified_diff(src.splitlines(True),new.splitlines(True),'a/'+fn,'b/'+fn))
