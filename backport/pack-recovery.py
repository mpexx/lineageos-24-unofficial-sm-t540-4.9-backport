"""Pack SM-T540 recovery tests or the development system BOOT. No device I/O."""
import sys, gzip, hashlib, os, shlex, struct, subprocess as sp, tempfile
from pathlib import Path

os.umask(0o077)
D = Path(__file__).resolve().parents[1]
root = D.parents[3]
stock = root/'sm-t540-linux/work/stock'
if sys.argv[1:] not in ([], ['--system'], ['--system10'], ['--system13'], ['--system14'], ['--system22'], ['--system23'], ['--system25'], ['--system29'], ['--system30'], ['--system33'], ['--system37']):
    raise SystemExit('usage: pack-recovery.py [--system|--system10|--system13|--system14|--system22|--system23|--system25|--system29|--system30|--system33]')
system = bool(sys.argv[1:])
boot_only = sys.argv[1:] in (['--system10'], ['--system13'], ['--system14'], ['--system22'], ['--system23'], ['--system25'], ['--system29'], ['--system30'], ['--system33'], ['--system37'])
base = D/('work/los-system49' if system else 'work/losrec49')
w = base/sys.argv[1][2:] if boot_only else base
version = w.name.encode() if boot_only else (b'system01' if system else b'recovery01')
key = root/'t540-build/external/avb/test/data/testkey_rsa4096.pem'
ramdisk = ((w if version==b'system37' else base)/'ramdisk.gz').read_bytes()
dt = (stock/'base.dtb').read_bytes()

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest(data):
    return hashlib.sha256(data).hexdigest()

check(digest(dt)=='9a8dc09d7d62bb3f295b249c87721bcf4d9ed7de0b4d291492821a26438e3723','T540 DTB')
if boot_only:
    check(digest(ramdisk)==('2202db37e39fed4350fb21318cb70850bd09cc28507a95d3d6b5d22b72c5a178' if version==b'system37' else '89606a89597e9771f09d157a932c1d9e6a9ac6c0ea0ff601d3c21c8b5e37265e'),'first-stage ramdisk')
    check(digest((base/'boot.img').read_bytes())=='02e76f9608dec4f2358f5cea0c9cdea4d48f5c16ffd30e12aafd542def020677','system01 fallback')
    check((w/'kernel/system.cpio.gz').read_bytes()==ramdisk,'unchanged initramfs')
if version in (b'system14', b'system22', b'system23', b'system25', b'system29', b'system30', b'system33', b'system37'):
    check(digest((base/'system13/boot.img').read_bytes())=='2308c28ca568c170458e0755b562268702932893599845ea4d53885f58aad694','system13 fallback')
if version in (b'system22', b'system23', b'system25', b'system29', b'system30', b'system33', b'system37'):
    check(digest((base/'system14/boot.img').read_bytes())=='3d5e272a8006980c32cee5dac06df0c305ec95bccae64306408cff14c063f0fb','system14 fallback')
    flags = (w/'kernel/drivers/fingerprint/.gf_common.o.cmd').read_text()
    check('-DENABLE_SENSORS_FPRINT_SECURE' in flags, 'secure fingerprint build')
    config22 = (w/'kernel/.config').read_text().splitlines()
    check('CONFIG_SENSORS_GW32X=y' in config22 and '# CONFIG_SENSORS_ET5XX is not set' in config22, 'Goodix')
    if version in (b'system23', b'system25', b'system29', b'system30', b'system33', b'system37'):
        check('CONFIG_GPIO_PCAL6524=y' in config22, 'T540 GPIO expander')
    if version in (b'system25', b'system29', b'system30', b'system33', b'system37'):
        audio = w/'kernel/techpack/audio/asoc'
        flags = (audio/'.sdm660-common.o.cmd').read_text()
        check('sdm710autoconf_gtactivexl.h' in flags, 'T540 audio header')
        data = (audio/'sdm660-common.o').read_bytes()
        check(b'cs35l41-codec.4.auto' in data and b'cs35l41-codec.8.auto' not in data, 'stereo codec table')
