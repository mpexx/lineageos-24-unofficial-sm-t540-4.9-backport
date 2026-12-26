"""Generate ARM64 build targets only. Never enable the services in PRODUCT_PACKAGES."""
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / 'wifi'))
from extract import CWJ1, IMPLICIT

stage = Path(sys.argv[1]).resolve()
dev = here.parents[2]
work = dev / 'work/los-system49'
image = dev.parents[3] / 'sm-t540-linux/work/stock/raw/vendor.img'
with image.open('rb') as f:
    if hashlib.file_digest(f, 'sha256').hexdigest() != CWJ1:
        raise ValueError('Unexpected T540 firmware')
source = sp.check_output(['git', '-C', work/'device_samsung_gts4lv-common', 'show',
    'e675b4e83eb351e55f3061e2d154bb196ecd4314:proprietary-files.txt'], text=True)
paths = {}
for section in ('Fingerprint', 'Gatekeeper', 'Keymaster', 'TrustZone', 'Trusted User Interface', 'Time'):
    for row in source.split('# '+section+'\n',1)[1].split('\n\n',1)[0].splitlines():
        if row.startswith(('vendor/lib64/', 'vendor/bin/')):
            path = row[7:].split(';')[0]
            paths[Path(path).name] = path

def module(name):
    if name == 'libdiag.so':
        return 't540_wifi_libdiag'
    if name not in paths:
        return name.removesuffix('.so')
    return 't540_auth_' + name.removesuffix('.so').replace('-', '_')

pending = ['libbauthserver.so','gatekeeper.mdfpp.so','libskeymaster4device.so',
           'qseecomd','vendor.qti.hardware.qseecom@1.0-service','vendor.qti.hardware.qseecom@1.0-impl.so']
if sys.argv[2:] == ['--listeners']:
    paths['vendor.display.config@1.0.so'] = 'lib64/vendor.display.config@1.0.so'
    pending.append('vendor.display.config@1.0.so')
    from qsee_listeners import listeners
    pending.extend(listeners)
elif sys.argv[2:]:
    raise ValueError('Expected STAGE [--listeners]')
# Match the pinned gts4lv-common extract-files.py compatibility rule.
compat = {'gatekeeper.mdfpp.so', 'libkeymaster_helper.so', 'libskeymaster4device.so'}
patchelf = dev.parents[2]/'prebuilts/extract-tools/linux-x86/bin/patchelf-0_18'
done = set()
out = stage/'t540-auth'
out.mkdir()
bp = []
while pending:
    name = pending.pop()
    if name in done:
        continue
    path = paths[name]
    dest = out/path
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = sp.check_output(['debugfs','-R','cat /'+path,image], stderr=sp.DEVNULL)
    dest.write_bytes(data)
    if name in compat:
        sp.run([patchelf, '--replace-needed', 'libcrypto.so', 'libcrypto-v33.so', dest], check=True)
    info = sp.check_output(['readelf','-hd',dest], text=True, env={'LC_ALL':'C'})
    binary = path.startswith('bin/')
    if data[:6] != b'\x7fELF\x02\x01' or 'AArch64' not in info:
        raise ValueError(path)
    if not binary and re.findall(r'\(SONAME\).*?\[([^]]+)\]',info) != [name]:
        raise ValueError('SONAME: '+path)
    deps = re.findall(r'\(NEEDED\).*?\[([^]]+)\]',info)
    if name in compat and ('libcrypto-v33.so' not in deps or 'libcrypto.so' in deps):
        raise ValueError('Missing Lineage VNDK 33 dependency: '+name)
    pending.extend(d for d in deps if d in paths)
    shared = [module(d) for d in deps if d not in IMPLICIT]
    done.add(name)
    bp.append(f"""
cc_prebuilt_{'binary' if binary else 'library_shared'} {{
    name: "{module(name)}",
    vendor: true,
    compile_multilib: "64",
    stem: "{name.removesuffix('.so')}",
    relative_install_path: "t540-audit",
    srcs: ["t540-auth/{path}"],
    strip: {{ none: true }},
    shared_libs: {json.dumps(shared)},
    stl: "{'libc++' if 'libc++.so' in deps else 'none'}",
}}
""")
with (stage/'Android.bp').open('a') as f:
    f.writelines(bp)
(stage/'auth.targets').write_text(''.join(module(d)+'\n' for d in sorted(done)))
print('Checked T540 ARM64 authentication dependencies:', len(done))
