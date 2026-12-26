"""Generate ARM32 vendor prebuilts in the temporary CAF namespace only."""
from pathlib import Path
import hashlib
import json
import re
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'wifi'))
from extract import read_stock, CWJ1, IMPLICIT

primary = 'audio.primary.sdm710.so'
alias = 'audio.primary.qcom.so'


def stage(image, dest, patchelf):
    with image.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != CWJ1:
            raise ValueError('Expected SM-T540 CWJ1 vendor image')
    files = [line.split() for line in (here/'stock.sha256').read_text().splitlines()]
    if (dest / "t540-cal.mk").exists():
        files += [line.split() for line in (here/"cal-libs.sha256").read_text().splitlines()]
    names = {Path(p).name: 't540_audio_' + Path(p).stem for _, p in files}
    outputs = []
    for digest, path in files:
        name = Path(path).name
        target = dest/'audio-stock'/path
        if name == primary:
            target = target.with_name(alias)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = read_stock(image, path, digest)
        if data[:6] != b'\x7fELF\x01\x01' or data[18:20] != b'\x28\x00':
            raise ValueError(f'Expected ARM ELF32 in {path}')
        target.write_bytes(data)
        if name == primary:
            sp.run([patchelf, '--set-soname', alias, target], check=True)
        # CWJ1 relies on the parent process for its C++ runtime.
        if name in {"lib_SoundAlive_SRC384_ver320.so", "lib_SamsungRec_07001.so"}:
            sp.run([patchelf, "--add-needed", "libc++.so", target], check=True)
        info = sp.check_output(['readelf', '-d', target], text=True)
        if re.findall(r'\(SONAME\).*?\[([^]]+)\]', info) != [target.name]:
            raise ValueError(f'Unexpected SONAME for {path}')
        deps = re.findall(r'\(NEEDED\).*?\[([^]]+)\]', info)
        shared = [names.get(d, d.removesuffix('.so')) for d in deps if d not in IMPLICIT]
        outputs.append(f"""
cc_prebuilt_library_shared {{
    name: "{names[name]}",
    vendor: true,
    compile_multilib: "32",
    stem: "{target.stem}",
    relative_install_path: "{'hw' if path.startswith('lib/hw/') else ''}",
    srcs: ["{target.relative_to(dest)}"],
    strip: {{ none: true }},
    stl: "{'libc++' if 'libc++.so' in deps else 'none'}",
    shared_libs: {json.dumps(shared)},
}}
""")
    with (dest/'Android.bp').open('a') as f:
        f.writelines(outputs)
    (dest/'t540-audio32.mk').write_text('PRODUCT_PACKAGES += ' + ' '.join(names.values()) + '\n')


if __name__ == '__main__':
    stage(*map(Path, sys.argv[1:]))
