"""Generate a local BOOT-only Android driver probe. Never access a tablet."""
import gzip, hashlib, os, shlex, struct, subprocess as sp, tempfile
from pathlib import Path

os.umask(0o077)
device = Path(__file__).resolve().parents[1]
root = device.parents[3]
stock = root/'sm-t540-linux/work/stock'
out = device/'work/t540-49'
key = root/'t540-build/external/avb/test/data/testkey_rsa4096.pem'
base = (stock/'boot.img').read_bytes()
dt = (stock/'base.dtb').read_bytes()
kernel = (out/'arch/arm64/boot/Image.gz').read_bytes()
image = gzip.decompress(kernel)
archive = (out/'usr/initramfs_data.cpio.gz').read_bytes()
config = (out/'.config').read_text().splitlines()
def check(condition, message):
    if not condition:
        raise ValueError(message)
check(hashlib.sha256(base).hexdigest()=='18e0646d246e848ec600493303b4b1ce76004c830921937dedcd3a3c6514d9c9','CWJ1 BOOT')
check(len(dt)==364392 and dt in base[4096:4096+15386552], 'CWJ1 DTB')
check(image[56:60]==b'ARM\x64' and b'Linux version 4.9.337-t540-los24-probe03' in image, 'kernel')
check(image.count(archive)==1 and (out/'probe-init').read_bytes() in gzip.decompress(archive),'initramfs')
members=sp.check_output(['cpio','-it','--quiet'],input=gzip.decompress(archive)).decode().splitlines()
check(sorted(members)==sorted(['init','dev','dev/null','dev/console','sys','config']),str(members))
for feature in 'BPF_SYSCALL BPF_JIT BPF_LSM ANDROID_BINDER_IPC ANDROID_BINDERFS EROFS_FS SECURITY_SELINUX USB_CONFIGFS_ACM SEC_GTACTIVEXLWIFI_EUR_PROJECT TOUCHSCREEN_STM_FTS1BA90 PANEL_HX8279_TV101WUM_WUXGA INITRAMFS_IGNORE_SKIP_FLAG'.split():
    check('CONFIG_'+feature+'=y' in config,feature)
for opt in ('ESE_SECURE=y','ESE_SPI_GPIO_START=0','ESE_SPI_GPIO_END=3','ESE_SPI_NUMBER=1'):
    check('CONFIG_'+opt in config,opt)
with tempfile.TemporaryDirectory(dir=out) as d:
    tmp = Path(d)
    def unpack(img):
        return shlex.split(sp.check_output(['unpack_bootimg','--boot_img',img,'--out',tmp,'--format','mkbootimg'],text=True))
    args=unpack(stock/'boot.img')
    target=tmp/'boot.img'
    (tmp/'kernel').write_bytes(kernel+dt)
    sp.run(['mkbootimg',*args,'--output',target],check=True)
    data=target.read_bytes()
    check(data[12:576]==base[12:576] and data[608:4096]==base[608:4096],'header')
    with target.open('ab') as f:
        f.write(b'SEANDROIDENFORCE')
    sp.run(['avbtool','add_hash_footer','--image',target,'--partition_name','boot','--partition_size',str(len(base)),'--algorithm','SHA256_RSA4096','--key',key,'--salt',hashlib.sha256(data).hexdigest()],check=True)
    sp.run(['avbtool','verify_image','--image',target,'--key',key],check=True)
    check(target.stat().st_size==len(base) and unpack(target)==args and (tmp/'kernel').read_bytes()==kernel+dt,'roundtrip')
    print(hashlib.sha256(target.read_bytes()).hexdigest(), 'probe03.img')
    target.replace(out/'probe03.img')
