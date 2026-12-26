"""Generate SM-T540 recovery and an Odin AP archive from our verified 35c."""
from pathlib import Path
import zipfile, gzip, hashlib, io, os, re, shlex, subprocess as sp, sys, tarfile, tempfile
d=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(d.parents[3]/'sm-t540-linux/tools'))
from boot_archive import archive_members,write_archive
mtg=None
installer=sys.argv[1:2]==['--file-installer']
if installer: sys.argv.pop(1)
manual=sys.argv[1:2]==['--manual-adb']
if manual: sys.argv.pop(1)
if sys.argv[1:]:
    if len(sys.argv)!=3 or sys.argv[1]!='--mtg-cert':raise SystemExit('usage: factory.py [--mtg-cert release.x509.pem]')
    mtg=Path(sys.argv[2]).read_bytes()
    if hashlib.sha256(mtg).hexdigest()!='efd45e07d29a13db60f6db46a6d8b7c42f65ed657b274a3e946c850766bc1399':
        raise ValueError('Unknown MindTheGapps certificate')
if manual and not mtg: raise ValueError('Need both trusted certificates')
if installer and not manual:raise ValueError('File installer needs manual-adb and both keys')
version='-release' if installer else '35g' if manual else '35f' if mtg else '35e'
out=d/('work/losrec'+version)
out.mkdir(exist_ok=True)
os.umask(0o077)
def require(cond):
    if not cond: raise ValueError('Recovery invariant failed')
if installer:
    import installer_policy
    installer_policy.build(d.parents[2],out)
def convert(blob,vm=False):
    items=archive_members(gzip.decompress(blob))[0]
    new=[]
    path=b'/dev/block/vdb' if vm else b'/dev/block/platform/soc/7c4000.sdhci/by-name/userdata'
    line=path+b' /data ext4 noatime,nosuid,nodev,discard wait,formattable,quota,fileencryption=aes-256-xts:aes-256-cts:v1\n'
    # Stock CACHE becomes Android /metadata. Wipe both on factory reset.
    meta=b'/dev/block/vdc' if vm else b'/dev/block/platform/soc/7c4000.sdhci/by-name/cache'
    line+=meta+b' /metadata ext4 nodev,noatime,nosuid wait,formattable\n'
    for n,m,b in items:
        if manual and n=='system/bin/recovery':
            require(hashlib.sha256(b).hexdigest()=='44106df58777f8ae625dde68234f0168acdf6b2204fe2a065667a8143b1f3def')
            b=(d/'work/losrec35g/recovery').read_bytes()
            require(b'Package may be unsafe' in b)
        if installer and n=='sepolicy':
            require(hashlib.sha256(b).hexdigest()=='035e8976525d831fc75849375e88a943ebed8a56199e8857e3e7cab3a0cdaa3a')
            b=(out/'policy-new').read_bytes()
        if mtg and n=='system/etc/security/otacerts.zip':
            store=io.BytesIO(b)
            with zipfile.ZipFile(store,'a') as z:
                require(z.namelist()==['t540.x509.pem'])
                z.writestr(zipfile.ZipInfo('mindthegapps.x509.pem'),mtg)
            b=store.getvalue()
        if n=='prop.default':
            b=re.sub(rb'eng\.[a-zA-Z0-9_-]+:',b'20261226:',b)
            b=re.sub(rb'eng\.[a-zA-Z0-9_-]+ test-keys',b'20261226 test-keys',b)
            b=re.sub(rb'(?m)^ro.build.user=.*$',b'ro.build.user=android',b)
            b=re.sub(rb'(?m)^ro.build.host=.*$',b'ro.build.host=lineage',b)
        if n=='system/etc/recovery.fstab':
            require(b' /metadata ' not in b and b' /cache ' not in b and b' /data ' not in b and b' /misc ' in b)
            b=b.rstrip()+b'\n'+line
        if n=='system/etc/mke2fs.conf.recovery':
            n='system/etc/mke2fs.conf'
            b=b.replace(b'extra_isize,uninit_bg',b'extra_isize,flex_bg,64bit,metadata_csum,encrypt,quota,project')
        new.append((n,m,b))
    files={n:b for n,m,b in new}
    if mtg:
        with zipfile.ZipFile(io.BytesIO(files['system/etc/security/otacerts.zip'])) as z:
            require(z.read('mindthegapps.x509.pem')==mtg and len(z.namelist())==2)
    require(len(files)==len(items) and files['system/etc/recovery.fstab'].endswith(line))
    require(b'encrypt,quota,project' in files['system/etc/mke2fs.conf'])
    raw=write_archive(new,0)
    require([(n,b) for n,m,b in archive_members(raw)[0]]==[(n,b) for n,m,b in new])
    return gzip.compress(raw+bytes(-len(raw)%512),compresslevel=6,mtime=0)
def unpack(f,path):
    return shlex.split(sp.check_output(['unpack_bootimg','--boot_img',f,'--out',path,'--format','mkbootimg'],text=True))
orig=d/'work/los-system49/ota35/dist/recovery-35c.img'
require(hashlib.sha256(orig.read_bytes()).hexdigest()=='b4a9162a82401b16773867f7be0c8ce23f27b6b6e95cb3e598ff87c4b3c2f88d')
vm=(d/'work/losrec35c/vm-only.gz').read_bytes()
require(hashlib.sha256(vm).hexdigest()=='2a0ca693b3ee7687afd928faa3624ba5dda61ba644568b68e5a51afa79e0e737')
(out/'vm-only.gz').write_bytes(convert(vm,True))
with tempfile.TemporaryDirectory(dir=out) as folder:
    tmp=Path(folder)
    args=unpack(orig,tmp)
    rd=tmp/'ramdisk'
    rd.write_bytes(convert(rd.read_bytes()))
    dest=tmp/'recovery.img'
    sp.run(['mkbootimg',*args,'--output',dest],check=True)
    salt=hashlib.sha256(dest.read_bytes()).hexdigest()
    with dest.open('ab') as f:f.write(b'SEANDROIDENFORCE')
    key=d.parents[3]/'t540-build/external/avb/test/data/testkey_rsa4096.pem'
    sp.run(['avbtool','add_hash_footer','--image',dest,'--partition_name','recovery','--partition_size','72744960','--algorithm','SHA256_RSA4096','--key',key,'--salt',salt],check=True)
    sp.run(['avbtool','verify_image','--image',dest,'--key',key],check=True)
    check=tmp/'check'
    require([v.replace(str(check),str(tmp)) for v in unpack(dest,check)]==args)
    for n in ('kernel','ramdisk','recovery_dtbo'):require((tmp/n).read_bytes()==(check/n).read_bytes())
    data=dest.read_bytes()
    require(len(data)==72744960)
    tar=tmp/('recovery.tar' if installer else f'recovery-{version}.tar')
    with tarfile.open(tar,'w',format=tarfile.USTAR_FORMAT) as t:
        info=tarfile.TarInfo('recovery.img')
        info.size=len(data)
        t.addfile(info,io.BytesIO(data))
    with tarfile.open(tar) as t:
        require(t.getnames()==['recovery.img'] and t.extractfile('recovery.img').read()==data)
    dest.replace(out/('recovery.img' if installer else f'recovery-{version}.img'))
    tar.replace(out/tar.name)
