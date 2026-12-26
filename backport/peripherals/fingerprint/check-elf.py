"""Report direct import mismatches against the local ARM64 build, without loading HALs."""
from functools import cache
from pathlib import Path
import re
import subprocess as sp
import sys

android = Path(__file__).resolve().parents[6]
product = android/'out/target/product/gtactivexlwifi'
stage = Path(sys.argv[1])/'t540-auth'
files = {p.name:p for p in stage.rglob('*') if p.is_file()}
dirs = [product/p for p in ('vendor/lib64','system/lib64/bootstrap','system/lib64','system/system_ext/lib64')]
dirs.append(android/'hardware/lineage/compat/vndk/v33/arm64')

@cache
def symbols(path, mode):
    entries = sp.check_output(['nm','-D',mode,path], text=True).splitlines()
    return {entry.split()[-1].split('@')[0] for entry in entries if entry.strip()
            and (mode == '--defined-only' or entry.split()[0] == 'U')}

from qsee_listeners import listeners
if sys.argv[2:] == ['--listeners']:
    daemon = files['qseecomd'].read_bytes().split(b'\0')
    for lib, names in listeners.items():
        if lib.encode() not in daemon:
            raise ValueError(lib)
        for name in names:
            if name.encode() not in daemon or name not in symbols(files[lib], '--defined-only'):
                raise ValueError((lib, name))
    print('PASS: 9 listener entry points in 8 CWJ1 libraries')
    print('Unverified: libspl.so referenced in qseecomd, absent from CWJ1 vendor/lib64')
elif sys.argv[2:]:
    raise ValueError('Expected STAGE [--listeners]')
if len(files) != (28 if sys.argv[2:] else 15):
    raise ValueError('Expected the complete T540 dependency set')
failed = False
for name, path in sorted(files.items()):
    need = symbols(path, '--undefined-only').copy()
    info = sp.check_output(['readelf','-d',path],text=True,env={'LC_ALL':'C'})
    for dep in re.findall(r'\(NEEDED\).*?\[([^]]+)\]',info):
        obj = files.get(dep) or next((p/dep for p in dirs if (p/dep).is_file()),None)
        if obj is None:
            raise FileNotFoundError(dep)
        need -= symbols(obj,'--defined-only')
    if need:
        print(name, 'unresolved imports:', *sorted(need))
        failed = True
if failed:
    sys.exit(1)
print('PASS: ARM64 direct imports by name for',len(files),'objects (not a runtime linker test)')
