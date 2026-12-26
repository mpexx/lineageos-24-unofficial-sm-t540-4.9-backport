"""Verify the recovery signature, run the exact transfer code on regular files."""
from pathlib import Path
import tempfile, subprocess as sp, struct, zipfile, shutil, os
os.umask(0o077)
w=Path(__file__).resolve().parents[2]/'work/los-system49/ota35'
pkg=w/'dist/lineage-24.0-system35-gtactivexlwifi.zip'
cert=w.parent/'private-ota35/ota.x509.pem'
if os.environ.get('T540_RELEASE') == '36':
    w=w.parent/'ota36'
    pkg,= (w/'dist').glob('lineage-24.0-????????-UNOFFICIAL-gtactivexlwifi.zip')
if os.environ.get('T540_RELEASE') == '36e':
    w=w.parent/'ota36e'
    pkg,= (w/'dist').glob('lineage-24.0-????????-UNOFFICIAL-r2-gtactivexlwifi.zip')
if os.environ.get('T540_RELEASE') == '37':
    w=w.parent/'ota37'
    pkg,= (w/'dist').glob('lineage-24.0-????????-UNOFFICIAL-gtactivexlwifi.zip')
def require(ok, msg):
    if not ok:
        raise ValueError(msg)
with tempfile.TemporaryDirectory(dir=w) as t:
    tmp=Path(t)
    with pkg.open('rb') as f:
        f.seek(-6,2)
        offset, magic, size=struct.unpack('<HHH',f.read(6))
        require(magic==65535 and 6<offset<=size,'OTA footer')
        f.seek(-size-22,2)
        eocd=f.read()
        require(eocd.startswith(b'PK\x05\x06') and eocd.count(b'PK\x05\x06')==1,'EOCD')
        (tmp/'signature').write_bytes(eocd[-offset:-6])
    with sp.Popen(['head','-c',str(pkg.stat().st_size-size-2),pkg],stdout=sp.PIPE) as data:
        sp.run(['openssl','cms','-verify','-binary','-noverify','-nointern','-certfile',cert,
                '-inform','DER','-in',tmp/'signature','-content','/dev/stdin','-out','/dev/null'],
                stdin=data.stdout,check=True)
        require(data.wait()==0,'signed stream')
    names=('system','vendor','boot') if w.name=='ota37' else ('system','vendor','product','boot')
    with zipfile.ZipFile(pkg) as z:
        require(z.read('META-INF/com/android/otacert')==cert.read_bytes(),'cert')
        require(z.read('META-INF/com/google/android/update-binary')==(w/'update-binary').read_bytes(),'installer')
        require(len(z.namelist())==4+len(names) and len(set(z.namelist()))==len(z.namelist()) and
                {n for n in z.namelist() if n.endswith('.img.gz')}=={n+'.img.gz' for n in names},'members')
        for n in names:
            with (tmp/(n+'.test')).open('wb') as f:
                f.truncate((w/(n+'.raw')).stat().st_size)
        def reject(path,reason):
            result=sp.run([w/'host-test','3','1',path],cwd=tmp,stdout=sp.PIPE)
            require(result.returncode==1 and reason in result.stdout and b'Writing' not in result.stdout,result.stdout)
            require(not any(p.stat().st_blocks for p in (tmp/(n+'.test') for n in names)),'negative test wrote data')
        meta=tmp/'metadata.test'
        with meta.open('wb') as f: f.truncate(419430400)
        sp.run(['mkfs.ext4','-q','-F','-b','4096','-I','256',meta],check=True)
        sp.run(['debugfs','-w','-R','ea_set / security.selinux u:object_r:cache_file:s0',meta],check=True)
        before=sp.check_output(['sha256sum',meta])
        reject(pkg,b'Samsung CACHE detected')
        require(sp.check_output(['sha256sum',meta])==before,'metadata changed')
        sp.run(['mkfs.ext4','-q','-F','-b','4096','-I','256',meta],check=True)
        (tmp/'boot.test').write_bytes(b'')
        reject(pkg,b'SEEK_END')
        with (tmp/'boot.test').open('wb') as f: f.truncate(67108864)
        with zipfile.ZipFile(tmp/'bad.zip','w') as bad:
            bad.writestr('system.img.gz',b'invalid')
        reject(tmp/'bad.zip',b'Z_STREAM_END')
        print('PASS wrong size and corrupted stream rejected without writes',flush=True)
    sp.run([w/'host-test','3','1',pkg],cwd=tmp,check=True)
    for n in names:
        sp.run(['cmp',w/(n+'.raw'),tmp/(n+'.test')],check=True)
    print('PASS',len(names),'raw partition images matched')
