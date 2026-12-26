"""Offline compatibility check only. No enrollment, playback, or tablet access."""
from pathlib import Path
import hashlib
import re
import subprocess as sp
import tempfile
import xml.etree.ElementTree as ET

device = Path(__file__).resolve().parents[2]
stock = device.parents[3] / 'sm-t540-linux/work/stock/raw/vendor.img'
bridge = device / 'work/los-system49/hardware_samsung'
with stock.open('rb') as f:
    if hashlib.file_digest(f, 'sha256').hexdigest() != '7f572e19d4c916345f5878b0623241f8fbf01a73998766e2af08c1478a165025':
        raise ValueError('Expected T540 CWJ1 VENDOR')


def read(path):
    data = sp.check_output(['debugfs', '-R', 'cat /'+path, stock], stderr=sp.DEVNULL)
    if not data:
        raise FileNotFoundError(path)
    return data


with tempfile.TemporaryDirectory() as tmp:
    for name in ('lib64/libbauthserver.so','lib64/libbauthtzcommon.so','lib64/libgf_in_system_lib.so',
                 'lib64/libQSEEComAPI.so','lib64/hw/gatekeeper.mdfpp.so','lib64/libskeymaster4device.so',
                 'lib/hw/audio.primary.sdm710.so'):
        data = read(name)
        if data[:6] != b'\x7fELF'+(b'\x02' if name.startswith('lib64/') else b'\x01')+b'\x01':
            raise ValueError(name)
        print('ELF', data[4]*32, name)
        if name.endswith('/libbauthserver.so'):
            lib = Path(tmp)/'libbauthserver.so'
            lib.write_bytes(data)
            symbols = sp.check_output(['nm','-D','--defined-only',lib],text=True)
            source = sp.check_output(['git','-C',bridge,'show',
                '2a94607df4a57460302c54d4310843389430d4b2:aidl/fingerprint/LegacyHAL.cpp'],text=True)
            needed = set(re.findall(r'dlsym\(handle,\s*"(ss_\w+)"',source))
            if not needed or needed - set(symbols.split()):
                raise ValueError(sorted(needed - set(symbols.split())))
            print(len(needed),'Samsung fingerprint bridge entry points available')
for name in ('mixer_paths','audio_platform_info'):
    root = ET.fromstring(read('etc/'+name+'.xml'))
    print(name, root.tag, len(root))

# These are source image checks. Never write the stock mixer gain to a device.
mixer = ET.fromstring(read('etc/mixer_paths.xml'))


def route(name, seen=()):
    if name in seen:
        raise ValueError(f'Cycle in mixer paths: {seen}')
    paths = mixer.findall(f"./path[@name='{name}']")
    if len(paths) != 1:
        raise ValueError(f'Expected exactly one route: {name}')
    values = {}
    for item in paths[0]:
        key = item.attrib['name']
        if item.tag == 'ctl':
            values[key] = item.attrib['value']
        elif item.tag == 'path':
            values.update(route(key, seen + (name,)))
    return values


if route('deep-buffer-playback speaker-protected').get('SEC_TDM_RX_0 Audio Mixer MultiMedia1') != '1':
    raise ValueError('Missing protected MultiMedia1 TDM route')
speaker = route('speaker')
for side in ('Left', 'Right'):
    for control, value in {'PCM Source': 'DSP', 'DSP RX2 Source': 'ASPRX1',
                           'Boost Enable': 'Enabled', 'AMP Enable Switch': '1'}.items():
        if speaker.get(f'{side} {control}') != value:
            raise ValueError(f'Incorrect {side} {control} route')
print('CWJ1 mixer: protected stereo via SEC_TDM_RX_0 and ASPRX1')
entries = Path(__file__).with_name('speaker.sha256').read_text().splitlines()
if len(set(entries)) != 3:
    raise ValueError('Expected three speaker protection artifacts')
for entry in entries:
    digest, filename = entry.split()
    if hashlib.sha256(read(filename)).hexdigest() != digest:
        raise ValueError(filename)
print('Verified CS35L41 firmware, protection configuration and calibration profile')
