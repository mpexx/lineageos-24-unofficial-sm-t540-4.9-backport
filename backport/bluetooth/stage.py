"""Add the SM-T540 CWJ1 Bluetooth stack to the disposable CAF tree."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'wifi'))
from extract import read_stock, elf_module, package

image, stage = map(Path, sys.argv[1:])
manifest = stage / 't540-manifest.xml'
tree = ET.parse(manifest)
tree.getroot().append(ET.fromstring("""
<hal format="hidl">
    <name>android.hardware.bluetooth</name>
    <transport>hwbinder</transport>
    <fqname>@1.0::IBluetoothHci/default</fqname>
</hal>"""))
tree.write(manifest)
files = {p: digest for digest,p in (line.split() for line in (here/'stock.sha256').read_text().splitlines())}
libs = {name+'.so': name for name in ('libqti_vndfwk_detect','libbase','libutils','libcutils','liblog','libhidlbase','android.hardware.bluetooth@1.0')}
libs.update({name+'.so': 't540_wifi_'+name for name in ('libdiag','libqmi_cci','libqmiservices')})
libs.update({Path(p).name: package(p) for p in files if p.startswith('lib64/')})
with (stage/'Android.bp').open('a') as bp, (stage/'wifi-stock.mk').open('a') as mk:
    print('PRODUCT_VENDOR_PROPERTIES += vendor.qcom.bluetooth.soc=cherokee persist.vendor.qcom.bluetooth.soc=cherokee', file=mk)
    for profile in ('gatt','a2dp.source','avrcp.target','hid.host','pan.panu','opp'):
        print(f'PRODUCT_VENDOR_PROPERTIES += bluetooth.profile.{profile}.enabled=true', file=mk)
    for name in ('bluetooth','bluetooth_le'):
        xml = f'android.hardware.{name}.xml'
        print(f'PRODUCT_COPY_FILES += frameworks/native/data/etc/{xml}:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/{xml}', file=mk)
    for p,digest in files.items():
        dest = stage/'wifi-stock'/p
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(read_stock(image, p, digest))
        if p.startswith(('bin/', 'lib64/')):
            module,_ = elf_module(p,dest,libs)
            if '/hw/' in p:
                module = module.replace('vendor: true,','vendor: true, relative_install_path: "hw",')
            print(module,file=bp)
            print('PRODUCT_PACKAGES += '+package(p),file=mk)
        else:
            print(f'PRODUCT_COPY_FILES += hardware/qcom-caf/sdm845/wifi-stock/{p}:$(TARGET_COPY_OUT_VENDOR)/{p}',file=mk)
