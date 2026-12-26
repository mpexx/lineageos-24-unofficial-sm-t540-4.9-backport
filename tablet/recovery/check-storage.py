#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the packed OS, Lineage Recovery and TWRP storage assignments offline."""
import gzip
from pathlib import Path
import struct
import subprocess as sp
import sys
import zlib

root = Path(__file__).resolve().parents[2]
work = root / 'work'


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def ramdisk(image):
    data = image.read_bytes()
    k, _, n = struct.unpack_from('<III', data, 8)
    require(data[:8] == b'ANDROID!' and struct.unpack_from('<II', data, 36) == (4096, 1),
            f'{image.name}: expected Android v1')
    start = 4096 + ((k + 4095) & ~4095)
    return data[start:start+n]


def rows(blob, member):
    raw = sp.check_output(['cpio', '--quiet', '-i', '--to-stdout', member],
                          input=gzip.decompress(blob))
    require(raw, f'Missing {member}')
    return [s.split() for s in raw.decode().splitlines() if s.strip() and not s.lstrip().startswith('#')]


def check(name, blob, member):
    mounts = rows(blob, member)
    relevant = [r for r in mounts if r[0].lower().endswith(('/cache', '/metadata'))
                or r[1] in ('/cache', '/metadata')]
    require(relevant == [['/dev/block/by-name/cache', '/metadata', 'ext4', 'nodev,noatime,nosuid',
                          'wait,check,first_stage_mount']], name + ': unexpected CACHE mapping')
    print('PASS', name, 'CACHE exclusively assigned to /metadata')


for name in ('avb-r03-dev', 'avb-r03-gki'):
    d = work / name
    blob = (d / 'initrd.gz').read_bytes()
    boot = (d / 'boot.img').read_bytes()
    length, = struct.unpack_from('<I', boot, 8)
    require(zlib.decompress(boot[4096:4096+length], 31)[:0x1000000].count(blob) == 1,
            name + ': unexpected embedded ramdisk')
    check(name, blob, 'first_stage_ramdisk/fstab.gtactivexlwifi')
check('Lineage Recovery', ramdisk(work / 'recovery-r03-layout/recovery.img'), 'system/etc/recovery.fstab')
twrp = Path(sys.argv[1]) if len(sys.argv) == 2 else root.parents[3] / 'android_device_samsung_gtactivexlwifi/work/lineage-v37/recovery.img'
mounts = rows(ramdisk(twrp), 'system/etc/recovery.fstab')
require([r[0] for r in mounts] == ['/system_root', '/vendor', '/product', '/boot', '/recovery', '/external_sd']
        and not any(w.lower().endswith(('/cache', '/metadata')) for row in mounts for w in row),
        'TWRP storage conflict or unexpected volume inventory')
print('PASS TWRP inventory excludes CACHE and /metadata')
