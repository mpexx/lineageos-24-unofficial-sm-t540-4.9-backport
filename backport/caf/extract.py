"""Stage only the approved T540 ARM64 graphics files from a local CWJ1 image."""
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys


def location(name):
    if name == 'vulkan.adreno.so':
        return 'hw'
    if name.startswith(('libGLES', 'libEGL', 'eglSubDriver')):
        return 'egl'
    return ''


def library(name, data, path):
    soname, = re.findall(r'\(SONAME\).*?\[([^]]+)\]', data)
    if soname != name or 'AArch64' not in data:
        raise ValueError(f'Unexpected ELF header for {name}')
    deps = re.findall(r'\(NEEDED\).*?\[([^]]+)\]', data)
    deps = [n[:-3] for n in deps if n not in {'libc.so','libm.so','libdl.so','libc++.so'}]
    if not all(re.fullmatch(r'[A-Za-z0-9._+-]+', d) for d in deps):
        raise ValueError(name)
    return f"""
cc_prebuilt_library_shared {{
    name: "{name[:-3]}",
    vendor: true,
    compile_multilib: "64",
    srcs: ["stock/{name}"],
    strip: {{ none: true }},
    relative_install_path: "{path}",
    shared_libs: {json.dumps(deps)},
    stl: "libc++",
}}
"""


def main():
    image, stage = map(Path, sys.argv[1:])
    sums = Path(__file__).with_name('cwj1-display.sha256')
    (stage/'stock').mkdir(mode=0o700)
    packages = []
    bp = []
    for line in sums.read_text().splitlines():
        sha, name = line.split()
        if not re.fullmatch(r'[A-Za-z0-9._+-]+\.so',name):
            raise ValueError('invalid filename')
        path = location(name)
        src = Path('/lib64')/path/name
        dst = stage/'stock'/name
        sp.run(['debugfs','-R',f'dump {src} stock/{name}',image.resolve()],
               cwd=stage, check=True, capture_output=True)
        if hashlib.sha256(dst.read_bytes()).hexdigest() != sha:
            raise ValueError(f'Version mismatch for {src}')
        info = sp.check_output(['readelf','-h','-d', dst], text=True, env={'LC_ALL':'C'})
        bp.append(library(name, info, path))
        packages.append(name[:-3])
        if name in ('libEGL_adreno.so','libGLESv2_adreno.so'):
            link = 't540_link_' + name[:-3]
            bp.append(f"""
install_symlink {{
    name: "{link}",
    vendor: true,
    installed_location: "lib64/{name}",
    symlink_target: "egl/{name}",
}}
""")
            packages.append(link)
    with (stage/'Android.bp').open('a') as f:
        f.write(''.join(bp))
    (stage/'stock.mk').write_text('PRODUCT_PACKAGES += ' + ' '.join(packages) + '\n')
    print(f'Checked {len(bp)-2} T540 graphics libraries with SHA-256, ABI and SONAME.')


if __name__ == '__main__':
    main()
