"""Resolve a private, disposable ARM32 linker test directory. No init or mixer."""
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys


def inspect(path):
    with path.open('rb') as f:
        header = f.read(20)
    if header[:6] != b'\x7fELF\x01\x01' or header[18:20] != b'\x28\x00':
        raise ValueError(f'not ARM32: {path}')
    return re.findall(r'\(NEEDED\).*?\[([^]]+)\]', sp.check_output(
        ['readelf', '-d', path], text=True))


def bundle(product, target):
    roots = [product/p for p in ('vendor/lib/hw', 'vendor/lib', 'system/lib',
                                  'system/lib/bootstrap', 'system_ext/lib')]
    target.mkdir(exist_ok=False)
    pending = [product/'system/bin/bootstrap/linker', product/'vendor/bin/t540-audio-probe',
               roots[0]/'audio.primary.qcom.so',
               roots[0]/'android.hardware.audio@6.0-impl.gts4lv.so',
               roots[0]/'android.hardware.audio.effect@6.0-impl.so',
               product/'vendor/bin/hw/android.hardware.audio.service']
    done = set()
    while pending:
        path = pending.pop()
        if path.name in done:
            continue
        done.add(path.name)
        for name in inspect(path):
            if Path(name).name != name:
                raise ValueError(name)
            match = next((d/name for d in roots if (d/name).is_file()), None)
            if not match:
                raise FileNotFoundError(f'{path.name} requires {name}')
            pending.append(match)
        shutil.copyfile(path, target/path.name)
    print(f'PASS {len(done)} ARM32 files, direct and indirect dependencies resolved')


if __name__ == '__main__':
    bundle(*map(Path, sys.argv[1:]))
