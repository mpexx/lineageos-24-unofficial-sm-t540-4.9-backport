"""Pack the fp01 RAM test using the verified system33 header and DTB."""
import gzip, hashlib, os, shlex, struct, subprocess as sp, tempfile
from pathlib import Path

os.umask(0o077)
device = Path(__file__).resolve().parents[3]
key = device.parents[3]/'t540-build/external/avb/test/data/testkey_rsa4096.pem'
work = device/'work/los-system49'
base = work/'system33/boot.img'
out = work/'fp01'
def check(condition, message):
    if not condition:
        raise ValueError(message)

original = base.read_bytes()
check(len(original)==67108864 and hashlib.sha256(original).hexdigest() ==
      '615ddb847d9570feb04568c10b39b1b58505469874a2be76f6dc7e1b790fa034', 'system33')
expected = (base.parent/'kernel/.config').read_text().replace(
    'CONFIG_LOCALVERSION="-t540-los24-system33"', 'CONFIG_LOCALVERSION="-t540-los24-fp01"').replace(
    'CONFIG_INITRAMFS_SOURCE="system.cpio.gz"', 'CONFIG_INITRAMFS_SOURCE="probe.list"')
check(expected==(out/'kernel/.config').read_text(), 'config')
path = 'kernel/arch/arm64/boot/Image.gz'
kernel = (out/path).read_bytes()
image = gzip.decompress(kernel)
offset, span = struct.unpack_from('<QQ', image, 8)
check(offset==0x80000 and span>=len(image) and image[56:60]==b'ARM\x64'
      and b'Linux version 4.9.337-t540-los24-fp01' in image, 'kernel')
archive = (out/'kernel/usr/initramfs_data.cpio.gz').read_bytes()
ram = gzip.decompress(archive)
check(image.count(archive)==1 and (out/'kernel/probe-init').read_bytes() in ram, 'init')
members = sp.check_output(['cpio','-it','--quiet'],input=ram).decode().splitlines()
check(sorted(members)==sorted(['init','dev','dev/null','dev/console','sys','config']), 'ramfs')
with tempfile.TemporaryDirectory(dir=out) as d:
    tmp = Path(d)
    def unpack(img):
        return shlex.split(sp.check_output(['unpack_bootimg','--boot_img',img,'--out',tmp,
                                            '--format','mkbootimg'],text=True))
    args = unpack(base)
    old = (base.parent/path).read_bytes()
    blob = (tmp/'kernel').read_bytes()
    dt = blob[len(old):]
    check(blob.startswith(old) and struct.unpack_from('>II',dt)==(0xd00dfeed, len(dt)), 'dtb')
    check(not (tmp/'ramdisk').stat().st_size, 'external ramdisk')
    target = tmp/'boot.img'
    (tmp/'kernel').write_bytes(kernel+dt)
    sp.run(['mkbootimg',*args,'--output',target],check=True)
    data = target.read_bytes()
    check(data[12:576]==original[12:576] and data[608:4096]==original[608:4096], 'header')
    with target.open('ab') as f:
        f.write(b'SEANDROIDENFORCE')
    sp.run(['avbtool','add_hash_footer','--image',target,'--partition_name','boot',
            '--partition_size',str(len(original)),'--algorithm','SHA256_RSA4096',
            '--key',key,'--salt',hashlib.sha256(data).hexdigest()],check=True)
    sp.run(['avbtool','verify_image','--image',target,'--key',key],check=True)
    check(target.stat().st_size==len(original) and unpack(target)==args
          and (tmp/'kernel').read_bytes()==kernel+dt,'roundtrip')
    checksum = hashlib.sha256(target.read_bytes()).hexdigest()+'  boot.img\n'
    target.replace(out/'boot.img')
    (out/'BOOT.sha256').write_text(checksum)
    print(checksum,end='')
