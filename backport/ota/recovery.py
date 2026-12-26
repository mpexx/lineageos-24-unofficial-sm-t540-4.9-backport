"""Repack the verified external-ramdisk SM-T540 Lineage Recovery, never BOOT."""
import gzip, hashlib, io, os, shlex, subprocess as sp, sys, tempfile, zipfile
from pathlib import Path
os.umask(0o077)
d = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(d.parents[3]/'sm-t540-linux/tools'))
from boot_archive import archive_members, write_archive
base = d/'work/losrec49'
w = d/'work/los-system49/ota35'
if sys.argv[1:] not in ([], ['--swap-keys']):
    raise SystemExit('usage: recovery.py [--swap-keys]')
swap = '--swap-keys' in sys.argv
vm = d/('work/losrec35c' if swap else 'work/losrec35b')
vm.mkdir(exist_ok=True)
cert = (w.parent/'private-ota35/ota.x509.pem').read_bytes()
with zipfile.ZipFile(w/'dist/lineage-24.0-system35-gtactivexlwifi.zip') as pkg:
    if pkg.read('META-INF/com/android/otacert') != cert:
        raise ValueError('OTA signing certificate mismatch')
store = io.BytesIO()
with zipfile.ZipFile(store,'w') as z:
    z.writestr(zipfile.ZipInfo('t540.x509.pem'),cert)
def checked(path,sha):
    b = path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=sha:
        raise ValueError(path)
    return b
def pack(blob, virtual=False):
    misc = b'/dev/block/vda' if virtual else b'/dev/block/platform/soc/7c4000.sdhci/by-name/misc'
    bcb = misc + b' /misc emmc defaults defaults\n'
    rotation = b'ro.minui.default_rotation=ROTATION_DOWN'
    entries,_ = archive_members(gzip.decompress(blob))
    out = []
    for name,f,b in entries:
        if swap and name=='system/lib64/librecovery_ui.so':
            if hashlib.sha256(b).hexdigest()!='bc9fcca149597d6368b6b7366bc092e589617f3968f28eba264b80a0bde26bf9':
                raise ValueError('unexpected recovery UI')
            b=(vm/'librecovery_ui.so').read_bytes()
        if name=='prop.default':
            if b'ro.minui.default_rotation=' in b:
                raise ValueError('conflicting display orientation')
            b=b.rstrip(b'\n')+b'\n'+rotation+b'\n'
        if name=='system/etc/security/otacerts.zip':
            b=store.getvalue()
        if name=='system/etc/recovery.fstab':
            b=b''.join(f'/dev/block/platform/soc/7c4000.sdhci/by-name/{n} /{n} ext4 ro,noload wait\n'.encode() for n in ('system','product','vendor'))
            b+=bcb
            fields=f.copy()
            fields[0]=max(e[1][0] for e in entries)+1
            fields[4]=1
            out.append(('system/etc/t540-ota35',fields,b'gtactivexlwifi\n'))
        out.append((name,f,b))
    raw=write_archive(out,0)
    raw+=bytes(-len(raw)%512)
    files={n:b for n,_,b in archive_members(raw)[0]}
    if files['system/etc/recovery.fstab'].splitlines().count(bcb.strip()) != 1 or rotation not in files['prop.default'].splitlines():
        raise ValueError('missing BCB or rotation')
    if files['system/etc/security/otacerts.zip']!=store.getvalue() or 'system/etc/t540-ota35' not in files:
        raise ValueError('missing OTA files')
    return gzip.compress(raw,compresslevel=6,mtime=0)
checked(base/'recovery.img','aa14ee81b8e1a152b7b1e187404037f68c305946e328964836f492403b779e16')
(vm/'vm-only.gz').write_bytes(pack(checked(base/'vm-only.gz','96bf464e6ef899fb4c86c96c37577410fde7933b63b4cfd07282ddbe1952b4d8'),virtual=True))
key=d.parents[3]/'t540-build/external/avb/test/data/testkey_rsa4096.pem'
def unpack(src,dst):
    return shlex.split(sp.check_output(['unpack_bootimg','--boot_img',src,'--out',dst,'--format','mkbootimg'],text=True))
with tempfile.TemporaryDirectory(dir=w) as temp:
    tmp=Path(temp)
    args=unpack(base/'recovery.img',tmp)
    rd=tmp/'ramdisk'
    rd.write_bytes(pack(checked(rd,'a69a9cdfbab9e5f3e1b39035bf872a488c3d136f486e5155e828eb167c31f276')))
    dest=tmp/'recovery.img'
    sp.run(['mkbootimg',*args,'--output',dest],check=True)
    salt=hashlib.sha256(dest.read_bytes()).hexdigest()
    with dest.open('ab') as f:
        f.write(b'SEANDROIDENFORCE')
    sp.run(['avbtool','add_hash_footer','--image',dest,'--partition_name','recovery','--partition_size','72744960','--algorithm','SHA256_RSA4096','--key',key,'--salt',salt],check=True)
    sp.run(['avbtool','verify_image','--image',dest,'--key',key],check=True)
    check=tmp/'check'
    again=unpack(dest,check)
    if [v.replace(str(check),str(tmp)) for v in again]!=args or any((tmp/n).read_bytes()!=(check/n).read_bytes() for n in ('kernel','ramdisk','recovery_dtbo')):
        raise ValueError('Recovery round trip failed')
    dest.replace(w/'dist'/('recovery-35c.img' if swap else 'recovery-35b.img'))
