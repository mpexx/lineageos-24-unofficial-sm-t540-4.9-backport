"""Build the SM-T540 menu-test ramdisk from the pinned local Lineage 24 user build."""
from pathlib import Path
import gzip, hashlib, os, struct, subprocess as sp, sys

os.umask(0o077)
D = Path(__file__).resolve().parents[1]
W = D/'work/losrec49'
W.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(D.parents[3]/'sm-t540-linux/tools'))
from boot_archive import archive_members, write_archive

def check(ok, what):
    if not ok:
        raise ValueError(what)

src = (D/'work/lineage-recovery/initrd.gz').read_bytes()
check(hashlib.sha256(src).hexdigest() == 'd5f28a1486620c5a7b2f181ffef42f50ac1a875e225764b39d4f458b93886aa3', 'Unexpected LOS ramdisk')
entries, _ = archive_members(gzip.decompress(src))
files = {name: data for name, _, data in entries}
check(len(entries) == len(files), 'duplicate path')
for prop in (b'ro.build.type=user', b'ro.debuggable=0', b'ro.build.version.release=17',
             b'ro.lineage.version=24.0-20261223-UNOFFICIAL-gtactivexlwifi_recovery'):
    check(prop in files['prop.default'].splitlines(), prop)
check(struct.unpack_from('<I', files['sepolicy'], 16)[0] == 30, 'policy version')
(W/'sepolicy').write_bytes(files['sepolicy'])
check(not sp.check_output([D.parents[2]/'out/host/linux-x86/bin/sepolicy-analyze',
                           W/'sepolicy','permissive']).strip(), 'permissive domain')
fstab = 'system/etc/recovery.fstab'
rc = 'system/etc/init/hw/init.rc'
check(files[fstab] == (D/'tablet/recovery/recovery.fstab').read_bytes(), 'unexpected fstab')
# Do not expose a bootloader command or format targets during bring-up.
# Use the full path also present in Samsung CWJ1's product/vendor entries.
safe = b'/dev/block/platform/soc/7c4000.sdhci/by-name/system /system ext4 ro,noload wait\n'
check(files[rc].count(b'\non init\n') == 1, 'init hook')
# Set the Samsung controller role before the standard recovery configfs actions.
hw = files[rc].replace(b'\non init\n', b'\non init\n    write /sys/class/udc/a600000.dwc3/device/../mode peripheral\n')
def pack(vm):
    out = []
    for n, f, data in entries:
        if not vm and (n == 'lib/modules' or n.startswith('lib/modules/')):
            continue
        if n == fstab:
            data = safe
        if n == rc:
            data = hw
        out.append((n,f,data))
    raw = write_archive(out,0)
    raw += bytes(-len(raw) % 512)
    parsed = {n:b for n,_,b in archive_members(raw)[0]}
    check(parsed[fstab] == safe and parsed[rc] == hw, 'device overrides')
    for n in ('init','system/bin/recovery','sepolicy','prop.default'):
        check(parsed[n] == files[n], n)
    if not vm:
        check(not any(n.endswith('.ko') or n.startswith('lib/modules/') for n in parsed), 'GKI module')
    return gzip.compress(raw,mtime=0)
(W/'ramdisk.gz').write_bytes(pack(False))
# The VM needs its own GKI display driver. Never package this file for the tablet.
(W/'vm-only.gz').write_bytes(pack(True))
print('LOS 24 ramdisk verified:', (W/'ramdisk.gz').stat().st_size)
