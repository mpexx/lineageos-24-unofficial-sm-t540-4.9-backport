"""Audit the S5e provider inputs against the pinned SM-T540 firmware offline."""
from pathlib import Path
import argparse
import json
import hashlib
import re
import subprocess as sp
import sys
import tempfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'wifi'))
from extract import CWJ1, IMPLICIT

dev = here.parents[1]
image = dev.parents[3] / 'sm-t540-linux/work/stock/raw/vendor.img'
work = dev / 'work/los-system49'
with image.open('rb') as src:
    if hashlib.file_digest(src, 'sha256').hexdigest() != CWJ1:
        raise ValueError('Expected the T540 CWJ1 vendor image')


def upstream(repo, rev, path):
    return sp.check_output(['git', '-C', work/repo, 'show', rev+':'+path], text=True)


listing = upstream('device_samsung_gts4lv-common', 'e675b4e83eb351e55f3061e2d154bb196ecd4314',
                   'proprietary-files.txt')
bridge = upstream('hardware_samsung', '2a94607df4a57460302c54d4310843389430d4b2',
                  'aidl/fingerprint/LegacyHAL.cpp')
parser = argparse.ArgumentParser()
parser.add_argument('--stage', type=Path, help='Generate camera prebuilts inside a disposable CAF stage')
parser.add_argument('--auth-stack', action='store_true', help='Also audit the S5e authentication stack offline, without installing it')
args = parser.parse_args()
stage = args.stage
if stage:
    dest = stage/'t540-camera'
    dest.mkdir()
    bp, mk = [], ['$(call soong_config_set_bool,samsungCameraVars,needs_sec_reserved_field,true)',
                  'PRODUCT_PACKAGES += android.hardware.camera.provider-service_32.samsung']
with tempfile.TemporaryDirectory() as tmp:
    groups = [('Camera', 'lib'), ('Fingerprint', 'lib64')]
    if args.auth_stack:
        groups.extend((label, 'lib64') for label in ('Gatekeeper', 'Keymaster', 'TrustZone', 'Trusted User Interface', 'Time'))
    for label, abi in groups:
        section = listing.split('# '+label+'\n', 1)[1].split('\n\n', 1)[0]
        paths = [s.split(';')[0][7:].replace('s5k3m5', 's5k3l6')
                 for s in section.splitlines() if s.startswith('vendor/'+abi+'/')]
        if label in ('TrustZone', 'Trusted User Interface'):
            paths.extend(s[7:] for s in section.splitlines() if s.startswith(('vendor/bin/', 'vendor/etc/')))
        if label == 'Camera':
            paths.append('firmware/CAMERA_ICP.elf')
            paths.extend('lib/'+name+'.so' for name in ('libOpenCL', 'libcdsprpc', 'vendor.qti.hardware.dsp@1.0',
                                                        'libsensorlistener',))
            modules = {Path(p).name: 't540_camera_'+Path(p).stem for p in paths if p.endswith('.so')}
            modules['libsecnativefeature.so'] = 't540_audio_libsecnativefeature'
            for sensor in ['0_s5k3l6', '1_s5k4ha']:
                if 'lib/camera/com.samsung.sensormodule.'+sensor+'.bin' not in paths:
                    raise ValueError(sensor)
        deps = set()
        for path in paths:
            data = sp.check_output(['debugfs','-R','cat /'+path,image], stderr=sp.DEVNULL)
            if not data:
                raise FileNotFoundError(path)
            if label == 'Camera' and stage:
                target = dest/path
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(data)
                if target.name in ('libsensorlistener.so', 'libvdis_core.so'):
                    patchelf = dev.parents[2]/'prebuilts/extract-tools/linux-x86/bin/patchelf-0_18'
                    sp.run([patchelf, '--add-needed', 'libshim_sensorndkbridge.so', target],check=True)
                    data = target.read_bytes()
                if not path.endswith('.so'):
                    mk.append(f'PRODUCT_COPY_FILES += hardware/qcom-caf/sdm845/t540-camera/{path}:$(TARGET_COPY_OUT_VENDOR)/{path}')
            if not path.endswith('.so') and not path.startswith('bin/'):
                continue
            if data[:5] != b'\x7fELF'+(b'\x01' if abi == 'lib' else b'\x02'):
                raise ValueError(path)
            elf = Path(tmp)/Path(path).name
            elf.write_bytes(data)
            info = sp.check_output(['readelf','-d',elf], text=True)
            needed_libs = re.findall(r'\(NEEDED\).*?\[([^]]+)\]',info)
            deps.update(needed_libs)
            if label == 'Camera' and stage:
                if re.findall(r'\(SONAME\).*?\[([^]]+)\]', info) != [elf.name]:
                    raise ValueError(f'Unexpected SONAME for {path}')
                name = modules[elf.name]
                mk.append('PRODUCT_PACKAGES += '+name)
                shared = [modules.get(d,d.removesuffix('.so')) for d in needed_libs if d not in IMPLICIT]
                rel = str(Path(path).parent.relative_to('lib'))
                bp.append(f"""
cc_prebuilt_library_shared {{
    name: "{name}",
    vendor: true,
    compile_multilib: "32",
    stem: "{elf.stem}",
    relative_install_path: "{rel if rel != '.' else ''}",
    srcs: ["t540-camera/{path}"],
    strip: {{ none: true }},
    allow_undefined_symbols: {'true' if elf.name == 'libmmcamera_faceproc.so' else 'false'},
    stl: "{'libc++' if 'libc++.so' in needed_libs else 'none'}",
    shared_libs: {json.dumps(shared)},
}}
""")
            if elf.name == 'libbauthserver.so':
                symbols = sp.check_output(['nm','-D','--defined-only',elf], text=True)
                needed = set(re.findall(r'dlsym\(handle,\s*"(ss_\w+)"',bridge))
                if not needed or needed - set(symbols.split()):
                    raise ValueError('Samsung fingerprint ABI mismatch')
                print(len(needed), 'fingerprint entry points verified')
        if not deps:
            raise ValueError(label)
        print(label, len(paths), 'stock files, external dependencies:')
        print(' '.join(sorted(deps - {Path(p).name for p in paths})))

if stage:
    with (stage/'Android.bp').open('a') as f:
        f.writelines(bp)
    (stage/'t540-camera.mk').write_text('\n'.join(mk)+'\n')
