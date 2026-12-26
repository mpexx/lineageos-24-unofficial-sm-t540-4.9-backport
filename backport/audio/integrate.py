"""Generate T540 CWJ1 audio data with conservative test levels, inside the temporary stage."""
from pathlib import Path
import subprocess as sp
import sys
import xml.etree.ElementTree as ET
import difflib

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'wifi'))
from extract import read_stock
from policy import adapt

image, stage, common, device = map(Path, sys.argv[1:])
rev = 'e675b4e83eb351e55f3061e2d154bb196ecd4314'
def upstream(name):
    return sp.check_output(['git', '-C', common, 'show', rev + ':' + name])

manifest = ET.parse(here.parent/'caf/manifest.xml')
for hal in ET.fromstring(upstream('manifest.xml')).findall('hal'):
    if hal.findtext('name') in ('android.hardware.audio', 'android.hardware.audio.effect'):
        manifest.getroot().append(hal)
manifest.write(stage/'t540-manifest.xml')
files = {'etc/audio_policy_configuration.xml': adapt(upstream('configs/audio/audio_policy_configuration.xml'))}
for listing in (here/'cal-files.sha256', here.parent/'peripherals/speaker.sha256'):
    for entry in listing.read_text().splitlines():
        digest, path = entry.split()
        files[path] = read_stock(image, path, digest)
root = ET.fromstring(files['etc/mixer_paths.xml'])
for side in ('Left', 'Right'):
    for ctrl, val in [('DSP1 Firmware', 'Protection'), ('DSP1 Preload Switch', '1')]:
        if root.find(f'./ctl[@name="{side} {ctrl}"]').get('value') != val:
            raise ValueError(ctrl)
    for ctrl, old, new in [('AMP PCM Gain', '17', '0'), ('Digital PCM Volume', '817', '529')]:
        controls = root.findall(f'.//ctl[@name="{side} {ctrl}"]')
        if {c.get('value') for c in controls} != {'0', old}:
            raise ValueError(ctrl)
        for c in controls:
            if c.get('value') == old:
                c.set('value', new)
files['etc/mixer_paths.xml'] = ET.tostring(root)
with (stage/'t540-cal.mk').open('w') as mk:
    for name, data in files.items():
        dest = stage/'cal'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        print(f'PRODUCT_COPY_FILES += hardware/qcom-caf/sdm845/cal/{name}:$(TARGET_COPY_OUT_VENDOR)/{name}', file=mk)
# Generate the follow-on patch against the actual post-CAF product.
target = 'lineage_gtactivexlwifi_dev.mk'
old = (device/target).read_text().splitlines(True)
old[old.index(next(s for s in old if s.startswith('PRODUCT_VENDOR_PROPERTIES += ro.vendor.hwc.drm.present_fence_not_reliable')))] = 'PRODUCT_COPY_FILES += hardware/qcom-caf/sdm845/ueventd.rc:$(TARGET_COPY_OUT_VENDOR)/etc/ueventd.rc\n'
start = next(i for i,s in enumerate(old) if s.startswith('PRODUCT_PACKAGES += com.android.hardware.audio '))
end = next(i for i,s in enumerate(old) if s.startswith('PRODUCT_SYSTEM_PROPERTIES += ro.hw_timeout_multiplier'))
new = old[:start] + ['include device/samsung/gtactivexlwifi/backport/audio/product.mk\n'] + old[end:]
(stage/'audio.patch').write_text(''.join(difflib.unified_diff(old, new, 'a/'+target, 'b/'+target, n=1)))
