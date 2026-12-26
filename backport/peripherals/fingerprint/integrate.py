"""Install CWJ1 components only in a disposable CAF stage."""
from pathlib import Path
import subprocess as sp
import sys
import xml.etree.ElementTree as ET

stage = Path(sys.argv[1]).resolve()
dev = Path(__file__).resolve().parents[3]
work = dev/'work/los-system49'
image = dev.parents[3]/'sm-t540-linux/work/stock/raw/vendor.img'
bp = stage/'Android.bp'
data = bp.read_text()
if data.count('relative_install_path: "t540-audit"') != 28:
    raise ValueError('unexpected module set')
for src in (stage/'t540-auth').rglob('*'):
    if not src.is_file():
        continue
    entry = 'relative_install_path: "t540-audit",\n    srcs: ["'+str(src.relative_to(stage))+'"]'
    if data.count(entry)!=1:
        raise ValueError(src)
    data = data.replace(entry,entry.replace('relative_install_path: "t540-audit",\n    ',
        'relative_install_path: "hw",\n    ' if src.parent.name=='hw' else ''))
# Use the CAF-built HIDL interface at runtime. Keep the offline copy out of PRODUCT_PACKAGES.
display_name = 'vendor.display.config@1.0'
audit = 't540_auth_'+display_name
data = data.replace('"'+audit+'",\n    vendor: true,','"'+audit+'",\n    relative_install_path: "t540-audit",\n    vendor: true,')
data = data.replace('"'+audit+'"]','"'+display_name+'"]')
if data.count('"'+audit+'"') != 1:
    raise ValueError('display dependency')
bp.write_text(data)
# No provisioning or changes to Samsung factory partitions.
rc, = (stage/'hidl/keymaster').glob('*.rc')
text = rc.read_text()
rc.write_text(text.split('on post-fs\n')[0]+'on post-fs-data\n'+text.split('on post-fs-data\n')[1])
base = stage/'t540-manifest.xml'
manifest = ET.parse(base)
source = ET.fromstring(sp.check_output(['git','-C',work/'device_samsung_gts4lv-common','show',
    'e675b4e83eb351e55f3061e2d154bb196ecd4314:manifest.xml']))
for name in ('android.hardware.gatekeeper','android.hardware.keymaster','vendor.qti.hardware.qseecom'):
    hal, = [h for h in source.findall('hal') if h.findtext('name') == name]
    manifest.getroot().append(hal)
manifest.write(base)
with (stage/'wifi-stock.mk').open('a') as f:
    print('PRODUCT_PACKAGES +=', *(display_name if t==audit else t for t in (stage/'auth.targets').read_text().split()),file=f)
    for path in ('etc/init/qseecomd.rc','etc/init/vendor.qti.hardware.qseecom@1.0-service.rc','etc/gpfspath_oem_config.xml'):
        data = sp.check_output(['debugfs','-R','cat /'+path,image],stderr=sp.DEVNULL)
        if not data:
            raise ValueError(path)
        if path == 'etc/init/qseecomd.rc':
            data += Path(__file__).with_name('init.extra.rc').read_bytes()
        (stage/Path(path).name).write_bytes(data)
        print('PRODUCT_COPY_FILES += hardware/qcom-caf/sdm845/'+Path(path).name+':$(TARGET_COPY_OUT_VENDOR)/'+path,file=f)
    print('''PRODUCT_PACKAGES += android.hardware.biometrics.fingerprint-service.samsung android.hardware.keymaster@4.0-service.samsung android.hardware.gatekeeper@1.0-impl:64 android.hardware.gatekeeper@1.0-service
PRODUCT_VENDOR_PROPERTIES += ro.hardware.gatekeeper=mdfpp ro.hardware.keystore=mdfpp
PRODUCT_COPY_FILES += frameworks/native/data/etc/android.hardware.fingerprint.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.fingerprint.xml''',file=f)