def package(part, size, ref):
    embedded = part == 'boot'
    path = stock/(part+'.img')
    original = path.read_bytes()
    check(len(original)==size and digest(original)==ref,'CWJ1 '+part)
    kernel = (w/('kernel/arch/arm64/boot/Image.gz' if embedded else 'external-Image.gz')).read_bytes()
    image = gzip.decompress(kernel)
    config = (w/('kernel/.config' if embedded else 'external.config')).read_text().splitlines()
    if version in (b'system33', b'system37'):
        check('CONFIG_LEDS_SM5705=y' in config and (w/'kernel/drivers/leds/leds-sm5705.o').is_file(), 'T540 flash LED')
    if version in (b'system30', b'system33', b'system37'):
        check(b'psq=%x ipk=%x vpk=%x cal=%x' in image, 'power snapshot')
    if version in (b'system29', b'system30', b'system33', b'system37'):
        check(b'T540AMP pwr=' in image, 'amplifier snapshot')
    check(image[56:60]==b'ARM\x64' and b'Linux version 4.9.337-t540-los24-'+version in image, 'kernel identity')
    off, span = struct.unpack_from('<QQ',image,8)
    check(off==0x80000 and len(image)<=span and off+span<=0x5700000,'r03 early RAM window')
    check(image.count(ramdisk)==int(embedded) and b'T540-LOS24-probe' not in image, 'embedded archive')
    for opt in ('ESE_SECURE=y','ESE_SPI_GPIO_START=0','ESE_SPI_GPIO_END=3','ESE_SPI_NUMBER=1',
                'RD_GZIP=y','INITRAMFS_IGNORE_SKIP_FLAG=y','SEC_GTACTIVEXLWIFI_EUR_PROJECT=y',
                'SECURITY_SELINUX=y','USB_CONFIGFS_F_FS=y','ANDROID_BINDERFS=y',
                'PANEL_HX8279_TV101WUM_WUXGA=y','TOUCHSCREEN_STM_FTS1BA90=y'):
        check('CONFIG_'+opt in config,opt)
    check('# CONFIG_FW_LOADER_USER_HELPER_FALLBACK is not set' in config,'firmware timeout')
    if system:
        for option in ('KEYS','FS_ENCRYPTION','EXT4_FS_ENCRYPTION','EXT4_FS_SECURITY',
                       'CRYPTO_AES','CRYPTO_CTS','CRYPTO_XTS','QUOTA'):
            check('CONFIG_'+option+'=y' in config,option)
        check('CONFIG_INITRAMFS_SOURCE="system.cpio.gz"' in config,'system archive')
    with tempfile.TemporaryDirectory(dir=w) as folder:
        tmp=Path(folder)
        def unpack(src, dest):
            return shlex.split(sp.check_output(['unpack_bootimg','--boot_img',src,'--out',dest,'--format','mkbootimg'],text=True))
        args=unpack(path,tmp)
        check(args[args.index('--header_version')+1]=='1','header')
        check(dt in (tmp/'kernel').read_bytes(), 'model DTB')
        payload_dt = dt
        if system:
            # Android 17 does not consume Samsung's androidboot.bootdevice.
            tree = tmp/'system.dtb'
            tree.write_bytes(dt)
            prop = ['/firmware/android','boot_devices']
            controller = 'soc/7c4000.sdhci'
            sp.run(['fdtput','-t','s',tree,*prop,controller],check=True)
            check(sp.check_output(['fdtget',tree,*prop],text=True).strip()==controller,'eMMC')
            payload_dt = tree.read_bytes()
        (tmp/'kernel').write_bytes(kernel+payload_dt)
        if not embedded:
            check(digest((tmp/'recovery_dtbo').read_bytes())=='7b1f3796414229dcbb11c91f19acf29558ed42614999efd56b9b4ea6a478c425','CWJ1 recovery DTBO')
            (tmp/'ramdisk').write_bytes(ramdisk)
        target=tmp/(part+'.img')
        sp.run(['mkbootimg',*args,'--output',target],check=True)
        payload=target.read_bytes()
        check(len(payload)+65536<size,'partition headroom')
        with target.open('ab') as f:
            f.write(b'SEANDROIDENFORCE')
        sp.run(['avbtool','add_hash_footer','--image',target,'--partition_name',part,'--partition_size',str(size),
                '--algorithm','SHA256_RSA4096','--key',key,'--salt',digest(payload)],check=True)
        sp.run(['avbtool','verify_image','--image',target,'--key',key],check=True)
        dest=tmp/'checked'
        check(target.stat().st_size==size,'size')
        new=unpack(target,dest)
        check([s.replace(str(dest),str(tmp)) for s in new]==args,'header round trip')
        check((dest/'kernel').read_bytes()==kernel+payload_dt,'kernel round trip')
        if version in (b'system13', b'system14', b'system22', b'system23', b'system25', b'system29', b'system30', b'system33', b'system37'):
            from caf.gpu_firmware import verify_kernel
            for option in ('FW_LOADER','QCOM_KGSL','QCOM_KGSL_IOMMU','ION','ION_MSM','MSM_PIL'):
                check('CONFIG_'+option+'=y' in config,option)
            packed_kernel = (dest/'kernel').read_bytes()[:-len(payload_dt)]
            verify_kernel(gzip.decompress(packed_kernel),config,w/'kernel/System.map')
        if version in (b'system14', b'system22', b'system23', b'system25', b'system29', b'system30', b'system33', b'system37'):
            check(digest(payload_dt)=='3597a17c0eb3a8bfe571b2f2012ced5998b965746752fedb2594f7a693b077d2','system13 DTB')
            for option in ('CFG80211','QCA_CLD_WLAN','ICNSS','CNSS_UTILS','CNSS_GENL',
                           'MSM_QMI_INTERFACE','MSM_PIL_MSS_QDSP6V5','WCNSS_MEM_PRE_ALLOC'):
                check('CONFIG_'+option+'=y' in config,option)
            for path in (b'/vendor/firmware',b'/vendor/firmware_mnt/image',b'/vendor/firmware-modem/image',
                         b'wlan/qca_cld/WCNSS_qcom_cfg.ini',b'boot_wlan'):
                check(path+b'\0' in image, path)
            for marker in (b'icnss probed',b'icnss %s ret=%d',b'boot_wlan sysfs ret=%d',
                           b'qcacld load requested',b'qcacld load failed',b'qcacld loaded'):
                check(b'T540WIFI '+marker+b'\n' in image, marker)
            print(version.decode()+': verified system13 DTB, WLAN drivers, search paths and startup markers')
        if not embedded:
            check((dest/'ramdisk').read_bytes()==ramdisk,'initrd round trip')
            check((dest/'recovery_dtbo').read_bytes()==(tmp/'recovery_dtbo').read_bytes(),'dtbo round trip')
        sp.run(['mkbootimg',*new,'--output',tmp/'roundtrip'],check=True)
        check((tmp/'roundtrip').read_bytes()==payload,'repack')
        out=w/(part+'.img')
        target.replace(out)
        return digest(out.read_bytes())+'  '+out.name

hashes=[] if system else [package('recovery',72744960,'b1aecad4d64c834d78c0c3873aa47ec81bc523c5293d57621a2a3fd237734ee2')]
if system and not boot_only:
    for name in ('system','product','vendor'):
        file = w/(name+'.img')
        with file.open('rb') as src:
            magic,major,_,_,_,block,blocks = struct.unpack('<I4H2I',src.read(20))
            expected = {'system':9633792, 'product':1228800, 'vendor':1835008}
            check(magic == 0xed26ff3a and major == 1 and block*blocks == expected[name]*512,name+' size')
            src.seek(0)
            hashes.append(hashlib.file_digest(src,'sha256').hexdigest()+'  '+file.name)
hashes.append(package('boot',67108864,'18e0646d246e848ec600493303b4b1ce76004c830921937dedcd3a3c6514d9c9'))
(w/('BOOT.sha256' if version in (b'system13', b'system14', b'system22', b'system23', b'system25', b'system29', b'system30', b'system33', b'system37') else 'SHA256SUMS')).write_text('\n'.join(hashes)+'\n')
print(*hashes,sep='\n')
