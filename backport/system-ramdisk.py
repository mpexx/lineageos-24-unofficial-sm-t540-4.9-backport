"""Repack the Android 17 development ramdisk, keeping GKI modules VM-only."""
from pathlib import Path
import gzip, sys
D = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D.parents[3]/'sm-t540-linux/tools'))
from boot_archive import archive_members, write_archive
w = D/'work/los-system49'
if sys.argv[1:] not in ([], ['--system05'], ['--system08'], ['--system09'], ['--system11'], ['--system12']):
    raise SystemExit('usage: system-ramdisk.py [--system05|--system08|--system09|--system11|--system12]')
vm_only = len(sys.argv) == 2
virt_path = (w/sys.argv[1][2:] if vm_only else w)/'virt.gz'
def read(src):
    return archive_members(gzip.decompress(src.read_bytes()))[0]
def pack(out, entries):
    raw = write_archive(entries,0)
    out.write_bytes(gzip.compress(raw+bytes(-len(raw)%512),mtime=0))
    read(out)

def check(cond, what):
    if not cond:
        raise ValueError(what)
source = read(w/'android.gz')
fstab = (D/'backport/fstab.qcom').read_bytes()
files = {n:b for n,_,b in source}
check(files['first_stage_ramdisk/fstab.qcom']==fstab, 'fstab mismatch')
check(files['init'][:4]==b'\x7fELF', 'init')
check(b':v1\n' in fstab and b'formattable' not in fstab, 'storage policy')
entries = [t for t in source if not t[0].startswith(('lib/modules', 'first_stage_ramdisk/fstab.gtactivexlwifi'))]
nodes = {'dev/console':(5,1),'dev/null':(1,3),'dev/kmsg':(1,11),'dev/urandom':(1,9)}
for name,(major,minor) in nodes.items():
    if name not in files:
        entries.insert(-1,(name,[1000+len(entries),0o20600,0,0,1,0,0,0,0,major,minor,0,0],b''))
if not vm_only:
    pack(w/'ramdisk.gz',entries)
gki=D/'work/gki-dev'
modules = [t for t in read(gki/'initrd.gz') if t[0].startswith('lib/modules') or (t[0]=='lib' and 'lib' not in files)]
check(any(t[0]=='lib/modules/t540_drm.ko' for t in modules),'VM display')
fixture = w/'vm-drm-linear/t540_drm.ko'
check(fixture.exists(),'run backport/vm-drm.sh first')
modules = [(n,f,fixture.read_bytes() if n=='lib/modules/t540_drm.ko' else data) for n,f,data in modules]
pack(virt_path,entries[:-1]+modules+entries[-1:])
original = (gki/'initrd.gz').read_bytes()
virt = (gki/'virt.gz').read_bytes()
check(virt.startswith(original) and len(virt)>len(original),'VM storage')
extra = virt[len(original):]
drivers=archive_members(gzip.decompress(extra))[0]
check(all(n.startswith('lib/modules/') or n=='TRAILER!!!' for n,_,_ in drivers),'VM overlay')
with virt_path.open('ab') as fp:
    fp.write(extra)
