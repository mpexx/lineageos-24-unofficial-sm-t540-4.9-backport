"""Model only the HAL declarations inside a temporary, unpacked system32d VENDOR."""
from pathlib import Path
import subprocess as sp
import sys
import xml.etree.ElementTree as ET

work = Path(__file__).resolve().parents[3]/'work/los-system49'
vendor = Path(sys.argv[1]).resolve()
if vendor.parent.parent != work/'system32d' or not vendor.parent.name.startswith('apex.') or vendor.name != 'vendor':
    raise ValueError('Only the disposable check-vintf tree is supported')
fragments = vendor/'etc/vintf/manifest'
for name in ('keymint','secureclock','sharedsecret'):
    (fragments/f'android.hardware.security.{name}-service.xml').unlink()
(vendor/'apex/com.android.hardware.gatekeeper.nonsecure.apex').unlink()
data = sp.check_output(['git','-C',work/'hardware_samsung','show',
    '2a94607df4a57460302c54d4310843389430d4b2:aidl/fingerprint/android.hardware.biometrics.fingerprint-service.samsung.xml'])
root = ET.fromstring(data)
source = ET.fromstring(sp.check_output(['git','-C',work/'device_samsung_gts4lv-common','show',
    'e675b4e83eb351e55f3061e2d154bb196ecd4314:manifest.xml']))
for name in ('android.hardware.gatekeeper','android.hardware.keymaster','vendor.qti.hardware.qseecom'):
    hal, = [h for h in source.findall('hal') if h.findtext('name') == name]
    root.append(hal)
ET.ElementTree(root).write(fragments/'t540-auth-test.xml')
matrix = vendor.parent/'framework/etc/vintf/compatibility_matrix.device.xml'
framework = ET.parse(matrix)
fragment = ET.parse(Path(__file__).with_name('matrix.xml'))
if not framework.findall(".//hal[name='vendor.qti.hardware.qseecom']"):
    framework.getroot().extend(fragment.getroot())
framework.write(matrix)
