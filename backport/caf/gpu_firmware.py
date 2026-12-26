"""Prepare only the six private CWJ1 GPU files for system13, offline."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile


DEVICE = Path(__file__).resolve().parents[2]
STOCK = DEVICE.parents[3] / 'sm-t540-linux/work'
OUT = DEVICE / 'work/los-system49/system13'
FWDIR = '../los-system49/system13/gpu-fw'  # relative to work/s5e24
FILES = {
    'a630_sqe.fw': (32304, 'a0e1b583f620fabe32729ce367959d1960638663244d7d0cfc21b9a5215a018b'),
    'a630_gmu.bin': (32768, 'b07f90299ff2ae33948fcfd6ed67f53fbd287b5bf85ff2d43db11d4d32c1621f'),
    'a615_zap.mdt': (6684, '0fa18a608f21e38091ef2865ff845ae01565e4241647f0a8676118e776fbf8d5'),
    'a615_zap.b00': (148, 'b2975f6a4c28a98197c1d694f6e275e71b23ec7e31e32ff5d1f83fdb80a94282'),
    'a615_zap.b01': (6536, 'aafb5e352b2d5a7f3111d38a924f44540a8ae8af36aee4b7493aac49dff1802d'),
    'a615_zap.b02': (1968, 'e10985301c23ab78b5f6f016ac0a31790e982ee11b203ad6bd115d1abeef067e'),
}
CONFIG = ('CONFIG_EXTRA_FIRMWARE="' + ' '.join(FILES) + '"', f'CONFIG_EXTRA_FIRMWARE_DIR="{FWDIR}"')


def verify(name, data):
    if (len(data), hashlib.sha256(data).hexdigest()) != FILES[name]:
        raise ValueError(f'CWJ1 firmware mismatch: {name}')


def prepare():
    files = {}
    for name in FILES:
        if name.startswith('a630_'):
            cmd = ['debugfs', '-R', 'cat /firmware/' + name, STOCK / 'stock/raw/vendor.img']
        else:
            cmd = ['mtype', '-i', STOCK / 'pm/linux7/nhlos.bin', '::/image/' + name]
        files[name] = subprocess.check_output(cmd)
        verify(name, files[name])

    dest = OUT / 'gpu-fw'
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    if dest.is_symlink() or dest.resolve() != dest or dest.stat().st_mode & 0o077:
        raise ValueError('expected a private firmware directory')
    with tempfile.TemporaryDirectory(dir=dest) as folder:
        for name, data in files.items():
            tmp = Path(folder) / name
            tmp.write_bytes(data)
            tmp.replace(dest / name)
    print(*CONFIG, sep='\n')


def verify_kernel(image, config, system_map):
    """Verify the named .incbin payloads in the unpacked ARM64 Image."""
    for line in CONFIG:
        if line not in config:
            raise ValueError('unexpected built-in firmware configuration')
    symbols = {}
    for line in system_map.read_text().splitlines():
        fields = line.split()
        if len(fields) == 3 and (fields[2] == '_text' or fields[2].startswith('_fw_a6')):
            symbols[fields[2]] = int(fields[0], 16)
    for name, (size, _) in FILES.items():
        prefix = '_fw_' + name.replace('.', '_')
        offset = symbols[prefix + '_bin'] - symbols['_text']
        label = symbols[prefix + '_name'] - symbols['_text']
        if min(offset, label) < 0 or not image.startswith(name.encode() + b'\0', label):
            raise ValueError(f'missing built-in firmware: {name}')
        verify(name, image[offset:offset + size])
    print('system13: verified all six CWJ1 GPU firmware payloads in BOOT')


if __name__ == '__main__':
    os.umask(0o077)
    prepare()
